# RDL-40 · Bàn giao điều động ca khi tín hiệu có thể sai

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

- Thiết kế. Đã chốt [giao thức](PROTOCOL.md) trước chạy. Không sửa P09 và nghiên cứu trước. Đối chứng chính là adaptive_edf, cùng quyền mua và điều động.
- Thử API. Đã kiểm tra vòng JSON, phát lại phút và chứng nhận điều động trên ba tình huống của hạt phát triển 4301. Mỗi lần chạy và kiểm toán riêng đều dưới một giây ở lượt thử. Chưa xác nhận ngoài tập phát triển.
- Kiểm thử ban đầu. Đạt 20 ca, kể cả 751 giá trị số lượt đến đối chiếu với bảng điều động cũ, 140 quy tắc hai đường tải và một phản ví dụ EDF. Có [bài luyện và đáp án](EXERCISE.md).
- Đo trực tuyến. Đã tuần tự hóa và kiểm lại 90 bản ghi trước khi xét lịch biết trước. Hòa đối chứng chính ở base, thua ở shift và thắng ở reversal. Không thay thuật toán theo quan sát này.
- Đo nhìn lại. Đã kiểm 2.520 lịch EDF có mua quyền mỗi lần chạy. So với reference, mức hối tiếc lớn nhất giảm từ 303,25 xuống 149,23, nhưng quy tắc đơn giản delayed chỉ mất tối đa 135,52 trong cùng mẫu. Đây là chênh lệch trong họ lịch đã định, chưa có bảo đảm cho mẫu mới.
- Kiểm lại phần báo cáo. Lượt đầu chỉ ghi nghiệm hòa vốn trong lưới phí đã thử. Đã sửa để ghi cả nghiệm không âm ngoài lưới, vẫn giới hạn tỷ trọng trong [0,1]. Hai lần chạy trùng từng byte của cả 90 bản ghi, trùng toàn bộ days.csv gồm dấu vân tay mọi lịch. Có đúng 6 trường nghiệm phí được bổ sung ở shift. Đã đối chiếu phần còn lại của hai bảng tổng hợp, không có thay đổi điểm hoặc quyết định.
- Khóa phát triển. [lock.json](lock.json) ghi SHA-256 mã, giao thức và phụ thuộc liên quan sau chuẩn hóa CRLF thành LF. [Bằng chứng](measurement.json) của lượt sau dùng Python 3.10.7 trên Windows, mỗi nhóm tính toán có một luồng, bộ nhớ thường trú cực đại 87.666.688 byte. Thời gian trung bình chạy 0,120 giây và kiểm toán 0,139 giây mỗi bản ghi. Gồm cả lịch nhìn lại, lượt đo mất 113,59 giây. Tệp JSON lớn nhất 88.202 byte. Đã chạy 22 kiểm thử, tất cả đạt.

## Bàn giao để kiểm độc lập

Dùng [lệnh và mã ví dụ](README.md#chạy-lại-tại-gốc-kho) từ gốc. API nhận base, shift và reversal. Các bản ghi có 750 hồ sơ, bảy phương pháp và cùng thế giới tiềm ẩn khi dùng chung hạt. Điểm lớn hơn tốt hơn. So sánh chính ở base hòa cả 30 lần. Trên shift và reversal, candidate trừ reference trung bình −29,881 và +117,275. Hạt 4320 là ca nên phát lại để thấy giới hạn của cách cộng hai nửa giờ.

Không sử dụng kết quả nhìn lại làm phương án có thể triển khai. Chưa xác nhận trên tập mới hay công bố. Cần kiểm riêng ảnh hưởng của giả định báo trước 30 phút, năng suất gộp, giá chờ lâu, sự đồng ý của người lao động và lựa chọn nhóm chịu đổi ca nhiều ngày. Chưa có phép suy rộng sang dữ liệu thực.
