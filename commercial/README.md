# Ba thử nghiệm có thể thẩm định trước khi tích hợp

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Ưu tiên đầu tiên là phân công chuyên viên nếu đã có dữ liệu ca làm. Bài này kiểm được bằng nhật ký công việc và không cần ước lượng hành vi mua. Nếu có thử nghiệm ngẫu nhiên hợp lệ về kênh tiếp cận, chuyển ưu tiên sang P01. Để P03 sau khi có thể đối chiếu dòng tiền giữa các tài khoản và giá vốn theo kỳ hạn.

| Đề xuất | Quyết định có thể thay đổi | Chỗ cần thẩm định | Nhánh đã có thể kiểm |
|---|---|---|---|
| [P07](../projects/P07/README.md) | Ai nhận từng hồ sơ, ai phải chờ | Thời lượng, kỹ năng và chi phí bàn giao | Phân công có công suất, kiểm tải và hàng chờ |
| [P01](../projects/P01/README.md) | Liên hệ khách nào qua kênh nào | Quyền tiếp cận và lợi ích do hành động tạo ra | Phân bổ thưa, giới hạn kênh và dự phòng |
| [P03](../projects/P03/README.md) | Kỳ hạn và ưu đãi cho nhóm đáo hạn | Tái tục tự nhiên và tiền chuyển nội bộ | Giá trị vốn theo ngày, ngân sách cứng |

Căn cứ hoạt động và giới hạn bằng chứng được đối chiếu trong [RESEARCH.md](../RESEARCH.md). Các lịch, chi phí, mốc và tiêu chuẩn dưới đây là đề xuất để thương thảo. Chưa có hợp đồng hoặc thông tin nào về ngân sách của tổ chức cụ thể.

## Phạm vi chung

Chỉ chạy ngoại tuyến trong môi trường do bên đặt thử nghiệm kiểm soát, trước hết bằng dữ liệu tổng hợp. Bên đặt thử nghiệm quyết định căn cứ sử dụng, cấp dữ liệu tối thiểu đã thay mã, quản lý khóa đối chiếu riêng, bố trí người duyệt quy tắc và biên bản nghiệm thu. Nhóm kỹ thuật giao mã nguồn đã rà soát, cấu hình khóa, biểu mẫu dữ liệu, lệnh chạy lại, báo cáo kết quả âm và dương, danh sách ngoại lệ và cách quay về quy trình cũ. Không đưa hồ sơ, ảnh chụp hoặc nhật ký cấp khách ra ngoài. Chỉ nhận bảng tổng hợp sau khi chủ dữ liệu kiểm duyệt.

Tuần đầu kiểm số dòng, mốc biết thông tin, trùng mã, tài khoản liên quan và đối chiếu một ngày mẫu. Hai bên cùng ký quy tắc loại trừ, cách quy đổi đơn vị và ngưỡng dừng trước khi khóa tập kiểm cuối. Phải tái tạo được lịch hiện hành hoặc giải thích được chênh lệch. Không có dữ liệu đúng thẩm quyền, sai cơ sở tính tiền hoặc dùng nhãn tương lai thì dừng nhánh đó. Lịch bên dưới tính theo tuần làm việc dự kiến khi dữ liệu đã sẵn sàng, không phải tổng ngày công.

### P07 — Phân công trong một cụm vận hành

**Phạm vi và dữ liệu.** Bốn tuần, một cụm, một loại ca và hai nhóm kỹ năng. Cần mã hồ sơ, thời điểm vào và đến hạn, thời lượng ước lượng, vùng, người đang phụ trách, kỹ năng, số phút còn rảnh và ghi nhận xử lý thực tế. Hỗ trợ quản lý ca kiểm tra lịch giả định, không xếp hạng cá nhân.

**Đối chứng.** Tuần hai tái hiện các ca cũ theo chia đều và quy tắc hiện hành, bổ sung cách chọn theo giá trị. Tuần ba thử thiếu nhân sự và tăng thời lượng. Tuần bốn kiểm lại trên các ca khóa, đối chiếu lịch với người trực tiếp phụ trách.

**Nghiệm thu và dừng.** Mọi hồ sơ phải được xếp một lần hoặc vào hàng chờ có lý do. Không được vi phạm năng lực, địa bàn hay kỹ năng. Đối chiếu thủ công ít nhất một ca có quá tải. Đánh giá theo tỷ lệ trễ, tải cao nhất, số lần đổi chuyên viên và điểm phục vụ. Nếu tỷ lệ trễ vượt giới hạn đã chốt hoặc thời lượng sai có hệ thống, chỉ giữ kết quả phân tích và dùng lịch cũ. Chưa bao gồm tích hợp nhân sự, lương thưởng hoặc tự giao việc.

