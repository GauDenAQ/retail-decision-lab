# Quy cách kiểm nhận P09 · OPS-P09/1

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

## Quyết định tại điểm nhận

Trưởng vận hành cần biết có đủ căn cứ so cách xếp hàng trên một lô của một ngày vận hành không. Quy tắc dưới đây dành cho diễn tập ngoại tuyến. Không phải biểu mẫu mời gửi dữ liệu. Không có kênh nhập lô ngoài, kể cả tệp đã đổi mã.

- Chỉ chạy bộ sinh P09 chuẩn qua [lớp đầu vào Studio](../../studies/queueing/inputs.py). Chọn hạt phát triển 3401–3430, một trong base và shift. Không đọc bảng hạt xác nhận. Cùng hạt cho cùng bộ hồ sơ tiềm ẩn, shift dời giờ đến sớm hai giờ theo P09.
- Đơn vị là một ngày vận hành từ 20:00 ngày 30/09/2026 giờ UTC+07 đến 06:00 hôm sau, dài 600 phút. Đây là mốc tổng hợp để thử qua ngày. Mọi phương pháp dùng chung mốc và cùng hồ sơ. Dữ liệu thời gian chỉ nhận dạng YYYY-MM-DDTHH:MM:00Z hoặc YYYY-MM-DDTHH:MM:00+07:00, ngày hợp lệ. Đổi sang mốc UTC rồi lấy số phút có dấu so với đầu ca. Không tự đoán múi giờ, cắt ngày ở nửa đêm hay dùng phần giờ còn dư khi trừ ngày.
- Chế độ studio dùng đúng ca cũ không nghỉ. Chế độ night trừ 15 phút nghỉ ở phút thứ 150, 165, 180 hoặc 195 của ca theo tổ bốn người. Ca, nghỉ và thời gian phục vụ là khoảng nửa mở [đầu, cuối). Không làm dở qua giờ nghỉ hay qua cuối ca. Hoàn thành đúng phút cuối ca được tính.
- Lô clean có 750 hồ sơ và 68 người. Lô dirty cố ý gây lỗi ở nhiều nhóm. Lô overload giữ nguyên hồ sơ nhưng chỉ có 34 người trong danh sách mô phỏng, nhằm thử khả năng chặn do thiếu công suất dù sổ nhất quán. Các kích thước này là quy ước diễn tập, không phải đề xuất biên chế.

## Ba bảng trong bộ nhớ

Chỉ nhận đúng các cột đã định, đúng kiểu, số nguyên không chấp nhận boolean. Các mã là chỉ số tổng hợp từ 0, không dùng số định danh hay dữ liệu liên hệ. Tiêu đề có phiên bản schema, nguồn source, ngày opened, closed, kiểu calendar và ba bảng. Mọi mã chỉ tồn tại trong bộ nhớ khi chạy.

| Bảng | Khóa và trường | Quy tắc |
|---|---|---|
| jobs | id, release, due, skill, minutes | id duy nhất 0–749. Đến trong [0,600), hạn bằng thời điểm đến cộng 60, 90, 120 hoặc 180 phút chặn tại 600. Kỹ năng 0, 1 hoặc 2. Phút công thuộc trung tâm 20, 30, 40 theo kỹ năng cộng một trong −10, −5, 0, 5, 10. |
| staff | id, skill, start, end, pause, resume | Mỗi người một ca 360 phút. Kỹ năng 3 xử lý được cả ba loại. Ca lịch sử vào phút 0 hoặc 240 theo lịch luân phiên Studio. Không nghỉ thì pause và resume đồng thời null. Nếu nghỉ, phải đúng cửa sổ quy định. |
| visits | id, attempt, ready, worker, start, end, returned | Khóa (id, attempt). Mỗi hồ sơ đúng một lượt đầu mang số 0. Chỉ cần một lượt 1 khi lượt đầu được trả lại. Bốn trường cuối đều null nếu đang đợi. Nếu đã làm, thông tin đủ và returned là boolean. |

