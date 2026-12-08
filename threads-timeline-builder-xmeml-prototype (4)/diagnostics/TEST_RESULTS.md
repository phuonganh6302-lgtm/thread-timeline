# TEST RESULTS — Premiere Pro XMEML Controlled Diagnostic (Tests 00–12)

Tài liệu này ghi nhận kết quả kiểm thử thực tế trên Adobe Premiere Pro cho bộ chẩn đoán `00`–`07` và mở rộng thêm **Tests 08–12** (kèm `10B`) lấy **Test 07 đã PASS** làm nền.

**Nguyên tắc bảo toàn**: Không sửa Production Generator (`prototype.py`, `generate_test_assets.py`, `test_timeline.py`, `run_prototype_windows.bat`, `Threads_Timeline_Sample.xml`, `/TEST_RESULTS.md`).

---

## 1. Ghi nhận kết quả Test 00–07 hiện tại

| Test | File XML | Trạng thái Premiere Pro | Ghi chú xác minh |
| :--- | :--- | :--- | :--- |
| **Test 00** | `00_original_generated.xml` | **FAIL (báo cáo ban đầu)** | Lỗi: `"The project appears to be damaged, it cannot be opened."` *(Cần xác nhận nếu bạn chưa chạy lại riêng file `00` trong lượt mới nhất)* |
| **Test 01** | `01_generated_v4.xml` | **CHƯA BÁO CÁO** | Chỉ đổi `version="5"` -> `version="4"` trên `00`. Cần chạy để xác định `version="5"` có phải nguyên nhân đơn lẻ hay không |
| **Test 02** | `02_premiere_reference_control.xml` | **CHƯA BÁO CÁO TRỰC TIẾP** | Reference gốc từ Premiere (`Petit_Planet_Icon__91a39188.xml`). Vì Test 03 (chỉ đổi `<pathurl>` của 02) đã PASS nên baseline này hợp lệ |
| **Test 03** | `03_reference_single_png.xml` | **PASS** | User xác nhận: Premiere mở được Reference XML với `thread_04.png` |
| **Test 04** | `04_generated_single_png.xml` | **PASS** | User xác nhận: Premiere mở được sequence `1080x1920 @ 30fps NDF` với 1 PNG trên V2 |
| **Test 05** | `05_generated_png_plus_mp3.xml` | **PASS** | User xác nhận: Thêm 1 MP3 (`vo_04.mp3`) trên A1 hợp lệ |
| **Test 06** | `06_generated_png_plus_meme.xml` | **PASS** | User xác nhận: Thêm 1 MP4 meme (`meme_01_long_with_audio.mp4`) trên V3 hợp lệ |
| **Test 07** | `07_generated_png_plus_audio_unlinked.xml` & `07_generated_png_plus_audio_link.xml` | **PASS (cần xác nhận đủ cả 2 biến thể)** | User báo `Test 07: PASS`. **Xác nhận thêm**: thư mục `diagnostics/` có **cả 2 file** (`07_generated_png_plus_audio_unlinked.xml` và `07_generated_png_plus_audio_link.xml`). Cần bạn xác nhận đã test **cả 2 biến thể link và không link**, đặc biệt là bản `07_generated_png_plus_audio_link.xml` vì chuỗi `08`–`12` sử dụng `<link>` đối xứng V3 <-> A3 |

---

## 2. Bảng thay đổi cô lập từng biến thể (Tests 07B -> 08 -> 09 -> 10 / 10B -> 11 -> 12)

