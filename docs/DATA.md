# Dữ liệu mô phỏng và thời điểm được phép dùng

**Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận**

Trước khi ghép dữ liệu, hãy phân biệt ngày sự kiện xảy ra với ngày kết quả đến hệ thống. Một giao dịch có thể đã biết số tiền trong khi phản hồi sau chiến dịch vẫn chưa đủ hạn. Dùng ngày sự kiện để lọc nhãn có thể khiến mô hình học từ tương lai.

## Tạo dữ liệu và kiểm tra

Chạy từ gốc kho, sau khi [dựng môi trường](../README.md).

```powershell
.\.venv\Scripts\python.exe lab.py data --profile small --seed 42
.\.venv\Scripts\python.exe lab.py learn --profile small --seed 42
.\.venv\Scripts\python.exe -m pytest -q tests/test_relational.py tests/independent/test_world.py tests/independent/test_p10.py
```

- `data` ghi 14 tệp CSV vào `runs/<lượt>_data_<mã>/world/`. Dùng UTF-8, dấu phẩy phân cột, dấu chấm thập phân, hàng đầu là tên cột. Ô trống biểu thị thiếu dữ liệu. Quy mô xuất theo [profiles.json](../configs/profiles.json) từ 3 đến 10.000 khách hàng. Lệnh từ chối `stress` vì vượt trần xuất CSV.
- `learn` chạy [P10](../projects/P10/README.md), ghi dự báo, trọng số và quyết định tại `runs/<lượt>_learn_<mã>/P10/`. Xem `calibration.json` trước, sau đó kiểm `input.json`, `metrics.json` và `validator.json`. Lệnh này không yêu cầu chạy `data` trước.
- [Bộ chạy](../src/retail_lab/engine.py) dựng quần thể bằng [world.py](../src/retail_lab/world.py), sau đó mô-đun từng bài tạo đầu vào riêng trong bộ nhớ. CSV là bản xuất phục vụ học và đối chiếu. Sửa CSV không thay đổi quyết định khi chạy `lab.py run`. Để tái lập phải giữ cả mã nguồn, phiên bản phụ thuộc, seed, quy mô và cấu hình. Cùng seed nhưng đổi số dòng có thể đổi cả quần thể.

## Quy ước chung

Mốc chốt là **23 giờ 59 phút ngày 30/09/2026, giờ Hà Nội**. Chuỗi thời gian có độ lệch UTC, ví dụ `2026-09-30T23:59:00+07:00`. Đây là mốc giả lập cố định. Trường `due` là ngày lịch. Số tiền mặc định là **nghìn đồng**, thu nhập và chi tiêu tính theo tháng. Một điểm cơ bản là 0,01 điểm phần trăm. P06 chuyển tiền sang đồng nguyên ở bước lập sổ hoàn tiền.

- `id` là mã khách hàng giả từ 0 đến n−1, chỉ có nghĩa trong một quần thể. Không ghép hai lượt khác seed hoặc quy mô theo mã này. Không dùng mã như biến dự báo.
- `event_at` là thời điểm sự kiện. `observed_at` là thời điểm biết **giá trị cụ thể trên hàng**. [Hàm known](../src/retail_lab/world.py) yêu cầu thời gian có múi giờ và ngày biết thông tin không sớm hơn ngày sự kiện. Giá trị đến đúng mốc chốt được dùng.
- `consent` là cờ đồng ý tiếp thị tại ngày chốt. `recent` là số liên hệ gần đây trong 30 ngày, chặn ở 3. Lịch sử minh họa dùng cùng cờ đồng ý cho toàn bộ 12 đợt. Chưa mô phỏng thay đổi quyền theo kênh, thời điểm, mục đích hoặc việc rút lại đồng ý. `recent` được sinh riêng, không suy ra bằng cách cộng các dòng chiến dịch.
- Bộ sinh tách bốn luồng ngẫu nhiên cho hồ sơ, biến bổ sung của bài, yếu tố ẩn và kết quả chấm. Các hệ số nhu cầu, nhạy cảm, rủi ro ẩn và biến ngẫu nhiên dùng để chấm không được đưa vào bảng ra quyết định. Seed trong `generation.csv` dùng cho tái lập, không làm đặc trưng.

