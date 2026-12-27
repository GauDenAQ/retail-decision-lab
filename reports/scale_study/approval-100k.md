# Duyệt P01 tại 100.000 hồ sơ

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

## Phạm vi duy nhất

Phê duyệt đúng 30 ca tại mốc 100k. Quyết định này không cho phép mở 1m hoặc 10m. Người duyệt kỹ thuật là tác nhân điều phối của dự án. Các phản biện bằng tác nhân khác và hai đường tính đều thuộc dự án.

- Mã chạy `838fee25b028da2401bdb67d2d3e9080fae37543`. [Hồ sơ công khai](https://github.com/GauDenAQ/retail-decision-lab/pull/25).
- Đăng ký gồm 61 tệp nguồn. SHA-256 `6550cb38d5cc9834dfb4cb7fb7bfcce5ce3191145d666f03a96dbfede608b3f1`.
- [Cam kết trước khi khóa](https://github.com/GauDenAQ/retail-decision-lab/issues/21) của 30 hạt theo thứ tự rút. SHA-256 `2df1f103d93d40e4ca3b5986ec754c005d72191bc0576681b233474cbc5cb56c`. Không xem danh sách trước khi phê duyệt. Miền hạt cấp cao khác các nghiên cứu trước trong phạm vi kiểm kê.
- Đầu sổ trước khi mở gồm 64 chữ số 0. Không thay thế ca và không dừng vì điểm. Khi có lỗi kỹ thuật giữ nguyên sổ và dừng. Chỉ chốt sau lượt kiểm gốc và lượt đọc độc lập đủ 30 ca.

## Lý do duyệt

Windows 3.10.7 trong môi trường đã đăng ký, một luồng đại số tuyến tính. Bộ thử tải và kiểm toán có 206 phép thử qua. Đường tính độc lập dựng lại 3.789.740 cạnh trong chín ca diễn tập có chồng lặp. Mười một trường hợp bất thường được chặn. Bộ tiền kiểm sẽ chạy lại trước lần mở sổ. [Kiểm Windows trên GitHub](https://github.com/GauDenAQ/retail-decision-lab/actions/runs/52090422337) đạt cả ba nhóm. Các phép thử này dùng dữ liệu phát triển.

Rà soát bổ sung trên 15 ca cũ ở năm cỡ với ba hạt cho cùng 78 dấu khối trên máy Windows gốc. [Ubuntu](https://github.com/GauDenAQ/retail-decision-lab/actions/runs/52091978995/job/161072643644) lệch dấu ở 14 khối. Bốn giá tiền thực vượt ngưỡng 64 ULP. Cả 15 dấu kiểm độc lập, điểm lịch, lựa chọn và cận nguyên trùng trên hai máy. Không suy từ mẫu này rằng kết quả mới tương đương trên Linux. [Lần dựng Ubuntu độc lập thứ hai](https://github.com/GauDenAQ/retail-decision-lab/actions/runs/52091978995/job/161072643650) khớp cả 15 hồ sơ của lần Ubuntu trước, tính cả các sai khác này. Chỉ xác nhận trên máy đã đăng ký. Không sửa mã nguồn đã khóa.

## Hạn và quy tắc

Ba ca diễn tập 50.000 khách mất 22,02 / 21,59 / 22,04 giây gồm phát lại. Nhân đôi theo số khối cho dự toán 43,18–44,08 giây mỗi ca. Nếu dùng tốc độ chậm nhất ở 20.000 thì khoảng 46,27 giây. Đỉnh quan sát 123,387 MiB, dung lượng tệp ngoại suy khoảng 0,35 MiB. Đây là dự toán tuyến tính trên ba hạt, có thể sai khi chi phí chương trình tuyến tính hoặc thời gian truy cập tệp tăng. Hạn từng ca 180 giây, 512 MiB, 16 MiB chứng thư. Theo dõi kích thước từng bản ghi, thời gian tích lũy và số dư trong ràng buộc. Kiểm giới hạn ở ranh giới thao tác.

Phương án thô trước dự phòng phải giảm ít nhất 20% khoảng cận dương và không hạ cận dưới. Phép thử chính duy nhất dùng 30 hạt, phải đạt ít nhất 20 và xác suất đuôi siêu bội một phía không quá 1/20. Không diễn giải độ chặt chứng thư thành lợi nhuận.
