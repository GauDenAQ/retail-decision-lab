# Thực hành lập lịch P01 trên trình duyệt

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Mở [index.html](index.html) trực tiếp bằng trình duyệt. Dữ liệu, chữ và mã đều ở máy người dùng. Không cần npm, thư viện JavaScript hay dịch vụ bên ngoài. Bản tĩnh cho phép phân tích từng lịch và thử thay đổi điều kiện. Việc **tính lại toàn bộ lịch** cần Python hoặc máy chủ cục bộ tương thích.

## Bài thực hành 5 phút

1. Mở **Đổi một lấy hai**. Mẫu có 1.000 khách và 101 triệu đồng để giữ chỗ. Mở bảng cận chi tiết. Điểm v0 là 5.200.001 đồng, còn v3 và Kiểm giá đạt 10.075.000 đồng. Đây là bài tập dựng riêng để lộ điểm yếu của việc chọn theo từng khách.
2. Chọn lịch v0, nhấn **Xóa bộ lọc**, nhập mã 998 và thử đề xuất SMS. Còn 49 triệu đồng nên thiếu 1 triệu. Chọn v3 để xem thay đổi tại các mã 0, 1 và 998. Thay một đề xuất 52 triệu bằng hai đề xuất 51 và 50 triệu. Lịch mới vẫn giữ cuộc gọi ở mã 999, với lợi ích 1 đồng và không cần giữ chỗ.
3. Ở **Thử điều kiện mới**, kéo quỹ xuống 99%. Lịch v3 thiếu 1.010.000 đồng. Điểm cũ không còn mô tả điều kiện mới. Dùng lệnh bên dưới thanh kéo để giải lại. Trong bài tập này, quỹ còn 99.990.000 đồng, không đủ cho hai tin nhắn rẻ nhất. Một tin nhắn 5.200.000 đồng cùng cuộc gọi 1 đồng đạt 5.200.001 đồng.
4. Chuyển sang **Ca trực thiếu người**. Có 4 mã bị chặn trên toàn bộ dân số giả lập, trong đó 3 mã nằm trong lịch cũ. Việc chặn mã do mô hình tạo ra, không chứng minh lịch sử đồng ý liên hệ. Đổi 2 đề xuất nên mất 400 đồng phí. Ba cách cùng đạt 133.179 đồng. Cận riêng của v0 cao hơn điểm 808 đồng, nhưng cận của hai cách khác đủ để xác nhận điểm này đã cao nhất trên cùng đề.
5. Mở **Khi cận còn mở**. Điểm tốt nhất tìm được là 1.400.954 đồng. Cận trên đã kiểm là 1.401.095 đồng. Mức cải thiện còn có thể nằm trong khoảng từ 0 đến 141 đồng. Ba cách hòa điểm chưa đủ chứng minh khớp cận. Chọn **Nạp lại mẫu và đặt 5 giây** rồi chạy lại trên máy. Nút này chỉ điền lại công thức, không tự gọi máy chủ. Lần đối chiếu đã lưu với 5 giây khép cận mà không tăng điểm. Kết quả có thể khác theo máy.

### Bằng chứng bổ sung cho mẫu còn cách cận

[Phép kiểm độc lập](../../quality/scheduling_cli_review/README.md) bằng quy hoạch động loại được mọi lịch có điểm từ 1.400.955 đồng. Mẫu gốc giữ mã 3 và cách cận 141 đồng. Lần chạy đối chiếu 5 giây là một hồ sơ khác, cùng dấu đề. Có thể chạy `python -B -S -X utf8 -m quality.scheduling_cli_review --check` từ gốc kho để kiểm lại ba mẫu đóng gói. Lệnh này không sinh lại lượt 5 giây.

Chỉ khi trình duyệt có Web Crypto, dấu đề khớp và SHA-256 của toàn bộ dữ liệu xem đúng mẫu gốc, trang mới hiện phần kết luận bổ sung. Dấu bao phủ cả ba danh sách hành động, đề, lịch cũ và bản tóm tắt, theo thứ tự khóa của tệp tĩnh. Kết quả lập mới trên máy không kế thừa kết luận này, kể cả khi dùng cùng hạt.

