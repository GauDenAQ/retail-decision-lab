# Phép thử hậu nghiệm về chi phí kiểm chứng

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Giao thức bổ sung này được định sau khi đã xem toàn bộ kết quả chính và biết hai đề còn khoảng mở có thể khép bằng cách nới ràng buộc nhân viên. Giữ nguyên kết quả gốc. Không coi lựa chọn sau khi xem số liệu là một đánh giá xác nhận mới.

1. Chạy lại trên đúng 60 lịch từ 30 đề trong kho nén đã lưu, bỏ chi phí tạo lịch. Không loại ca chậm. Cùng một tiến trình ghim vào một bộ xử lý logic, một luồng tính toán. Đảo vòng thứ tự bốn chế độ sau mỗi lịch. Dùng đề đầu tiên để khởi động, loại khỏi đồng hồ.
2. So chuẩn chính với ba lựa chọn có bước kiểm trước ở giá nộp. Khoảng tìm kiếm mềm của chuẩn là 30 giây. Khi bước kiểm trước không khép, ba lựa chọn dùng mốc 0, 1 hoặc 30 giây tương ứng cho bộ tìm kiếm chính. Các mốc không bao gồm kiểm trước, kiểm sau hoặc tuần tự hóa. Không gọi thời gian này là giới hạn cứng. Chế độ 0 không tìm lịch tốt hơn. Không thay đổi phí, ngân sách hay prior.
3. Kiểm trước dùng research.scheduling.certificate với giá lịch và tối đa 16.384 trạng thái ở mỗi nửa. Mọi hồ sơ dùng kết luận này phải được tính lại bằng đường mã khác dựa trên mức hụt so với cận giá và chữ ký lượng dùng. Chỉ phương án đúng cả hai phép kiểm được ghi nhận. Hồ sơ còn lại phải qua bộ kiểm nguyên chính. Đối chiếu các khoảng kết quả giữa mọi lịch cùng đề và với chứng cứ đã lưu. Sai khác dấu đầu vào hoặc hồ sơ mất nhất quán làm dừng phép đo.
4. Ghi số khép cận, số bác bỏ lịch ban đầu, mức tăng, khoảng mở, số lịch qua kiểm trước, thời gian tìm và kiểm trên từng lịch, CPU, đỉnh bộ nhớ tiến trình. So tốc độ theo tổng thời gian và số lần nhanh hơn lẫn chậm hơn cùng lịch. Tổng hợp riêng kết quả theo phương pháp và quy mô. Vòng này đo lại chuẩn cùng tải, tách khỏi thời gian lần đầu.
5. Lưu bằng chứng thực sự trả về, tái kiểm toàn bộ từ tệp, không dùng đồng hồ cũ làm chứng cứ toán học. Hạn mức 1 giây có thể làm thay đổi điểm khi dựng lại trên máy hoặc tải khác. Hồ sơ đã lưu vẫn phải kiểm được bằng Python chuẩn.
