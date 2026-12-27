# P07 · Đổi lịch sao cho ít lỡ hẹn hơn?

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

[Word 14 trang](word/Appointment_Review.docx) · [PowerPoint 14 trang](slides/Appointment_Brief.pptx) · [Bảng 4.096 dòng](trial/observations.csv) · [Biên bản kết quả](https://github.com/GauDenAQ/retail-decision-lab/issues/32#issuecomment-8120577519)

**54 ca có điểm quy đổi cao hơn dù khách bị lỡ hẹn nhiều hơn.** Mở dòng `index=824`, `policy=R30` trong CSV. So với lịch theo hạn, số hẹn hủy giữ nguyên ở 14, số hẹn trễ trên 30 phút tăng từ 4 lên 8. Điểm trước quy đổi tăng 102.153 đồng mô phỏng. Trừ 14.000 đồng cho từng hẹn bị ảnh hưởng thêm, điểm vẫn tăng 46.153 đồng. Nếu mục tiêu là bảo đảm từng ca không làm xấu hơn, quy tắc này chưa đáp ứng.

Trên 1.024 ca, R30 có **313 ca tăng điểm, 546 ca hòa và 165 ca giảm điểm**. Tổng số hẹn bị hủy hoặc trễ vượt ngưỡng giảm 221 trên 66.070 hẹn (68 hẹn hủy và 153 hẹn trễ ít hơn). Tính theo số hẹn bị ảnh hưởng, 240 ca tốt hơn, 629 ca bằng nhau và 155 ca xấu hơn. [Bộ kiểm bảng](../../quality/appointment_delivery/README.md) trình bày cả bốn phép so.

## Hai tiêu chí của phép kiểm chính

Mỗi ca có 144 hồ sơ và 12 chuyên viên. Tại phút 125, mỗi vùng có một người xin nghỉ sau khi hoàn tất việc đang làm. R30 chọn giữa bốn lịch trước khi biết thời lượng còn ẩn. Điểm số là đại lượng giả định, chưa phải thu nhập thực tế.

| Hiệu R30 trừ lịch theo hạn | Trung bình mỗi ca | Cận một phía 95% | Điều kiện |
|---|---:|---:|---|
| Điểm quy đổi (đồng) | +12.710,41 | Cận dưới +10.252,69 | Cận dưới > 0 |
| Số hẹn bị ảnh hưởng | −0,21582 | Cận trên −0,144875 | Cận trên ≤ 0 |

Cả hai tiêu chí đều đạt. Đơn vị phân tích là ca. Dùng [hiệu theo cặp](https://www.itl.nist.gov/div898/handbook/prc/section3/prc311.htm) của cùng một ca, giữ cả các ca không đổi. Mức 95% áp dụng cho từng cận. Kết luận phụ thuộc vào giả định mô phỏng và phép xấp xỉ t. [Giao thức](../../research/appointment_trial/PROTOCOL.md) giải thích vì sao không thể diễn giải đây là độ bao phủ đồng thời 95%.

## Ba lần chốt

[Đợt đầu](incident/README.md) dừng trước khi chấm, loại trọn 1.024 hạt. [Mã bản 2](https://github.com/GauDenAQ/retail-decision-lab/tree/f1175fee16acf85a0196504bc183583623c792f8) có thêm bằng chứng về nghiệm nguyên. Giữ cả ca chạm giới hạn ở vị trí 528 và kiểm từng ràng buộc. Chỉ có 1 vùng như vậy trong 4.096 vùng.

1. [C · mã nguồn](https://github.com/GauDenAQ/retail-decision-lab/issues/32) khóa trước khi sinh mẫu.
2. [H · danh sách](https://github.com/GauDenAQ/retail-decision-lab/issues/32#issuecomment-8120405305) khóa trước khi lập lịch.
3. [B · quyết định](https://github.com/GauDenAQ/retail-decision-lab/issues/32#issuecomment-8120452857) khóa trước khi chấm.

## Tự kiểm tra từ gốc kho

Không cần tải sổ để kiểm các bảng, dấu đầu vào và tài liệu.

```sh
python -B -S -X utf8 -m quality.appointment_delivery --check
python -B -S -X utf8 -m reports.appointment.word.checks
python -B -S -X utf8 reports/appointment/slides/verify.py
```

Để kiểm từng quyết định, tải `trial.zip` từ [bản phát hành](https://github.com/GauDenAQ/retail-decision-lab/releases) về gốc kho và đối chiếu SHA-256 với `c9bff1c00cb85abfb3292a761e38689c641dfef3d0396d11595f17351c34de9b`. Dùng [môi trường đã khóa](../../requirements.lock) và nguyên tệp ZIP. Hai lệnh sau xử lý trọn 1.024 ca. Không cần chạy lại bộ tối ưu.

```sh
python -B -X utf8 -m research.appointment_trial verify trial.zip --sha256 18e2cb823da39c10a0e1e51bdd45d179829b18c2375054a8a240504a7c4f7fa5 --code 8e73020609f17df2e1fd671a0244bb068d5558746b4cd3778a665db8a79fb8e0 --seal 538abeed558b1c631730bebe281fa6a324fd425475c07dfcfb4aa07835bcfcc2
python -B -X utf8 -m quality.appointment_review trial.zip --sha256 18e2cb823da39c10a0e1e51bdd45d179829b18c2375054a8a240504a7c4f7fa5 --code 8e73020609f17df2e1fd671a0244bb068d5558746b4cd3778a665db8a79fb8e0 --seal 538abeed558b1c631730bebe281fa6a324fd425475c07dfcfb4aa07835bcfcc2
```

[Bộ đọc độc lập](../../quality/appointment_review/README.md) đối chiếu các lịch, quyết định và 589.824 dòng hồ sơ theo từng phương pháp. Xem [kết quả kiểm](trial/independent.json) cùng [tổng hợp gốc](trial/summary.json). [Phòng đổi lịch](https://gaudenaq.github.io/retail-decision-lab/shift/) dùng ví dụ phát triển riêng để tự thử thay giả định.