### Đọc từng dòng

- Vùng đầu luôn ghi **lịch đề xuất**, ưu tiên v0, v3 rồi Kiểm giá khi đồng điểm. Việc chọn một thẻ để phân tích chỉ đổi phần nguồn lực và khách đang xem. Bảng cận riêng trình bày chứng cứ của từng cách.
- Mốc **lịch cũ trước biến động** đo thay đổi vận hành và phí. Mốc **v0 cùng điều kiện** đo khác biệt giữa hai cách giải cùng đề. Chuyển mốc không thay đổi phí. Lịch trước biến động có thể không còn khả thi.
- Mã khách và nhân viên đánh số từ 0. Tìm mã chính xác trong nhóm đang lọc. Bấm **Xóa bộ lọc** để tìm trên toàn bộ khách, kể cả khách không có đề xuất.
- Thử một đề xuất sẽ trả lại phần quỹ, lượt kênh và phút gọi của riêng khách đó trước khi kiểm phương án thay thế. Với cuộc gọi, người gọi phải đúng vùng, có kỹ năng và đủ phút. Giữ nguyên lựa chọn hiện tại khi chọn lại cùng đề xuất. Nếu thử khôi phục đề xuất cũ, ưu tiên người cũ nếu còn đủ điều kiện, sau đó chọn nhân viên hợp lệ đầu tiên. Khi đổi người mà không đổi đề xuất, phí là 50 đồng thay vì 200 đồng.
- Một thay đổi đơn lẻ bị chặn không loại trừ khả năng đổi cả nhóm. Kết quả thử không được ghi đè lên lịch đã kiểm. Khi sáu thông số khớp, trang cho biết đang xem hồ sơ mẫu hay kết quả mới trên máy. Nếu chỉ đổi số giây tìm, phải chạy ở mốc mới rồi mới so sánh. Thanh kéo chỉ xét mức thiếu nguồn lực nếu giữ nguyên lịch. Khi thay hạt, kịch bản hoặc quy mô, phép kiểm này bị tắt.
- Quỹ giữ chỗ chỉ là ràng buộc. Điểm bằng tổng lợi ích dự báo đã trừ chi phí theo đề, trừ thêm phí đổi lịch đúng một lần. Số âm có thể xuất hiện do phí bỏ liên hệ khi hạn mức bằng 0. P04 là cuộc gọi rà soát, không phê duyệt vay. Không có hành động liên hệ hay dữ liệu cá nhân thật.

## Dùng trong một trang tĩnh

Chép cùng thư mục đúng năm tệp `index.html`, `app.css`, `cases.js`, `model.js`, `app.js`. Có thể thêm `?sample=exchange`, `?sample=combined` hoặc `?sample=open` vào URL. Không có yêu cầu dữ liệu từ xa, tệp tải lên, phông ngoài hay mã nội tuyến. Trang từ chối hồ sơ thiếu hoặc sai phép tính thay vì tự tạo dữ liệu thay thế.

Các nguồn gốc là [exchange](../examples/exchange/report.md), [combined](../examples/combined/report.md) và [open](../examples/open/report.md). Trước khi xuất, Python đọc từng `result.json`, chạy bộ kiểm chứng thư, đối chiếu `summary.json` và `report.md` rồi mới tạo `cases.js`. Mẫu là các minh họa đã chọn, không phải thử nghiệm đánh giá độc lập.

## Tích hợp máy chủ cục bộ

Trang chỉ hiện nút chạy khi địa chỉ là HTTP hoặc HTTPS trên `127.0.0.1`, `localhost` hay `[::1]` với `?local=1`. Ví dụ phần đuôi `?local=1&sample=open` mở sẵn ca còn cách cận. Trang chỉ gọi sau thao tác bấm nút, dùng `POST /api/scheduling/run` cùng nguồn, từ chối chuyển hướng, gửi `Content-Type: application/json` và `X-RDL-Request: schedule`.

