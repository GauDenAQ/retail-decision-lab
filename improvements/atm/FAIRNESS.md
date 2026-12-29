# Phục vụ các máy yếu hơn trong cùng số lượt tiếp quỹ

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Giữ hai lựa chọn phục vụ mục tiêu khác nhau.** Lịch chỉ cập nhật tồn với trọng số 10% vẫn là mốc về chi phí. Với chi phí tăng 0,29–0,31% ở ba hướng cầu tăng, phương án `fair_500` giúp nhóm 10% máy yếu nhận thêm trung bình 0,21–0,31 điểm phần trăm trong ba hướng cầu tăng. Cả hai lịch dùng đúng số lượt như nhau trong từng kỳ. Số kỳ đạt ngưỡng 98% không đổi. Khi nhu cầu tiếp tục thấp, thêm tiền không cải thiện mức phục vụ nhóm yếu.

[Quy tắc trước kiểm tra](FAIRNESS_PROTOCOL.md) · [Sổ 32 kỳ mới](fairness_fair.json) · [Mã lập lịch](fair_policy.py) · [Cận trên](tail_bound.py) · [Kết quả quy trình ngày 11](OBSERVATION.md)

## Điều gì đã thay đổi?

Giữ nguyên toàn bộ chuyến cho đến hết ngày 10. Đầu ngày 11, phương án cơ sở chọn lịch cho ba ngày cuối theo tồn đã biết và hai giả thuyết về cầu. Đếm số chuyến thật sự lịch này đề xuất. Lấy con số đó làm trần của phép tối ưu mới cho cùng ba ngày. Ngân sách cả kỳ vẫn tối đa 604 lượt và phí đã tính thêm 100 nghìn đồng cho lần sửa thứ tư.

Mỗi lịch theo máy được bổ sung hai lựa chọn nạp. Có thể nâng đích lên thêm một bó, giới hạn bởi sức chứa, hoặc nạp đầy trong những ngày đã chọn ghé. Máy không có lịch ghé trong ngày không được nhận thêm. Các lịch ngày khác nhau vẫn cạnh tranh suất với nhau. Ở nhánh cầu cao, gọi L là số bó hụt kỳ vọng trong ba ngày còn lại, V là số bó đã giao từ đầu kỳ cộng số bó dự báo cho ba ngày đó. Cộng 500 × L / max(1, V) vào chi phí tìm kiếm của lịch máy đó. Mẫu số là một ước lượng, vì người lập lịch không thấy những yêu cầu đã từng bị từ chối. Khoản cộng này chỉ dùng để tìm lịch.

Thước đo cuối kỳ tính từ toàn bộ yêu cầu ở phía chấm. Tính phần đã giao riêng từng máy có cầu, xếp từ thấp đến cao rồi lấy trung bình của 10% máy đầu, làm tròn số máy lên. Thành viên của nhóm này có thể đổi theo kỳ và theo lịch. Không dùng chỉ số này để kết luận về nhóm khách hàng hay khu vực dân cư.

## Đánh đổi trên mẫu tách riêng

Các tỷ lệ trong ba cột mức phục vụ đều là trung bình nhóm 10% máy yếu, tính riêng từng kỳ rồi lấy bình quân của 32 kỳ. Cột cận cho biết mức cao nhất nếu biết trước cầu ba ngày cuối và không phạt chi phí. Hai cột lịch thực hiện sử dụng cùng dữ liệu đã khép lại, không biết trước cầu. Đơn vị tăng phí là nghìn đồng mỗi kỳ.

| Hướng cầu | Số kỳ đạt của mỗi lịch | Cơ sở | Hệ số 500 | Cận biết trước | Tăng phí |
|---|---:|---:|---:|---:|---:|
| Tiếp tục thấp | 32 | 99,071% | 99,071% | 99,071% | 158,06 |
| Tăng từ ngày 10 | 31 | 95,240% | 95,552% | 97,691% | 175,19 |
| Tăng theo nấc | 31 | 95,559% | 95,830% | 98,129% | 178,19 |
| Sau quan sát cuối mới tăng | 31 | 95,510% | 95,718% | 98,027% | 166,31 |

Khoảng t ghép cặp 95% cho chênh lệch nhóm yếu, tính bằng điểm phần trăm, lần lượt là 0,171 đến 0,453 khi tăng ngày 10, 0,189 đến 0,353 khi tăng theo nấc và 0,120 đến 0,296 khi tăng sau quan sát cuối. Các khoảng thăm dò chưa hiệu chỉnh nhiều phép so sánh. Tỷ lệ tăng chi phí theo hướng dao động từ 0,258% đến 0,311%, nằm trong ngưỡng tự đặt 0,5%. Không có số liệu về mức sẵn lòng trả thực tế cho phần phục vụ thêm này.

