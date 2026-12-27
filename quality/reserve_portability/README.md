# Kiểm tính tái lập của lô diễn tập P04

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Chỉ 10 danh mục diễn tập 4201–4210.** [Giao thức](../../research/reserve_trial/PROTOCOL.md), lệnh tạo, kiểm và đóng lô xác nhận, phép chấm và ngưỡng không thay đổi. Bộ kiểm ở thư mục này không nhận đầu vào là lô xác nhận. Nó không cấp quyền dùng máy, thư viện hay môi trường khác để nối lô.

Lần kiểm [trên GitHub](https://github.com/GauDenAQ/retail-decision-lab/actions/runs/52076297827) phát hiện các phép toán số thực khác nhau giữa máy tạo và máy chạy lại. Ví dụ, tổn thất đuôi của đối chứng trong hạt 4201 là 29215,609157459385 nghìn đồng ở bản gốc và 29215,609157459374 trong phép kiểm ở máy khác. Kiểm thử cũ lấy danh sách của máy gốc và yêu cầu cả kết quả số thực sinh ở máy khác phải khớp từng bit. Phải giữ nguyên yêu cầu đó cho lệnh xác nhận trên môi trường đã khóa.

## Hai câu hỏi kiểm tra riêng

**Có thể chấm lại quyết định đã lưu không?** Lệnh `python -m quality.reserve_portability.compare` kiểm chuỗi bằng chứng trước tiên. Lệnh tái tạo đầu vào độc lập với bộ giải. Chỉ hai cột activity và risk được so với dữ liệu tham chiếu với sai lệch tuyệt đối tối đa 2 × 10⁻¹⁵. Sau khi thay hai cột đó trong bản sao dùng riêng để so dấu, toàn bộ trường đã băm phải khớp. Dữ liệu bản địa vẫn được dùng nguyên trạng để kiểm.

Với mỗi danh mục, lệnh kiểm 43 phương án trên ma trận bản địa, toàn bộ cận đối ngẫu và 5 đối chứng, rồi tính lại dãy hiệu chỉnh, lựa chọn, biến cố và từng khoản trong sổ chấm. Số nguyên, tên, hạt, thứ tự, lời giải và số đếm phải trùng. Chỉ tiền dạng số thực trong bảng chấm được phép lệch tối đa 10⁻⁸ nghìn đồng, chặt hơn ngưỡng sổ 10 lần. Mọi sai lệch vượt ngưỡng đều chặn CI trên hai hệ điều hành.

**Giải mới có ra cùng danh sách không?** Mỗi lần chạy đều giải lại và kiểm chứng riêng ngay trên máy vừa giải. Ở chế độ mặc định, các lựa chọn, số đếm, giá đối ngẫu và toàn bộ trường rời rạc phải khớp bản lưu. Hai dấu danh sách được xác minh riêng trên đúng đối tượng rồi đối chiếu trường thành phần. Cận trên phải lệch không quá 8 đơn vị ở chữ số nhị phân cuối cùng của số gốc và không quá 10⁻⁸ nghìn đồng. Điều chỉnh so cận này có từ sau khi thấy phương án 36 của hạt 4202 khác biểu diễn.

[Lượt giải lại trên Ubuntu](https://github.com/GauDenAQ/retail-decision-lab/actions/runs/52078641889/job/161029855167) không tái lập được mọi phương án. Ví dụ, độ dài một danh sách khác ở hạt 4206. Một số đếm của hạt 4209 là 36 ở bản gốc và 37 trên Ubuntu. Cả hai nằm dưới cùng ngưỡng nhưng điều đó không đủ để kết luận các lịch giống nhau.

Trên cả Windows và Ubuntu, CI hiện bắt buộc qua cả hai câu hỏi khi cố định nhân OpenBLAS Haswell, sau khi kiểm khả năng chạy AVX2 và FMA3. Ở cấu hình mặc định, cả hai máy chạy `python -m quality.reserve_portability.compare --diagnose`. Cờ này chỉ phục vụ đo độ lệch khi giải mới. Mọi trường hợp khác bản lưu phải giải lại thêm một lần trên cùng máy, kiểm khớp nguyên bản ghi giữa hai lần và nêu cảnh báo công khai. Nhật ký nêu tên phương án khác, danh sách chốt khác, biến cố và sai lệch điểm lớn nhất. Lỗi trên phép kiểm cố định hoặc kiểm nội tại của lịch mới vẫn chặn CI. **Qua kiểm cố định trên Ubuntu không chứng minh bộ giải cho cùng danh sách trên hai hệ điều hành.**

Chạy `python -m pytest -q quality/reserve_portability research/reserve_trial` để thử các trường hợp sửa dữ liệu, lập lại dấu sau khi sửa danh sách, giá, tiền, biến cố, số đếm. Các kiểm thử nguồn gốc và thứ tự thời gian sử dụng danh mục 4201 đã đối chiếu ở chế độ mặc định.

## Kết quả đo trên hai hệ điều hành

Cùng [mã nguồn d673812](https://github.com/GauDenAQ/retail-decision-lab/commit/d673812ef890f1b9f859836d50492bea8d8659c6). [Từng dòng đối chiếu](observed.json) được trích từ nhật ký hai công việc bên dưới, gồm cả trường hợp sai khác. Đây là kết quả diễn tập.

| Kiểm tra | [Windows](https://github.com/GauDenAQ/retail-decision-lab/actions/runs/52080190276/job/161034844582) | [Ubuntu](https://github.com/GauDenAQ/retail-decision-lab/actions/runs/52080190276/job/161034844601) |
|---|---:|---:|
| Lô khớp khi chấm lại lịch đã lưu | 10/10 | 10/10 |
| Lệch tiền lớn nhất khi giữ lịch, nghìn đồng | 0 | 2,91 × 10⁻¹¹ |
| Danh mục khớp mọi phương án khi giải lại theo phép so trên | 10/10 | 8/10 |
| Danh mục có cùng toàn bộ lựa chọn cuối | 10/10 | 9/10 |
| Danh mục có cùng toàn bộ biến cố | 10/10 | 10/10 |

Trên Ubuntu, tại 4206 và 4209 mỗi danh mục có ba lịch ứng viên khác bản gốc. Riêng 4209 có thay đổi lựa chọn cuối ở nhánh conditional, làm điểm một kịch bản chênh tới **59,106 nghìn đồng**. Không thể quy chênh lệch điểm này cho làm tròn lúc trình bày. Tại 4209, dấu đầu vào và giá đối ngẫu khớp. Lượt CI [52081182508](https://github.com/GauDenAQ/retail-decision-lab/actions/runs/52081182508) sau đó lại cho hai sai khác này trên Windows trong khi Ubuntu khớp. [Thử riêng hai nhân OpenBLAS trên cùng máy](../reserve_diagnosis/README.md) xác định bước xếp hạng gần hòa có thể đổi vì sai khác trong tích vô hướng. [Cấu hình tham chiếu](https://github.com/GauDenAQ/retail-decision-lab/actions/runs/52081801232) dùng Haswell đã tái giải khớp cả 10 danh mục trên cả hai hệ thống theo phép so trên. Không thay môi trường hay điều chỉnh lô xác nhận bằng những quan sát này.
