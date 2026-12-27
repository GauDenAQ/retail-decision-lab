# P03 · Biên bản kiểm tra chéo bài thực hành tái tục

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Kết luận kiểm tra chéo sau sửa.** Đạt 17/17 ca gốc và [66/66 ca kiểm tra chéo](test_cross_p03.py) của [bài thực hành P03](../../../training/labs/p03/README.md), tổng cộng 83/83. Đã giữ đủ 40 ca kiểm tra chéo ban đầu. Trong phạm vi đã kiểm, chưa phát hiện lỗi tính giá trị, chấp nhận quyết định vi phạm hay chấm nhầm trường hợp sát 80 điểm. Đây là đánh giá kỹ thuật của bài tự học, chưa phải nghiệm thu toàn dự án.

## 1. Thiết kế kiểm tra riêng

Từ gốc dự án chạy bằng môi trường Python 3.10 có pytest.

~~~powershell
.\.venv\Scripts\python.exe -B -m pytest quality/classroom/p03 -q -p no:cacheprovider
~~~

Đã chạy một luồng, mã thoát 0. Các lệnh con gọi CLI trong tiến trình riêng, lần lượt, tắt gói ngoài bằng `-S`. Tệp thử được tạo dưới thư mục kiểm tra này rồi tự dọn. Không sửa mã bài P03. Đối tượng kiểm là đề do bộ sinh chính thức tạo, lời giải mẫu và trình chấm. Không dùng lời giải mẫu hoặc hàm tính giá của trình chấm để tìm đáp số đối chiếu.

- Tập kiểm có 23 đề. Ba mốc là 0, 42 và 2147483647. Hai mươi hạt còn lại do `Random(32003).sample(range(101, 2147483647), 20)` sinh, không trùng nhau. Cùng tập được dùng cho cả nghiệm mẫu và bộ chấm.
- Tính ngày bằng cách đi từng ngày lịch, đếm số lần qua đầu tháng và dừng đúng ngày hoặc cuối tháng đích. Kiểm riêng 31/01/2024 đến 31/01/2025 có 366 ngày, 29/02/2024 đến 28/02/2025 có 365 ngày, 31/08/2024 đến 28/02/2025 có 181 ngày. Mẫu số ACT/365 giữ nguyên.
- Tự tính tiền tái tục trước và sau ưu đãi bằng số thập phân chính xác. Phần tăng bằng hiệu hai khoản tiền. Phần chuyển nội bộ bị chặn bởi số dư có thể chuyển. Hệ số biên vốn của 3, 6 và 12 tháng lần lượt bằng 200, 215 và 235 bp. Đối chiếu trực tiếp với trường lãi gốc và giá thay thế trên từng đề.
- Với $A$ là gốc, $P$ là tiền tái tục sau ưu đãi, $N$ là tăng ròng, $s$ là biên vốn, $b$ là bp cộng thêm, $D$ là số ngày, tính các tử số $AbD$ cho quỹ, $PbD$ cho chi kỳ vọng, $NsD$ cho lợi ích. Mẫu số là $3\,650\,000$. Tất cả tử số là số nguyên trên các đề đã xét. Giữ nguyên đến khi so hạn mức, lấy phần nguyên của tỷ lệ điểm trước khi làm tròn số hiển thị.
- Chia A–C và D–F thành hai nửa. Liệt kê đủ 343 phương án mỗi nửa, kể cả lựa chọn âm và tự tái tục hoàn toàn. Ghép mọi cặp, so tổng quỹ và tổng gốc từng kỳ với trần. Mỗi chính sách có đúng một cách tách như vậy. Duyệt đủ $343^2=117\,649$ chính sách mỗi đề.
- Tổng cộng đã xét **2.705.927 chính sách**, trong đó 64.094 khả thi. Đề 42 có 2.393 phương án khả thi. Lời giải mẫu đạt đúng cực đại độc lập trên cả 23 đề. Đây là số phương án do chương trình đối chiếu liệt kê. Bộ chấm được gọi trên các quyết định cụ thể đã chọn để kiểm, không gọi 2.705.927 lần.
- Kiểm lại bảy khoản tiền, gốc theo từng kỳ, giá trị tối ưu, điểm, trạng thái đạt và phản hồi. Ngoài nghiệm mẫu, có phương án ngẫu nhiên, toàn KEEP, chỉ ưu đãi F và 72 bài chỉ chọn một gói thuộc hai đề 0 và 42. Bao gồm trường hợp chuyển nội bộ bằng 0, chạm trần số dư và chi phí của khoản tự tái tục.