| Test | File XML | Khác biệt duy nhất so với bước trước | Tracks (`V`/`A`) | Số items / clips | Tái sử dụng `<file id>` | Ký tự đặc biệt | Premiere import |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Test 07A** | `07_generated_png_plus_audio_unlinked.xml` | Thêm WAV trên A3 (không `<link>`) | 3V / 3A | 1 item / 4 clips | Không (4 files) | ASCII | PASS *(xác nhận lại bản unlinked)* |
| **Test 07B** | `07_generated_png_plus_audio_link.xml` | **CHỈ** thêm `<link>` đối xứng V3 <-> A3 | 3V / 3A | 1 item / 4 clips | Không (4 files) | ASCII | PASS *(xác nhận lại bản link)* |
| **Test 08** | `08_two_items.xml` | So với `07B`: **CHỈ** thêm nội dung thứ 2 (`thread_06.png`, `vo_06.mp3`, `meme_02_short_with_audio.mp4`, `06_item_06_...wav` + `<link>` V3<->A3) | 3V / 3A | 2 items / 8 clips | **Không** (8 files riêng biệt, `masterclip-1` & `masterclip-2`) | ASCII | `[ ] PASS / [ ] FAIL` |
| **Test 09** | `09_six_items_no_pop.xml` | So với `08`: **CHỈ** mở rộng thành 6 nội dung theo đúng cấu trúc manifest (item 3 meme không audio, item 4 không meme, item 5 meme tắt audio, item 6 có WAV; tái sử dụng `<file id>` cho meme/asset trùng). **Chưa thêm Pop** | 3V / 3A | 6 items / 20 clips | Có (`file-1/2/3/5/6/7/9` dùng lại ở items 4–6) | ASCII | `[ ] PASS / [ ] FAIL` |
| **Test 10** | `10_six_items_with_pop.xml` | So với `09`: **CHỈ** thêm `pop_sfx.wav` dùng chung (`file-pop`) được tham chiếu 6 lần trên A2 (`clipitem-a2-1`..`6`) | 3V / 3A | 6 items / 26 clips | Có thêm `file-pop` (dùng **6 lần** trên A2) | ASCII | `[ ] PASS / [ ] FAIL` |
| **Test 10B** *(kiểm tra phụ)* | `10b_pop_no_file_reuse.xml` | So với `10`: **CHỈ** bỏ tái sử dụng `<file id="file-pop"/>` (mỗi Pop clip dùng `<file id="file-pop-1">`..`file-pop-6` riêng) | 3V / 3A | 6 items / 26 clips | Không tái sử dụng Pop file (19 files) | ASCII | `[ ] PASS / [ ] FAIL` *(chỉ chạy nếu Test 10 FAIL)* |
| **Test 11** | `11_full_tracks_7v_6a.xml` | So với `10`: **CHỈ** thêm các track rỗng để đủ 7 video tracks (`V1..V7`) và 6 audio tracks (`A1..A6`) | **7V / 6A** | 6 items / 26 clips | Như Test 10 (`file-pop` dùng 6 lần) | ASCII | `[ ] PASS / [ ] FAIL` |
| **Test 12** | `12_full_timeline_special_chars.xml` | So với `11`: **CHỈ** thay items 1–3 sang đúng file manifest có Unicode (`bài đăng đầu`, `bài đọc`), khoảng trắng (`space test`), `#` và `&` (`special#&char`) -> 743f, 19 files | **7V / 6A** | 6 items / 26 clips | Chỉ tái sử dụng `file-3` (meme_01), `file-7` (meme_02), `file-pop` (Pop x6) | **Unicode, space, `#`, `&`** | `[ ] PASS / [ ] FAIL` |

---

## 3. Kiểm tra tự động DTD, Structural & Tính nhất quán ID / Link (00–12)

Toàn bộ kết quả dưới đây được đo tự động bằng `diagnostics/generate_diagnostics.py` (lưu chi tiết tại `diagnostics/validation_results.json`):

