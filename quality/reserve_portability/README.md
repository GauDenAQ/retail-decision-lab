# Kiểm tính tái lập của lô diễn tập P04

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Chỉ 10 danh mục diễn tập 4201–4210.** [Giao thức](../../research/reserve_trial/PROTOCOL.md), lệnh tạo, kiểm và đóng lô xác nhận, phép chấm và ngưỡng không thay đổi. Bộ kiểm ở thư mục này không nhận đầu vào là lô xác nhận. Nó không cấp quyền dùng máy, thư viện hay môi trường khác để nối lô.

Lần kiểm [trên GitHub](https://github.com/GauDenAQ/retail-decision-lab/actions/runs/52076297827) phát hiện các phép toán số thực khác nhau giữa máy tạo và máy chạy lại. Ví dụ, tổn thất đuôi của đối chứng trong hạt 4201 là 29215,609157459385 nghìn đồng ở bản gốc và 29215,609157459374 trong phép kiểm ở máy khác. Kiểm thử cũ lấy danh sách của máy gốc và yêu cầu cả kết quả số thực sinh ở máy khác phải khớp từng bit. Phải giữ nguyên yêu cầu đó cho lệnh xác nhận trên môi trường đã khóa.

## Cách kiểm ngoài môi trường khóa

Chạy `python -m quality.reserve_portability.compare`. Lệnh sẽ tái tạo 10 danh mục, tái giải 43 phương án và 5 đối chứng trên từng danh mục. Nhật ký công bố chỉ số trường lệch và độ lệch lớn nhất cho từng trường liên tục. Các bằng chứng giữ nguyên trên đĩa.

1. Kiểm nguyên chuỗi 10 hồ sơ và dấu đuôi có từ trước. Tái sinh cùng danh mục bằng hai đường khác nhau, so dấu đầu vào. Kho nhị phân chỉ lưu hai cột liên tục activity và risk của bản gốc. Sai số tuyệt đối được phép tới 2 × 10⁻¹⁵ cho hai cột đó. Dùng bản sao tạm khôi phục dấu đầu vào để chặn mọi thay đổi ở các cột đã băm khác.
2. Tái giải từ dữ liệu trên máy đang kiểm. Đối chiếu chính xác từng phương án, giá, danh sách cuối, mức dừng, biến cố, số đếm, phương pháp và luồng sinh. Hai bộ chứng nhận phải thỏa cùng ma trận bản địa, giá đối ngẫu giữ nguyên. Cho phép cận trên lệch tối đa 8 đơn vị ở chữ số nhị phân cuối cùng của số gốc và đồng thời không quá 10⁻⁸ nghìn đồng. Đây là phép kiểm bổ sung sau khi thấy cận của phương án 36 ở hạt 4202 khác biểu diễn. Số thực trong bảng chấm tiền cho phép lệch tuyệt đối tối đa 10⁻⁸ nghìn đồng, chặt hơn ngưỡng sổ 10 lần. Không thay số trong dữ liệu đem chấm.
3. Kiểm độc lập bản ghi vừa sinh bằng hàm chính thức trên chính môi trường đó. Kiểm thử thứ tự thời gian và nguồn gốc dùng bản ghi bản địa vừa đối chiếu. Những kiểm thử chuỗi, tệp CSV, tổng hợp, ghi nối và thay hạt vẫn dùng dữ liệu gốc.
4. Chạy `python -m pytest -q quality/reserve_portability research/reserve_trial` để thử lỗi sai số, giá trị không hữu hạn, đổi xác suất, điều kiện chọn, biến cố, danh sách và cận. Trên máy tạo gốc, 57 phép thử đạt và lệnh tái giải 10 danh mục khớp từng số.
