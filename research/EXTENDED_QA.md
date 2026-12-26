# Kiểm định độc lập P13–P16

**Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận**

Reviewer trong nhóm agent chọn tình huống riêng, viết phép đối chiếu và chạy mỗi bài ở một thư mục mới. Các kiểm tra dưới đây đánh giá cách cài đặt và độ nhất quán của mô phỏng. Chúng chưa kiểm định dữ liệu thực, chưa thẩm định rủi ro triển khai và không thay chữ ký nghiệm thu kỹ thuật của Leader.

## Tái lập và tra biên bản

Chạy từ gốc kho với môi trường đã khóa. Dòng đầu chạy kiểm tra và tạo biên bản, dòng sau chỉ so biên bản mới nhất với mã hiện có.

```powershell
.\.venv\Scripts\python.exe tests/extended/review.py all
.\.venv\Scripts\python.exe tests/extended/review.py --check-latest all
```

Có thể thay `all` bằng mã bài cần kiểm. Mỗi tiến trình lưu kết quả tại `runs/reviewer_<bài>_<UTC>/`. Đọc `review.json` và `pytest.txt` cùng đầu vào, quyết định của từng phương pháp, điểm ẩn, diễn giải và các tệp thử sửa sai. Không quay về lượt thành công cũ nếu lượt mới hỏng hoặc bị ngắt. Các thư mục này lưu cục bộ. Lệnh đầu sinh lại khi lấy mã sang máy khác.

[Bộ kiểm định](../tests/extended/review.py) tính riêng `code_hash` theo đúng thứ tự tệp của [bộ chạy](../extensions/runner.py), gồm hai lệnh gốc, phụ thuộc, cấu hình, mã dùng chung, mô-đun mở rộng và mọi tệp Python của bài. `review_hash` thêm toàn bộ `tests/extended/*.py`. `sources_sha256_lf` lưu từng dấu vân tay sau chuẩn hóa xuống dòng. Cấu hình pytest và nội dung tệp bằng chứng được kiểm tra riêng. Có thay đổi mã trong lúc đo, thiếu bằng chứng, bỏ qua phép thử hay có lỗi thì không ghi nhận kết quả sạch.

## Bốn tình huống đối chiếu

Các ví dụ nhỏ sau được chủ động thiết kế để kết quả thay đổi theo điều kiện. Không tính chúng như mẫu đánh giá ngẫu nhiên.


### P13 · Giữ lịch tiếp quỹ khi nhu cầu thay đổi

[Kiểm P13](../tests/extended/test_p13.py) liệt kê mọi mức tồn đích mỗi máy mỗi ngày ở 14 tình huống, mỗi tình huống thử bảy hạn mức chuyến. Sổ tính bằng tay kiểm thêm cân bằng lượng tiền, phí chuyến đã đặt dù không nạp, chi phí vốn, tồn cuối kỳ và ngày hay mã máy không hợp lệ. Thay giá trị dự báo trong đầu vào bị trình kiểm tra từ chối. Với lịch chốt và nhiễu ẩn cố định, việc sửa dự báo không được làm đổi nhu cầu dùng để chấm.

Một máy giả có sức chứa sáu bó và ban đầu một bó, cho phép một chuyến. Dự báo trong ba ngày là 1, 2, 1. Phí chuyến, giữ một bó một ngày và thiếu một bó lần lượt là 4, 2 và 10 nghìn đồng. Nạp đến ba bó vào ngày thứ hai dự kiến tốn 6, trong khi nạp đầy theo kỳ tốn 18. Nếu ngày cuối cần bốn bó, hai con số đổi thành 36 và 12. Trường `kpi` là số đối của chi phí. Xem `demand_reversal.json`.

### P14 · Hai điểm đông người có thể cùng phục vụ một nhóm

[Kiểm P14](../tests/extended/test_p14.py) liệt kê bộ điểm mở và mọi cách gán chỗ hoặc bỏ qua cho từng khách, dùng phân số để so quãng đường. Có 28 bản đồ nhỏ và 28 bản nới thêm một suất. Với hai người vùng xa, yêu cầu 51% buộc giữ tròn hai suất. Một vị trí cách ba mét ngang, bốn mét dọc vừa đủ ở bán kính bảy mét và bị loại ở sáu mét. Ca sửa sai đồng thời tính lại số mét và điểm, buộc trình kiểm tra phát hiện chính ràng buộc bị vi phạm.

Trong ví dụ có bảy người và ba điểm, hai điểm đầu cùng phủ bốn người. Mở cả hai chỉ bố trí được bốn chỗ. Mở điểm thứ hai và thứ ba tạo đủ bảy chỗ. Ở ca khác, tối ưu quãng đường chọn hai khách ở gần nhưng cả hai không đến. Đối chứng đặt chỗ cho hai khách ở xa hơn và cả hai đến. Xem `arrival_reversal.json`. Suất đã bố trí cho người vùng xa và số người thực tế được phục vụ là hai chỉ tiêu riêng.


### P15 · Đổi một ngày ghi nhận có thể đổi điểm cảnh báo