| File | Well-formed | DTD v4 | DTD v5 (`xmeml_v5.dtd`) | Structural (`prototype.py`) | `clipitem@id` duy nhất | `file@id` nhất quán | `<link>` (`linkclipref`, `trackindex`, `clipindex`) | Timing (`seq >= end`, no overlap) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `00_original_generated.xml` | PASS | NOT_RUN (thiếu `xmeml_v4.dtd`; 0 tag v5) | **PASS (0)** | **PASS (0)** | **PASS (0 trùng)** | **PASS (0 lỗi)** | **PASS (0 lỗi)** | **PASS (743f)** |
| `01_generated_v4.xml` | PASS | NOT_RUN (thiếu `xmeml_v4.dtd`; 0 tag v5) | **PASS (0)** | 1 diff (`v='4'`) | **PASS (0 trùng)** | **PASS (0 lỗi)** | **PASS (0 lỗi)** | **PASS (743f)** |
| `02_premiere_reference_control.xml` | PASS | NOT_RUN (thiếu `xmeml_v4.dtd`; 0 tag v5) | 87 Premiere ext | 2 diffs (Premiere shell) | **PASS (0 trùng)** | **PASS (0 lỗi)** | **PASS (0 link)** | **PASS (149f)** |
| `03_reference_single_png.xml` | PASS | NOT_RUN | 87 Premiere ext | 2 diffs (Premiere shell) | **PASS (0 trùng)** | **PASS (0 lỗi)** | **PASS (0 link)** | **PASS (149f)** |
| `04_generated_single_png.xml` | PASS | NOT_RUN | 87 Premiere ext | 2 diffs (Premiere shell) | **PASS (0 trùng)** | **PASS (0 lỗi)** | **PASS (0 link)** | **PASS (145f)** |
| `05_generated_png_plus_mp3.xml` | PASS | NOT_RUN | 87 Premiere ext | 2 diffs (Premiere shell) | **PASS (0 trùng)** | **PASS (0 lỗi)** | **PASS (0 link)** | **PASS (145f)** |
| `06_generated_png_plus_meme.xml` | PASS | NOT_RUN | 87 Premiere ext | 2 diffs (Premiere shell) | **PASS (0 trùng)** | **PASS (0 lỗi)** | **PASS (0 link)** | **PASS (145f)** |
| `07_generated_png_plus_audio_unlinked.xml` | PASS | NOT_RUN | 87 Premiere ext | 2 diffs (Premiere shell) | **PASS (0 trùng)** | **PASS (0 lỗi)** | **PASS (0 link)** | **PASS (145f)** |
| `07_generated_png_plus_audio_link.xml` | PASS | NOT_RUN | 87 Premiere ext | 2 diffs (Premiere shell) | **PASS (0 trùng)** | **PASS (0 lỗi)** | **PASS (0 lỗi)** | **PASS (145f)** |
| `08_two_items.xml` | PASS | NOT_RUN | 103 Premiere ext | 3 diffs (Premiere shell) | **PASS (0 trùng)** | **PASS (0 lỗi)** | **PASS (0 lỗi)** | **PASS (287f)** |
| `09_six_items_no_pop.xml` | PASS | NOT_RUN | 137 Premiere ext | 7 diffs (Premiere shell) | **PASS (0 trùng)** | **PASS (0 lỗi)** | **PASS (0 lỗi)** | **PASS (727f)** |
| `10_six_items_with_pop.xml` | PASS | NOT_RUN | 137 Premiere ext | 7 diffs (Premiere shell) | **PASS (0 trùng)** | **PASS (0 lỗi)** | **PASS (0 lỗi)** | **PASS (727f)** |
| `10b_pop_no_file_reuse.xml` | PASS | NOT_RUN | 137 Premiere ext | 7 diffs (Premiere shell) | **PASS (0 trùng)** | **PASS (0 lỗi)** | **PASS (0 lỗi)** | **PASS (727f)** |
| `11_full_tracks_7v_6a.xml` | PASS | NOT_RUN | 189 Premiere ext | 7 diffs (Premiere shell) | **PASS (0 trùng)** | **PASS (0 lỗi)** | **PASS (0 lỗi)** | **PASS (727f)** |
| `12_full_timeline_special_chars.xml` | PASS | NOT_RUN | 189 Premiere ext | 7 diffs (Premiere shell) | **PASS (0 trùng)** | **PASS (0 lỗi)** | **PASS (0 lỗi)** | **PASS (743f)** |

