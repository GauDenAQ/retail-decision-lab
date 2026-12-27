# Một khách, một quyết định trong 30 ngày

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Chạy `python lab.py integrated --profile small --seed 42`. Xem `input.json` để kiểm tra nguồn đề xuất, `decisions.json` để truy theo mã khách, `validator.json` để xem vi phạm và `metrics.json` để so kết quả. Mã nguồn nằm ở [integrated.py](../src/retail_lab/integrated.py).

## Kiểm cả số tiền đã lưu

Ghi lại đường dẫn của chính lần chạy vừa rồi, ví dụ `runs/<mã_lượt>/integrated`. Mở [bộ kiểm quyết toán](../quality/settlement_review/README.md) bằng lệnh sau, thay phần giữa dấu ngoặc nhọn bằng mã thật.

```sh
python -B -X utf8 -m quality.settlement_review "runs/<mã_lượt>/integrated" --expect-seed 42
```

Nhãn `VERIFIED` ở lần chạy gốc xác nhận các ràng buộc đã kiểm khi lập kế hoạch. Nếu muốn kiểm số tiền đã lưu sau đó, cần đối chiếu tiếp cả mô phỏng chi, điểm ròng, số xung đột và phương án được chọn. Khi đổi hạt, đổi cả `--expect-seed`. Mã thoát khác 0 nghĩa là cần dừng và xem lại hồ sơ đó.

Tùy chọn `--public` chỉ có thể tái tính từ đầu vào và hai lịch đã công bố. Bộ mẫu cũ thiếu sổ trước gỡ trùng, kết quả thanh toán gốc và lựa chọn lưu cuối. Ba cờ kiểm tương ứng trong bản công khai có giá trị `false`. Những lần chạy mới giữ đủ dữ liệu để đối chiếu riêng.

## Cùng kỳ đo, ghi nhận một lần

Đề xuất P02 là chênh lệch so với giữ dịch vụ cũ khi giới thiệu một gói. Phân bổ đều giá trị năm trên 12 tháng quy ước. Chi phí triển khai danh mục đã phát sinh như nhau ở hai phương án. P03 phân bổ giá trị cả kỳ theo 30 ngày trên số ngày hợp đồng, loại tiền chuyển nội bộ. P04 chỉ chuyển chi phí và giá trị kiểm tra hồ sơ một lần ở tháng đầu. Không tiếp thị khoản tín dụng, không cộng giá trị cấp vốn. Đây là kịch bản tháng chuẩn hóa sau khi chấp nhận, không chiết khấu hiện giá.

Chặn khách không đồng ý, đã liên hệ hai lần hoặc đề xuất hết hiệu lực. Một khách chỉ nhận một hành động. Cuộc gọi cần chuyên viên đúng kỹ năng và địa bàn. Phí gọi, nhắn và thông báo lần lượt là 3, 0,7 và 0,18 nghìn đồng. Giả định tin nhắn giữ 67% hiệu quả của cuộc gọi. Thông báo giữ từ 45% tới 95% theo mức sử dụng số. Phí liên hệ được trừ một lần. Giá trị ròng nguồn đã bao gồm chi phí sản phẩm. Không cộng thêm điểm phục vụ P07.

Sổ dự phòng chặn chi tối đa trong **mô hình thanh toán riêng của kịch bản**. Chi phí biến đổi bằng 0 hoặc chi phí kỳ vọng chia 0,6, xác suất chi là 60%. Phí xem xét cố định. Bộ chấm dùng cùng số ngẫu nhiên theo khách cho hai chính sách và nhân phần thu trước chi với hệ số nhu cầu ẩn. Đây là phép thử độ nhạy, không phải bảo đảm ngân sách theo hợp đồng tiền gửi thật. Trần rủi ro đã áp ở P04 trước khi đưa vào hàng đợi. Đề xuất ở đây không cấp thêm dư nợ.

## So sánh ba quy trình

1. Từng phòng dùng cùng nguồn lực giả định. Chỉ đếm khách trùng và số đề xuất, không ghi lợi ích của lịch xung đột.
2. Xếp giảm theo ròng, giữ đề xuất đầu tiên còn quỹ và suất kênh, sau đó chuyển sang P07. Các cuộc gọi không bố trí được đưa vào danh sách chờ, không ghi lợi ích.
3. P01 chọn chung, P07 phân công. Loại cạnh không bố trí được rồi thử lại tối đa 3 vòng. Giữ lịch đặt được tốt nhất qua các vòng. Việc loại hẳn một cạnh có thể mất cơ hội, không có chứng minh tối ưu chung. Hàng chờ ghi bằng chỉ số trong unscheduled, không được liên hệ.

Thử khi không còn nhân sự bằng `--set staff_pct=0`. Thử tình huống hòa có giá trị dương bằng `python lab.py integrated --profile smoke --seed 42 --set staff_pct=40 --set budget_each=100 --set call_pct=100 --set sms_pct=100 --set app_pct=100`. Khi không còn cạnh tranh suất, chọn tốt nhất của từng khách đã đủ. [Các ca kiểm lỗi](../tests/test_integrated_campaign.py) thử ghi lặp, phí kép, rút đồng ý và quá tải.

## Khi ba vòng vẫn chưa đủ

Ca kiểm độc lập `staff_bottleneck` có một vùng không còn chuyên viên. Ba lượt phối hợp liên tiếp bỏ các cuộc gọi không xếp được và đạt 10 nghìn đồng. Lịch sửa theo quy tắc đạt 11. Tăng lên bốn lượt thì hai cách hòa ở 11. Vì vậy trường `preferred` chọn lịch khả thi có ròng dự báo lớn hơn trước khi mở dữ liệu chấm. Giữ nguyên cả kết quả thua để đánh giá. Biện pháp này không bảo đảm lợi ích ngoài mẫu.
