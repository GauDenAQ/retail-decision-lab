# C · Kiểm chứng cứ trong trợ lý tra cứu O32

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Câu hỏi.** Tại thời điểm s, chuyên viên có thể trích duy nhất đoạn nào cho sự kiện t? Nếu không đủ căn cứ, phải hỏi gì hoặc chuyển cho ai? Ưu tiên tránh trích sai, sau đó mới giảm phút lao động trên mỗi yêu cầu đến. Thử nghiệm thực hiện [đề cương C](../../atlas/VIETINBANK.md) và [điều kiện dừng bổ sung](../../atlas/REVIEW.md). Không sinh câu trả lời tự do, thao tác tài khoản hay dùng nghiệp vụ thật. Các giả định dưới đây chỉ áp dụng trong thế giới đóng. Không suy ra hiệu quả hay sự cố của một tổ chức.

## Khóa mẫu, tham số và phương án

Python 3.10.7, NumPy 2.2.6 và orjson 3.11.5. Chạy một luồng. [Bộ sinh](world.py) dùng một Random mới cho mỗi ca. Một ca gồm bộ tài liệu, 120 yêu cầu và lịch của riêng ca đó. Không dùng chung cú sốc, ấn bản, gia đình tài liệu hoặc biến thể cùng sự kiện giữa các mẫu. Tên hư cấu có thể lặp lại. Mã họ gồm một không gian tên 64 bit độc lập của ca và số chủ đề. Chỉ sử dụng thứ tự mã để phá hòa. Không dùng hạt làm đặc trưng.

| Mẫu | Hạt liên tiếp, lấy cả hai đầu | Chế độ |
|---|---|---|
| Phát triển | 291000–291119 | 40 ca thường, 40 thay phiên bản, 40 dồn việc |
| Xác nhận | 292000–292599 | steady, nhận đều |
| Xác nhận | 293000–293599 | updates, thay thêm 10/50 tài liệu đang hiệu lực ở phút 180 |
| Xác nhận | 294000–294599 | surge, đúng 48/120 câu ở [150,180), còn lại ngoài khoảng này |

Dùng chung thế giới của ca cho mọi cách và độ nhạy. Không giới hạn thời gian tính để loại ca chậm. Thiếu ca, trùng mã, sai lịch, thiếu lượt hỏi, thiếu kết quả cuối hoặc số liệu không khớp thì dừng. Không mở mẫu xác nhận trước khi khóa [quy tắc và kết quả phát triển](lock.json).

**Bốn cách vận hành.** Trước khi đếm tần số từ, lọc theo nhóm tại s, kênh, công bố ≤ s, bắt đầu ≤ t < kết thúc. Nếu thiếu kênh hoặc t, hỏi bổ sung. Nếu có các phiên bản mâu thuẫn cùng áp dụng, không chọn bằng điểm. Mọi đoạn trích phải đúng phần ngày thường hoặc cuối tuần. Toàn bộ thao tác chọn chỉ thấy dữ liệu hiện có. Tính lại điều kiện khi người kiểm thao tác.

1. **bm25** lấy một tiêu đề có khớp từ đứng đầu sau lọc, chuyển kiểm nếu không có hoặc tiêu đề trùng hiệu lực. Tách từ Unicode, bỏ phân biệt hoa thường. BM25 trên tiêu đề với k₁ = 1,2 và b = 0,75, mỗi từ hỏi tính một lần. IDF = ln(1 + (N − df + 0,5)/(df + 0,5)). Phá hòa sau làm tròn 12 số lẻ bằng mã tăng. Đây là đối chứng có thể gây lỗi chủ đề dù đúng quyền.
2. **manual3** chuyển tất cả sang người kiểm. Người kiểm xem tối đa ba **tiêu đề** đã lọc, dùng từ điển tên gọi đầy đủ để chọn đúng chủ đề rồi mới được trích. Không hiển thị ba đoạn thử. Nếu không khớp, chuyển chuyên viên rà toàn danh mục có tính thêm công. Nếu mâu thuẫn hoặc không có căn cứ sau khi rà, kết thúc bằng thông báo thiếu căn cứ. Người rà so khớp theo ngữ pháp, không được đọc nhãn ẩn. Đây cũng chính là đối chứng luôn chuyển người.
3. **rerank** ưu tiên khớp chủ đề trong các tiêu đề có điểm BM25 dương. Bản đang hiệu lực và đúng điều kiện là ràng buộc bắt buộc. Điểm quy ước lần lượt là 100 với tên chuẩn, 90 với cách gọi gần nghĩa, 80 với viết tắt, 40 với ứng viên đứng đầu nhưng chưa xác nhận được chủ đề. Chỉ trích khi điểm ≥ ngưỡng. Điểm này không phải xác suất. Phần không chắc chuyển theo cùng quy trình manual3. Đây là luật từ điển, không dùng mô hình ngôn ngữ hay huấn luyện bộ mã hóa.
4. **first** bỏ bước xếp lại, vẫn kiểm cùng ngưỡng và điều kiện trên đúng một ứng viên BM25. Chỉ đo đóng góp của xếp lại, không chọn làm đối chứng sau xác nhận.

