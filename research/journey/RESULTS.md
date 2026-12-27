# Kết quả P05 · Đặt trước, chờ và lập lại lịch

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

## Kết luận và phạm vi

Mỗi hạt có 180 hồ sơ, hai phiên 75 phút và bốn tình huống liên quan. Tập phát triển 12 hạt và tập xác nhận 100 hạt tách rời. Một quan sát thống kê là một hạt với hiệu giữa hai chính sách trên cùng thế giới. Không gộp 400 tình huống thành 400 quan sát độc lập. Tất cả chỉ tiêu là mô phỏng. Không có dữ liệu thật để đánh giá độ đúng của xác suất hay chi phí.

**So sánh chính đã chốt.** Ở base, candidate trừ rolling là +0,09 lượt hoàn tất trên 180 hồ sơ, SD 0,818, trung vị 0, P10 bằng −1, cực trị −1 và +4. Khoảng t hai phía 95% [−0,072, 0,252] chứa 0. Thắng 27, hòa 51 và thua 22. Không đủ bằng chứng về ưu thế bình quân của việc tối ưu thêm lần đặt trước so với tối ưu từng ngày. Hiệu này tương ứng 0,05 điểm phần trăm trên tổng số hồ sơ. Ở tập phát triển, cùng hiệu là −0,083 lượt, thắng/hòa/thua 3/7/2, khoảng [−0,917, 0,750].

## Đối chiếu cùng mẫu

Số trong bảng là **lượt hoàn tất tăng thêm đến ngày 7**, trung bình mỗi lô. Cột không giúp luôn 0 theo định nghĩa, dù có 46,84 lượt tự hoàn tất. Giữ nguyên quyền, quỹ và kênh khả dụng giữa các phương pháp.

| Lịch | base | fast | late_harm | null |
|---|---:|---:|---:|---:|
| none | 0 | 0 | 0 | 0 |
| fifo | 2,77 | 3,00 | 0,70 | 0 |
| rate | 6,11 | 6,56 | 2,36 | 0 |
| rolling | 6,15 | 6,66 | 2,44 | 0 |
| booked | 5,71 | 5,79 | 2,62 | 0 |
| candidate | 6,24 | 6,81 | 2,41 | 0 |
| timing_now | 3,23 | 3,23 | 3,23 | 0 |
| timing_wait | 2,45 | 2,51 | −1,02 | 0 |

**Khác biệt phụ trong base.** Candidate hơn FIFO 3,47 lượt nhưng vẫn thua 5 hạt. So rate, chênh lệch chỉ 0,13 lượt, thắng/hòa/thua 28/53/19, khoảng mô tả [−0,021, 0,281]. So booked, chênh lệch 0,53 lượt, thắng/hòa/thua 42/51/7. Đây là hiệu của quyền lập lại lịch tại mốc hai vì hai phương pháp này đã thực hiện cùng lịch ban đầu. Không dùng các đối chiếu phụ thay kiểm định chính.

| Lịch trong base | Hoàn tất | Bỏ dở % | Phút đầu / sau | Liên hệ | Chi phí nghìn đồng | Nghìn đồng / lượt tăng ròng | Giờ bình quân chặn ở 168 |
|---|---:|---:|---:|---:|---:|---:|---:|
| none | 46,84 | 73,98 | 0 / 0 | 0 | 0 | — | 156,42 |
| fifo | 49,61 | 72,44 | 74,21 / 74,27 | 19,48 | 217,68 | 78,58 | 156,14 |
| rate | 52,95 | 70,58 | 74,26 / 74,32 | 37,96 | 196,79 | 32,21 | 155,20 |
| rolling | 52,99 | 70,56 | 75 / 75 | 37,73 | 199,75 | 32,48 | 155,21 |
| booked | 52,55 | 70,81 | 75 / 57,07 | 33,88 | 176,52 | 30,91 | 155,29 |
| candidate | 53,08 | 70,51 | 75 / 75 | 37,78 | 200,62 | 32,15 | 155,29 |
| timing_now | 50,07 | 72,18 | 74,21 / 0 | 18,72 | 99,13 | 30,69 | 155,39 |
| timing_wait | 49,29 | 72,62 | 0 / 54,48 | 13,85 | 72,90 | 29,75 | 156,42 |

