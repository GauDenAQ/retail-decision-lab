# C · Cần bao nhiêu thời gian để đọc được tài liệu mới?

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

## Câu hỏi và dữ liệu

Trong [lần kiểm thứ hạng](rank_evidence.json), ở thời lượng cơ sở, 347 lần trích của rerank chỉ có nguồn hoặc quyền sau lúc bắt đầu công đoạn. Có 79 lần vừa đủ điều kiện ở đúng phút trả lời. Chúng hợp lệ theo đồng hồ cuối lượt của [giao thức gốc](PROTOCOL.md). Lần này yêu cầu nguồn khả dụng suốt lượt đọc và tính công nếu phải đọc lại. Không sửa kết quả đã công bố, không dùng lại ca cũ để ước lượng chênh lệch.

Giữ nguyên bộ sinh, hai cách **rerank 80** và **manual3**, thời lượng cơ sở, 120 câu mỗi ca. Mỗi ca chạy hai lần cho mỗi cách trên cùng dữ liệu, một lần theo quy tắc cũ, một lần theo quy tắc liên tục. Các hạt phát triển 291000–291119 đã dùng để kiểm mã. Chỉ mở các hạt dưới đây sau khi lưu mốc mã và giao thức.

| Chế độ | Hạt, lấy cả hai đầu | Số ca |
|---|---|---:|
| steady, nhận đều | 310000–310239 | 240 |
| updates, đổi thêm 10 họ ở phút 180 | 310240–310479 | 240 |
| surge, dồn 48 câu trong 30 phút | 310480–310719 | 240 |

## Quy tắc liên tục

Ký hiệu t là phút sự kiện được hỏi, a là lúc người xử lý bắt đầu công đoạn hiện tại, s là lúc xong công đoạn. Văn bản phải đúng kênh, đúng đoạn theo loại ngày và có hiệu lực tại t theo khoảng nửa kín. Kiểm quyền của người hỏi và thời điểm công bố từ a đến hết s. Không thay t bằng a hoặc s. Giữ lịch nghỉ, công việc dở sang ca sau, thời điểm bổ sung và nhóm quyền như bài gốc. Loại ngày luôn có trong bộ sinh.

- Tại a chỉ xét tài liệu đã công bố, đủ quyền và phù hợp. Mọi mốc công bố và mốc đổi nhóm ở phút 210 trong (a, s] đều được đối chiếu, kể cả giữa giờ nghỉ. Việc đối chiếu các mốc đã qua thực hiện khi kết thúc, không sử dụng thông tin của phút sau s. Nếu chưa thể trích thì theo đúng luồng hỏi bổ sung, chuyển kiểm, rà danh mục hoặc kết luận chưa đủ căn cứ. Không chủ động đợi đến giờ đổi quyền hay công bố.
- Không hiện đoạn trích trong khi đọc. Nếu quyết định hoặc mã nguồn thay đổi ở bất kỳ mốc nào, hủy kết quả đang đọc. Khi người kiểm đọc ba tiêu đề, thay đổi danh sách hoặc thứ tự cũng hủy lượt. Khi rà toàn danh mục, rút quyền với bất kỳ mục đã mở lúc a cũng hủy lượt. Bổ sung mục không liên quan mà không đổi quyết định hay danh sách cần đọc không buộc làm lại. Việc chuyển kiểm ban đầu của manual3 không đọc nội dung.
- Ở lượt hủy, chặn trích dẫn và ghi mốc thay đổi đầu tiên. Giữ nguyên thời lượng đã bố trí cho công đoạn đó, không rút việc khỏi lịch sớm. Tại s đưa lại **cùng công đoạn** vào hàng đợi với hạn ban đầu và thời điểm sẵn sàng mới bằng s. Có thể bị việc khác vượt lên. Lượt sau tính đủ 1, 4 hoặc 8 phút theo công đoạn, nhân hệ số khó như cũ. Thử lại bao nhiêu lần tùy số thay đổi thật trong khi đọc. Nội dung bị rút quyền không được dùng để trả lời.
- Lưu ý về mô phỏng. Việc đọc là một khối thời gian. Mã kiểm các mốc thay đổi và chỉ trả kết quả nếu hợp lệ suốt khối. Không mô phỏng thao tác đóng cửa sổ thật hay khả năng người dùng ghi nhớ nội dung cũ.

## Đối chiếu và thước đo

[Chương trình](read_window.py) phát lại cách cũ bằng bộ giải và kiểm toán ban đầu. Lịch mới được chuyển qua JSON rồi dựng lại bằng sổ đáp án và [chỉ mục tiêu đề độc lập](inspection.py). Đối chiếu từng lượt với mọi mốc thay đổi, quyền, tiêu đề, nguồn, đoạn, ca, kỹ năng, thứ tự theo hạn, thời lượng và cả các lần bị hủy. Dừng nếu có sai khác, mất câu hoặc trích mà chưa đủ thời gian đọc. [Kiểm thử](check_window.py) gồm cấp hoặc rút quyền ngay khi hết lượt, công bố trong giờ nghỉ, đổi ca, không chờ tài liệu tương lai, chặn trả lời tức thời và không cho chen hàng.

Đếm phút lao động đến kết quả cuối, công sau phút 360, câu trễ hạn, câu còn tồn, trích dẫn và trích đúng hạn. Báo riêng số yêu cầu mất hoặc có thêm trích dẫn, kể cả loại đúng hạn, khi đổi đồng hồ cho cùng một cách. Chờ đến kết quả cuối tính theo phút lịch, lấy phân vị 95 theo phần tử thứ ⌈0,95 n⌉ khi xếp tăng. Lưu số lượt bị hủy, phút của các lượt hủy và số lần phải chặn một trích dẫn ban đầu do mất quyền. Phút hủy và thay đổi tổng công có thể khác nhau vì xếp hàng lại làm đổi kết quả cuối và các bước sau. Thay đổi mốc đọc có thể làm chuyển từ trích dẫn sang thông báo thiếu căn cứ hoặc ngược lại.

So mức giảm công của rerank bằng 1 trừ tỷ số tổng phút rerank trên tổng phút manual3 trên cùng chế độ, cùng đồng hồ. Báo riêng từng chế độ. Đây là thí nghiệm mô tả, không kiểm định lại các ngưỡng của vòng đầu và không suy rộng sang vận hành thật. Không loại hoặc thay ca. Mỗi ca lưu dấu vết bằng mã kiểm dữ liệu, mã kiểm nhật ký, các chỉ tiêu, thời gian chờ và ví dụ thay đổi. Phát lại toàn bộ từ hạt bằng lệnh dưới đây sau khi có kết quả.

~~~sh
python -m pytest -q improvements/knowledge/check_window.py
python -m improvements.knowledge.read_window trace --seed 291001 --mode steady --ticket 35
python -m improvements.knowledge.read_window run --out .cache/read-new
python -m improvements.knowledge.read_window verify --full
~~~