## Từ điển 14 bảng

Số dòng dưới đây được đọc lại từ đầu ra `small`, seed 42, không tính tiêu đề. Các khóa chỉ duy nhất trong mỗi lượt xuất. Mỗi `id` ở bảng con phải có mặt trong `customers`.

| Tệp CSV | Khóa | Dòng | Cột và ý nghĩa |
|---|---|---:|---|
| `generation.csv` | Một hàng cho cả lượt | 1 | `as_of` ngày chốt, `n` số khách, `seed` hạt ngẫu nhiên, `version` phiên bản cấu trúc xuất. |
| `customers.csv` | `id` | 1.000 | `household` nối sang hộ, `region` từ 0 đến 3, `segment` từ 0 đến 2, `income` thu nhập tháng. `activity` và `digital` là hai chỉ số từ 0 đến 1 về hoạt động và khuynh hướng số. Kèm `consent`, `recent`, `as_of`. |
| `households.csv` | `household` | 500 | `members` bằng 1 hoặc 2. Hai mã liên tiếp ghép thành một hộ bằng phép chia nguyên cho 2. |
| `accounts.csv` | `id` | 1.000 | Một hàng mỗi khách. `balance` số dư và `spend` chi tiêu tháng tham chiếu. |
| `deposits.csv` | `id` | 300 | Chỉ khách có `amount` tiền gửi dương. `due` trong 1–30 ngày sau chốt, xếp luân phiên theo mã để dựng lịch hợp đồng. |
| `credit.csv` | `id` | 532 | Chỉ khách có `limit` hiện hữu dương. `risk` là xác suất vỡ nợ năm dự báo dạng tỷ lệ, không phải kết quả trả nợ. |
| `campaigns.csv` | `event_at` | 12 | Mỗi đợt cách nhau 30 ngày. `propensity` bằng 0,5 là xác suất được gán vào nhánh can thiệp. `horizon_days` bằng 30. |
| `interactions.csv` | `id, event_at` | 9.804 | `assigned` bằng 0 cho đối chứng, 1 cho can thiệp. Gồm cả hai nhánh và chỉ có khách đồng ý. |
| `transactions.csv` | `id, event_at` | 9.804 | `monthly_spend` chi tiêu tháng có thể thiếu. `observed_at` trùng ngày sự kiện. Đây là số tổng hợp theo đợt của nhóm đồng ý, không phải từng giao dịch. |
| `history.csv` | `id, event_at` | 8.501 | `observed_at` đã đến hạn, `spend` có thể trống, `arm` khớp `assigned`, `response` là nhãn nhị phân 30 ngày. |
| `future.csv` | `id, event_at` | 1.303 | Cùng cấu trúc với `history`. Nhãn chỉ được biết sau ngày chốt. Cách ly khi huấn luyện, chọn mô hình và ra quyết định. |
| `staff.csv` | `staff_id` | 67 | Nhân sự mặc định của P07. `region`, danh sách mã `skills` ngăn bằng dấu gạch đứng và `minutes` số phút khả dụng. |
| `channels.csv` | `channel` | 3 | P01 dùng 0 gọi, 1 tin nhắn, 2 ứng dụng. `capacity` là số lượt tối đa, `unit_cost` là phí mỗi lượt. |
| `products.csv` | `product` | 6 | Danh mục P01 mặc định. `condition` là mô tả điều kiện đủ. `margin` là biên trước rủi ro, `gift` là ưu đãi khi sử dụng. |

Với thiết kế này, `customers` nối `accounts` một–một, nối `households` nhiều–một. Nối trái `deposits` và `credit` để không làm rơi người không có sản phẩm. Không thấy hàng tín dụng không có nghĩa xác suất vỡ nợ bằng 0. Các bảng nhân sự, kênh và sản phẩm là danh mục riêng. Chỉ nối với công việc hoặc đề xuất khi có khóa tương ứng trong dữ liệu của bài.


