# Phòng giả định chi phí giữ hẹn · P07

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Mở [trang tĩnh](../docs/appointments/index.html) bằng trình duyệt hiện đại hỗ trợ `BigInt`. Bản tĩnh có sáu tệp cùng thư mục, không gọi API, không ghi dữ liệu người dùng và không dùng thư viện bên ngoài. Giữ cả cây `docs` để các liên kết về [đổi lịch giữa ca](../docs/shift/index.html) và [trang chủ](../docs/index.html) còn hoạt động. Các liên kết dùng đường dẫn tương đối, cả khi triển khai dưới tiền tố `/retail-decision-lab/`. Trên `file:` chúng trỏ trực tiếp tới tệp HTML.

## Bài thực hành ngắn

1. Bắt đầu với ca **19710**, tín hiệu thiếu người, ngưỡng chậm 30 phút và quy tắc thận trọng. Đổi phí từ 4.548 sang 4.549 đồng. Dự báo đổi từ lịch theo thời lượng sang lịch theo hạn hẹn. Đường xanh thể hiện lợi thế kỳ vọng tốt nhất so với theo hạn hẹn. Mốc đổi được tính bằng phân số trước khi hiển thị.
2. Đặt 14.000, chủ động chốt lịch **Theo thời lượng** rồi mở kết quả. Điểm tiền tăng 31.378 đồng nhưng thêm bốn hẹn bất lợi. Sau khoản trừ giả định, chênh lệch là −24.622 đồng. Không suy ngược mức phí ra quyết định từ kết quả sau ca.
3. Thử ca **19725** theo cùng giả định. Phân lại P07 giảm 2.095 đồng tiền, bớt một hẹn bất lợi và tăng 11.905 đồng sau điều chỉnh. Với **19719** quy tắc thận trọng vẫn thua 42.000 đồng. Giới hạn bảo đảm chỉ áp dụng cho kỳ vọng của hai mô hình và hỗn hợp của chúng.
4. Chọn **Chậm thêm 5 phút** rồi chốt. Chuyển giữa hai kết quả độc lập và chung vùng. Dự báo, lịch đã chốt, mức phí và ngưỡng không đổi. Thử lọc các ca thua hoặc ca tăng tiền kèm tăng số hẹn bất lợi. Bảng 30 ca luôn dùng quyết định của quy tắc tự động, kể cả khi bạn chọn khác trong một ca.

## Đọc số liệu

- Mỗi hạt phát triển 19701–19730 có ba tín hiệu công khai, bốn kết quả. Hai tình huống chậm dùng đúng cùng một bộ đầu vào. Tổng cộng có 90 bộ dự báo và 120 ca sau chấm. Các ca lặp cùng hạt không phải quan sát độc lập.
- Bốn lịch cố định được lấy từ [phụ lục chi phí](../quality/appointment_cost/README.md). Ngưỡng 0, 15, 30, 45, 60 phút so với giờ hẹn gốc. Đếm hẹn chưa bắt đầu tại phút 125 nếu bị hủy hoặc trễ **hơn** ngưỡng. Điểm tiền tính cả ca. Phép thử phí có thể trùng tổn thất đã tính, không đề xuất khoản thu thực tế.
- Với mỗi lịch và luật, tính kỳ vọng điểm tiền trừ phí nhân kỳ vọng số hẹn bất lợi. Quy tắc I và C lần lượt ưu tiên luật độc lập và luật nhiễu chung vùng. R lấy lợi thế so với theo hạn hẹn dưới từng luật, giữ số thấp hơn rồi chọn lịch có số này cao nhất. Khi hòa, ưu tiên theo hạn hẹn, theo thời lượng, P07 gốc rồi vá lịch cũ.
- Trục ngang đồ thị là phí nguyên mỗi hẹn, mặc định từ 0 đến 20.000. Mở toàn dải hoặc nhập đến 20.000.000 để đi qua tất cả mốc của dữ liệu này. Nút hai phía mốc cho phép kiểm tới từng đồng. Mốc chỉ đổi luật gây bất lợi nhất có thể làm đồ thị gãy mà không đổi tên lịch.
- Cận biết luật là kỳ vọng cao nhất trong bốn lịch theo luật đang xét. Cận biết trước đường đi là điểm thực hiện tốt nhất trên đúng ca đã mở. Không lấy điểm thực hiện trừ cận kỳ vọng để suy ra vi phạm.

## Dựng và kiểm

Từ gốc kho, dùng Python của dự án và Node có `node:test`. Không cần khởi động máy chủ để chạy kiểm.

```shell
python -B -S -X utf8 -m appointment_view
python -B -S -X utf8 -m appointment_view --check
python -B -S -X utf8 -m unittest appointment_view.test_build -v
node --test appointment_view/test_model.cjs appointment_view/test_dom.cjs
```

[build.py](build.py) kiểm SHA-256 sau chuẩn hóa LF của [dữ liệu từng ca](../quality/appointment_cost/cases.json), [bảng tổng hợp](../quality/appointment_cost/summary.csv) và [giao thức](../quality/appointment_cost/PROTOCOL.md), sau đó chạy bộ đọc kiểm riêng. Lệnh dựng ghi lại bản xuất tại `docs/appointments/`. Chỉ sửa nguồn ở đây, chạy lại lệnh dựng rồi `--check`. Tùy chọn kiểm chỉ đọc và từ chối tệp khác phiên bản, thiếu hoặc thừa.

`signals.js` không mang kết quả thực hiện. Lịch và dự báo trùng của hai tình huống chậm chỉ được lưu một lần. `outcomes.js` có sẵn trong gói tĩnh để dùng ngoại tuyến. Giao diện chỉ đọc các kết quả khi chốt và xóa phần hiển thị sau khi đổi quyết định. Cách tách này phục vụ học tập, không chống người chủ động xem tệp. [model.js](model.js) tính lại lựa chọn bằng phân số với `BigInt` và đối chiếu đường bao, chỉ dùng dấu phẩy động để vẽ và trình bày.

Kiểm Node đối chiếu 5.400 lựa chọn trên lưới phí chuẩn, 4.151 mốc gồm cả mốc 0, các điểm hai phía và 420 dòng số tổng hợp. Mô phỏng DOM thử sự kiện, đóng mở, lọc, nhập sai và đường dẫn ngoại tuyến. Cần kiểm bố cục và tương tác trực tiếp riêng trên trình duyệt. Đây là hậu kiểm trên mẫu đã quan sát, chưa xác nhận ngoài mẫu.