Thời gian theo lưới chỉ ghi 24 giờ cho hồ sơ hoàn tất sớm, còn lại 168 giờ, kể cả chưa hoàn tất. Đây là thời gian theo dõi bị chặn, không phải thời lượng thật hoặc thời gian phục vụ. Chi phí trên lượt tăng là tổng chi chia tổng tăng ròng khi mẫu số dương. Một phương án có tỷ số thấp vẫn có thể tạo ít lượt tăng hơn. Không mặc định giá trị của một lượt hoàn tất.

## Điều gì xảy ra ở phiên sau?

- **Đặt trước rồi lập lại lịch.** Trong base, candidate giữ 17,32 chỗ ban đầu. Có 2,69 hồ sơ tự hoàn tất, 1,21 rút quyền khi chưa xong, 0,37 đổi kênh. Tổng 6,16 cặp người và kênh đặt trước không thực hiện, gồm thêm 1,89 không được chọn lại dù còn điều kiện. Có 5,79 liên hệ mới ngoài danh sách đặt trước. Phương án dùng thêm 17,93 phút so với booked và tốn thêm 24,094 nghìn đồng, cho 0,53 lượt tăng ròng bình quân. Khi tự đi tiếp nhanh, booked chỉ dùng 44,35 phút phiên hai và lợi thế của lập lại lịch tăng lên 1,02 lượt.
- **Đúng người và kênh, đổi thời điểm.** Cùng danh sách 18,72 người, chờ làm mất 3,70 cơ hội vì đã tự xong và 1,17 vì rút quyền. Thực tế giúp 13,85 người, trong đó 1,16 người đổi bước. Chênh lệch timing_wait trừ timing_now là −0,78 lượt, khoảng mô tả [−0,972, −0,588], thắng/hòa/thua 3/45/52. Chờ giảm 26,237 nghìn đồng chi phí. Đây là hiệu của **quyết định chờ cả nhóm** bao gồm hủy và chuyển bước. Không phải hiệu riêng trên những người chắc chắn sẽ nhận cả hai cách và không so tỷ lệ trên hai tập người thực nhận khác nhau.
- **Phân bố hỗ trợ.** Candidate trong base trung bình 33,56 lượt nhắn và 4,22 lượt gọi. Theo thứ tự thông tin, xác minh, xác nhận, kích hoạt lần lượt 3,13, 6,57, 10,80, 17,28 lượt. Do tối ưu hoàn tất, bước gần cuối có lợi thế cơ học từ tích xác suất đoạn còn lại. Đây không phải lập luận để hạ yêu cầu xác minh. Chưa đặt ràng buộc công bằng giữa bước, kỹ năng số hoặc nhóm người.

## Sai dự báo có thể đổi kết luận

| Tình huống | Dự báo đã thực hiện | Hiệu xác suất thật có điều kiện | Cứu được | Mất do hỗ trợ | Tăng ròng | Tỷ lệ bỏ dở % | So rolling | So booked |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| base | 6,109 | 6,168 | 6,24 | 0 | 6,24 | 70,51 | +0,09 | +0,53 |
| fast | 5,946 | 6,667 | 6,81 | 0 | 6,81 | 70,19 | +0,15 | +1,02 |
| late_harm | 6,109 | 2,147 | 3,63 | 1,22 | 2,41 | 72,64 | −0,03 | −0,21 |
| null | 6,109 | 0 | 0 | 0 | 0 | 73,98 | 0 | 0 |

Các cột đầu đến bỏ dở đều thuộc candidate. Dự báo cộng lợi ích từng hành động khi nó được thực hiện, không phải mục tiêu đặt trước. Hiệu xác suất thật thay bằng tham số của bộ sinh tại cùng mốc quan sát. Hai đại lượng đều khác số tăng thực hiện sau khi so U chung. Cứu được là xong khi giúp và không xong tự nhiên, mất do hỗ trợ là chiều ngược lại. Đây là hai phản thực cá nhân giả định dưới quy tắc dùng chung U. Ngoài mô phỏng không quan sát được cả hai đường của cùng người.

Ở late_harm, candidate có trung bình 14,92 liên hệ có hiệu xác suất âm. Tăng ròng âm ở 10 hạt, bằng 0 ở 6 hạt và dương ở 84 hạt. So với booked, lập lại lịch làm tệ hơn 29 hạt và tốt hơn 10 hạt. Tận dụng hết quỹ trở thành bất lợi khi kênh muộn có hại. Ở null chi phí vẫn là 200,618 nghìn đồng mà không có một lượt tăng thêm. Không báo chi phí trên lượt tăng khi mẫu số bằng 0.