## Vì sao một đợt có nhãn ở cả hai tệp?

Mỗi khách đồng ý có 12 dòng tương tác. Với seed 42 và 1.000 khách, có 817 người đồng ý. Tổng số khóa khác nhau là 817 × 12 = 9.804, bằng 8.501 nhãn đã biết cộng 1.303 nhãn chưa biết. Để đọc nhãn hợp lệ, ghép `interactions` với `history` bằng **cả hai cột** `id` và `event_at`. Nối chỉ bằng mã khách sẽ nhân chéo các đợt của cùng người.

Nhãn đến sau 30 ngày theo dõi cộng độ trễ từ 0 đến 6 ngày. Đợt 29/08/2026 đã diễn ra 32 ngày trước chốt, nhưng chỉ 331 nhãn kịp đến và 486 nhãn còn lại nằm ở `future.csv`. Đợt 28/09/2026 chưa có nhãn đủ hạn. Chuỗi `transactions` vẫn có thể ghi chi tiêu tại ngày sự kiện. Trong nhóm nhãn đã biết có 382 ô chi tiêu trống. Không thay ô trống bằng 0 nếu chưa xác định ý nghĩa.

## P10 dùng một thử nghiệm 90 ngày riêng

[Mã học mô hình](../projects/P10/learning.py) tạo lịch sử thử nghiệm với ba nhánh cùng xác suất một phần ba. Nhánh 0 không can thiệp, nhánh 1 hướng dẫn số vào ngày 1, nhánh 2 hẹn hỗ trợ ngày 7. Mỗi hồ sơ lịch sử xuất hiện một lần, tách khỏi khách mục tiêu. Một biến nhị phân duy nhất đại diện cho điều kiện còn hoạt động ở **cả ngày 60 và ngày 90**. Không thể tách độ bền ở hai mốc từ biến này hoặc lấy `response` 30 ngày trong CSV để thay thế.

| Mục đích | Ngày sự kiện so với ngày chốt 0 | Điều kiện dùng nhãn |
|---|---|---|
| Huấn luyện | −420 đến −300 | Biết nhãn trước ngày −190. |
| Chọn hệ số phạt | −190 đến −96 | Biết nhãn chậm nhất vào ngày 0. |
| Chấm xác suất trên đối tượng hiện tại | Sau khi khóa quyết định | Dùng nhóm đủ điều kiện và gán nhánh ngẫu nhiên riêng trong bộ mô phỏng. Không đưa ngược về huấn luyện. |

Nhãn lịch sử đến sau 90–95 ngày. [Lệnh learn](../src/retail_lab/learn.py) đọc kết quả và kiểm thứ tự thời gian theo từng nhánh. Mặc định có 7.200 hồ sơ lịch sử, tách 5.400 huấn luyện và 1.800 xác nhận. Tham số `history_size` độc lập với quy mô khách mục tiêu. Mỗi nhánh khớp hồi quy logistic có phạt, so ba mức 1, 8, 32 bằng sai số Brier trên phần xác nhận.

Trong lần chạy `small`, seed 42, có 306 hồ sơ đủ điều kiện được dùng để đo hiệu chỉnh. Brier là trung bình bình phương sai số giữa xác suất và nhãn. ECE là trung bình có trọng số của độ lệch tuyệt đối giữa xác suất và tần suất quan sát ở năm khoảng xác suất. Cả hai càng thấp càng tốt. Hồi quy logistic giảm Brier từ 0,2559 xuống 0,2380 so với xác suất hằng theo nhánh, nhưng ECE tăng từ 0,0739 lên 0,0773. Không thể kết luận mọi mặt của dự báo đều tốt hơn hay suy ra hiệu quả can thiệp ngoài mô phỏng.

## Đầu vào thật sự của từng bài

