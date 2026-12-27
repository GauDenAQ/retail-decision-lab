# Chương trình thử độ bền của quyết định

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Những ca bất lợi trong [Studio](../evidence/REPORT.md) gợi ra một câu hỏi mới. Khi môi trường đổi hướng, lợi thế còn lại bao nhiêu sau khi tính cả chi phí thích nghi? Giữ nguyên các kết luận và thang đo đã công bố ở vòng trước. Vòng này khảo sát chính sách mới và một số giả định khác, không gộp điểm giữa hai vòng.

## Thiết kế trước khi mở dữ liệu xác nhận

| Mã | Thư mục | Hạt phát triển | Quyết định |
|---|---|---|---|
| P02 | pricing | 4601–4630 | Chọn danh mục gói dịch vụ |
| P03 | deposits | 4501–4530 | Ưu đãi tái tục khi giá trị vốn thay đổi |
| P04 | reserves | 4201–4230 | Dự phòng vốn khi giả định sử dụng sai |
| P09 | shifts | 4301–4330 | Dời ca dưới tín hiệu đầu ngày không hoàn hảo |
| P13 | refill | 4401–4430 | Điều chỉnh tiếp quỹ dựa trên những gì đã quan sát |

Mỗi nhóm có giao thức, chỉ tiêu và đối chứng cụ thể trong PROTOCOL.md của nhóm, chốt trước khi mở hạt xác nhận. P10 trong thư mục retention có thiết kế khám phá riêng, không thuộc năm giả thuyết này.

- Chọn 100 hạt mới cho mỗi nhóm bằng bộ sinh ngẫu nhiên của hệ điều hành. Các hạt rời nhau, không trùng hai kế hoạch của Studio. Cam kết tệp UTF-8 bằng SHA-256. Không dùng hạt xác nhận để chọn tham số. Đóng băng mô hình trước khi tính điểm. Lỗi ở một nhóm làm dừng xác nhận nhóm đó. Trước khi thay thuật toán sau khi mở bộ hạt, lưu lỗi và cấp tập mới cho toàn nhóm.
- Mỗi hạt có ba phép chấm có liên hệ với nhau, gồm cơ sở, dịch chuyển và đảo chiều. Các phương pháp có cùng thông tin tại thời điểm quyết định. Chỉ được cập nhật với thông tin đã có tại mốc đó. Bộ chọn không nhận mã tình huống, hạt hoặc kết quả tương lai. Mô phỏng tạo tín hiệu riêng nếu hành động làm thay đổi lượng quan sát được.
- Hiệu ứng chính của một hạt là **trung bình số học ba hiệu điểm candidate trừ reference**. Gán trọng số bằng nhau là quy ước so sánh, không ước lượng tần suất xảy ra. Mỗi nhóm có 100 cụm, không coi 300 tình huống là 300 quan sát độc lập. Không cộng tiền hoặc điểm giữa các nhóm.
- Kiểm định t hai phía trên hiệu ứng chính, hiệu chỉnh Holm trên năm giả thuyết với mức 5%. Công bố khoảng t 95% riêng từng so sánh, số thắng/hòa/thua với dung sai 10⁻⁸, phân vị 10%, trung vị, trung bình, độ lệch chuẩn mẫu và cực trị. Nếu phương sai bằng 0 chỉ báo mô tả. Cận chỉ có ý nghĩa với mô hình tổng hợp đã chọn.
- Công bố riêng từng tình huống, từng đối chứng phụ và ràng buộc sau khi thực hiện. Tính thay đổi **điểm xấu nhất** bằng chênh lệch hai cực tiểu của mỗi phương pháp theo ba tình huống trong cùng hạt. Phân biệt với cực tiểu của ba hiệu điểm. Tất cả là chỉ tiêu phụ. Không gọi một phương án là ưu thế trong mọi điều kiện chỉ vì có trung bình dương.
- Mỗi bản ghi phải qua kiểm nghiệm độc lập ở mức quyết định theo giao thức của nhóm. Trình điều phối đối soát bộ khóa, số liệu và nhật ký. Trình kiểm thứ hai tính lại thống kê từ bảng. Ghi rõ trường hợp chỉ có đối chiếu điểm hoặc quyết định mà chưa có chứng minh tối ưu. Không triển khai trên người thật.

## Phạm vi xác nhận và các chỉ tiêu phát triển

Giao thức từng nhóm chốt trước các phép đo **phát triển** trên 30 hạt, chọn điều kiện cơ sở làm phân tích chính khi phát triển. Giữ nguyên phân tích ấy để đọc sau này. Năm câu hỏi **xác nhận** của chương trình này cùng kiểm tra độ bền qua ba môi trường, nên dùng trung bình ba hiệu trên mỗi hạt như trên. Cách gộp này được chọn sau khi biết các điểm yếu trong các nghiên cứu trước. Trung bình không phải ước lượng có căn cứ về tần suất của thị trường. Các kết quả cơ sở, dịch chuyển và đảo chiều luôn phải được trình bày riêng. Mọi đánh giá thay trọng số từ giao diện đều có tính thăm dò.

Bản ghi được kiểm bằng hàm độc lập không gọi bộ giải của ứng viên khi chấm. Sau đó chương trình phát hành chạy lại cả 1.500 lượt, so toàn bộ quyết định đã chuẩn hóa và chặn sai khác. Chính sách xếp ca được phép phản ứng với lịch công việc đã lộ, chính sách quỹ với các giao dịch quá khứ mà nó quan sát được. Ba nhóm còn lại phải đưa ra cùng quyết định ở cả ba kịch bản của một hạt. Kiểm sự trùng khớp của quyết định khi giải lại không chứng minh phương án là tối ưu toàn cục.