**Quy tắc trên 120 ca.** Trong hai đối chứng, loại cách có bất kỳ trích dẫn sai nào rồi chọn cách ít tổng công nhất, hòa chọn tên tăng. Thử ngưỡng 40, 80, 90, 100. Loại ngưỡng có lỗi, bao phủ dưới 50% hoặc thiếu 600 lượt trong nhóm bắt buộc trên cả phần phát triển. Chọn ít công nhất rồi ưu tiên ngưỡng cao hơn. Nếu không có đối chứng hoặc ngưỡng, dừng.

| Cách | Phút công | Gợi ý sai | Bao phủ |
|---|---:|---:|---:|
| bm25 | 113.799 | 8.783 | 60,63% |
| manual3 | 161.103 | 0 | 0% |
| rerank 40 | 81.251 | 5.697 | 94,28% |
| rerank 80 | 108.703 | 0 | 89,37% |
| rerank 90 | 127.947 | 0 | 62,26% |
| rerank 100 | 143.019 | 0 | 40,95% |

Đã chọn **manual3 và rerank 80** trước xác nhận. Cách chuyển tất cả có độ chính xác tự động chưa xác định. Nếu dùng nó làm ứng viên thì mức giảm công so với chính nó và mức bao phủ đều bằng 0.

## Thế giới giả lập và lịch làm việc

- Năm loại nội dung vô hại về đơn mẫu, giờ trực, bảo trì và bản sao kết hợp với 10 tên lấy trong 20 tên. Mỗi họ có 2–4 phiên bản, mã tiền nhiệm, kênh, quyền, thời gian công bố và hiệu lực. Lần đổi đầu ở phút 30–130, công bố sớm 10 phút, đúng giờ hoặc trễ 10 phút với xác suất 1/4, 1/2, 1/4. Mỗi họ có xác suất 12% xuất hiện thêm một ấn bản cạnh tranh 30 phút. Đồng thời hai ấn bản phù hợp được coi là xung đột kể cả khi tình cờ trùng số liệu. Mẫu updates đổi thêm đúng 10 họ, bản mới công bố ở 180 hoặc 190. Quyền xem chung có xác suất 4/6, còn lại chia đều A và B. Kênh chung có xác suất 3/5, còn lại chia đều quầy và kiosk.
- Câu chuẩn, gần nghĩa, viết tắt và tiếng lóng lần lượt chiếm xác suất 40%, 22%, 27%, 11%. Ghi đè 5% bằng chủ đề ngoài danh mục. Sự kiện trước lúc đến 0–35 phút. Xác suất thiếu t, kênh hoặc cả hai cộng lại là 12%, tăng thành 35% ở surge. Giả định luôn nhận đủ dữ kiện 20 phút sau khi hỏi, tính lại một lượt tra cứu. Mỗi yêu cầu có nhóm truy cập riêng, xác suất đổi nhóm ở phút 210 là 20%. Không chuyển giao quyền của người kiểm cho người hỏi.
- Nhận yêu cầu ở [0,360), hạn bằng giờ đến cộng 15, 30 hoặc 60 phút đồng khả năng. Sáu chuyên viên gồm ba cặp kỹ năng, một người kiểm. Mỗi người nghỉ [165,180) mỗi 360 phút. Tạm dừng việc đang làm trong giờ nghỉ. Hết ca chuyển tất cả việc dở và việc đang chờ bổ sung sang ca kế, cùng lịch nghỉ, không thêm khách mới. Không dồn phần chưa làm vào số 0. Việc đã sẵn sàng xếp theo hạn tăng trong từng nhóm kỹ năng, hòa theo thời điểm sẵn sàng rồi số yêu cầu, người rảnh có mã nhỏ hơn đi trước. Không cắt ngang để nhường việc khác.
- Mỗi lượt tra cứu ban đầu hoặc sau bổ sung tốn 1 phút chuyên viên. Việc chuyển người thêm 4 phút kiểm. Nếu không thấy trong ba tiêu đề, thêm 8 phút chuyên viên rà danh mục. Một trích dẫn sai là một sự cố và phát sinh 8 phút chuyên viên làm lại. Bộ chấm giả định phát hiện sai ngay sau khi hiện đoạn. Không xóa sự cố khi đã sửa. Các thời lượng này nhân đôi với câu phức tạp, xác suất 40% ở viết tắt/tiếng lóng, 20% ở câu khác. Bộ phân công không biết độ dài trước lúc cấp việc. Chạy thêm review2 tăng riêng công kiểm lên 8 và repair2 tăng riêng công sửa sai lên 16 trước hệ số khó. Nếu ca không có sửa sai, thay thời lượng không sử dụng không thể đổi lịch, dùng lại đúng bản ghi ca. Chỉ base dùng cho kiểm định chính.