| Bài | Dữ liệu được tạo trước quyết định |
|---|---|
| [P01](../projects/P01/simulation.py) | Đặc điểm tài chính và hành vi, quyền tiếp thị, tần suất và rủi ro sinh các đề xuất khách – sản phẩm – kênh – ngày. Danh mục mặc định có sáu họ. Nhánh xử lý theo khối có cách tạo bậc riêng. |
| [P02](../projects/P02/market.py) | Mã, phân khúc, thu nhập, số dư, chi tiêu, hoạt động và mức dùng số. Danh mục phí, miễn phí và quyền lợi đến từ cấu hình mô hình. |
| [P03](../projects/P03/funding.py) | Tiền gửi, số dư, lịch đáo hạn, phân khúc, hành vi, đồng ý và tần suất. Sinh nhóm chính sách, độ nhạy và xác suất tự tái tục. Mặc định lịch khớp `deposits.csv`. |
| [P04](../projects/P04/model.py) | Hạn mức hiện hữu, thu nhập, chi tiêu, rủi ro dự báo và hoạt động. Vùng dùng kiểm soát tập trung, phân khúc phục vụ báo cáo. |
| [P05](../projects/P05/model.py) | Mức dùng số, đồng ý và tần suất. Bước đang dừng, tuổi hồ sơ và độ khó được sinh riêng. |
| [P06](../projects/P06/model.py) | Chi tiêu, mức hoạt động và mức dùng số để tách tiền chi trên thẻ và ngoài thẻ, rồi dựng lưới hoàn tiền. |
| [P07](../projects/P07/model.py) | Vùng, sản phẩm hiện có, hành vi và phân khúc. Tạo hàng việc và nhân sự theo vùng, kỹ năng, số phút khả dụng. |
| [P08](../projects/P08/model.py) | Quy mô dùng làm số kịch bản rủi ro cho 24 tổ hợp sản phẩm, kỳ hạn, vùng. Một dòng kịch bản không đại diện một khách hàng. |
| [P09](../projects/P09/model.py) | Lượng hồ sơ, phân bố giờ đến và kỹ năng theo giả định. Dùng danh sách ca riêng. Lịch đến thực tế trong mô phỏng không được dùng để chốt ca trước. |
| [P10](../projects/P10/model.py) | Đặc trưng hiện tại và mức hoạt động trước đó giả lập, kết hợp dự báo ba nhánh của mô hình học trên lịch sử 90 ngày. |
| [P11](../projects/P11/model.py) | Thành viên đầu tiên trong mỗi cặp đại diện hộ. Tính doanh số giả định từ thu nhập và chi tiêu của người đó. Chưa hợp nhất số dư thật của cả hộ. |
| [P12](../projects/P12/model.py) | Số người theo phân khúc chỉ dùng ước lượng lưu lượng. Quy mô thử nghiệm và số lần xem kết quả là biến quyết định riêng. |

## Giới hạn và phép kiểm

Thu nhập, chi tiêu và số dư được tạo có tương quan. Phân khúc dựa vào tổng thu nhập và số dư với hai ngưỡng 25.000 và 65.000. Lịch sử xuất thêm nhiễu, mùa vụ, thiếu chi tiêu với xác suất 4,5% và tác động có thể âm. Thông tin hồ sơ được tái dùng qua nhiều tháng nên các dòng của một người không độc lập. Quy tắc ghép hộ, khả năng dùng kênh số và quan hệ phản hồi chưa được hiệu chỉnh bằng quan sát thực.

- [Kiểm 14 bảng](../tests/test_relational.py) đối chiếu khóa và số lượng, thử cả quần thể trống, lẻ thành viên và năm lỗi cố ý gồm trùng dòng, sai cờ đồng ý, nhãn muộn, khóa không có khách, sai nhánh.
- [Kiểm thời điểm và cách ly dữ liệu](../tests/independent/test_world.py) thử múi giờ, giá trị đến sát mốc chốt, trật tự mã, kênh, danh mục và nhân sự.
- [Kiểm học và chấm](../tests/independent/test_p10.py) thay nhãn đến muộn, tính tay Brier và ECE, đối chiếu chính sách với vét cạn khi không có tác động.
