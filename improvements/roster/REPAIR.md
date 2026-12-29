# P09 · Kiểm tra bổ sung đối với lượt sửa sát cuối ca

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Sau [vòng chính](PROTOCOL.md), đề xuất có điểm cao hơn nhưng tồn sửa tăng. Không đổi kết luận hay số liệu vòng đó. Dùng lại 30 hạt phát triển 4301–4330 để điều tra. Tách 60 hạt mới 287001001–287001060, cùng ba luồng RDL-40, tỷ lệ sửa 16%, các quyền và cơ chế phí gốc. Không gộp hạt giữa hai vòng.

Tách tồn sửa theo thời gian vật lý. Nhóm thứ nhất sẵn sàng sau phút 600. Nhóm thứ hai sẵn sàng đúng hoặc trước 600 nhưng không còn đủ thời lượng dù xử lý ngay. Nhóm còn lại có cửa sổ đủ dài theo đồng hồ, có thể vẫn không có nhân viên phù hợp. Không dùng các nhãn hậu kiểm này trong quyết định.

So hai cách sửa với phương án đã thắng vòng chính. Giữ mọi quyết định trừ thứ tự khi một lượt sửa đã sẵn sàng và có thể kết thúc ở phút 598, 599 hoặc 600 nếu nhận ngay. Khi đó trừ 120 hoặc 240 phút quy đổi khỏi khóa ưu tiên đầu tiên, bao gồm trường hợp đã lỡ hạn ban đầu. Giữ nguyên điều kiện khớp kỹ năng, thứ tự nhân viên, giờ nghỉ và ca. Không bỏ hồ sơ. Hai mức lấy từ tập phát triển sau khi thử bảo vệ sớm hơn, chỉ bảo vệ việc còn kịp, và đổi cách phá hòa. Báo thêm guard110, delayed và phương án gọi bốn người sớm đã thử ở vòng phát triển.

Trên mỗi hạt mới lấy trung bình cộng ba chênh lệch của cùng đại lượng. Tính bốn khoảng t Bonferroni có độ bao phủ đồng thời danh nghĩa 95% cho hai hiệu điểm và hai hiệu số sửa còn tồn, đều tính phiên bản bổ sung trừ phương án thắng vòng chính. Chỉ thay thế khi cận dưới hiệu điểm dương và cận trên hiệu tồn sửa âm ở cùng một phiên bản, đồng thời số đúng hạn trung bình không giảm. Nếu không đạt, giữ bản cũ và tính phí hòa vốn của một lượt sửa còn tồn từ hiệu điểm và hiệu tồn, cố định các lựa chọn. Các đối chiếu khác chỉ mô tả.

Kiểm lại điểm và ràng buộc từng lịch. Nếu thay đổi phân công, kiểm quyết định đầu tiên khác nhau là cùng nhân viên ở cùng phút và công việc mới là một lượt sửa có thể hoàn tất trong ba phút cuối. Không dùng các hạt mới để chỉnh tiếp tham số.