Lượt đầu sẵn sàng đúng lúc đến. Chỉ biết cần sửa khi kết thúc lượt đầu. Lượt sau có cùng id, sẵn sàng sau đúng 12 phút, kỹ năng chuyển 0 → 1 → 2 → 0 và thời lượng bằng nửa lượt đầu làm tròn lên. Không có lần trả thứ hai. Lượt sửa sẵn sàng sau phút 600 vẫn được ghi là tồn, không cộng thời gian chờ âm. Xếp theo thứ tự lượt, không tin thứ tự dòng. Kiểm khóa ngoại, trùng lịch, khớp kỹ năng và thời lượng. Hệ thống này không mô hình hóa việc chỉ làm một phần.

## Cổng trước so sánh

1. Tạo lô tham chiếu trong tiến trình. Mẫu lỗi chỉ thay đổi bản sao. Kiểm cấu trúc, quan hệ và tính hợp lệ của từng bảng. Đối chiếu toàn bộ nội dung với bản sinh lại, kể cả trường hợp bị đổi sang giá trị khác vẫn có vẻ hợp lệ. Không tin nhãn nguồn tự khai. Khi có lỗi, chỉ trả thống kê gộp và dừng. Không tự bỏ dòng để làm sạch.
2. Tính công suất khả dụng theo người và theo giờ sau nghỉ. Với từng tập con khác rỗng của ba kỹ năng, cộng công gốc cần thiết của tập và so với thời lượng khả dụng của người trong tập cộng người đa kỹ năng đúng một lần. Bất kỳ thiếu hụt cả ngày nào đều chặn diễn tập. Đây là điều kiện cần để làm hết việc gốc trong ngày. Đạt điều kiện chưa bảo đảm kịp hạn. Không dùng cờ sửa chưa lộ để chặn.
3. Tải từng giờ lấy công gốc đến trong giờ so với công khả dụng của giờ đó. Giờ quá tải là cảnh báo, vì có thể dồn hàng sang giờ khác. Báo riêng công sửa đã biết và công phục vụ thực tế. Số lỗi đếm theo quy tắc kích hoạt, một dòng có thể vi phạm nhiều quy tắc. Luôn tách lỗi khỏi số dòng bị ảnh hưởng.
4. Trước khi so, phát lại lịch gốc trên đúng dữ liệu đã chuẩn hóa. Yêu cầu khớp sổ phục vụ và các chỉ tiêu. Chế độ studio còn so từng hành động và chỉ tiêu với bộ phát lại [Studio](../../studies/queueing/events.py). Không lấy điểm bình quân báo cáo thay điểm lô đang kiểm. Mọi sai khác làm dừng.
5. So trên cùng ngày, cùng quy tắc giờ nghỉ, khối lượng và nhân sự. Chỉ môi trường tổng hợp được phép giữ cờ sửa tiềm ẩn để so phản thực. Quyết định hàng chờ chỉ biết lượt đã sẵn sàng, quyết định chuyển ca chỉ biết dự báo lịch sử và lượt đến trước phút 30. Đây là phép diễn tập có bộ sinh, không thể suy ra kết quả phản thực từ sổ lịch sử đơn thuần.

## Cổng kiểm từng phương án sau điều phối

- Chốt một bản JSON bất biến của hồ sơ, kỹ năng nhân sự, tải lịch sử và tham số. Cấp bản sao riêng cho từng phương pháp. Sau khi điều phối, tính chỉ tiêu và đối soát, kiểm lại nội dung đầu vào. Bảng lượt được chụp trước khi tính điểm. Không cho phép sửa hạn, lịch sử, bảng lượt hay đầu vào riêng để tự nâng điểm.
- Đối chiếu kiểu, bộ cột, kỹ năng, nghỉ, mốc phát sinh lượt sửa và thứ tự thời gian. Boolean không thay cho số lượt. Đối chiếu cả danh sách hành động [phút bắt đầu, mã người, mã hồ sơ] theo đúng thứ tự, kể cả khi nhiều việc bắt đầu cùng phút.
- Kiểm tra lại lựa chọn theo chính sách đã khai báo ở cả hai lịch. Mỗi lần có người vào ca, hết nghỉ, xong việc hoặc có lượt sẵn sàng, xét tất cả người rảnh theo thứ tự quy định. Một người không được bỏ qua việc phù hợp đứng đầu. Giữa hai mốc như vậy không có người mới hay việc mới, thời gian còn làm được chỉ giảm. Vì vậy không xuất hiện thêm cơ hội nhận việc nếu tất cả người rảnh vừa được xét. Kiểm này vẫn phát hiện sai khi cả nhật ký và sổ cùng bị xóa lượt phục vụ.
- Sai đối soát nội bộ dừng cả phép so, trả mã 3 và STOP, không xuất một phần điểm. Không xếp trường hợp này vào lỗi dữ liệu nguồn hay thiếu công suất.

