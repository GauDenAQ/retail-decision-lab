# P07 · Biên bản kiểm tra chéo bài thực hành xếp lịch

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Bản sửa đạt 34/34 kiểm thử chéo và 12/12 kiểm thử gốc, tổng 46/46, mã thoát 0.** Đã tái hiện lỗi lặp tham số trên bản trước và xác minh bản mới từ chối lệnh trước khi đọc hoặc ghi tệp. Chưa phát hiện sai lệch còn lại về tính khả thi, phí chuyển, giá trị tối ưu, điểm hoặc xử lý các tệp lỗi đã thử. Đây là kiểm tra chéo trong dự án. Phạm vi chỉ gồm [bài thực hành P07](../../../training/labs/p07/README.md).

Từ gốc kho, dùng một tiến trình và Python 3.10.7 với pytest. [Bộ kiểm tra](test_cross_p07.py) chỉ dùng thư viện chuẩn, pytest và hai mô-đun của bài được kiểm. Các lần chạy CLI dùng cùng trình thông dịch với tùy chọn `-B -S`, tệp thử nằm trong thư mục tạm thuộc gói kiểm định.

```powershell
$env:PYTHONDONTWRITEBYTECODE = "1"
.\.venv\Scripts\python.exe -m pytest quality/classroom/p07 -q -p no:cacheprovider
```

## Tái kiểm lỗi lặp tham số

**Bản trước.** SHA-256 của `cli.py` là `46ae8beba0912f16cdf29528ba9c8519fd64b98dfc25e46bbef7db509f2c3bb3`. Cả 32 ca kiểm chéo ban đầu đạt nhưng chưa bao phủ tùy chọn dòng lệnh bị lặp. Khi cùng một tên xuất hiện hai lần, argparse giữ giá trị cuối. Với đề 42, tệp đầu là bài trống và tệp sau là đáp án, lệnh dưới đây từng trả 100 điểm, 635 nghìn đồng, mã thoát 0.

```text
grade --case case.json --submission submission.json --submission=answer.json
```

**Đối chiếu trước khi thay khóa.** Khóa cũ đã dừng pytest đúng tại `cli.py`. Loại riêng hàm `reject_duplicate_flags` và hai dòng chuẩn hóa, kiểm tra đối số trong bộ nhớ cho đúng SHA-256 cũ. Đã chạy bản tái tạo sau khi đối chiếu mã băm để xác minh lỗi trên cùng ba tệp. Năm tệp được khóa còn lại khớp. Các hàm kiểm thử chéo cũ và mới đã chạy trực tiếp trên mã sửa trước khi thay khóa. Chỉ cập nhật giá trị khóa của `cli.py` sau khi tất cả đều đạt.

**Bản sửa.** Cùng đầu vào, chương trình trả mã 1, `score=0`, `passed=false`, thông báo “Tham số bị lặp. Mỗi tùy chọn chỉ được dùng một lần.” Khi truyền duy nhất đáp án, chương trình vẫn trả 100 điểm. Hai nhóm hồi quy bổ sung giữ nguyên 32 ca cũ.

- Trong tiến trình, kiểm 96 tổ hợp gồm sáu cặp lệnh–tùy chọn, bốn cách viết có hoặc không có dấu bằng ở hai lần xuất hiện, giá trị giống hoặc khác nhau và đối số trực tiếp hoặc qua sys.argv. Chặn bằng kiểm thử nếu chương trình kiểm tra đường dẫn, tạo đề, đọc, chấm, gọi lời giải hoặc ghi trước khi báo lỗi.
- Qua tiến trình CLI thật, kiểm 24 lệnh lặp tùy chọn nghiệp vụ, bao gồm đổi giữa hai tệp đề thật, chuyển từ bài trống sang đáp án và chuyển hướng đầu ra. Kiểm thêm năm lệnh có tùy chọn trợ giúp lặp hoặc che tùy chọn lặp. So sánh cây thư mục và nội dung từng tệp sau mỗi lệnh. Không có tệp nào bị ghi đè hoặc tạo thêm. Dấu bằng trong chính đường dẫn hợp lệ vẫn được chấp nhận.

