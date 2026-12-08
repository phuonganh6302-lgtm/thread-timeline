#!/usr/bin/env python3
"""
Path Audit Tool for Threads Timeline Builder Diagnostic XMEML files.

Inspects raw XML encoding/BOM/escaping, decodes every <pathurl> into a Windows
absolute path, checks os.path.exists()/Path.exists(), detects double-encoding or
invalid URI escaping, and produces a structured Markdown + JSON audit report.

Important distinction:
  1. XML path validity (UTF-8, no BOM, proper &amp; XML text escaping,
     single UTF-8 percent-encoding in <pathurl>, no double-encoding).
  2. Filesystem resolution (decoded path exists via os.path.exists / Path.exists).
  3. Adobe Premiere Pro recognition (only verified by actual Premiere import).
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.parse
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent

_DOUBLE_ENCODED_RE = re.compile(r"%25[0-9A-Fa-f]{2}")
_PERCENT_TOKEN_RE = re.compile(r"%([0-9A-Fa-f]{2})")
_UNESCAPED_XML_AMP_RE = re.compile(r"&(?!amp;|lt;|gt;|quot;|apos;|#\d+;|#x[0-9A-Fa-f]+;)")
_RAW_PATHURL_RE = re.compile(r"<pathurl>(.*?)</pathurl>", flags=re.DOTALL)


def classify_uri_style(pathurl: str) -> str:
    if pathurl.startswith("file://localhost/"):
        rest = pathurl[len("file://localhost/") :]
        if len(rest) >= 4 and rest[0].isalpha() and rest[1:4].lower() == "%3a":
            return "premiere_localhost_c3a (file://localhost/C%3a/...)"
        if len(rest) >= 2 and rest[0].isalpha() and rest[1] == ":":
            return "generator_localhost_c_colon (file://localhost/C:/...)"
        return "localhost_other"
    if pathurl.startswith("file:///"):
        rest = pathurl[len("file:///") :]
        if len(rest) >= 4 and rest[0].isalpha() and rest[1:4].lower() == "%3a":
            return "triple_slash_c3a (file:///C%3a/...)"
        if len(rest) >= 2 and rest[0].isalpha() and rest[1] == ":":
            return "triple_slash_c_colon (file:///C:/...)"
        return "triple_slash_posix"
    return "non_file_uri"


def validate_pathurl_encoding(pathurl: str) -> list[str]:
    """Validate URI percent-encoding rules (no raw space/# /non-ASCII, no double-encoding, valid UTF-8)."""
    issues: list[str] = []
    if not pathurl.startswith("file://"):
        issues.append("NOT_FILE_URI")
        return issues

    if " " in pathurl:
        issues.append("UNENCODED_SPACE")
    if "#" in pathurl:
        issues.append("UNENCODED_HASH")
    if "&" in pathurl:
        issues.append("UNENCODED_AMPERSAND_IN_URI")
    if any(ord(ch) > 127 for ch in pathurl):
        issues.append("UNENCODED_NON_ASCII")
    if "\\" in pathurl:
        issues.append("BACKSLASH_IN_URI")
    if _DOUBLE_ENCODED_RE.search(pathurl):
        issues.append("DOUBLE_ENCODED (%25XX)")

    # Check malformed '%' not followed by 2 hex digits
    i = 0
    while i < len(pathurl):
        if pathurl[i] == "%":
            if i + 2 >= len(pathurl) or not all(
                c in "0123456789abcdefABCDEF" for c in pathurl[i + 1 : i + 3]
            ):
                issues.append("MALFORMED_PERCENT_ESCAPE")
                break
            i += 3
        else:
            i += 1

    try:
        urllib.parse.unquote(pathurl, encoding="utf-8", errors="strict")
    except UnicodeDecodeError:
        issues.append("INVALID_UTF8_PERCENT_SEQUENCE")

    return issues


def decode_file_uri_to_windows_path(pathurl: str) -> str:
    """Decode file:// URI (both C:/ and C%3a/ forms) into a Windows absolute path string."""
    parsed = urllib.parse.urlparse(pathurl)
    if parsed.scheme != "file":
        return pathurl
    raw_path = parsed.path
    decoded = urllib.parse.unquote(raw_path, encoding="utf-8", errors="replace")
    # Convert '/C:/foo/bar' or '/C%3a/foo/bar' -> 'C:\foo\bar'
    if len(decoded) >= 3 and decoded[0] == "/" and decoded[1].isalpha() and decoded[2] == ":":
        win = decoded[1].upper() + decoded[2:]
        return win.replace("/", "\\")
    return decoded


def _resolve_workspace_candidate(decoded_path: str, workspace_root: Path) -> Path | None:
    """Map portable Windows paths like C:\\Threads_Timeline_Sample\\test_assets\\... to workspace files."""
    normalized = decoded_path.replace("\\", "/")
    for marker in ("diagnostics/", "test_assets/", "derived_audio/"):
        idx = normalized.find(marker)
        if idx != -1:
            candidate = workspace_root / normalized[idx:]
            return candidate
    return None


def audit_xml_file(xml_path: Path, workspace_root: Path | None = None) -> dict[str, Any]:
    ws_root = workspace_root or REPO_ROOT
    raw_bytes = xml_path.read_bytes()

    bom_type: str | None = None
    if raw_bytes.startswith(b"\xef\xbb\xbf"):
        bom_type = "UTF-8 BOM (EF BB BF)"
    elif raw_bytes.startswith(b"\xff\xfe"):
        bom_type = "UTF-16 LE BOM"
    elif raw_bytes.startswith(b"\xfe\xff"):
        bom_type = "UTF-16 BE BOM"

    file_level_errors: list[str] = []
    if bom_type:
        file_level_errors.append(f"BOM_PRESENT: {bom_type}")

    try:
        raw_text = raw_bytes.decode("utf-8-sig" if bom_type == "UTF-8 BOM (EF BB BF)" else "utf-8")
        utf8_valid = True
    except UnicodeDecodeError as exc:
        return {
            "file": xml_path.name,
            "utf8_valid": False,
            "bom": bom_type,
            "well_formed": False,
            "file_level_errors": [f"INVALID_UTF8_BYTES: {exc}"],
            "entries": [],
        }

    # Check raw XML text before ET parsing (e.g. unescaped '&' or raw '&amp;' inside <pathurl>)
    raw_pathurl_matches = [m.group(1) for m in _RAW_PATHURL_RE.finditer(raw_text)]
    for raw_pu in raw_pathurl_matches:
        if "&amp;" in raw_pu:
            file_level_errors.append(f"XML_ENTITY_IN_PATHURL: {raw_pu}")
        elif _UNESCAPED_XML_AMP_RE.search(raw_pu):
            file_level_errors.append(f"UNESCAPED_AMP_IN_RAW_PATHURL: {raw_pu}")

    if _UNESCAPED_XML_AMP_RE.search(raw_text):
        file_level_errors.append("UNESCAPED_XML_AMPERSAND_IN_DOCUMENT")

    try:
        root = ET.fromstring(raw_text)
        well_formed = True
    except ET.ParseError as exc:
        return {
            "file": xml_path.name,
            "utf8_valid": utf8_valid,
            "bom": bom_type,
            "well_formed": False,
            "file_level_errors": file_level_errors + [f"XML_PARSE_ERROR: {exc}"],
            "entries": [],
        }

    # Map file@id -> pathurl from full definitions
    file_defs: dict[str, str] = {}
    for f_el in root.iter("file"):
        fid = f_el.get("id")
        pu = f_el.findtext("pathurl")
        if fid and pu is not None and fid not in file_defs:
            file_defs[fid] = pu

    entries: list[dict[str, Any]] = []
    for ci in root.iter("clipitem"):
        cid = ci.get("id") or ""
        clip_name = ci.findtext("name") or ""
        f_el = ci.find("file")
        if f_el is None:
            continue
        fid = f_el.get("id") or ""
        direct_pu = f_el.findtext("pathurl")
        is_backref = direct_pu is None
        pathurl = direct_pu if direct_pu is not None else file_defs.get(fid, "")

        errors: list[str] = []
        if not pathurl:
            errors.append("MISSING_PATHURL")
            decoded = ""
            uri_style = "missing"
            exists_host = False
            exists_ws = False
        else:
            errors.extend(validate_pathurl_encoding(pathurl))
            uri_style = classify_uri_style(pathurl)
            decoded = decode_file_uri_to_windows_path(pathurl)
            exists_host = os.path.exists(decoded) and Path(decoded).exists()
            ws_candidate = _resolve_workspace_candidate(decoded, ws_root)
            exists_ws = bool(ws_candidate and ws_candidate.exists())
            if not exists_host and not exists_ws:
                errors.append("TARGET_FILE_NOT_FOUND")

        entries.append(
            {
                "clipitem_id": cid,
                "file_id": fid,
                "is_file_ref": is_backref,
                "clip_name": clip_name,
                "pathurl": pathurl,
                "uri_style": uri_style,
                "decoded_windows_path": decoded,
                "exists_host_os": exists_host,
                "exists_workspace": exists_ws,
                "xml_path_valid": len([e for e in errors if e not in ("TARGET_FILE_NOT_FOUND",)]) == 0 and well_formed,
                "errors": errors,
            }
        )

    return {
        "file": xml_path.name,
        "utf8_valid": utf8_valid,
        "bom": bom_type or "None",
        "well_formed": well_formed,
        "file_level_errors": file_level_errors,
        "total_clip_file_refs": len(entries),
        "unique_file_urls": len({e["pathurl"] for e in entries if e["pathurl"]}),
        "xml_valid_paths": sum(1 for e in entries if e["xml_path_valid"]),
        "host_exists_count": sum(1 for e in entries if e["exists_host_os"]),
        "workspace_exists_count": sum(1 for e in entries if e["exists_workspace"]),
        "entries": entries,
    }


def render_markdown_report(audits: list[dict[str, Any]]) -> str:
    lines: list[str] = []
    lines.append("# PATH AUDIT RESULTS — XMEML Media Path & Special Character Investigation\n")
    lines.append(
        "Báo cáo tách biệt 3 lớp kiểm chứng cho toàn bộ `<pathurl>` trong các file XML chẩn đoán:\n"
        "1. **XML path hợp lệ**: UTF-8 sạch (không BOM), escape `&amp;` đúng trong XML text, "
        "percent-encode UTF-8 đơn lần trong `<pathurl>` (không khoảng trắng/`#`/`&`/non-ASCII thô, không double-encoded `%25XX`).\n"
        "2. **Đường dẫn trỏ đúng file (`exists`)**: Tách rõ `exists_host_os` (`os.path.exists()`/`Path.exists()` trên OS đang chạy script) "
        "và `exists_workspace` (file thực tế tồn tại trong cây thư mục project).\n"
        "3. **Premiere thực sự nhận diện media**: Chỉ được xác nhận qua thao tác `File -> Import` trong Adobe Premiere Pro "
        "(không suy đoán từ `Path.exists()`).\n"
    )

    lines.append("## 1. Tổng quan kiểm toán từng file XML\n")
    lines.append(
        "| File XML | UTF-8 / BOM | Well-formed | Số clip refs | XML path hợp lệ | `exists` (Host OS) | `exists` (Workspace) | Lỗi XML / Encoding |"
    )
    lines.append("| :--- | :--- | :--- | ---: | ---: | ---: | ---: | :--- |")
    for a in audits:
        fl_err = ", ".join(a.get("file_level_errors", [])) or "Không có"
        bom_txt = f"UTF-8 / {a.get('bom', 'None')}" if a.get("utf8_valid") else "INVALID UTF-8"
        n = a.get("total_clip_file_refs", 0)
        lines.append(
            f"| `{a['file']}` | {bom_txt} | {'PASS' if a.get('well_formed') else 'FAIL'} | "
            f"{n} | {a.get('xml_valid_paths', 0)}/{n} | {a.get('host_exists_count', 0)}/{n} | "
            f"{a.get('workspace_exists_count', 0)}/{n} | {fl_err} |"
        )

    lines.append("\n## 2. Bảng chi tiết từng `<clipitem>` / `<pathurl>` (các nhóm chẩn đoán trọng tâm)\n")
    focus_prefixes = (
        "02_premiere_reference_control.xml",
        "04_generated_single_png.xml",
        "uri_01_",
        "uri_02_",
        "uri_03_",
        "11_full_tracks_7v_6a.xml",
        "12_full_timeline_special_chars.xml",
        "12a_",
        "12b_",
        "12c_",
        "12d_",
        "12e_",
        "12f_",
    )
    for a in audits:
        if not a["file"].startswith(focus_prefixes):
            continue
        lines.append(f"### `{a['file']}`\n")
        lines.append(
            "| clipitem ID | file ID | pathurl | decoded Windows path | exists (Host / Workspace) | lỗi nếu có |"
        )
        lines.append("| :--- | :--- | :--- | :--- | :--- | :--- |")
        # For 12a-12f, show clipitem-v2-1 (the mutated file) + note others match Test 11, or show all unique file defs
        entries = a["entries"]
        if a["file"].startswith(("12a_", "12b_", "12c_", "12d_", "12e_", "12f_")):
            entries = [e for e in entries if e["clipitem_id"] == "clipitem-v2-1"]
            lines.append(
                f"_(*Ghi chú: 25 clipitems còn lại giữ nguyên y hệt `11_full_tracks_7v_6a.xml`; "
                f"bảng dưới hiển thị clipitem duy nhất thay đổi: `clipitem-v2-1`*)_\n"
            )
        for e in entries:
            fid_label = f"`{e['file_id']}`" + (" *(ref)*" if e["is_file_ref"] else "")
            err_txt = ", ".join(e["errors"]) if e["errors"] else "Không có"
            ex_txt = f"{e['exists_host_os']} / {e['exists_workspace']}"
            lines.append(
                f"| `{e['clipitem_id']}` | {fid_label} | `{e['pathurl']}` | "
                f"`{e['decoded_windows_path']}` | {ex_txt} | {err_txt} |"
            )
        lines.append("")

    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Audit XMEML <pathurl> URIs, encoding, BOM, and file existence.")
    parser.add_argument(
        "xml_files",
        nargs="*",
        help="XML files to audit (defaults to all *.xml in diagnostics/ plus Threads_Timeline_Sample.xml).",
    )
    parser.add_argument(
        "--workspace",
        default=str(REPO_ROOT),
        help="Workspace root for verifying asset existence relative to project tree.",
    )
    parser.add_argument(
        "--md-out",
        default=str(Path(__file__).resolve().parent / "PATH_AUDIT_RESULTS.md"),
        help="Output Markdown audit path (default: diagnostics/PATH_AUDIT_RESULTS.md).",
    )
    parser.add_argument(
        "--json-out",
        default=str(Path(__file__).resolve().parent / "path_audit_results.json"),
        help="Output JSON audit path (default: diagnostics/path_audit_results.json).",
    )
    args = parser.parse_args()

    ws_root = Path(args.workspace).resolve()
    if args.xml_files:
        targets = [Path(p) for p in args.xml_files]
    else:
        diag_dir = Path(__file__).resolve().parent
        targets = sorted(diag_dir.glob("*.xml"))
        sample_xml = ws_root / "Threads_Timeline_Sample.xml"
        if sample_xml.is_file():
            targets.append(sample_xml)

    audits = [audit_xml_file(p, workspace_root=ws_root) for p in targets]

    md_text = render_markdown_report(audits)
    Path(args.md_out).write_text(md_text, encoding="utf-8")
    Path(args.json_out).write_text(
        json.dumps(audits, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    for a in audits:
        n = a.get("total_clip_file_refs", 0)
        print(
            f"{a['file']:42s} wf={a.get('well_formed')} bom={a.get('bom')} "
            f"xml_valid={a.get('xml_valid_paths')}/{n} host_exists={a.get('host_exists_count')}/{n} "
            f"ws_exists={a.get('workspace_exists_count')}/{n} file_errs={a.get('file_level_errors')}"
        )


if __name__ == "__main__":
    main()
