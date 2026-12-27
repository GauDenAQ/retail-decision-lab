# Kiểm chéo quyết định đã lưu và thí điểm giữ chân

**Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận**

Nhóm kiểm tra nội bộ đã tính lại **5.200 điểm phương án thuộc 1.200 lượt đánh giá** trong gói quyết định. Không thấy chênh lệch vượt dung sai. Sáu nghiên cứu dùng 600 hạt rời, mỗi hạt có hai kịch bản. Số điểm lớn hơn số lượt vì mỗi lượt có nhiều đối chứng. Không quy đổi số điểm thành số mẫu độc lập.

[Bằng chứng gói quyết định](replay.json) · [Bằng chứng thí điểm](pilot.json) · [Bảng thống kê](../../evidence/REPORT.md) · [Giao thức](../../studies/CONTRACT.md)

## Điều phối liên thông

| Kịch bản | Lượt chấm | Lần giải nguyên | Hai lần giải trong một lượt | Lượt chạm giới hạn | Lượt dùng dự phòng | Chênh cận lớn nhất khi báo giải xong |
|---|---:|---:|---:|---:|---:|---:|
| Cơ sở | 100 | 143 | 43 | 0 | 0 | 7,23 × 10⁻¹¹ |
| Thiếu nhân lực | 100 | 147 | 47 | 0 | 0 | 1,07 × 10⁻¹⁰ |

Cả 200 chứng nhận có trạng thái `solved`. Mọi lần giải nguyên đều trả mã 0. Có một lượt bằng điểm đối chứng ở điều kiện cơ sở. Hai danh sách quyết định của lượt đó khác nhau. Không tính bằng điểm là dùng dự phòng. Các số đếm chỉ phản ánh mã thoát đã ghi cho phần nguyên và cờ dự phòng. Không suy diễn thời gian xử lý tối đa của cả quy trình.

Chênh cận trong bảng là trị tuyệt đối của cận do bộ giải nguyên báo trừ dự báo từ phương án đã lưu, đơn vị nghìn đồng mỗi 30 ngày. Với từng bản ghi, [bộ kiểm](replay.py) còn liệt kê cách dùng 60 phút cho từng chuyên viên và tính lại cận trên từ giá đối ngẫu, kiểm số phút, kỹ năng, trần kênh, chi và thu thực hiện. Cận đối ngẫu và cận kết thúc của bộ giải được đối chiếu riêng.

Ở bốn lượt thiếu nhân lực có khoảng cách đến cận đối ngẫu dưới 0,01 nghìn đồng, bộ kiểm [số nguyên](../review87/exact.py) không tìm thấy phương án dự báo tốt hơn. Đây là tập nhỏ được chọn sau khi xem độ lớn khoảng cách vì chi phí tính toán. Không có chứng minh tối ưu độc lập cho cả 200 lượt. Mức tăng trung bình so với đối chứng chính là **0,032** khi đủ người và **7,202** khi thiếu người. Khoảng 95% của phép so sánh chính ở cơ sở đi qua 0.

## Kết quả nên đọc cùng đối chứng

- **P04, nghìn đồng trong 12 tháng.** So với phương án dự trữ cố định, chênh trung bình là +55,93 ở cơ sở và −187,54 khi mức sử dụng tăng. Khoản phạt lúc tăng sử dụng bình quân 1.802,17 ở ứng viên và 1.454,88 ở đối chứng. p hiệu chỉnh Holm ở cơ sở bằng 0,06267.
- **P08, triệu đồng quy đổi mỗi năm.** Ứng viên hơn đối chứng chính 2,665 ở cơ sở và 3,171 khi tăng tương quan. Trong điều kiện thay đổi, trung bình tổn thất đuôi của ứng viên là 603,49, đối chứng là 625,89. Đây là thước đo của bộ sinh giả lập.
- **P09, hồ sơ đúng hạn mỗi ngày.** Ứng viên kém 1,80 ở cơ sở. Khi giờ đến thay đổi, ứng viên hơn đối chứng chính 310,48 nhưng vẫn kém `adaptive_edf` 1,13 và `unguarded` 1,37. Kết luận phụ thuộc vào khả năng thay đổi ca của đối chứng.
- **P10, nghìn đồng trong 90 ngày.** Khi tác động hỗ trợ suy giảm, ứng viên hơn đối chứng chính 31,75 nhưng có điểm âm ở 99/100 lượt. Điểm trung bình là −4.350,97 với trung bình 380,30 lượt liên hệ làm giảm xác suất duy trì. Chỉ báo tác hại dùng phản thực ẩn của bộ sinh.
- **P13, nghìn đồng trong 14 ngày.** Điểm bằng số đối của chi phí. Ứng viên tiết kiệm 1.128,62 ở cơ sở. Khi nhu cầu giảm, ứng viên thiếu ít hơn 10,84 bó nhưng giữ dư thêm 1.058,77 bó-ngày và chi phí tăng 899,77 so với đối chứng chính.