## Hai ca cần phát lại

Chỉ số bắt đầu từ 0 trong tập xác nhận. Dùng lệnh sample với `--phase confirm`, chỉ số và kịch bản.

- **base, chỉ số 3.** Cùng 53 tự hoàn tất và 202,1 nghìn đồng, candidate hoàn tất 62 còn rolling hoàn tất 63. Hai lịch đều dùng đủ 75 phút mỗi ngày, cùng số tin và cuộc gọi. Tối ưu dự phòng không bảo đảm thắng khi trạng thái ngày sau được mở.
- **late_harm, chỉ số 47.** Candidate dự báo +6,061 lượt nhưng hoàn tất 49 so với 54 tự nhiên. Không cứu được hồ sơ nào và có 5 hồ sơ phản tác dụng. Chi phí 198,0 nghìn đồng. Đây là ngày xấu nhất theo tăng ròng của candidate trong kịch bản này.

## Quy mô, bằng chứng và giới hạn

| Hồ sơ | Phút mỗi phiên | Chạy 8 lịch (giây) | Kiểm (giây) | Kích thước JSON (byte) |
|---:|---:|---:|---:|---:|
| 80 | 33 | 0,009 | 0,011 | 13.571 |
| 180 | 75 | 0,026 | 0,028 | 24.481 |
| 500 | 208 | 0,127 | 0,124 | 60.017 |

Mỗi cỡ đo một lần trên hạt phát triển 6101, base, không dùng để suy tỉ lệ tăng tốc hay chọn siêu tham số. Trong toàn lượt xác nhận một luồng, 400 bản ghi mất 22,15 giây. Thời gian trung bình tạo một bản ghi 0,024 giây, kiểm 0,028 giây. Bộ nhớ thường trú cực đại của tiến trình khoảng 98,39 MiB. Đây là phép đo trên môi trường hiện tại.

- [Phát triển](evidence/develop/summary.json) · [Từng hạt](evidence/develop/days.csv) · [Chỉ tiêu](evidence/develop/metrics.csv) · [Môi trường và cỡ mẫu](evidence/develop/manifest.json)
- [Xác nhận](evidence/confirm/summary.json) · [Từng hạt](evidence/confirm/days.csv) · [Chỉ tiêu](evidence/confirm/metrics.csv) · [Môi trường và dấu vân tay](evidence/confirm/manifest.json)

Mỗi hàng days là một cặp hạt và kịch bản, các cột tên lịch là số tăng ròng. Ghép metrics bằng index và scenario trong cùng đợt. minutes theo giờ 0 và 24, by_step theo thứ tự 0–3, by_channel theo nhắn và gọi, cost_kvnd tính bằng nghìn đồng. Những số đếm về đặt chỗ chỉ có nghĩa với phương án đặt trước. Điểm, tất cả hiệu, độ lệch chuẩn, P10, cực trị và thắng/hòa/thua đầy đủ trong summary. Với mẫu hằng không có khoảng t. Chỉ có một so sánh chính, các khoảng khác mang tính mô tả.

Nhóm so thời điểm được chọn theo lợi ích dự báo **sớm** trên phút dự phòng. Vì vậy phép so giữ đúng người và kênh nhưng có chủ đích tập trung vào người được dự báo hưởng lợi từ giúp sớm. Không diễn giải −0,78 thành lợi ích của giúp sớm cho mọi người, hoặc so hai chiến lược đều đã tối ưu riêng việc chọn người. Trong base, tỷ lệ nâng của bộ sinh P05 không tạo ca gây hại trong mẫu. Đây là đặc điểm mô hình. Kịch bản late_harm chủ động phá giả định này chứ không ước lượng tần suất xảy ra ngoài thực tế.

Chưa có mô hình thời gian liên tục, ảnh hưởng giữa hồ sơ, khác biệt chi phí theo ca, ngân sách tiền, nhãn thực hoặc tác động do liên hệ lặp. Nếu thiết kế nghiên cứu thực địa riêng, cần thống nhất quyền rút, đồng hồ quan sát, ghi nhận cả người không được giúp, đánh giá phản tác dụng và chốt trước điều kiện dừng. Kết quả này chưa cho phép liên hệ hay thay đổi quy trình thật.