Để kiểm chung với bộ gốc mà mọi tệp thử đều nằm trong thư mục kiểm chéo, chỉ chuyển vị trí thư mục tạm của bộ kiểm thử gốc trong tiến trình. Mã nguồn, bộ chấm và các điều kiện kiểm tra giữ nguyên.

```powershell
.\.venv\Scripts\python.exe -B -c "import pytest; from pathlib import Path; from training.labs.p07 import test_lab_p07_schedule as suite; suite.HERE=Path('quality/classroom/p07').resolve(); raise SystemExit(pytest.main(['training/labs/p07','quality/classroom/p07','-q','-p','no:cacheprovider']))"
```

## Cách dựng chuẩn độc lập

Dùng 24 seed giả lập chọn tất định bằng `random.Random(70931).sample(range(100000, 10000000), 24)` và ba mốc 0, 42, 2.147.483.647. Gọi hàm tạo đề để lấy đầu vào, kiểm tra mã băm cùng cấu trúc ca, kỹ năng và thời lượng. Tính mục tiêu chuẩn trước khi gọi bộ chấm hoặc lời giải mẫu.

- Chia ca thành bốn khoảng liên tục của hai người. Khoảng dài nhất 50 phút, một việc cần ít nhất 20 phút, nên mỗi khoảng chỉ nhận 0, 1 hoặc 2 việc. Xét từng phút bắt đầu nguyên. Với mỗi cặp, xét cả hai thứ tự. Trong một thứ tự, đẩy việc đầu tới giờ sớm nhất và việc sau tới giờ muộn nhất. Nếu vẫn đè nhau thì thứ tự đó bất khả thi. Nếu vừa, giữ một lịch đại diện vì giá trị chỉ phụ thuộc vào người và việc.
- Ghép tích Descartes của bốn danh sách, bỏ mọi phương án lặp mã. Các việc còn lại chờ. Không có xung đột giữa các khoảng của cùng người. Do đó cách ghép xét đủ mọi giá trị có thể đạt, không cần dùng lại quy hoạch động tập con của bộ chấm hay lưới 10 phút của [bài giải mẫu](../../../training/labs/p07/answers/sample.py).
- Bộ kiểm lịch riêng đánh dấu từng cặp người–phút đã dùng, kiểm thời hạn, thời điểm sẵn sàng, kỹ năng và việc mỗi mã xuất hiện đúng một lần. Cộng giá trị theo mã, tính phí khi người cũ là người còn lại, kể cả mã 0. Kiểm điểm bằng chia nguyên và kiểm mốc đạt bằng 5 × thu ròng ≥ 4 × tối ưu. Không cho bất kỳ lỗi cứng nào qua mốc đạt.

## Kết quả và ca tái hiện