## Đo lường và cách dừng

[Bộ kiểm](audit.py) quét sổ gốc tách khỏi chỉ mục, không gọi hàm tìm kiếm. Kiểm từng cặp mã và nguyên văn đoạn, hành động hỏi, từ chối, ba tiêu đề có quyền, hạn, kỹ năng, giờ nghỉ và công từ nhật ký đã chuyển qua JSON. Với câu đủ thông tin, nếu có đúng một bản thích hợp phải trích đúng bản đó, nếu không phải giữ lại vì chưa đủ căn cứ. Chuyển người là thao tác nội bộ. Mốc hợp lệ đầu là lần đầu người hỏi nhận đúng yêu cầu bổ sung, trích dẫn hoặc kết luận thiếu căn cứ. Mốc kết thúc là khi đã có một trong hai kết quả sau cùng, không dừng ở câu hỏi bổ sung.

- Mẫu số chung là toàn bộ 120 yêu cầu mỗi ca. Công gồm tất cả các lượt đến khi xong kể cả công sau phút 360, không cộng thời gian chờ. Ghi riêng số yêu cầu chưa xong và số phút thực hiện sau mốc 360. Tỷ lệ giảm là 1 − tổng công ứng viên / tổng công đối chứng trong cùng chế độ. Mẫu số bằng 0 thì dừng.
- Mẫu số bao phủ cố định tại lúc đến, gồm câu đủ dữ kiện có đúng một nguồn hợp lệ khi ấy. Chỉ tính tử số nếu tự động trích đúng ngay không qua người. Báo riêng tỷ lệ đúng đầu tiên kể cả người, số câu mất hoặc mới có nguồn sau khi chờ, số chuyển kiểm và số sai trên tất cả lần gợi ý tự động, kể cả sau bổ sung. Không có gợi ý thì độ chính xác tự động là null. Ứng viên cần bao phủ ít nhất 50% trong từng chế độ. Điều kiện không trích sai áp dụng như nhau cho hai bên.
- Chờ tính bằng phút lịch đến hành động hợp lệ đầu và đến lúc xong. Ghi cực đại và phân vị 95 theo phần tử thứ ⌈0,95 n⌉ sau sắp tăng trên toàn bộ lượt của nhóm. Nhóm viết tắt có thể giao hai nhóm thiếu và đủ dữ kiện. Mỗi nhóm và mẫu số bao phủ cần ít nhất 600 lượt mỗi chế độ. Không được tăng phân vị 95 quan sát quá 5 phút ở bất kỳ nhóm hoặc đồng hồ nào.
- Lấy mẫu lại 20.000 lần theo **cặp ca** với 600 chỉ số có hoàn lại. NumPy default_rng, hạt 298000, 298001, 298002 cho ba chế độ theo thứ tự bảng. Giữ toàn bộ yêu cầu của ca bằng trọng số trên bảng tần suất tích lũy, tính lại phân vị từng lần. Nội suy tuyến tính cho cận dưới 0,5% của mức giảm công và cận trên 99,5% của chênh phân vị chờ. Cận chờ để tham khảo. Cận dưới công phải vượt 5% ở cả ba chế độ. Đặt vùng chưa đủ bằng chứng tới hết 5,1% để tránh kết luận sát ranh giới.
- Một lần trích sai ở bất kỳ bên chính nào đủ để dừng, kể cả sau khi sửa. Gộp theo ca có sự cố ở ít nhất một bên. Nếu đối chứng sai, không kết luận tiết kiệm và không đổi đối chứng. Khi không thấy sự cố trong 600 ca độc lập cùng chế độ, cận trên một phía 99,5% của xác suất **ca** có sự cố là 1 − 0,005^(1/600). Ba so sánh công và ba cổng sự cố là chính, cận bootstrap chỉ xấp xỉ. Vượt mọi cổng chỉ đủ đề nghị kiểm tra độc lập tiếp theo trên dữ liệu giả.

Tải 120 yêu cầu, báo lỗi tức thời, độ tin cậy từ điển, thời lượng, giờ bổ sung và năng lực tra toàn danh mục đều là giả định. Không ngoại suy phút công thành nhân sự hoặc tiền tiết kiệm. Áp dụng lại bộ từ vựng không kiểm tra khả năng hiểu chủ đề ngoài ngữ pháp đã đặt.
