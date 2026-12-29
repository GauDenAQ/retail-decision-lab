# O32 · Thử thay BM25 bằng tra thẳng

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Đây là vòng kiểm bổ sung sau khi đã xem kết quả [vòng 1](PROTOCOL.md).** Không đổi giao thức, bằng chứng hoặc đối chứng đã chọn ở vòng 1. Nghi vấn xuất phát từ mẫu phát triển. Nếu tên chuẩn xác định duy nhất chủ đề, điểm từ khóa có thể không giúp gì. Nếu kết thúc ngay vì chưa có quyền, công giảm nhưng kết quả cuối có thể đổi.

## Chốt trước khi sinh mẫu bổ sung

Giữ bộ sinh, thế giới theo ca, quy tắc hai đồng hồ, kiểm độc lập, quyền truy cập, lịch và thời lượng **base** ở vòng 1. Dùng các hạt 295000–295599 cho steady, 296000–296599 cho updates, 297000–297599 cho surge. Tổng 1.800 ca mới, mỗi ca 120 câu, không dùng lại mẫu xác nhận chính. Cả bốn cách trên cùng ca và đều dùng sáu chuyên viên, một người kiểm, nghỉ 15 phút, công tra 1, kiểm 4, tra sâu hoặc sửa sai 8 phút, nhân đôi nếu phức tạp. Không kết thúc ca trước khi xử lý hết. Đối chiếu cố định là **rerank 80** của [bản đã khóa](https://github.com/GauDenAQ/retail-decision-lab/commit/633686de85e95c729a21668a3cdb56acb8f30002).

**Kiểm riêng bước tự động.** Tại từng thời điểm kết thúc lượt tra cứu của rerank, dùng cùng dữ kiện để so sánh ba trường hành động, mã và đoạn với cách tra thẳng dict3. Đổi kết quả thì dừng giả thuyết tương đương. Mọi tên được nhận ra đều chứa hai từ chỉ sản phẩm có trong tiêu đề. Bản khớp duy nhất do đó có điểm BM25 dương. Khi không khớp, ngưỡng 80 loại kết quả chỉ đạt 40. Dự đoán hai cách trùng trong ngữ pháp này. Không suy rộng sang ngôn ngữ tự nhiên.

**Kiểm trọn quy trình.** [Ba nhánh mới](direct.py) không gọi BM25 ở bất kỳ bước nào. Sau lọc, chỉ so sánh bằng tuyệt đối tiêu đề chuẩn. Khi phải hỏi lại thì chờ 20 phút như cũ. Trường hợp mâu thuẫn đều chuyển kiểm. Người kiểm dùng đủ bốn cách gọi, chỉ xem tối đa ba tiêu đề khớp đã lọc. Không có tiêu đề khớp thì chuyển chuyên viên tra lại toàn danh mục và ghi đủ công. Mỗi quyết định chỉ dùng quyền và bản đã công bố tại đúng thời điểm trả lời, không chủ động chờ đổi quyền.

| Nhánh | Tự động hóa | Nếu nhận diện được chủ đề nhưng không có bản hợp lệ |
|---|---|---|
| dict3 | Tên chuẩn, gần nghĩa, viết tắt | Chuyển người |
| dict4 | Thêm tiếng lóng trong từ điển của người kiểm | Chuyển người |
| dict_stop | Cùng ba cách gọi như dict3 | Kết luận chưa đủ căn cứ ngay |

**Đơn vị và tiêu chí.** Chỉ dict3 là đối chứng mạnh đăng ký chính cho vòng bổ sung. Mức giảm là 1 − tổng công dict3 / tổng công rerank trong cùng chế độ. Ghi cận dưới 0,5% xấp xỉ, lấy mẫu lại theo cặp 20.000 lần và tính lại chờ như vòng 1 bằng NumPy, hạt 298000/298001/298002, nội suy tuyến tính. Các nhánh còn lại chỉ mô tả. Không chọn lại nhánh tốt nhất. Các phép so sánh bổ sung không thuộc sáu phép đánh giá đã khóa lúc đầu.

Để khuyến nghị thay thế trong mô phỏng, dict3 phải đồng thời vượt cận 5,1% ở cả ba chế độ, bao phủ ≥ 50%, không có gợi ý sai ở hai bên, không tăng phân vị chờ 95 quá 5 phút trên từng đồng hồ và nhóm, **không làm mất trích dẫn hợp lệ ở bất kỳ yêu cầu nào** kể cả so tại hạn. Báo số mất và số thêm riêng dù chênh ròng nhỏ. Thiếu cụm, thiếu nhóm, thiếu kết quả cuối hoặc sai lịch thì dừng.

- Trên từng câu, so kết quả cuối đúng theo nguồn ở thời điểm thực hiện. Lưu danh sách chỉ số mất hoặc thêm trích dẫn so với rerank. Một kết luận hợp lệ nhưng thiếu nguồn được phân biệt với việc cung cấp được trích dẫn.
- Đối chiếu riêng tại hạn của yêu cầu. Dùng t, kênh và điều kiện đã có chung. Với câu cần hỏi lại, chỉ nhận dữ kiện nếu **mọi nhánh** đã có câu trả lời bổ sung trước hoặc đúng hạn. Số còn thiếu ghi riêng. Bộ chấm quét nguồn theo quyền và công bố tại hạn. Trên số có thể trích lúc đó, đếm những câu đã trao đúng cặp mã và đoạn này trước hoặc đúng hạn. Số đã nhận trích hợp lệ trước hạn theo quyền tại lúc nhận cũng được báo độc lập. Chuẩn tại hạn chỉ dùng để chấm, không được đưa ngược vào quyết định.
- Mô hình gốc lấy bản tại **cuối lượt**, nên một đoạn vừa được công bố hoặc vừa được cấp quyền có thể chưa đủ thời gian đọc. Kiểm riêng từng lượt ở hai đầu thời gian, giữ dữ kiện câu hỏi cố định. Ghi số lượt đổi đáp án, số lượt nguồn cũ mất hiệu lực truy cập và số trích dẫn hợp lệ lúc xong nhưng chưa thể đọc lúc bắt đầu. Lưu mã yêu cầu và hai mốc. Đây là nơi cần đọc lại, chưa mô phỏng lịch phát sinh do đọc lại.
- Dùng [mã chạy](challenge.py), lưu từng ca, tổng hợp, băm nhật ký và phát lại theo hạt. Chỉ dùng luật từ điển đóng, không đo năng lực xử lý câu tự do. Không dùng hồ sơ này để đề nghị cấp thêm quyền truy cập.