## 2. Các trường hợp dễ chấm sai

Đơn vị tiền là nghìn đồng. Dấu bằng tại giới hạn phải được chấp nhận. Vượt một giới hạn phải nhận 0 dù giá trị kinh tế đủ cao. Các bộ mã cụ thể theo thứ tự A–F nằm trong `test_p03_boundary_and_false_winners`.

| Seed | Tình huống | Kết quả quan sát |
|---:|---|---|
| 642748700 | Tỷ lệ giá trị 79,998110% | 79 điểm, trượt |
| 153657074 | Tỷ lệ giá trị 80,003960% | 80 điểm, đạt |
| 42 | Cam kết đúng 364 trên quỹ 364 | 80 điểm, đạt |
| 0 | Gốc 12 tháng đúng 320.000 trên trần 320.000 | 82 điểm, đạt |
| 42 | Dự phòng 364,054795 trên quỹ 364 dù chi kỳ vọng 287,166575 | 0 điểm, trượt |
| 1562661647 | Gốc 3 tháng 500.000 trên trần 392.000, các giới hạn khác đạt | 0 điểm, trượt |
| 1821473061 | Gốc 6 tháng 610.000 trên trần 365.400, các giới hạn khác đạt | 0 điểm, trượt |
| 0 | Gốc 12 tháng 480.000 trên trần 320.000, các giới hạn khác đạt | 0 điểm, trượt |

Ba ca vượt trần kỳ hạn cuối bảng có giá trị trước khi xét ràng buộc còn cao hơn cực đại hợp lệ. Bài kiểm cũng xét trường hợp chỉ vượt ngân sách và trường hợp vượt cả ngân sách lẫn trần kỳ hạn.

## 3. Sửa đúng một quyết định rồi chấm lại

Đề 42, chạy `new`, chấm mẫu trống, sinh lời giải bằng `solve`, chấm lại. Mẫu chưa điền trượt. Lời giải 100 điểm có giá trị 726,022904 và quỹ 363,753425. Giữ nguyên năm nhóm A–E, trong bản sao chỉ thay lựa chọn nhóm F từ `KEEP` thành `3M+10`.

Nhóm F vốn đã tự tái tục hoàn toàn nên không có vốn mới. Sau sửa, giá trị vẫn còn 698,899616 và chi kỳ vọng chỉ 326,413425, nhưng cam kết tăng lên **390,876712**, vượt quỹ 364. CLI trả 0 điểm, trượt, mã thoát 1 và nêu đúng ngân sách. Tệp đáp án gốc được giữ nguyên. Ca này tái hiện trong `test_p03_cli_modified_sample_and_malformed_files`.

## 4. Dữ liệu và định dạng

- Đã thử bỏ từng nhóm, lặp mã nhóm, để trống, sửa mã gói, khai nội dung sai kiểu, thêm giá trị hoặc điểm tự chấm, đổi mã đề và bỏ dòng mô phỏng. Không có trường hợp sai nào được chấp nhận.
- Đã sửa gốc, tỷ lệ chuyển nội bộ, xác suất, trần, lãi gốc, quỹ, seed, cơ sở ngày và ngày bắt đầu, đồng thời tính lại mã đề và ghép lại mã bài nộp. Bộ chấm vẫn từ chối.
- Đã thử đề mất dữ liệu hoặc sai phiên bản, JSON bị cắt, dư dữ liệu sau tài liệu, UTF-8 sai, khóa trùng biểu diễn bằng chuỗi thoát Unicode, giá trị NaN, số thực và tệp quá lớn. Bài hợp lệ dài đúng 65.536 byte được chấp nhận, thêm một byte bị từ chối. Lệnh tạo đề và lệnh giải không ghi đè tệp đang có.
- Các thử nghiệm giới hạn ở giao diện tự học. Nếu thay toàn bộ bằng cặp đề và bài khác nhưng cùng hợp lệ, cần giữ mã đề được giao để đối chiếu. Không suy ra xác thực danh tính, hiệu quả tài chính thực hay tính đúng cho mọi hạt.