| Phép kiểm | Kết quả |
|---|---|
| Giá trị tối ưu trên 27 đề | Cả hai cách tính của bài P07 khớp chuẩn, từ 480 đến 795 nghìn đồng. 13 lịch mẫu có phí chuyển dương, cao nhất 85 nghìn đồng. |
| Tất cả mức thu ròng theo từng đề | 2.881 cặp đề–giá trị, mỗi cặp kiểm ít nhất một lịch đại diện. Đối chiếu giá trị gộp, phí, giá trị ròng, số giao, số chờ, điểm và trạng thái đạt. |
| Dịch từng dòng của nghiệm mẫu một phút về cả hai phía | 324 lần, trong đó 22 lịch vẫn hợp lệ và 302 lịch vi phạm. Bộ chấm phân biệt đúng toàn bộ. |
| Một việc bất kỳ trên đề 42 | Tám việc × hai người × 92 mốc từ −1 đến 90. Có 196 lịch hợp lệ và 1.276 lịch sai. Hợp lệ không tự động đạt điểm. |
| Biên chấm và phí | Kiểm đúng 79 trượt và 80 đạt khi vô hiệu hóa hàm sinh đáp án. Đổi người theo cả hai chiều trong cùng lịch có thu gộp 365, phí 30, thu ròng 335 nghìn đồng. |
| Tệp và bảo toàn dữ liệu | Từ chối ghi lên đề, bài trống và đáp án có sẵn. Thư mục chỉ còn một tệp vẫn giữ nguyên nội dung sau lệnh tạo đề bị từ chối. |
| Sai định dạng | Tệp JSON hợp lệ 65.536 byte đạt. Thêm một byte bị từ chối. Khóa trùng ngoài và trong, số thực, boolean, NaN, UTF-8 lỗi, tệp cụt, nội dung dư hoặc tự khai điểm đều trượt. |
| Can thiệp dữ liệu | Đề đổi giá trị, phí, kỹ năng, giờ làm hoặc thiếu việc bị từ chối cả khi băm lại. Bài bỏ việc, lặp việc, vừa giao vừa chờ hoặc sai mã đề không đạt. |

**Sửa trực tiếp một bài 100 điểm.** Với seed 42, giữ nguyên người, công việc và hàng chờ, chỉ đổi phút bắt đầu hồ sơ 4 của người 0 từ 0 thành 11. Việc kéo dài 20 phút nên chiếm cả phút 30 đầu giờ nghỉ. Giá trị nếu chỉ cộng tiền vẫn là 635 nghìn đồng. Bộ chấm trả 0 điểm, `passed=false` và phản hồi “Hồ sơ 4 vướng giờ nghỉ hoặc ngoài ca của chuyên viên 0.” Để chạy lại riêng ca này, thêm `-k alter_a_perfect_sample` vào lệnh kiểm thử.

## Phiên bản được kiểm

SHA-256 trên byte sau khi thay CRLF bằng LF. Đường dẫn dưới đây tính từ `training/labs/p07/`. Fixture tự động đối chiếu đủ sáu tệp khi chạy, kể cả khi chỉ chọn một ca. Khác phiên bản sẽ làm kiểm thử lỗi. Cần kiểm tra lại thay đổi trước khi xác lập mốc mới.

| Tệp | SHA-256 |
|---|---|
| `__init__.py` | `fb2e32fff05e0aba0240716a6882800dbe2c8b824699509115f38ff137e881e5` |
| `cli.py` | `560e82b2ccf6e4fad7340b85d922c543b35fcbd8d5b724e80a4722ae7b564c32` |
| `README.md` | `7d307cf6d5116cf6bfe76b554b831f8a3a11e1a2b2231907dd2ca43a31b0158b` |
| `answers/__init__.py` | `888af5d38aa4f979b1b09f487ea45a93ab0aa9b4b1f588adc48ededea25e79eb` |
| `answers/sample.py` | `2c4a63bf4e9ccda3ca2a01cf557e49172ca0d1300906d31264a77bdc527b3129` |
| `answers/README.md` | `e2daf414753378313eb6c032655368df9889bedc403d2db73290b9da4051c29a` |

## Giới hạn

Kiểm tra mọi mức giá trị cho 27 đầu vào đã chọn, không duyệt mọi cách đặt phút của mọi lịch nhiều việc hoặc mọi seed. Lập luận mỗi khoảng tối đa hai việc cần kiểm lại nếu thay thời lượng hoặc cửa sổ. Bộ sinh đề là nguồn đầu vào chung. Mã băm ràng buộc bài với đề đã chọn, không chứng minh danh tính. Khi chấm chính thức cần dùng bản đề giảng viên giữ. Kiểm tra bảo toàn dữ liệu bao gồm từ chối ghi đè, chưa mô phỏng lỗi đĩa, mất điện hoặc nhiều tiến trình ghi đồng thời.
