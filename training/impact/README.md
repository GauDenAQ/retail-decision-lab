# Phòng thực hành P10 · Đánh giá hai lịch từ nhật ký ngẫu nhiên

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Câu hỏi phỏng vấn** — Mỗi người chỉ có một kết quả. Nếu hai chính sách đã chốt sẽ chọn hai hành động khác nhau, có thể so sánh chúng sau chi phí bằng cách nào? Hãy trả lời bằng ước lượng, kiểm thử độc lập và một ví dụ mà sai số chuẩn sai làm đổi kết luận.

[Đề bài và thang điểm](DE_BAI.md) · [Gợi ý tính tay](GOI_Y.md) · [Mã khởi đầu](starter.py) · [Biên bản kiểm](HANDOFF.md)

## Tạo một lượt riêng

Chạy tại thư mục gốc của kho với Python 3.10 trở lên. Bài học chỉ dùng thư viện chuẩn. Kiểm thử tự động dùng thêm pytest của dự án. Không cần mạng, dịch vụ, tài khoản hay tải dữ liệu.

```sh
python -m training.impact new --seed 42 --out runs/log42
python -m training.impact grade --case runs/log42/case.json --submission runs/log42/submission.json
```

Lệnh đầu tạo thư mục mới với đề, gợi ý, `case.json`, bảng trả lời trống `submission.json` và bản sao `starter.py`. Hạt bài tập là số nguyên 0–2147483647. Cùng hạt, cùng phiên bản Python và mã cho cùng đề. Lệnh thứ hai phải báo chưa đạt với 0 điểm. Dùng thư mục khác nếu muốn tạo thêm đề. Mọi lệnh ghi từ chối đích đã tồn tại.

Hoàn thiện ba hàm trong **bản sao do bạn kiểm soát**, giữ nguyên mẫu trống. Tự chạy chương trình của mình ở máy riêng để xuất câu trả lời, rồi chỉ đưa tệp JSON cho bộ chấm.

```sh
python runs/log42/starter.py try1
python -m training.impact grade --case runs/log42/case.json --submission runs/log42/try1.json
```

Đổi mã lần thử để giữ cả bài cũ. `points` là điểm từng mục, `feedback` chỉ ra vị trí sai, `blocking` là các tiêu chí bắt buộc còn thiếu. Đạt khi ít nhất 80/100, đúng kiểm dữ liệu, IPW, AIPW từng lô và toàn bộ tổng hợp. Mã thoát 0 khi đạt hoặc thao tác thành công, 1 khi trượt hoặc có lỗi. Bộ chấm kiểm kết quả số, không thực thi hay đánh giá tác giả mã đã tạo câu trả lời.

### Sau khi tự làm

```sh
python -m training.impact solve --case runs/log42/case.json --out runs/log42/answer.json
python -m training.impact grade --case runs/log42/case.json --submission runs/log42/answer.json
python -m training.impact demo --case runs/log42/case.json
python -m pytest -p no:cacheprovider -q training/impact
```

`solve` chỉ tạo tệp mới sau khi [bài mẫu](answers.py) đạt 100 qua bộ kiểm. `demo` tự chấm một lời giải đúng và năm lỗi có chủ ý. Không cần và không nhận đường dẫn tới mã người học. Với hạt 42, kết quả là

| Phương án | Điểm | Kết quả cần quan sát |
|---|---:|---|
| correct | 100 | Hai cách tính khớp |
| flat | 46 | Lấy xác suất chia đều thay cho xác suất theo tầng |
| omit_fee | 50 | Bỏ hiệu chi phí, làm thiếu 8 nghìn đồng mỗi lô |
| reverse | 50 | Đảo R trừ T thành T trừ R |
| rows_as_lots | 84 | Trượt vì dùng căn 480 thay cho căn 8, dẫn đến chọn R sai |
| skip_design | 96 | Trượt vì chấp nhận hai nhật ký thử sai xác suất |

Ở hạt này, ước lượng AIPW trung bình R trừ T là **+258,99 nghìn đồng/lô**, sai số chuẩn 265,28. Khoảng t 95% xấp xỉ [−368,30 đến +886,29]. Chưa đủ bằng chứng chọn R. Chỉ đổi mẫu số tính sai số chuẩn thành căn 480 sẽ làm khoảng hẹp giả tạo còn [+178,01 đến +339,98] dù toàn bộ 8 tổng theo lô đều đúng. Thử giải thích trên bảng trước khi xem [mã kiểm](test_impact_lesson.py).

## Liên hệ nghiên cứu và các giới hạn