## Phạm vi tin cậy nội bộ

So hai lượt sinh độc lập trong cùng tiến trình theo cùng cấu hình. Ngoài ba bảng, phải khớp 750 cờ sửa và toàn bộ ma trận lịch sử 3 × 10. Dù lượt đầu còn tồn, cờ sửa chưa lộ vẫn phải khớp để dùng trong so sánh phản thực. Cờ chỉ truyền qua hàm tra cứu khi hoàn tất lượt đầu. Bảng tải được kiểm lại bằng độ dài giao giữa các khoảng làm việc và từng giờ, tách khỏi cách đếm từng phút.

Ngay sau xác thực, giữ bản tuần tự hóa bất biến. Mỗi phép đo tải, tính điểm, kiểm người và lịch, kiểm lựa chọn, so Studio nhận bản giải mã riêng. Kiểm lại toàn bộ tham số có thể thay đổi sau mỗi lời gọi. Kết quả được tách khỏi tham chiếu mà hàm vừa gọi có thể còn giữ. Trạng thái cũ bị sửa muộn có thể bị bỏ qua an toàn nếu không còn đường làm thay đổi kết quả. Không dùng chung bộ nhớ đệm qua các lần chạy. Xem [cách chụp dữ liệu](snapshot.py) và [kiểm thử](test_operations_snapshots.py).

Biện pháp trên phát hiện sai lệch quan sát được tại biên lời gọi. Vẫn phải tin mã bộ sinh, lúc tạo bản chụp, phép tuần tự hóa, mã kiểm và môi trường Python. Không chứng minh rằng dữ liệu chưa bị sửa rồi khôi phục trong một lời gọi, hai lượt sinh không cùng lỗi, hay một thành phần có quyền sửa mã không thể vô hiệu hóa kiểm tra. Không có cơ chế cách ly tiến trình hay đồng hồ độc lập tại hàm lấy cờ. Quy tắc này không cấp quyền nhận tệp bên ngoài hoặc dữ liệu thật.

## Thước đo khóa trước

Hạn giữ từ lúc đến đầu tiên. Đúng hạn khi lượt bắt buộc cuối cùng xong không muộn hơn hạn. SLA = số đúng hạn / 750. Đúng hạn + hoàn tất muộn + tồn = 750. Chờ cộng theo từng lượt từ sẵn sàng đến bắt đầu hoặc đóng cửa nếu còn đợi, chặn dưới tại 0. Không tính 12 phút bổ sung vào chờ. P95 nội suy tuyến tính trên cả 750 giá trị tại chỉ số 0,95 × 749. Chờ lâu khi tổng chờ trên 120 phút. Hiệu số so lịch gốc luôn tính cùng mẫu, đơn vị hồ sơ hoặc điểm phần trăm.

Đo độ nhạy lần lượt theo hạn nghiêm ngặt (<), dừng đồng hồ 12 phút cho hồ sơ phải sửa, chỉ tính lần đầu hoặc loại hồ sơ tồn khỏi mẫu số. Hai cách cuối cố ý phơi bày nguy cơ báo cáo đẹp giả tạo. Không xếp hạng bằng cách thay định nghĩa giữa hai lịch. Mọi quy ước bổ sung ngoài P09 ở mức giả định.
