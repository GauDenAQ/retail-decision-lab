# Phạm vi kiểm thử

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Bản kiểm của người viết công cụ. Phản biện bên ngoài và quyết định nghiệm thu thuộc quy trình riêng.

| Kiểm tra đã chạy từ gốc dự án | Kết quả quan sát |
|---|---|
| `python -B -m pytest research/certificate_engine -q -p no:cacheprovider` | 20 kiểm thử qua, mã 0 |
| `python -B -S -m research.certificate_engine.replay` | Đọc 30 đề và kiểm 60 chứng thư gốc, mã 0 |
| `python -B -m research.certificate_engine.challenges` | 9 ca phụ khớp khi chạy lại, mã 0 |
| `python -B -m research.certificate_engine.benchmark --rebuild` | 60 dấu lịch và chứng thư khớp khi dựng lại, mã 0 |
| `python -B -S -m research.certificate_engine.followup --panel` | Tái kiểm 4 hồ sơ mở từ 2 đề, mã 0 |
| `python -B -S -m research.certificate_engine.followup.study --check` | 240 chứng thư mới và 60 chứng thư đối chiếu, mã 0 |
| Cả hai giao diện CLI trên ví dụ hai khách | Các lệnh tạo và đọc tệp chứng thư đều trả 0, giữ nguyên lịch nộp |
| Dấu nguồn của hai hồ sơ đo, liên kết nội bộ Markdown và chuỗi cảnh báo | Khớp trong lần rà cuối |

### Phép đối chiếu

- [Liệt kê đầy đủ](test_certificate.py) xét mọi lịch khả thi của 1.000 đề nhỏ, kể cả các lựa chọn âm và đồng điểm. Đối chiếu cả điểm ban đầu và tối ưu. Thử giá lớn, lịch có điểm âm, chuyển người, thời hạn 0, gợi ý số bị lỗi, tệp sai và hồ sơ bị sửa.
- [Cận và phép ghép](test_kernels.py) so với liệt kê trực tiếp 1.200 hệ nhỏ, có tọa độ giá bằng 0. Kiểm các độ dài ca 0–60 phút và tập kỹ năng, xét bất đẳng thức theo từng cuộc gọi, từ chối chứng thư giả ngưỡng hoặc thiếu nhánh.
- [Hậu kiểm](followup/test_followup.py) đối chiếu thêm 400 đề nhỏ. [Tiền kiểm](followup/test_quick.py) đối chiếu hai cách tính trên 700 đề nhỏ với giá nhân viên và hạn mức thay đổi, từ chối trường hợp giả mạo nhãn đã khép.
- Cả 117 lần kết luận bằng tiền kiểm trong kho bốn cấu hình đều phải qua phép kiểm độc lập từ mức hụt. Đây là 39 lịch được chứng minh ngay, lặp lại ở ba cấu hình. Không coi các lần lặp là các mẫu thống kê độc lập. Các hồ sơ còn lại qua bộ kiểm chính.

### Tính di chuyển

Đã chạy trên Windows với Python 3.10.7 trong môi trường dự án, tắt ghi bytecode. Hai thử nghiệm tách nguồn không dùng Git, không phụ thuộc thư mục đệm máy.

1. Chép đúng các mô-đun trong danh sách nguồn chính, cấu hình cần cho bộ sinh, dữ liệu đo, ví dụ và kiểm thử chính vào một thư mục trống. Đổi tệp văn bản sang CRLF, bỏ biến PYTHONPATH kế thừa. Chạy lại kho bằng Python chuẩn, kiểm thử chính, ca phụ và dựng lại đủ 30 đề bằng môi trường dự án.
2. Chép mã kiểm, kho dữ liệu và các mô-đun phụ thuộc tối thiểu vào thư mục trống khác. Đổi tệp văn bản sang LF, bỏ biến PYTHONPATH kế thừa. Dùng `-S` cho ví dụ CLI tiền kiểm, kiểm bốn khoảng mở và toàn bộ phép đo 240 chứng thư. Không nạp trình tối ưu trong các lệnh kiểm.

Các phép thử trên xác nhận khả năng đọc và tái lập ở hai dạng xuống dòng trong phạm vi đã chạy. Chưa chạy Linux hoặc một phiên bản Python khác ở đợt này. Thời gian thực và CPU ghi trong báo cáo là số đo từng lần, không so bằng dấu quyết định. Dự phòng theo mốc mềm có thể cho kết quả khác khi tải máy thay đổi.