### P01 — Một chiến dịch, ba kênh

**Phạm vi và dữ liệu.** Năm tuần, một chu kỳ 30 ngày được phát lại. Cần danh sách được phép liên hệ theo kênh và thời điểm, số lần đã liên hệ, điều kiện sản phẩm, khả năng phục vụ, chi phí cố định và ưu đãi có điều kiện, biên đóng góp, đồng ý hoặc từ chối, nhãn đã đủ hạn và cách phân nhóm chiến dịch cũ.

**Đối chứng.** Tuần hai kiểm định quy tắc xếp theo phản hồi và giá trị ròng. Tuần ba chạy phân bổ dưới cùng hạn mức, tuần bốn đo ảnh hưởng khi mất kênh hoặc thay quỹ. Tuần năm đối chiếu trên giai đoạn khóa và bàn giao. Đo tổng lãi chênh trên mỗi hồ sơ đủ điều kiện, chi thực, vi phạm và tác động bất lợi. Chỉ ước lượng tác động khi có đối chứng cùng thời điểm và đủ độ bao phủ.

**Nghiệm thu và dừng.** Dự phòng và công suất không vượt mức duyệt. Không có liên hệ bị cấm hoặc ghi trùng phí. Kiểm bằng ví dụ ba khách và tính lại một nhóm từ sổ. Mất căn cứ về sự đồng ý thì không xuất danh sách. Không có nhóm đối chứng thì nghiệm thu phần ràng buộc, chưa kết luận tăng doanh thu. Không gửi tin hoặc kết nối kênh thật. Thử nghiệm ngẫu nhiên mới cần đề xuất và phê duyệt riêng.

### P03 — Danh mục tiền gửi sắp đáo hạn

**Phạm vi và dữ liệu.** Sáu tuần, một đợt tiền gửi cá nhân cùng loại tiền, tối đa ba kỳ hạn. Cần liên kết tài khoản cùng người, gốc và ngày đáo hạn, cách xử lý mặc định, quy ước tính ngày, các bậc được phê duyệt, dòng tiền nội bộ và bên ngoài, giá vốn theo kỳ hạn, hạn mức vốn, lịch ưu đãi và kết quả sau đáo hạn.

**Đối chứng.** Tuần hai đối chiếu một sổ lãi có tháng ngắn. Tuần ba dựng phương án đồng loạt và ưu tiên số dư lớn. Tuần bốn so lợi ích biên với tối ưu nhóm. Tuần năm thay đường cong giá vốn và tỷ lệ chuyển nội bộ. Tuần sáu thẩm định bằng giai đoạn đã đủ hạn, cùng phòng nguồn vốn. Đo giá trị vốn tăng thêm sau ưu đãi, cam kết tối đa, vốn tăng ròng và cơ cấu kỳ hạn.

**Nghiệm thu và dừng.** Không vượt ngân sách trong trường hợp toàn bộ người đủ điều kiện nhận ưu đãi. Khoản tự tái tục vẫn phải tính chi phí ưu đãi. Số dư chuyển nội bộ không được tính là huy động mới. Dừng khuyến nghị khi thiếu giá vốn biên hoặc chưa liên kết được các tài khoản liên quan. Chưa gồm cập nhật biểu lãi suất, thay hợp đồng, nối sổ cái hay triển khai ở quầy.

## Điều kiện chuyển bước

Tách nghiệm thu kỹ thuật khỏi quyết định tiếp tục kinh doanh. Có thể nghiệm thu bộ giải tái lập được, đúng chính sách và minh bạch về giới hạn ngay cả khi không tạo thêm lợi ích. Chỉ xem xét thử có giám sát nếu chủ nghiệp vụ xác nhận tác động đáng kể so với đối chứng mạnh nhất, đạt chỉ tiêu bảo vệ đã ký và có phương án dừng. Bản chạy thương mại cần dự toán riêng cho quản trị dữ liệu, bảo mật, kết nối, kiểm định pháp lý, hạ tầng và hỗ trợ vận hành.

Xem [giả định giá](COSTS.md), [bảng tính chi tiết](estimate.csv) và [kịch bản mười phút](DEMO.md).