[Kiểm P15](../tests/extended/test_p15.py) dựng lại đường số dư bảy ngày theo từng sai số đã kịp ghi nhận, sắp xếp số dư thấp nhất và lấy phân vị theo hạng. So mọi ngưỡng và phương án tắt, kể cả trường hợp không có lịch sử, số dư vừa chạm 0, thiếu đồng ý hoặc đã nhận quá nhiều thông báo. Một nhãn biết ở ngày −28 dùng được tại lần chốt đầu của kỳ hiệu chỉnh. Dời sang ngày −27 làm điểm tối đa trong ví dụ giảm từ 19,2 xuống 14,4.

Trong ca `fixed_reversal.json`, phân vị 10% cho bốn cảnh báo đúng trong lịch sử nhưng báo nhầm tuần chấm, mất 2,2 điểm so với im lặng. Khi có khoản chi lớn ở ngày thứ ba và được bù ngày thứ tư, cảnh báo ấy đúng, được 4,8 điểm và đi trước sự cố ba ngày. Không có giao dịch thật hoặc tự động chuyển tiền.

### P16 · Sáng kiến lỗ riêng có thể mở đường cho sáng kiến khác

[Kiểm P16](../tests/extended/test_p16.py) thử đệ quy từng thời điểm bắt đầu hợp lệ sau khi đã biết lịch của mọi điều kiện tiên quyết, trừ nhân lực và tiền ở đúng quý. Trên 30 danh mục nhỏ và 30 lần tăng thêm một đơn vị nguồn lực, đối chiếu nghiệm và kiểm giá trị tối ưu không giảm. Ca khác cắt ngân sách từ quý ba, kiểm tra điều kiện phụ thuộc, lịch chồng lấn và phương án khi giới hạn thời gian bằng 0.

Một nghiên cứu và hai giai đoạn hạ tầng mở đường cho sáng kiến có giá trị cao. Dự báo của danh mục tối ưu là 81 triệu đồng, còn xếp theo tỷ suất thu về trên chi phí cho 42 triệu. Khi lợi ích sáng kiến chính giảm còn 30% và sáng kiến thay thế tăng gấp đôi, điểm chấm đảo thành 10,5 và 92 triệu. Giá trị mất do chậm trong phương án đầu là 45 triệu. Khoản này đã phản ánh bằng số quý được hưởng lợi ngắn hơn nên không trừ lần hai. Xem `hidden_reversal.json`.


## Q-012 · Cao · Leader · Đã sửa

Lệnh `.venv/Scripts/python.exe -m pytest tests/extended/test_p16.py -k release_report -q` kiểm bộ đọc báo cáo chung bằng bản ghi thử, tách khỏi các tệp công bố. Khi đổi riêng khoảng tin cậy 95% đang xấp xỉ −2,93 đến 4,93 thành khoảng 400 đến 401, đổi riêng chênh lệch của một lượt hoặc đổi riêng quy mô của một lượt, bộ báo cáo ban đầu vẫn xác nhận hợp lệ. Nhật ký trước sửa tại `runs/reviewer_Q012_20261226T192528809009Z`, mã 1. Sau khi đối chiếu hai cận, quy mô và chênh lệch từng lượt, phép kiểm giữ nguyên dữ liệu hợp lệ và chặn cả ba thay đổi. Nhật ký sau sửa tại `runs/reviewer_Q012fixed_20261226T192636743552Z`, mã 0. Dấu vân tay bộ đọc từng lần nằm trong `subject_sha256.txt`. Không sử dụng các giá trị cố tình sửa này làm kết quả mô phỏng.

## Chốt kiểm định ngày 27/12/2026 lúc 02:27 giờ Hà Nội

Các tác giả xác nhận khóa mã trước khi kiểm. Lệnh `review.py all` chạy 34 phép thử qua bốn tiến trình riêng. Chạy tiếp `review.py --check-latest all` nhận bốn MATCH. Cả hai trả mã 0. Bản kiểm tra cùng 34 phép thử trên môi trường dựng sạch qua 34/34 ở `runs/reviewer_extended_clean_20261226T192728911442Z/pytest.txt`. Cả bốn dấu vân tay ứng dụng khớp phép tính riêng và `extensions.runner.version`.

| Bài | Thư mục trong runs | Mã ứng dụng | Mã gồm kiểm định | Số phép thử | Kiểm định |
|---|---|---|---|---:|---|
| P13 | `reviewer_P13_20261226T192739131675Z` | 8d88cdf16fcd | 12cfe7e5c53b | 10 | INDEPENDENT_PASS |
| P14 | `reviewer_P14_20261226T192740015934Z` | 6d2857585c88 | ebd96ea11063 | 9 | INDEPENDENT_PASS |
| P15 | `reviewer_P15_20261226T192740765053Z` | 6021c25c2b09 | 4ac6921e2b14 | 6 | INDEPENDENT_PASS |
| P16 | `reviewer_P16_20261226T192741620771Z` | eed07676c0c7 | e427a1329327 | 9 | INDEPENDENT_PASS |

Bảng rút gọn còn 12 ký tự đầu của từng dấu vân tay. Mỗi bài đều được thử đảo thứ tự, gắn cột kết quả chưa thể biết, tạo lại quyết định trên dữ liệu ngoài mẫu, đọc phương án từ JSON, chấm với cùng biến ẩn cho mọi chính sách và thử thay riêng dữ liệu, cấu hình, quyết định, điểm số, trạng thái hoặc kết quả đối chiếu trong bản sao tạm. Cần chạy kiểm lại nếu thay mã. Kết quả trong bảng chỉ áp dụng cho bộ mã và phép thử trên.
