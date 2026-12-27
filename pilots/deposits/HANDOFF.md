# RDL-37 · Bàn giao

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

- 11:09 ngày 27/12/2026, giờ Hà Nội. Đã khóa [giao thức](PROTOCOL.md) trước phát triển, SHA-256 UTF-8 xuống dòng LF `a65932127f0611d84c4519be8d0788c99622f374807f724d9c25c12cd7a7d7e1`. Chưa chấm hạt phát triển. Chỉ thư mục này và bộ nhớ tạm riêng được thay đổi. Không dùng mẫu xác nhận cũ.
- 11:16. Chạy xong 30 hạt phát triển, ba điều kiện mỗi hạt và các biến thể bớt từng thành phần. Cả 90 bản ghi đọc lại từ JSON đều khớp. Đã thử đổi tương lai sau khi chốt, sửa bản ghi rồi băm lại, thử sát quỹ và đối chiếu vét cạn.
- 11:19. Chạy lại cho kết quả trùng từng byte ở `summary.json` và `by_seed.csv`. Bổ sung [tổng hợp](aggregate.json) từ chính bảng cũ theo [giao thức cấp chương trình](../CONTRACT.md). Bảo lưu phép so ở cơ sở để báo phát triển. Với xác nhận mới, dùng trung bình ba hiệu trong từng hạt. Không đổi quyết định hoặc tham số.
- 11:23. Chốt mã nguồn chờ kiểm định bên ngoài. Lệnh `python -m pilots.deposits.development`, `python -m pilots.deposits.paired`, kiểm tra định dạng và `python -m pytest -p no:cacheprovider pilots/deposits -q` đều thoát mã 0, 37 ca kiểm qua. Xem [README](README.md) và [mô hình](METHODS.md).

- 11:35. RDL-37b sau phản biện RDL-46. Kiểm cận đơn thuần từng bỏ lọt hai ca thay nghiệm rồi sửa lại mục tiêu, sổ tiền và mã băm. Bổ sung [kiểm chứng trên cây hữu hạn](proof.py), [lập luận và dung sai](METHODS.md). Phát hiện cả hai ca, qua 41 kiểm thử và 90 bản ghi. Chạy lại `development` và `paired` thoát mã 0, giữ nguyên SHA-256 của ba bảng kết quả. Không sửa giao thức, chính sách, API hay nghiệm.

Trình điều phối nhập `lab` trước, rồi `from pilots.deposits.api import run, audit`. Mỗi hạt phải dùng đủ `base`, `shift`, `reversal`, cùng `input_hash` và `decisions_hash`. Hàm kiểm độc lập đối chiếu khả thi, cận, giá trị tối ưu nguyên trong dung sai ở mô hình lập kế hoạch và điểm ẩn. Nghiệm đồng hạng được chấp nhận. Dừng khi gặp lỗi hoặc hết ngân sách kiểm. Ở đảo chiều, ưu đãi đồng loạt thắng trung bình trong phân tích phát triển. Không bỏ phương án này khi báo cáo. Chưa chạy tập xác nhận mới.
