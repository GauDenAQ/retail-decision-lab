# Ba quyết định để trình diễn trong mười phút

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**[Mở báo cáo 8 trang](word/Portfolio_Review.docx) · [Tải 12 slide và ghi chú](slides/Portfolio_Brief.pptx) · [Thử thay đổi chi phí](https://gaudenaq.github.io/retail-decision-lab/replay/) · [Xem toàn bộ danh mục](../../FINAL.md)**

## 1. P07 · Cho phép đổi lịch trong ca nào?

Mở [bảng 1.024 ca](../appointment/trial/observations.csv) và lọc đồng thời `index=824` và `policy=R30`. Trên dòng này, so lịch theo hạn ở các cột `ref_` với R30. Thêm bốn hẹn trễ trên 30 phút, nhưng điểm sau khi trừ phạt vẫn tăng 46.153 đồng quy đổi. Trên toàn lô, 54 ca tăng điểm trong khi có thêm hẹn bị ảnh hưởng. Nếu trưởng ca yêu cầu từng ca đều giữ được chất lượng, cần thử thêm điều kiện này trước khi thay lịch.

[Xem quy tắc và kết quả theo ca](../appointment/README.md) · [Đọc lại sổ quyết định](../../quality/appointment_review/README.md)

## 2. P01 · Có nên chi thêm để siết cận?

Ở ca 10 triệu hồ sơ, giá trị dự báo tăng 905.026 đồng, tương ứng 0,0052732% so với lịch ban đầu. Khoảng cận thu hẹp 94,0803%. Mức thứ hai cho biết ta hiểu tốt hơn chất lượng nghiệm. Khi cân nhắc mua thêm thời gian tính, cần dùng mức tăng giá trị và chi phí tính toán. Chỉ có một ca ở quy mô này.

[Xem 34 ca](../scale_study/README.md) · [Thử đổi quy mô](https://gaudenaq.github.io/retail-decision-lab/scale/)

## 3. P13 · Đổi đối chứng có làm đảo kết luận?

Trong [bàn tính](https://gaudenaq.github.io/retail-decision-lab/replay/), chọn P13, hạt 9001. So với lịch có dự trữ, phương án đề xuất tốn thêm 889 nghìn đồng. Tắt phạt tồn cuối kỳ, chênh lệch còn 1 nghìn đồng. Thay đổi này chỉ tính lại điểm trên các quyết định đã lưu. Ở thí nghiệm tiếp quỹ riêng, cần xem cả máy yếu nhất trước khi quyết định thử tiếp.

[Đọc lý do dừng](../../commercial/atm_review/README.md) · [Đối chiếu trực tiếp 60 điểm ở ba bài gốc](../../quality/decision_replay/README.md)

## Dùng lại hồ sơ

- [Nguồn báo cáo](word/README.md) và [nguồn trình chiếu](slides/README.md) có lệnh kiểm, dữ liệu biểu đồ và hướng dẫn sửa trong Office.
- [Bộ thực hành](../../training/README.md) tách đề bài và lời giải. [Ba hồ sơ ước tính chi phí](../../commercial/README.md) xét P01, P03 và P07. P13 dùng để luyện phản biện.
- Các phép kiểm danh mục gốc, lô 1.024 ca và nghiên cứu quy mô sử dụng mẫu khác nhau. Giữ riêng các đơn vị và mốc thời gian khi trình bày.