**Cải thiện bình quân không bảo vệ mọi kỳ.** Ba hướng tăng có lần lượt 2, 3 và 3 kỳ nhóm yếu nhận ít hơn. Ví dụ kỳ 12 ở hướng tăng sau lần quan sát cuối, mức giao giảm từ 97,737% xuống 97,475% trong khi phí tăng từ 58.957 lên 59.220 nghìn. Không được bỏ các kỳ bất lợi khỏi đánh giá.

## Vì sao dừng ở mức 500?

- Trên cùng 32 kỳ phát triển, [giữ nguyên mức nạp cũ](fairness_development.json) và chỉ thêm phạt phần hụt vượt 3% theo máy giúp dưới 0,1 điểm phần trăm trong từng hướng tăng. [Mở rộng mức đích](fairness_expanded.json) mà vẫn giữ ngưỡng 3% giúp tối đa khoảng 0,141 điểm trong các hướng đó. [Tính cả hụt nhỏ](fairness_linear.json) với hệ số 500 giúp 0,297–0,335 điểm. Chốt mức nhẹ nhất có tín hiệu nhất quán trước khi chấm mẫu mới.
- Trên mẫu tách, chỉ mở rộng mức đích, đặt hệ số bằng 0, cải thiện 0,009–0,042 điểm trên ba hướng tăng. Với hệ số 5.000, mức giao nhóm yếu tăng 0,526–0,727 điểm nhưng phí tăng 0,978–1,184% tùy hướng. Không cứu thêm kỳ đạt nào so với hệ số 500. Mức mạnh hơn vượt giới hạn chi phí đã đặt.
- So với khoảng cách từ cơ sở đến cận biết trước, hệ số 500 thu hẹp được khoảng 8,3–12,7% trên ba hướng tăng. Phần còn lại phản ánh cả bất định và hạn chế của cách tìm lịch. Không thể suy ra toàn bộ phần này là khoản có thể thu hồi bằng tối ưu. Ở hướng thấp, cận đã bằng kết quả cơ sở. Muốn cải thiện nhóm yếu ở hướng ấy phải xem lại các quyết định trước ngày 11 hoặc thay đổi giả thiết.

## Kiểm tra cận bằng cách nào?

Sau khi khóa mọi lịch, giả sử biết trước ba ngày cầu còn lại cho từng máy. Với số lượt cố định, nạp đầy giúp tối đa số bó giao khi bỏ qua chi phí. Liệt kê 8 tập ngày ghé để có mức giao cao nhất rᵢ(j) cho máy i nếu được dùng tối đa j lượt. Tính cả những bó đã hụt trước ngày 11. Rồi phân bổ cùng trần số lượt ba ngày cuối cho các máy.

Nếu k là số máy thuộc nhóm yếu, tổng k giá trị nhỏ nhất trong dãy x bằng giá trị lớn nhất theo z của k × z − tổng max(0, z − xᵢ). Thật vậy, khi z chưa tới giá trị nhỏ thứ k, tăng z thêm một chút làm biểu thức không giảm. Qua giá trị nhỏ thứ k thì biểu thức không tăng. Chỉ cần thử các z có trong bảng rᵢ(j). Với mỗi z, quy hoạch động theo máy và ngân sách lượt tìm tổng thiếu so với z nhỏ nhất. Dùng giá trị tốt nhất trong các z và chia cho k. Đó là mức tối đa cho mục tiêu duy nhất này với thông tin hoàn hảo, không đòi đồng thời chi phí thấp hay cả mạng phải đạt 98%.

[Kiểm thử độc lập](check_fairness.py) vét cạn cả ngày lẫn mức nạp trên ví dụ nhỏ và so với mọi phân bổ nguyên trên 25 bảng phục vụ giả lập nhỏ khác. Các lịch thực tế được kiểm hạn mức, dấu kiểm của phần đã khóa, đường cầu không thể phân biệt và mức phục vụ không vượt cận. Chạy lại từ gốc kho.

```shell
python -B -X utf8 -m improvements.atm.fairness development
python -B -X utf8 -m improvements.atm.fairness expanded
python -B -X utf8 -m improvements.atm.fairness linear
python -B -X utf8 -m improvements.atm.fairness fair
python -B -X utf8 -m pytest -q improvements/atm/check.py improvements/atm/check_fairness.py
```

Phép thử này chỉ xét bốn tình huống gắn với tuần đầu thấp và lịch có thêm một lần sửa. [Kết luận dừng của P13](README.md) vẫn giữ nguyên.

## Đối chiếu độc lập

Chạy `python -B -m improvements.atm.fairness fair` để tái tạo lịch và đối chiếu sổ. Chạy `python -B -m pytest -q improvements/atm/check_fairness.py` để thử các trường hợp lịch sử bị đổi, sửa ngược lịch đã chốt và kiểm tra lại 128 cận bằng quy hoạch nguyên. Phép kiểm cận dùng lịch tới hết ngày 10 đã tái tạo và hạn mức ba ngày cuối ghi trong sổ từng hướng. Mỗi máy chọn một trong tám tập ngày ghé. Không dùng kết quả này để chọn lịch.
