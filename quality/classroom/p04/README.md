# Kiểm chéo bài thực hành P04

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

## Kết luận sau kiểm tra lại ngày 27/12/2026

**INDEPENDENT_PASS cho bài thực hành P04 ở phiên bản đã khóa bên dưới.** Lỗi P04-CLI-01 đã được khắc phục. Cả 11 kiểm thử gốc và 97 kiểm thử chéo đều qua khi chạy chung, tổng 108 ca, mã thoát 0. Không thay đổi mã bài học. Kết luận giới hạn ở bài tự chấm ngoại tuyến.

Bản mới có thêm [hàm kiểm tra tên cờ và lời gọi ở đầu dispatch](../../../training/labs/p04/cli.py#L218). Bỏ tạm hai phần bổ sung này trong bộ nhớ, mã băm khớp đúng phiên bản trước. Bỏ riêng hai kiểm thử mới trong bộ nhớ cũng khôi phục đúng mã băm của bộ kiểm thử gốc. Năm tệp còn lại trong khóa ban đầu không đổi. Công thức, điểm và logic giải giữ nguyên.

**Ví dụ đề 42.** Lệnh chấm có cả `--submission submission.json --submission answer.json` hiện trả mã 1, `score=0`, `passed=false`, phản hồi “Tham số bị lặp. Mỗi tùy chọn chỉ được dùng một lần.” Không có tổng tiền. Chỉ nộp `answer.json` trả mã 0 và 100 điểm, thu ròng 373, vốn 1.342, EL 152, hai lượt rà soát.

- Chạy lại đủ 43 kiểm thử cũ. Bốn ca lỗi cũ đã qua. Trước khi cập nhật khóa, chỉ kiểm tra phiên bản báo thay đổi ở `cli.py` như dự kiến.
- Bổ sung 48 ca cho sáu vị trí cờ trên `new`, `grade`, `solve`. Mỗi cờ được lặp với giá trị giống và khác nhau, theo đủ bốn cách ghép hai dạng `--key value` và `--key=value`. Mỗi ca chạy một tiến trình thật và so đối chiếu toàn bộ tên, nội dung tệp và thư mục trước sau. Cũng thử trong tiến trình kiểm tra với các hàm xử lý đường dẫn, đọc, ghi, sinh đề, chấm và giải được thay bằng hàm báo lỗi nếu bị gọi. Không lần nào đến các hàm đó.
- Sáu ca nữa kiểm tra trợ giúp xuất hiện sớm, cờ rỗng và lặp ba lần. Đường dẫn hợp lệ có khoảng trắng, tiếng Việt và dấu bằng vẫn dùng được.
- Đủ 96 ca hành vi qua trước khi thay khóa. Sau cập nhật SHA-256, toàn bộ bộ kiểm tra phiên bản và hành vi đều qua. Không bỏ hay làm yếu ca cũ.

Chạy lại bằng `python -m pytest training/labs/p04 quality/classroom/p04 -q -p no:cacheprovider` từ gốc kho. Trong lần kiểm tra này dùng `pytest.main` với cùng hai thư mục và tùy chọn. Chỉ chuyển biến `HERE` của mô-đun kiểm thử gốc trong bộ nhớ sang thư mục kiểm chéo để chứa tệp tạm. Gốc chạy CLI và mã kiểm thử không đổi.

## Lịch sử P04-CLI-01 trước khi sửa

**P04-CLI-01 · Chấm nhầm tệp khi lặp tham số.** [cli.py](../../../training/labs/p04/cli.py) dòng 218–231 ở bản SHA-256 `34c9c8972f932e36b301baa2c5483d3b5466dfd8a36051615ec4c38426949503` để bộ phân tích tham số giữ giá trị cuối. Với đề 42 vừa tạo, chấm mẫu trống riêng cho 0 điểm và mã 1. Thêm `--submission answer.json` vào cuối cùng lệnh đó, kết quả thành 100 điểm, `passed=true`, mã 0. Đây là lỗi chọn tệp khi đầu vào mơ hồ. Mẫu trống tự nó không được chấm đạt.

Tiêu chí sửa đã đặt ra là từ chối mọi lần lặp cờ đơn trị `--submission`, `--case`, `--seed`, `--out`, kể cả dạng `--flag=value`. Trả JSON lỗi có cảnh báo, mã thoát 1 trước khi đọc hoặc ghi tệp.

### Kết quả lần đầu ngày 27/12/2026

**Chưa đạt kiểm định chéo.** Chạy từ gốc kho bằng `.venv/Scripts/python.exe -m pytest quality/classroom/p04 -q --tb=no` trả mã 1. Có 39 ca qua và 4 ca trượt, cùng một nguyên nhân ở phần phân tích cờ. Không dùng `xfail`, bỏ qua kiểm thử hay hạ ngưỡng. Không sửa bài P04.

| Cờ lặp | Phép thử | Hiện tượng quan sát |
|---|---|---|
| `--submission` | Mẫu chưa giải rồi đáp án hợp lệ | Chấm tệp sau và báo đạt 100 điểm |
| `--case` | Đề không tồn tại rồi đề hợp lệ | Chấm đề sau và báo đạt 100 điểm |
| `--seed` | 2147483648 rồi `--seed=42` | Bỏ số ngoài miền và tạo đề 42 |
| `--out` | Đích đầu là tệp đã có, đích sau chưa có | Ghi tệp vào đích sau. Tệp đầu không bị ghi đè |

Bốn ca tái hiện gốc vẫn ở [test_cross_p04.py](test_cross_p04.py). Chúng tạo tệp trong thư mục tạm riêng, thử cả dạng cờ dính dấu bằng và tách bằng khoảng trắng. Chỉ chạy nhóm kiểm tra này bằng `python -m pytest quality/classroom/p04 -q -k "repeated_submission or ambiguous_arguments"`.

## Phương pháp và số đo độc lập

Dùng 20 hạt giống lấy mẫu bằng `random.Random(20261227).sample(range(1, 2**31 - 1), 20)`, thêm 0, 42 và 2147483647. So thêm các ca biên vốn tổng 15 và 166 trong tài liệu kiểm thử của bài. Không đọc dữ liệu riêng hoặc kết quả nghiên cứu.

- Đọc đề do chương trình sinh. Tính lại bằng phân số từ hệ số ghi trong [đề học viên](../../../training/labs/p04/README.md), làm tròn nửa lên tại từng khâu. So khớp tập hành động và toàn bộ giá trị, vốn, EL, lượt rà soát trên 230 hồ sơ của 23 đề chính.
- Tìm nghiệm bằng cách duyệt riêng mọi cách tăng hạn mức hoặc giữ nguyên. Có 3⁷ × 2 = 4.374 tổ hợp mỗi đề. Khi đã cố định các khoản tăng, chỉ những người đủ điều kiện còn lại mới có thể rà soát. Rà soát không tiêu hao vốn hoặc EL, mỗi người dùng một suất. Chọn tối đa hai giá trị dương lớn nhất là tối ưu vì có thể đổi bất kỳ lựa chọn kém hơn sang người có giá trị cao hơn mà không vi phạm giới hạn. Cách này không dùng bộ ghép vùng hay nhánh cận của bài.
- Cả 23 đề khớp mức tối ưu, từ 148 đến 477 nghìn đồng trong 12 tháng. Đối chiếu thêm bốn danh mục ngẫu nhiên mỗi đề. Tính lại tổng theo vùng, vốn tổng, EL, số lượt và điểm, kể cả khi danh mục có lợi ích cao nhưng không khả thi.
- Tại đề 42, danh mục mẫu thu 373, EL 152 và vốn 1.342. Chỉ đổi H01 từ thấp lên cao thì thu lên 484, EL thành 236, điểm bị hạ về 0 như mong đợi. Trên tệp lời giải thật, chỉ đổi H10 từ giữ nguyên sang rà soát cũng bị từ chối. Đã kiểm 79/80 điểm, từng giới hạn đúng trần và vượt 1, sai mã, mất dòng, giả trường điểm, đề bị sửa kèm băm lại và hai phía biên 128 KiB. Các ca này đều qua.

## Khóa phiên bản

SHA-256 tính trên byte của từng tệp sau khi đổi CRLF thành LF, giữ nguyên mọi byte khác. [Bộ kiểm thử](test_cross_p04.py) có hàm `test_reviewed_version` khóa bảy tệp sau khi kiểm lại, đường dẫn tính từ `training/labs/p04/`.

| Tệp | SHA-256 |
|---|---|
| `__init__.py` | `5dad050f0dbbcb55495d2286524ea481f978a2388e0773d38610c860a0e7d387` |
| `cli.py` | `ea37e4215afc7e03efaa3fe39ffed6c26b6cedb22137f23feda4d25f1ac9700f` |
| `test_p04_classroom.py` | `7550440b7cb64bf9faeee7c4bf65b690ecc288b578c3e409ffc659d8c22121d7` |
| `README.md` | `39333e4738e0d79cfe666f5c00fe8cc0d480105e6e493e81e3942f3083bc4056` |
| `answers/__init__.py` | `e589c5c9cb43e23254d9059be9070e47c10f6042ee210dc61131f44bba4335e1` |
| `answers/solution.py` | `3f12f0d88a4fc018d9fa8d7b1a8bc6e7b8a6a3d38056fa354bf4fafe154fafb3` |
| `answers/README.md` | `a60e4eb27e080cc4ecf6e3064c4557abab70402e07e8a4685296d4d1d791e2af` |

Mọi thay đổi tiếp theo trong bảy tệp cần được kiểm tra lại trước khi cập nhật khóa.
