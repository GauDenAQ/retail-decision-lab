# Khi một lần giải khác đi

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Không có bằng chứng đủ mạnh để thay lịch hiện tại ở cấu hình 40 chuyên viên.** Chênh lệch trung bình nhỏ đến mức một lần dừng sớm làm đổi dấu. Bảng dưới giữ riêng phép đo gốc và lần tái lập trên cùng mẫu.

| So với lịch đối chứng, nghìn đồng mỗi 30 ngày | Chạy xác nhận | Giải lại |
|---|---:|---:|
| Điểm của lịch mới ở hạt 313893907 | 1.458,000 | 1.445,110 |
| Chênh lệch ở riêng hạt này | +58,045 | +45,156 |
| Chênh trung bình trên 100 hạt | +0,032 | −0,097 |
| Khoảng t 95% riêng | [−2,709 đến +2,773] | [−2,740 đến +2,546] |
| Giá trị p hai phía sau Holm | 0,9817 | 0,9420 |
| Thắng · hòa · thua | 60 · 1 · 39 | 60 · 1 · 39 |

## Vì sao cần giữ cả hai lần?

**Chấm lại** bằng bộ kiểm trên [kho quyết định đã phát hành](../../evidence/README.md) xác nhận đủ 1.200 bản ghi. **Giải lại từ đầu** trong một bản sao sạch với Python 3.10.7, NumPy 2.2.6 và SciPy 1.15.3 cho 1.199 bản ghi trùng từng byte JSON trước nén. Cả 1.200 dấu dữ liệu đầu vào trùng nhau và tất cả phương án đều qua bộ kiểm. Thời gian đo và mức dùng bộ nhớ nằm ngoài bản ghi được so.

Ở hạt trên trong kịch bản cơ sở, [trình giải](../../studies/coordination/api.py) đặt ngưỡng 5 giây cho mỗi lần gọi bộ giải. Nhật ký ghi tổng thời gian tạo phương án 4,694 giây ở lần đầu và 5,268 giây ở lượt lặp, gồm cả chuẩn bị dữ liệu. Lần đầu hoàn tất tìm kiếm, lượt lặp dừng ở giới hạn. Chênh lệch trên mục tiêu dự báo chỉ khoảng 0,026 nghìn đồng. Chênh lệch điểm khi thực hiện lớn hơn nhiều vì người nhận đề xuất thay đổi. Các điểm này là đầu ra giả lập. Hai lần dùng cùng dữ liệu, cỡ mẫu vẫn là 100.

## Kiểm tra

Từ thư mục gốc, dùng `python -m quality.reproduction.compare --fixture` để kiểm [phương án dừng sớm](limit/run_manifest.json) và tính lại [độ nhạy](comparison.json) bằng cách thay đúng một quan sát vào bảng công khai. Lệnh này dùng kết quả đã lưu. Để tự giải lại toàn bộ, chọn thư mục đầu ra mới.

```sh
python studio.py confirm all --out runs/reproduction
python -m quality.reproduction.compare --root runs/reproduction --out runs/reproduction/diff.json
```

Lệnh so sánh trả 0 khi tất cả khớp, 2 khi có phương án hợp lệ khác bản gốc, 1 khi dữ liệu sai hoặc kiểm tra thất bại. Dùng tệp đầu ra chưa tồn tại. Lần chạy khác có thể dừng ở ca khác hoặc trùng hoàn toàn. Không chạy lại để chọn kết quả thuận lợi. [Bảng xác nhận](../../evidence/paired.csv) vẫn giữ nguyên giá trị đo ban đầu.
