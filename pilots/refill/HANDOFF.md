# RDL-41 · Bàn giao nghiên cứu cập nhật lịch dưới kiểm duyệt cầu

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

## Mốc 1 · Chốt thiết kế

Đã đọc lại mô hình P13 và đối chứng nhiều kịch bản RDL-23. [Giao thức](PROTOCOL.md) được ghi trước khi chạy kế hoạch hoặc chấm điểm. Dùng 30 hạt phát triển 4401–4430, không đọc tập xác nhận. Chỉ thực hiện mô phỏng cục bộ.

## Mốc 2 · Chạy thử tích hợp

API đã trả được JSON ở ba kịch bản trên hạt 4401. Bộ kiểm riêng tái dựng đường cầu, cân bằng từng ngày, bốn khoản phí, quỹ từng mốc và điều kiện cực trị của hệ số từ tín hiệu đã thấy. Cả ba bản ghi qua lượt đọc lại. Chưa suy rộng từ hạt thử.

## Mốc 3 · Kiểm thử và lượt phát triển đầu tiên

Bộ kiểm qua 30 ca trước khi thêm phép thử gộp cụm. Toàn bộ 90 bản ghi API qua kiểm độc lập, thêm 30 đường cầu ở mức 60% qua kiểm sổ tồn. Thời gian API trung bình 0,592 giây, cực đại 1,279 giây. Sau khi lập giao thức riêng, [giao thức chung](../CONTRACT.md) quy định hiệu ứng chính là trung bình ba hiệu trong từng hạt và chỉ tiêu phụ là hiệu hai cực tiểu. Bổ sung đúng hai phép thống kê này vào báo cáo sau lượt phát triển đầu tiên, trước xác nhận, đồng thời giữ phép so sánh cơ sở đã định trước. Không đổi nhãn, chính sách, chi phí, đầu vào hay quy tắc chấm. Chạy lại để đối chiếu từng bản ghi.

## Mốc 4 · Phản biện F01 trước xác nhận

Đã tái hiện trên 4401 đảo pha. Đổi đồng thời quyết định, nhật ký và điểm của reference với state hoặc simple với naive đều lọt kiểm tra cũ. Một khóa lạ ngoài cùng cũng lọt. Sửa ở lớp bằng chứng, gắn từng nhãn phương pháp với toàn bộ lịch nguồn và dấu vân tay đầu vào **trước khi rút cầu**. Hai lịch cố định phải còn nguyên đến ngày cuối. Bốn lịch cập nhật phải cùng trỏ vào lịch reference trọn kỳ. Bộ kiểm dựng lại từng cam kết, đòi chính xác tập khóa và kiểm điều kiện đích có cộng hai bó của simple sau ngày 3. Thêm ca đổi mọi cặp và thử tráo lịch trong khi giữ nhãn băm ban đầu. 34 kiểm thử đạt. Mã băm công khai kiểm tính nhất quán, không chứng minh xuất xứ hay chứng nhận bộ giải đã chạy.

## Mốc 5 · Đối chiếu lại sau sửa

Lượt tái chạy đầu sau F01 dừng ngay ở bảng đối chiếu phụ vì chưa dựng trường initial_hash. Giữ dấu vết trong vùng tạm. Đã bổ sung phép kiểm độc lập trường này trong study.py rồi chạy lại đủ dãy. Cả 90 bản ghi API qua audit và 30 bản bổ sung qua sổ độc lập. Sau khi tách trường mới, 120 bản ghi đều trùng bản trước sửa. Bảng thống kê giữ nguyên. Đổi reference/state hoặc simple/naive tại hạt 4401 đảo pha nay báo sai initial_hash. Kiểm cả 15 cặp hoán đổi. Bản ghi cũ thiếu trường mới phải sinh lại.

- [Báo cáo và lệnh](README.md) có mô hình, bằng chứng nguồn, đối chứng, hiệu ứng theo cụm và giới hạn. Hiệu điểm trung bình ba tình huống so với lịch cố định là +9 297,7 nghìn đồng mỗi kỳ, khoảng t mô tả 8 882,4–9 713,0. Ở mức gốc ứng viên thua lịch chỉ cập nhật tồn trung bình 203,8. Khi cầu giảm, ứng viên thua lịch cập nhật đơn giản 196,3 và phục vụ kém lịch cố định 1,354 điểm phần trăm.
- [Dữ liệu từng hạt](pairs.json), [thống kê](summary.json), [dấu vân tay](manifest.json). Thời gian trung bình 0,652 giây mỗi lượt API, đỉnh tiến trình 72,52 MiB. Đã đối chiếu hàm băm nguồn, hai tệp kết quả, 18 hàng chi phí, sáu hàng hiệu ứng và 12 so sánh phụ với số liệu gốc.
- [Bài tự học](EXERCISE.md) gồm ví dụ một máy thua 52, bảng chín phương án và đáp án. Đã chạy lại mã trong bài và tính độc lập bảng vét cạn.

Chuyển cho nhóm phản biện kiểm F01 và người phụ trách tích hợp chốt nguồn. Chỉ là dữ liệu phát triển. Chưa nghiệm thu, xác nhận bằng hạt mới hoặc phát hành.
