# Kiểm tra lại bốn quyết định vận hành

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**[Bản Word](brief/word/Decision_Review.docx) · [Bài trình bày 7 phút](brief/slides/Decision_Review.pptx) · [Dựng và kiểm tra](brief/slides/README.md)**

Bắt đầu bằng [tình huống ba đơn cùng giá](https://gaudenaq.github.io/retail-decision-lab/settlement/). Đổi cách ghép rồi bỏ xác nhận phạm vi khoản thu. Một cặp tưởng như chắc chắn sẽ biến mất. Bốn nghiên cứu bên dưới cùng kiểm tra một câu hỏi. **Khi điều kiện thực hiện thay đổi, kết quả tốt hơn trên trung bình có còn đủ để đổi quyết định?**

| Bài toán | Kết quả trên mẫu mới | Điều làm thay đổi quyết định |
|---|---|---|
| [Đối soát đơn và khoản thu](receipts/README.md) | 1.800 tuần. Khi đông, mức giảm công là 50,44% so với chỉ dùng mã nhưng chỉ 1,17% so với luật duy nhất ở hai phía. | Nếu có khoản ngoài sổ mà không phân biệt được, dừng suy diễn từ giá và giờ. |
| [Giữ lịch hẹn P07](service/README.md) | 256 ca có giờ đến. Lấp khoảng trống khi khách tới đúng hẹn giảm 357 lượt hủy. | Nếu giờ đến lệch ngẫu nhiên trong ±15 phút, [kiểm lại theo thông tin sẵn có](service/evidence/causal/summary.json) ghi nhận 5 hẹn xấu mới và 7 lượt mất phục vụ. Bản dự phòng không ghi nhận hai loại thiệt hại đó nhưng tăng điểm ít hơn. |
| [Xếp ca P09](roster/README.md) | 80 hạt, mỗi hạt ba tình huống. Tăng 2,66 điểm/ngày so với đối chứng mạnh nhất, vượt cả 11 đối chứng theo tiêu chí điểm. | Sửa còn tồn tăng 0,49 hồ sơ/ngày. Hai cách ưu tiên sửa trên 60 hạt khác đều làm ít hồ sơ đúng hạn hơn. |
| [Tiếp quỹ P13](atm/README.md) | 32 kỳ ở vòng cuối. Cập nhật tồn đầu ngày 11, giữ trọng số dự phòng 10% cho ít nhất 31 kỳ đạt mục tiêu trong từng hướng đã xét. | Giảm trọng số xuống 7,5% tiết kiệm thêm nhưng mất hai kỳ đạt khi cầu tăng từ ngày 10. Tỷ lệ toàn mạng che khuất tình trạng từng máy. |

Giữ nguyên kết quả 16 dự án và các bản phát hành trước. Mỗi hàng là một phép thử có đơn vị, đối chứng và mức chấp nhận riêng. Không cộng số lượt giữa các bài. Mọi mức tiền là quy ước tính điểm. Không có khách hàng thật hoặc xác nhận triển khai. Các hồ sơ gốc của [đề cương A, B, C](../atlas/VIETINBANK.md) mô tả trạng thái lúc công bố. Đợt này đã triển khai A. B và C chưa được xác nhận thực nghiệm.

## Hai lượt kiểm tra bổ sung

Trang 5 trong báo cáo Word bổ sung hai kết quả sau các vòng trên. Bộ slide giữ riêng số liệu các vòng trước để thảo luận quyết định tại thời điểm đó.

- [256 ca mới sau sửa đồng hồ P07](arrival_check/README.md). Với giờ đến ngẫu nhiên trong ±15 phút, 154 hẹn thoát bất lợi, 102 lượt hủy được tránh. Khi tất cả khách có hẹn cùng trễ 15 phút, hai số lần lượt là 144 và 110. Không ghi nhận mất lượt, hẹn xấu mới hoặc tăng chờ trong hai kịch bản. Có hai trường hợp xa giờ hẹn hơn khi khách tới sớm.
- [Thử ưu tiên nhóm máy yếu P13](atm/FAIRNESS.md). Trên 32 kỳ mới, dùng đúng số lượt của lịch cơ sở. Ở ba hướng tăng, tỷ lệ phục vụ của nhóm 10% máy yếu nhất tăng 0,21–0,31 điểm phần trăm. Chi phí tăng 0,26–0,31% trên bốn hướng. Có kỳ vừa đắt hơn vừa phục vụ nhóm yếu kém hơn.

## Tự kiểm

Từ thư mục gốc với môi trường [đã khóa phiên bản](../requirements.lock), chạy các lệnh sau. Các README thành phần mô tả cách tạo lại toàn bộ mẫu và trường hợp phản ví dụ.

~~~sh
python -m pytest -q improvements/receipts/check.py improvements/roster/check.py improvements/atm/check.py improvements/atm/check_fairness.py improvements/arrival_check/check.py
python -m improvements.service.checks -v
python -m unittest improvements.service.causal_checks
python -m improvements.service.causal_grade verify
python -m improvements.arrival_check verify
python -m improvements.receipts.site --out .cache/Settlement.html
~~~

Các phép thử trên đọc kết quả đã lưu và kiểm lại các trường hợp chọn trước. Muốn phát lại toàn bộ nhật ký 1.800 tuần, xem [hướng dẫn kiểm sổ](receipts/README.md). Muốn mở từng trường hợp, xem [một ngày P09](roster/README.md), [giờ đến P07](service/ARRIVAL_PLAN.md) và [ngày thay đổi cầu P13](atm/OBSERVATION.md).

## Dấu vết của các lần thử

- **P07** có [giao thức ban đầu](https://github.com/GauDenAQ/retail-decision-lab/commit/5e070cb329749cc06d7a4d96350a4efe13bd707b), [điều kiện giờ đến](https://github.com/GauDenAQ/retail-decision-lab/commit/d7e6c43a747f4807538391898b9c64a4cf8573a0) và [lịch trước khi chấm](https://github.com/GauDenAQ/retail-decision-lab/commit/c0a2f69e8d39fda4a0b25a1438f046a2f6e5d6cd).
- **P09** có [11 cách đối chiếu](https://github.com/GauDenAQ/retail-decision-lab/commit/aac997b0f9f22b383d065abcac5460b5e02620c3) và [bài thử sửa hồ sơ sát giờ](https://github.com/GauDenAQ/retail-decision-lab/commit/eb92bd2bbe33878e13622a5bddc9e3a2770c3824).
- **P13** có bốn lần kiểm trên các lô riêng. Từ [bài gốc](atm/PROTOCOL.md) đến [thêm quan sát](atm/OBSERVATION_PROTOCOL.md), [thay thời điểm cú sốc](atm/AMBIGUITY_PROTOCOL.md) và [giảm dự phòng](atm/RESERVE_PROTOCOL.md).
- **A** có [quy tắc và mô hình trước khi chấm](https://github.com/GauDenAQ/retail-decision-lab/commit/5e070cb329749cc06d7a4d96350a4efe13bd707b) và [phép thử riêng khi có đơn chưa trả](receipts/unpaid.json).

Đây là hồ sơ nghiên cứu trong cùng dự án. Các tác vụ viết mã, phản biện và tính lại có sự hỗ trợ của các tác nhân AI. Dấu phiên bản không chứng minh thẩm định bên ngoài.