Ghi chú kỹ thuật về **tái sử dụng cùng một file Pop/WAV bằng nhiều clipitem**:
- Trong bộ media test hiện tại, mỗi WAV tách trong `derived_audio/` đều riêng theo từng item (`01_item_01_...wav`, `02_item_02_...wav`, `06_item_06_...wav`), **chỉ có `pop_sfx.wav` (file WAV dùng chung)** được tham chiếu lại nhiều lần (`file-pop` định nghĩa đầy đủ ở `clipitem-a2-1` và dùng `<file id="file-pop" />` ở `clipitem-a2-2`..`6`).
- Biến thể `10_six_items_with_pop.xml` giữ cơ chế tái sử dụng `<file id="file-pop" />` này; biến thể `10b_pop_no_file_reuse.xml` tách thành 6 `<file id="file-pop-1">..`6` riêng biệt để kiểm tra riêng giả thuyết này nếu Test 10 FAIL.

---

## 4. Hướng dẫn chạy tiếp Tests 08–12 trên Adobe Premiere Pro

1. Trên Windows, nếu thư mục project không đặt tại `C:\Threads_Timeline_Sample`, chạy trước:
   ```bat
   python diagnostics\generate_diagnostics.py --use-local-paths
   ```
2. Trong Premiere Pro (project trống mới), dùng `File -> Import...` (`Ctrl + I`) kiểm tra theo đúng thứ tự:
   1. **Xác nhận bổ sung lượt trước**: `07_generated_png_plus_audio_link.xml` (nếu lượt trước bạn mới thử bản `unlinked`) và `01_generated_v4.xml`.
   2. **`08_two_items.xml`**: **Nếu FAIL -> DỪNG NGAY**, ghi nguyên văn thông báo lỗi và gửi lại trước khi chạy tiếp `09`–`12`.
   3. Nếu `08` PASS -> chạy `09_six_items_no_pop.xml`.
   4. Nếu `09` PASS -> chạy `10_six_items_with_pop.xml` (nếu `10` FAIL -> chạy thêm `10b_pop_no_file_reuse.xml`).
   5. Nếu `10` PASS -> chạy `11_full_tracks_7v_6a.xml`.
   6. Nếu `11` PASS -> chạy `12_full_timeline_special_chars.xml`.

---

## 5. Kết luận về biến đầu tiên khiến Premiere import thất bại

- **Hiện trạng sau lượt kiểm thử 03–07**: Chưa có biến thể nào từ `Test 03` đến `Test 07` làm Premiere báo lỗi (**03–07 đều PASS**).
- **Biến đầu tiên gây lỗi trong `08`–`12` (và `01`)**: **Chưa xác định cho tới khi có kết quả chạy Premiere thực tế cho `01` và `08`–`12`**. Khi bạn gửi lại kết quả từng file (`PASS/FAIL` + nguyên văn lỗi nếu có), nguyên nhân gốc sẽ được khoanh vùng chính xác theo quy tắc:
  - `01` PASS -> lỗi chỉ do `<xmeml version="5">`.
  - `08` FAIL -> lỗi từ cấu trúc đa nội dung (`>= 2` items).
  - `09` FAIL -> lỗi từ cấu trúc 6 items / edge cases (`meme_03_no_audio`, item không meme, item tắt audio, hoặc tái sử dụng `<file id>`).
  - `10` FAIL & `10B` PASS -> lỗi do tái sử dụng cùng một `<file id>` Pop WAV cho nhiều clipitem trên A2.
  - `10` FAIL & `10B` FAIL -> lỗi do track A2 / clip Pop WAV.
  - `11` FAIL -> lỗi do 7 video tracks / 6 audio tracks có track rỗng.
  - `12` FAIL -> lỗi do tên file / URL có Unicode, khoảng trắng, `#` hoặc `&`.
  - `12` PASS & `01` FAIL -> lỗi nằm ở khác biệt vỏ `<sequence>`/`<clipitem>` giữa XML Reference (`12`) và XML Generator tối giản (`01`).
