# Cùng quyết định, khác dấu đầu vào

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Kết luận kiểm tra trên Windows.** Với 100 danh mục, 400 tình huống, sáu phương án mỗi tình huống, mọi lịch, cận nguyên, khoản tiền quyết toán và cả bảng 2.400 dòng đã khớp. Python 3.10.7 dựng lại được đầu vào gốc. Python 3.13.17 cho dấu đầu vào P03 khác ở cả 100 danh mục. [Kết quả lần chạy thứ hai](windows313.json) lưu cả số trường khác và sai lệch lớn nhất.

## Tái lập

Đứng ở gốc kho. Tải `dispatch-400.zip` và `dispatch-p03.zip` từ [bản 2.2.0](https://github.com/GauDenAQ/retail-decision-lab/releases/tag/v2.2.0) vào thư mục này. Không giải nén. Dùng Python của dự án.

```sh
python -m dispatch.publication verify
python -m dispatch.publication verify --archive dispatch-400.zip --resolve
python -m quality.dispatch_portability.compare verify dispatch-400.zip dispatch-p03.zip
```

1. Kiểm bảng công bố cùng thống kê, không giải lại.
2. Giải lại và yêu cầu khớp chính xác bản ghi ban đầu. Trên bộ cài Python 3.13.17, lệnh này trả mã lỗi với thông báo `Initial portfolio differs on replay`. Môi trường tham chiếu Windows 3.10.7 đã qua bước này.
3. So lại toàn bộ hành động và dòng tiền bằng một phép kiểm phụ có giới hạn rõ ràng. Đây là hậu kiểm thiết kế sau khi phát hiện sai khác. Giữ thông báo ở bước 2 khi báo cáo. Các nền tảng khác có thể khác cả lịch do phá hòa hoặc cách tính.

## Những gì được phép khác

- Hai bảng đầu vào P03 gốc và tái sinh phải có SHA-256 khớp tuyệt đối với bản ghi tương ứng. Chi phí và giá trị lựa chọn là hai trường có sai khác. Có 731 giá trị chi phí và 5.368 giá trị lợi ích khác, độ lệch lớn nhất 4,55 × 10⁻¹² nghìn đồng.
- Mỗi phiên bản cộng riêng giá trị của các nhóm được chọn bằng `math.fsum`. Mục tiêu và cận phải cùng khớp tuyệt đối với tổng vừa tính, trạng thái tối ưu và khoảng cách bằng không. Hai tổng khác nhau ở 40 hạt. Đây là kiểm tính nhất quán của lời giải P03, không chứng minh lại tối ưu toàn cục.
- Chỉ cho sai lệch tuyệt đối tối đa 10⁻¹⁰ nghìn đồng ở hai trường trên, mục tiêu và cận vừa kiểm, cùng bốn trường giá trị số thực trên đề xuất P03. Từ đầu vào nguyên của bài xếp lịch, yêu cầu giống hệt. Phép kiểm lỗi còn bao gồm sai kiểu, thay quyết định, sai nơi phát sinh, đổi dấu số không và giá trị vô hạn.
- [Bộ kiểm khác tác giả](../replan/README.md) kiểm kế hoạch được sinh mới. Công cụ phát lại sổ gốc, so toàn bộ kết quả, danh sách hạt, tệp nguồn khóa và từng byte bảng CSV chuẩn. Xem [mã](compare.py) và [ca bác hồ sơ](test_compare.py).

Dữ liệu P03 bổ sung được tái sinh từ bộ tạo ban đầu trên môi trường tham chiếu. Muốn dựng lại, chạy `python -m quality.dispatch_portability.compare export dispatch-400.zip p03-new.zip`. Chỉ tạo tệp mới khi cả 100 dấu đầu vào đều khớp kho gốc. Dấu ZIP phụ thuộc bộ nén. Mỗi mục bên trong được kiểm riêng.

- Kho gốc `0faa9bce528b5538aa210001fe983dc113c7e3673629b73621b10ac2aacb572c`
- Kho bổ sung `8945237def8a11a529f4a0c099e4db245828b15bd08ce71729bf3e55825c5c8b`