## Thí điểm RDL-29

Phần này dùng riêng 30 hạt khám phá, bốn chế độ và sáu quy tắc. [Bộ kiểm thí điểm](pilot.py) lấy danh sách và phân công từ API, dùng lại bộ sinh, sau đó tính riêng xác suất hoạt động, tác động, chi phí, quyết định mở và các chỉ số trong [720 dòng CSV](../../pilots/retention/by_seed.csv). Quy tắc cận dưới chuẩn 95% dừng cả 30 lượt suy giảm kéo dài nhưng phần thử vẫn lỗ bình quân 1.126,74 nghìn đồng. Khi hiệu quả đảo chiều sau thử, 22/30 lượt vẫn mở và cả 22 đều lỗ ở đợt sau. Sổ quan sát và quyết định ở ngày 95 giống hệt kịch bản ổn định.

Đã lặp lại phép thăm dò hòa vốn bổ sung sau lượt đầu. Quy tắc cận dưới chuẩn mở 102/1.920 lần. Khoảng tin cậy của tỷ lệ mở được đối chiếu trên 30 tỷ lệ theo hạt, mỗi hạt 64 lần phân công. Chưa có căn cứ để coi tỷ lệ này áp dụng cho phân phối khác. Đây là kiểm tra khám phá riêng, không thay thế mẫu xác nhận P10.

## Phạm vi và cách chạy

1. Kiểm SHA-256 toàn ZIP, 2.400 mục bên trong, từng tệp gzip, nội dung sau giải nén trong bộ nhớ, định danh mẫu, mã nguồn khóa và bảng điểm. [Kiểm ghép cặp](../paired/README.md) đối chiếu cả hai kế hoạch sau khi thay nhóm liên thông.
2. [Hàm tính lại điểm](../../studies/verification/cross_scores.py) dùng quyết định đã lưu và tái sinh các biến ẩn theo hạt. Dung sai đối chiếu số thực là 10⁻⁷ tuyệt đối hoặc 10⁻¹⁰ tương đối. Tính riêng các chênh lệch theo từng hạt. [Bộ kiểm đối chứng](../../studies/verification/legacy.py) chạy lại 115 đối chứng tại các vị trí 1, 25, 50, 75 và 100 trong mỗi mảng hạt. Các vị trí khác chỉ đối chiếu điểm và quyết định có trong gói. Kết quả phụ thuộc bộ sinh dùng chung và phiên bản số học trong tệp khóa. Không kiểm lại mọi tham số huấn luyện hoặc mọi chỉ tiêu phụ.
3. Chạy từ gốc kho với Python trong môi trường dự án. Tệp ZIP được đọc trực tiếp, không tạo bản giải nén. Đổi đường dẫn đối số nếu đặt gói ở nơi khác. Mặc định các lệnh chỉ đối chiếu biên bản đã lưu. Tùy chọn `--write` ở hai lệnh đầu ghi lại biên bản sau khi các đối chiếu nghiệp vụ đã qua.

```powershell
.venv/Scripts/python.exe -B -m quality.decisions.replay --archive .cache/decisions-1200.zip
.venv/Scripts/python.exe -B -m quality.decisions.pilot
.venv/Scripts/python.exe -B -m pytest quality/decisions -q -p no:cacheprovider
```

Đã chạy lại hai lệnh đối chiếu và cả 14 kiểm thử cục bộ. Trong [replay.json](replay.json), dấu SHA-256 của gói là `218753bae21a24fb82e16f3c8be88236f8703b41d0643a6de0564617ec8fd01c`. Dấu của từng nguồn và tệp bằng chứng nằm trong hai biên bản JSON. Dấu băm giúp phát hiện lệch phiên bản so với các tệp đã khóa cục bộ. Không chứng minh tác giả hoặc thời điểm tạo tệp.
