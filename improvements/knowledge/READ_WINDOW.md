# C · Chỉ được trích khi có thể đọc trọn lượt

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Yêu cầu đủ quyền và nguồn suốt lượt đọc loại bỏ tình huống trích ngay khi vừa có nguồn.** Với rerank, số lần nguồn mới khả dụng trong công đoạn trích giảm từ 144 xuống 0. Đổi lại, thêm 3.670 phút công và giảm ròng 55 trích dẫn đúng hạn. Cả hai con số tính trên 86.400 yêu cầu giả lập. Không có cơ sở để coi thời gian chờ không đổi.

[Kiểm tra trước](rank_evidence.json) ghi nhận 347 trường hợp ở rerank trên 1.800 ca cũ. Vòng này dùng **720 ca khác**, mỗi chế độ 240 ca, mỗi ca 120 yêu cầu. [Giao thức](READ_PROTOCOL.md) đã lưu tại [5c6b9e6](https://github.com/GauDenAQ/retail-decision-lab/commit/5c6b9e6c8757508c67a4fda89ebdc2afb8100f3f) trước khi mở mẫu. Từng ca chạy hai cách tra, mỗi cách chạy với quy tắc cũ và mới trên cùng dữ liệu. Không loại ca nào.

## Cùng việc, khác thời điểm đủ căn cứ

Quy tắc cũ chỉ cần đủ điều kiện lúc trả lời. Quy tắc mới giữ thời điểm sự kiện được hỏi để kiểm hiệu lực văn bản, đồng thời kiểm công bố, kênh và quyền trong suốt lượt đọc. Nếu đổi nguồn, mất quyền hoặc danh sách đang kiểm thay đổi, không hiện trích dẫn. Tính đủ công đã bố trí, rồi xếp lại đúng công đoạn theo hạn cũ. Nếu tài liệu chưa có, hệ thống đi theo luồng kiểm thường lệ, không cố đợi đến khi đủ quyền.

| Kết quả trên cả ba chế độ | rerank cũ | rerank mới | manual3 cũ | manual3 mới |
|---|---:|---:|---:|---:|
| Phút công | 659.679 | 663.349 | 967.343 | 969.559 |
| Trích đúng | 54.510 | 54.511 | 54.229 | 54.229 |
| Trích đúng và kịp hạn | 47.844 | 47.789 | 5.969 | 5.959 |
| Câu hoàn tất trễ, kể cả thông báo thiếu căn cứ | 23.842 | 24.086 | 78.194 | 78.211 |
| Câu chưa xong khi hết ca | 3.817 | 3.864 | 40.201 | 40.289 |
| Trích khi nguồn chỉ khả dụng từ giữa lượt hoặc lúc kết thúc | 144 | 0 | 58 | 0 |
| Trong đó chỉ vừa khả dụng đúng phút kết thúc | 38 | 0 | 8 | 0 |

- **rerank** hủy và xếp lại 442 lượt, tăng 0,56% công. Trong đó 12 lượt phải chặn nguồn dự kiến vì mất quyền đối với chính nguồn đó. Có 69 yêu cầu mất trích dẫn đúng hạn và 14 yêu cầu có thêm trích dẫn đúng hạn.
- **manual3** hủy và xếp lại 246 lượt, tăng 0,23% công. Có 21 lượt phải chặn nguồn dự kiến vì mất quyền. Mất 10 trích dẫn đúng hạn, không có yêu cầu nào được thêm. Công của lượt bị hủy là 2.232 phút nhưng tổng công chỉ tăng 2.216 phút vì thay đổi lịch cũng thay đổi bước xử lý tiếp theo.

Số lượt hủy còn bao gồm thay đổi ba tiêu đề và mất quyền ở mục đã mở khi rà danh mục, kể cả khi cuối cùng không trích. Hai cột số cũ và mới cùng tuân thủ điều kiện theo thời điểm trả lời. Các trường hợp nguồn mới khả dụng trong lúc đọc ở bản cũ phản ánh giả định thời gian chưa đủ chặt, không phải bằng chứng trích sai quyền tại thời điểm trả lời.

## Từng chế độ

Mức giảm công tính bằng 1 trừ tỷ số tổng phút rerank trên tổng phút manual3 dưới cùng quy tắc. Chờ đến kết quả cuối tính cho tất cả câu đến, kể cả câu cần bổ sung và câu xử lý qua ca sau. Mỗi dòng có 28.800 yêu cầu.

| Chế độ | Giảm công cũ → mới | Công tăng thêm rerank / manual3 | Phân vị 95 chờ rerank, phút | Phân vị 95 chờ manual3, phút | Trích đúng hạn rerank cũ → mới |
|---|---:|---:|---:|---:|---:|
| Đều | 31,86% → 31,72% | 1.028 / 844 | 51 → 51 | 296 → 297 | 16.912 → 16.888 |
| Đổi phiên bản | 31,95% → 31,69% | 1.331 / 720 | 51 → 52 | 298 → 299 | 16.926 → 16.908 |
| Dồn việc | 31,60% → 31,34% | 1.311 / 652 | 115 → 116 | 330 → 331 | 14.006 → 13.993 |

Đây là chênh lệch quan sát theo các giả định đã khóa. Không thực hiện kiểm định mới hoặc quy đổi chênh lệch này thành chi phí thực tế. Mốc so sánh là manual3. Vòng này không tách hiệu quả của từ điển khỏi xếp hạng. Việc đọc được mô phỏng theo khối và không kiểm chứng khả năng thu hồi giao diện thực.

## Ba câu có thể phát lại

1. **Hạt 310025, câu 112, nhận đều.** Người kiểm bắt đầu ở phút 125 và nguồn công bố đúng phút 129. Lịch cũ trích lúc 129. Lịch mới tính lại bốn phút và trích lúc 133.
2. **Hạt 310007, câu 106, nhận đều.** Đang tra từ 209 đến 211 thì quyền đổi từ A sang B ở 210. Nguồn ban đầu bị chặn. Sau khi tra lại và chuyển người kiểm, câu kết thúc lúc 238 với thông báo chưa đủ căn cứ.
3. **Hạt 310000, câu 20, nhận đều.** Hạn là 227. Câu 26 cùng kỹ năng phải rà lại danh mục từ 219 đến 235 do bị rút quyền trong lần rà trước. Vì vậy câu 20 vẫn trích đúng nguồn, nhưng từ phút 222 chuyển sang 237. Đây là lý do cần kiểm cả những câu không bị rút quyền.

## Bằng chứng và kiểm lại

[Bảng tổng hợp](window/summary.json) · [Ca đều](window/steady.jsonl.gz) · [Đổi phiên bản](window/updates.jsonl.gz) · [Dồn việc](window/surge.jsonl.gz) · [Chương trình](read_window.py) · [Kiểm thử](check_window.py).

Sổ nén lưu từng ca và mã kiểm nhật ký. Lệnh verify --full dựng lại cả bốn lịch mỗi ca rồi so với bản đã lưu. Lệnh trace hiện từng công đoạn mới. Mỗi dòng lần lượt là mã yêu cầu, công đoạn, phút sẵn sàng, mã người, phút bắt đầu, phút kết thúc, hành động, mã và đoạn đã trích, tiêu đề đã đối chiếu, phút phát hiện thay đổi, mã dự kiến trước và sau đổi. Mã dự kiến chỉ phục vụ kiểm toán nội bộ.

~~~sh
python -m pytest -q improvements/knowledge/check_window.py
python -m improvements.knowledge.read_window verify --full
python -m improvements.knowledge.read_window trace --seed 310025 --mode steady --ticket 112
python -m improvements.knowledge.read_window trace --seed 310007 --mode steady --ticket 106
python -m improvements.knowledge.read_window trace --seed 310000 --mode steady --ticket 20
~~~