## 5. Kiểm lại sau sửa cờ lặp

**Bản trước.** Đã đối chiếu bản CLI cũ theo SHA-256 `ea9b3a3568b966b5772cb1261394046761ff95eb4fd65b88082643b073ad1dfe`. Bản này dùng lớp `Once` và đã từ chối hai cờ `--submission` thông thường. Lỗi tái hiện trên P03 là trợ giúp có thể kết thúc sớm trước khi phát hiện cờ lặp. Ví dụ `grade --submission=first --help --submission second --case=x` hoặc `--help -h` in trợ giúp và thoát mã 0. Mã 0 ở đây không kèm kết quả chấm hay điểm 100.

**Bản sửa.** Trong sáu tệp được khóa chỉ `cli.py` thay đổi. Hàm `_check_flags` rà toàn bộ danh sách trước khi chuyển cho argparse. Tên cờ được lấy trước dấu bằng đầu tiên, hai tên trợ giúp được quy về cùng cờ. Các ví dụ trên nay trả JSON có phản hồi về tham số lặp, 0 điểm, `passed=false`, mã thoát 1. Mỗi cờ trợ giúp dùng riêng vẫn mở hướng dẫn và trả mã 0.

- Bổ sung 24 ca tham số hóa cho sáu vị trí gồm seed và out của new, case và submission của grade, case và out của solve. Mỗi vị trí thử cả hai cờ viết cách, cả hai dùng dấu bằng và hai thứ tự trộn. Mỗi ca còn thử hai giá trị giống nhau, khác nhau và hai dạng trợ giúp chen giữa. Đặt chốt phát hiện nếu lệnh chạm bộ sinh, đọc dữ liệu, chấm, giải, tạo thư mục, mở hoặc ghi tệp trước khi báo lỗi.
- Thêm một ca kiểm biệt danh trợ giúp và một ca chạy CLI trên tệp thật. Trong thư mục có dấu cách, tiếng Việt và dấu bằng, mẫu trống đi trước đáp án đúng vẫn bị từ chối khi lặp cờ. Dùng riêng đáp án nhận 100 điểm. Cả 24 tổ hợp cờ trên đĩa đều trượt đúng lý do, nội dung các tệp khớp từng byte và không xuất hiện đích ngoài dự kiến.
- Lượt kiểm trước đổi khóa có 65 ca đạt, đúng một ca báo sai phiên bản CLI. Đã xác minh năm dấu vân tay còn lại khớp, sau đó cập nhật riêng dấu vân tay CLI. Chạy gộp hai bộ bằng pytest đạt 83/83, mã 0. Khi chạy bộ gốc, chỉ đổi biến `HERE` của mô-đun kiểm thử trong bộ nhớ để đặt thư mục tạm dưới vùng kiểm tra chéo. Giữ nguyên thư mục gốc chạy CLI, mã nguồn và các điều kiện kiểm tra.

## 6. Phiên bản đã kiểm

Các tệp dưới `training/labs/p03/` được đọc theo byte, thay CRLF bằng LF trước khi tính SHA-256. Ca `test_p03_reviewed_source_revision` kiểm sáu dấu vân tay và vị trí mô-đun. Thay đổi mã phải được kiểm lại trước khi cập nhật dấu vân tay.

| Tệp | SHA-256 |
|---|---|
| `__init__.py` | `abd79982a5d0a62e9a2d99a6ccfbd2c8c6e1d3bb3cd18ca99f7ec39e5082bf7c` |
| `domain.py` | `9c57703a23d514f5b50c83ee98e4c49e5ad389263340f16f814471b2f1b7defd` |
| `grading.py` | `25c84d34de881e617467d929f25b39402c78307bc69112a2e5f1a39c0a40ae45` |
| `cli.py` | `14187d1212ba5a005f541b3dbf35a3f442e501b05a7ff47b7f0d20930545edee` |
| `answers/__init__.py` | `ef19f7d3e4bf079f6bd7b65e4521ef56220a54db2938a7f123ca7f8a476bdc17` |
| `answers/solution.py` | `655515379d92f011965020d77b1cf3c9c48a2e907b984e8bdb8201168c468598` |