[Phạm vi RDL-103](../../quality/uplift_confirmation/SCOPE.md) và [báo cáo kiểm lại](../../quality/uplift_confirmation/README.md) phân biệt tiêu chí chấm bằng xác suất ẩn với phép đo chỉ dùng một nhãn thực nhận trên mỗi người. Ở nghiên cứu đó, hiệu kỳ vọng ẩn R trừ T là −66,85 nghìn đồng/lô, khoảng t 95% từ −94,41 đến −39,30. Khoảng từ nhật ký AIPW lại từ −411,36 đến +150,40. Hai kết quả có độ bất định khác nhau. Không dùng kết quả của hạt 42 để thay thế, xác nhận lại hoặc bác nghiên cứu gốc.

- Bài học giữ đơn vị tiền, phí kênh, ba tầng ngẫu nhiên hóa, thời hạn nhãn và chiều đối chiếu của [P10 mở rộng](../../research/uplift/PROTOCOL.md). Mỗi lô chỉ có hai lịch mô phỏng gắn nhãn R, T cho việc luyện chấm. Không khớp lại hai mô hình nghiên cứu. Bộ sinh riêng dùng nhiễu, dự báo phụ và hạn ngạch minh họa. Không nhập nhật ký, hạt hay kết quả xác nhận để tạo bài.
- [Bộ sinh](data.py) chốt lịch theo lợi ích dự báo có nhiễu và hạn mức số lượt trước khi bốc nhánh hoặc tạo Y. Lịch R cấp 16 gói 1, 5 gói 2. Lịch T cấp 12 gói 1, 7 gói 2. Trong từng tầng, xáo thứ tự của số nhánh cố định, thay cho bốc độc lập từng người như ở nghiên cứu. Đây là thiết kế từ đầu, không phải bốc lại cho đến khi đủ nhánh. Xác suất biên đã biết. Không giả định từng hàng độc lập.
- [Bộ chấm](grader.py) dùng phân số cho hiệu trực tiếp. Với a là nhánh thực nhận, d bằng 1{a=R} − 1{a=T} và Δc là phí R trừ phí T, phần đóng góp AIPW theo đơn vị xác suất là m × (q[R] − q[T]) + m × d × (Y − q[a])/e[a] − Δc. Mã đã chuyển đúng thang phần trăm. Lời giải mẫu dựng đủ ba giá trị theo từng hành động rồi trừ hai tổng của hai lịch. Bộ chấm không đọc lời giải mẫu. Hai cách dùng chung đề và quy ước đơn vị.
- [Ví dụ RDL-103](../../quality/uplift_confirmation/lesson.py) được tính tay lại trong [gợi ý](GOI_Y.md). Nếu thay xác suất thật bằng (0,40, 0,10, 0,05), dự báo phụ bằng (0,80, 1, 1), hai kỳ vọng vẫn cùng bằng 14 nghìn. Vét đủ sáu trạng thái cho phương sai IPW 11.004 và AIPW 113.724 theo bình phương nghìn đồng. Dự báo phụ kém có thể làm tăng nhiễu.
- Khoảng theo tám lô là xấp xỉ, không bảo đảm độ bao phủ ở mẫu nhỏ. Kênh và thời điểm thay đổi cùng nhau nên không tách được tác động thuần của sáu ngày chờ. Nhãn cá nhân không tiết lộ kết quả của một hành động chưa thực hiện.

## Đưa vào hồ sơ năng lực

Theo [hướng dẫn của dự án](../PORTFOLIO.md), chỉ ghi phần tự làm và giải thích được. Một bộ minh chứng tốt gồm chương trình do bạn viết, mã đề, lệnh tái lập, bài trượt trước sửa và bài sau sửa, kiểm thử tự dựng, một trang phân tích quyết định. Giữ nhật ký chi tiết trên máy, chỉ dùng ví dụ giả lập khi chia sẻ.

Gợi ý một dòng sau khi tự thực hiện và hiểu rõ công việc

> Bài tập cá nhân Python về đánh giá chính sách từ nhật ký thử nghiệm giả lập. Tôi tính IPW và AIPW theo lô, tự kiểm bằng liệt kê các trạng thái quan sát và phát hiện lỗi làm khoảng tin cậy quá hẹp.

Nếu dùng bài mẫu hoặc trợ lý AI, nêu chính xác phần được hỗ trợ. Không ghi số lượt học như số hồ sơ khách hàng thật hoặc mô tả kết quả mô phỏng như doanh thu đã đạt.

**Bảo vệ trong ba phút.** Một phút tính tay một hàng, một phút giải thích ngẫu nhiên hóa và ghép cặp, một phút đổi từ mẫu số sai về đúng trước người phỏng vấn và nói rõ khi nào phải dừng. Câu hỏi mở rộng là thiết kế phép đo mới nếu mất một nhánh ở tầng quen số thấp. Không tự điền nhãn thiếu, không lấy dữ liệu thật cho bài học này.