```json
{"seed":13601,"profile":"smoke","scenario":"combined","budget_pct":80,"capacity_pct":100,"seconds":5}
```

Máy chủ nhận đúng sáu trường [đã quy định](../INTEGRATION.md), kiểm địa chỉ nội bộ, Host, Origin, tiêu đề, kích thước, số nguyên và phạm vi. Không nhận dữ liệu khách hoặc đường dẫn từ trình duyệt. Chạy mỗi yêu cầu trong một tiến trình có giới hạn tài nguyên. Sau khi kiểm yêu cầu, có thể lấy dữ liệu trả về theo mẫu sau.

```python
from scheduling_app import run
from scheduling_app.web.build import project

view = project(run(**recipe))
```

Trả mã HTTP 200 cùng JSON chứa đúng `summary`, `problem` và `plans`. `problem` là đề sau biến động. `plans` chứa ba danh sách cặp chỉ số đề xuất và người thực hiện, theo khóa `v0`, `v3`, `screen`. Trên kênh số, người thực hiện là null. Nếu không có đề xuất tốt hơn từ kiểm giá, `screen` dùng lịch v0.

Cả hồ sơ mã 3 hoặc 7 đều có thể chứa lịch hợp lệ đã kiểm. Mã 7 báo bước phụ bị ngắt ngay cả khi lịch đã khớp cận. Trình duyệt bỏ kết quả sai công thức, HTTP lỗi hoặc phản hồi hỏng và giữ nguyên hồ sơ trước. Sau 90 giây chờ, trình duyệt hủy yêu cầu. Điều này không cam kết tiến trình máy chủ đã dừng.

Trình duyệt kiểm cấu trúc, số nguyên, hạn mức, phí và phép tính sổ, kể cả điểm, cận chung và danh sách chỉnh sửa. Chứng thư lớn được giữ ở Python. Dữ liệu xem không chứng thực nguồn, lịch sử tính toán hay đồng hồ. Tệp tải bằng **Tải tóm tắt JSON** không thay thế `result.json` cho [bộ kiểm gốc](../README.md).

## Tái lập và kiểm thử

Chạy từ gốc kho sau khi kích hoạt môi trường dự án. Node.js 18 trở lên dùng thư viện chuẩn. Không có bước cài gói giao diện.

```powershell
python -B -S -m scheduling_app.web.build --check
python -B -m pytest scheduling_app/web/test_projection.py -q -p no:cacheprovider
node --test scheduling_app/web/test_dom.cjs scheduling_app/web/test_model.cjs
python -B -m scheduling_app.web.check_live
```

Lệnh đầu chỉ kiểm tra. Khi chủ động cần tạo lại mẫu từ hồ sơ gốc, bỏ `--check`. Chạy `check_live` để sinh mới 11 hồ sơ, gồm đủ 7 kịch bản, hai quy mô, quỹ và lượt kênh bằng 0, rồi gửi qua đường nhập chuẩn cho Node kiểm. Không ghi tệp và không mở máy chủ.

### Phạm vi đã kiểm

Trên Windows, Node.js 24.11.1 và Python 3.10 trong môi trường dự án, các lệnh trên lần lượt khớp ba mẫu, qua 4 phép thử Python, qua 15 phép thử Node và đối chiếu thành công 11 hồ sơ mới. Các lệnh đều trả mã 0. Mã kết thúc của từng hồ sơ là một trường khác với mã thoát của lệnh kiểm thử.

Bộ kiểm Node dựng lại lịch sau từng thay đổi của một khách và duyệt người gọi theo một phép tính độc lập. Kiểm cả thiếu quỹ, trùng khách, sai kỹ năng, mã bị chặn, điểm âm, dữ liệu bị sửa, phản hồi sai yêu cầu và sự kiện điều hướng. Kiểm giao diện bằng mô hình DOM trong bộ nhớ không xác nhận bố cục, trình đọc màn hình hoặc kết nối HTTP trên máy chủ thực.
