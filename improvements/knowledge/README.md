# O32 · Khi nào nên dừng ở kết quả tìm kiếm đầu tiên?

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Một người hỏi lịch trực cuối tuần của điểm Mây Lam. Bản mới có hiệu lực từ phút 180 nhưng đến phút 190 mới công bố. Với sự kiện ở phút 185, trả lời ở phút 186 phải chuyển kiểm. Đến phút 191, nhóm A mới được trích **M2, cuối tuần trực lúc 11h**. Nhóm B vẫn không được đọc bản này. Nếu hỏi về phút 179 thì phải quay lại M1.

**[Kiểm thêm thời gian đọc](READ_WINDOW.md).** 720 ca khác yêu cầu nguồn khả dụng suốt lượt. Xếp lại cần 442 lượt đọc lại, tốn 3.670 phút. Mức giảm công so với chuyển người kiểm theo cùng điều kiện là 31,34–31,72%. Chỉ so trên các ca đã sinh. Dùng kết quả này khi cần tính đủ công đọc lại.

**Quyết định sau hai vòng.** Mức giảm công 31,94–32,33% chỉ đúng khi so với chuyển mọi câu cho người kiểm. Tra thẳng từ điển cho cùng gợi ý tự động ở cùng thời điểm. Chưa có căn cứ cho rằng BM25 tạo ra mức tiết kiệm này. Cũng chưa đủ điều kiện thay cả quy trình bằng tra thẳng vì một số yêu cầu riêng lẻ bị thiệt.

Từ gốc kho mã với [môi trường đã khóa](../../requirements.lock), mở sáu tình huống hoặc tra một câu trong danh mục mẫu. Chương trình chạy cục bộ và chỉ in kết quả.

~~~sh
python -m improvements.knowledge demo
python -m improvements.knowledge ask "ght mây lam" --event 185 --now 191 --channel quầy --group A --weekend
python -m improvements.knowledge trace --seed 291000 --method bm25 --ticket 4
python -m improvements.knowledge trace --seed 291000 --method rerank --ticket 4
~~~

Thử thay A bằng B, bỏ kênh, đổi phút trả lời thành 186, hoặc hỏi **ght hoa tím** để gặp hai văn bản cùng hiệu lực. Lệnh ask minh họa quyết định tức thời, lệnh trace phát lại cả ca trước khi in một yêu cầu. Tham số --weekend chọn cuối tuần, mặc định ngày thường. Tên sản phẩm và các cụm từ trong ví dụ chỉ thuộc ngữ pháp thử nghiệm.

## Bài toán giao cho kỹ sư

Tại thời điểm s, chỉ được xem văn bản có đúng quyền và đã công bố. Hiệu lực phải tính tại thời điểm sự kiện t. Mỗi yêu cầu cần hành động đầu tiên hợp lệ và kết quả cuối. Có thể hỏi thêm hoặc chuyển người. Một lần trích sai cũng phải dừng dù sau đó đã sửa đúng. Xếp công việc theo hạn và kỹ năng. Đếm cả công và chờ đến lúc kết thúc, kể cả khi vượt ca. Hãy tìm cách giảm tổng công, kiểm tỷ lệ tự trả lời đúng trên toàn bộ câu có thể trả lời và so chờ riêng ở nhóm viết tắt, thiếu hoặc đủ dữ kiện.

Nguồn là [đề cương C](../../atlas/VIETINBANK.md) và [phản ví dụ về điều kiện áp dụng](../../atlas/REVIEW.md). [Giao thức vòng đầu](PROTOCOL.md) quy định hạt, mẫu số, giới hạn và các phép thử [trước khi mở bộ xác nhận](https://github.com/GauDenAQ/retail-decision-lab/commit/633686de85e95c729a21668a3cdb56acb8f30002).

## Kết quả so với kiểm tay

Qua 120 ca phát triển, chọn đối chứng **manual3**. Người kiểm đối chiếu tối đa ba tiêu đề được phép xem trước khi chọn một đoạn. Ứng viên **rerank** nhận diện chủ đề theo từ điển sau lọc bắt buộc và chuyển kiểm khi điểm dưới 80. Không dùng mô hình sinh văn bản.

Mỗi hàng dưới đây có 600 ca mới, 72.000 yêu cầu. [Bảng kết quả đầy đủ](evidence/summary.json) gồm cả phương án bị loại và độ nhạy. Công là phút của chuyên viên và người kiểm trên một yêu cầu đến. Cận dưới xấp xỉ lấy từ 20.000 mẫu ghép theo ca.

| Chế độ | Công kiểm tay → ứng viên | Giảm công | Cận dưới 99,5% | Tự trích đúng ngay / có thể trả lời lúc đến | Chuyển kiểm |
|---|---:|---:|---:|---:|---:|
| Thông thường | 11,07 → 7,49 | 32,33% | 31,80% | 35.545 / 39.987 | 31.570 |
| Đổi 10/50 tài liệu | 11,08 → 7,51 | 32,26% | 31,75% | 35.530 / 39.915 | 31.608 |
| Dồn 48 câu | 11,35 → 7,72 | 31,94% | 31,44% | 26.232 / 29.489 | 31.492 |

Không ghi nhận lần trích sai nào trong cặp chính. Với 0/600 ca ở mỗi chế độ, cận trên một phía 99,5% cho xác suất **một ca có sự cố** là 0,879% nếu các ca độc lập và cùng phân phối. Phạm vi kết luận chỉ tới việc đề nghị kiểm thêm trên dữ liệu giả. Cách đọc ba mẫu số như sau.

- **Bao phủ ngay** của ứng viên đạt 88,89%, 89,01%, 88,96% theo thứ tự ba hàng. Tính cả người kiểm, số trả lời đúng ngay trên cùng mẫu số lần lượt là 39.969, 39.892, 29.442. Có 18, 23 và 47 câu ban đầu đủ nguồn nhưng cuối cùng thiếu căn cứ do điều kiện truy cập thay đổi.
- **Sai trên số gợi ý tự động**, tính cả sau bổ sung, là 0/40.430, 0/40.392 và 0/40.508. Với manual3, độ chính xác có điều kiện chưa xác định do không có gợi ý tự động. Nếu chỉ lấy kết quả BM25 đứng đầu thì sai 44.043/71.558, 44.157/71.503 và 43.890/71.393. Mọi lần sai đều được ghi lại trước khi sửa.
- **Tồn qua ca** của ứng viên là 2.664, 2.730, 3.944 yêu cầu, gồm 26.836, 27.067 và 41.125 phút công sau mốc 360. Không cộng thời gian nghỉ và thời gian chờ trả lời vào công.

### Chờ ở phân vị 95, tính bằng phút lịch

| Chế độ | Viết tắt, đến khi xong | Thiếu dữ kiện, đến khi hỏi | Thiếu dữ kiện, đến khi xong | Đủ dữ kiện, đến khi xong |
|---|---:|---:|---:|---:|
| Thông thường | 296 → 50 | 6 → 8 | 297 → 59 | 296 → 48 |
| Thay tài liệu | 298 → 49 | 5 → 8 | 299 → 60 | 297 → 47 |
| Dồn câu | 333 → 110 | 19 → 22 | 332 → 117 | 332 → 114 |

**Có đánh đổi.** Câu thiếu dữ kiện phải chờ thêm 2–3 phút mới được hỏi. Mức tăng này nằm trong giới hạn 5 phút đã chốt. Khi dồn câu, vẫn có trường hợp mất 200 phút mới giải quyết xong. Nếu gấp đôi thời lượng kiểm thủ công, mức giảm công là 39,46–39,89%. Gấp đôi thời lượng sửa không đổi kết quả của cặp chính vì hai bên không có gợi ý sai trong mẫu.

**Cần kiểm tra phần nào thật sự có ích.** Nếu chỉ kiểm ngưỡng trên kết quả BM25 đầu tiên, giữ mọi bước khác, ứng viên giảm thêm 19,49–19,84% công so với cách đó. Phép so này chưa tách được tác dụng của từ điển và việc xếp hạng từ khóa.

## Vòng bổ sung · Bỏ hẳn BM25 có lợi hơn không?

[Giao thức bổ sung](DICTIONARY_PROTOCOL.md) đã [khóa riêng](https://github.com/GauDenAQ/retail-decision-lab/commit/399ec6de8099dd9fb0c53d312659cb073da56921) sau khi biết kết quả vòng đầu. Trên 1.800 ca mới, cùng 216.000 yêu cầu cho bốn cách, tra thẳng dict3 **trùng từng hành động, mã và đoạn tự động** khi dùng đúng dữ kiện tại từng lượt tra của rerank. Lý do là trong bộ sinh, tên sản phẩm luôn có mặt trong tiêu đề. Khớp chính xác theo từ điển đủ để tìm ra nó.

Khi bỏ BM25 cả ở bước người kiểm, lịch làm việc thay đổi. [Kết quả bổ sung](dictionary/summary.json) ghi riêng từng chế độ. So với rerank, dict3 giảm công lần lượt 1,94%, 1,82% và 1,86%. Cận dưới chỉ 1,76%, 1,66% và 1,69%, thấp hơn ngưỡng 5,1%. Giữ nguyên quyết định ban đầu và không chọn lại phương án sau khi biết kết quả.

| Cách tra | Trích dẫn hợp lệ cuối | Mất / thêm so với rerank | Đã trả đúng bản tại hạn | Mất / thêm tại hạn |
|---|---:|---:|---:|---:|
| rerank, mốc so | 137.056 | — | 119.793 | — |
| dict3, ba cách gọi | 137.067 | 1 / 12 | 120.403 | 10 / 620 |
| dict4, thêm tiếng lóng | 137.074 | 105 / 123 | 124.173 | 262 / 4.642 |
| dict_stop, dừng sớm | 136.224 | 953 / 121 | 123.551 | 303 / 4.061 |

Bảng cộng số lượt của ba chế độ để tìm trường hợp bất lợi. Khi chấm tại hạn, 16.348 câu chưa có đủ dữ kiện chung giữa các cách. Có 126.112 câu có nguồn hợp lệ tại hạn, làm mẫu số chung cho cột thứ tư. Một câu đã được trả lời đúng sớm hơn vẫn có thể không khớp với nguồn được phép lúc đến hạn. Hai cột mất và thêm so từng yêu cầu, không bù trừ giữa các câu.

**Hai phản ví dụ.** Ở ca thường 295488, câu 45 hạn phút 241. Cùng đoạn đúng, rerank trả lúc 238 còn dict3 trả lúc 242. Trong ca thay tài liệu 291040 ở phần phát triển, câu 78 đến lúc 208. Nhóm B chưa được phép trích khi kết thúc lượt tra lúc 209. Dict_stop dừng đúng lúc đó. Đến lượt người kiểm kết thúc ở phút 213, nhóm đã đổi thành A và có thể trích. Không được dùng quyền tương lai để trích ở phút 209.

**Các nhánh thăm dò.** Dict4 giảm 6,87–7,15% công, dict_stop giảm 56,09–58,26%. Cả hai đều mất trích dẫn ở một số yêu cầu. Không có lần trích sai theo điều kiện cuối lượt trong cả bốn cách. Số lần phải xem lại do đáp án hợp lệ ở cuối lượt chưa có lúc bắt đầu lần lượt là 351, 369, 400 và 93 theo thứ tự bảng. [Bộ đo từng câu](challenge.py) lưu các chỉ số bị ảnh hưởng ở [ca thường](dictionary/steady.jsonl.gz), [ca thay tài liệu](dictionary/updates.jsonl.gz) và [ca dồn câu](dictionary/surge.jsonl.gz).

## Một câu sai dù đoạn trích có quyền hợp lệ

Ở hạt 291000, yêu cầu 4 đến phút 359 hỏi “vé phụ tới đâu hoa xanh”. Mục cần tìm là trạng thái **bản sao**. BM25 cho trạng thái **đơn** V205 ở phút 360. Sau 8 phút sửa mới có câu đúng B739. Ứng viên nhận thấy cụm từ lạ, chuyển kiểm, rồi phải tra toàn danh mục vì không có tiêu đề đúng trong ba kết quả. Đến phút 372 mới trích được B739. Ứng viên ở đây chậm hơn cách đã để lộ thông tin sai.

Yêu cầu 1 cùng ca minh họa hai đồng hồ. Khách đến lúc 317, được hỏi bổ sung lúc 319, trả lời lúc 339. Kết luận thiếu căn cứ đến lúc 365. Chờ lần đầu là 2 phút, chờ xong là 48 phút. Cả hai đều tính vào báo cáo riêng.

## Hai điểm được phát hiện khi phản biện

**Kiểm đủ quyền vẫn có thể bỏ lọt việc tráo tiêu đề.** Khi tách riêng yêu cầu 15 của ca 291000, thay tiêu đề thứ ba bằng một tiêu đề hợp quyền nằm ngoài ba kết quả đầu sẽ làm công giảm từ 26 xuống 10 phút. Bộ chấm gốc chấp nhận vì chỉ kiểm quyền, số tiêu đề và đoạn cuối. [Bộ kiểm thứ tự riêng](inspection.py) đã bác bản sửa này. [Lượt đối chiếu](check_rank.py) phát lại 21.600 lịch của bốn cách ở ba cấu hình, kiểm 4.077.737 vị trí tiêu đề trong 1.359.375 lượt kiểm tay. Tất cả khớp với [hồ sơ đã lưu](rank_evidence.json). Đây là kiểm riêng trong cùng dự án.

**Thời điểm được đọc có thể muộn hơn thời điểm bắt đầu làm.** Ở thời lượng cơ sở, trong 137.356 trích dẫn đúng của rerank, có 347 đoạn chỉ được phép đọc sau khi đã bắt đầu lượt cuối. Trong đó 291 do đổi quyền và 56 do công bố. Có 79 đoạn mới đọc được đúng phút kết thúc. Với manual3, các con số tương ứng là 131 và 16 trên 136.599 trích dẫn. Ví dụ, hạt 292013 yêu cầu 72 bắt đầu ở phút 209, chỉ có quyền ở phút 210 và hệ thống đã ghi trả lời lúc 210. Đoạn này đúng theo điều kiện tại s. Chưa thể coi người xử lý đã có đủ thời gian đọc. Các mức tiết kiệm ở trên chưa tính công đọc lại.

## Tái tạo và kiểm tra

~~~sh
python -m pytest -q improvements/knowledge/check.py improvements/knowledge/check_dictionary.py improvements/knowledge/check_rank.py
python -m improvements.knowledge develop
python -m improvements.knowledge verify
python -m improvements.knowledge verify --full
python -m improvements.knowledge.check_rank
python -m improvements.knowledge confirm --out .cache/knowledge-new
python -m improvements.knowledge trace --mode updates --seed 293000 --ticket 1 --out .cache/knowledge-example.json
python -m improvements.knowledge.challenge trace --seed 291040 --mode updates --method dict_stop --ticket 78
python -m improvements.knowledge.challenge verify --full
python -m improvements.knowledge.challenge run --out .cache/knowledge-dictionary-new
~~~

Dùng thư mục và tên tệp mới khi chạy lại. Môi trường chuẩn là Python 3.10.7, đặt OMP_NUM_THREADS, OPENBLAS_NUM_THREADS và MKL_NUM_THREADS bằng 1. Trên Windows có thể thay python bằng .venv/Scripts/python.exe.

- [Bộ sinh](world.py) tách sổ đáp án khỏi chỉ mục. [Bộ tra](search.py) nhận câu hỏi hiện thời. [Lịch](schedule.py) cấp việc trước khi nhận thời lượng. [Bộ kiểm](audit.py) dùng JSON sau tuần tự hóa và quét sổ nguồn độc lập với xếp hạng. [Bộ đo](stats.py) khôi phục đủ dòng của từng ca khi lấy mẫu lại.
- [Mã chạy](study.py) lưu [ca thường](evidence/steady.jsonl.gz), [đổi phiên bản](evidence/updates.jsonl.gz) và [dồn việc](evidence/surge.jsonl.gz). Mỗi dòng sau giải nén có hạt, chế độ, mã băm dữ liệu và kết quả của từng cách ở ba mức thời lượng. Mỗi kết quả gồm tổng công theo loại việc, số lượt, hai dãy chờ ở từng nhóm, chỉ số yêu cầu có lỗi và mã băm lịch chi tiết. Dùng trace với cùng hạt, chế độ, phương án và mức thời lượng để lấy lại toàn bộ dữ liệu và từng dòng lịch.
- Dòng lịch theo thứ tự gồm số yêu cầu từ 0, loại việc, phút sẵn sàng, mã người, phút bắt đầu và kết thúc, hành động, mã tài liệu, nguyên văn đoạn, lý do và các mã tiêu đề người kiểm đã xem. verify tính lại tổng và phân vị từ bằng chứng. Thêm --full để dựng và so từng ca.
- BM25 quét D tiêu đề theo từng từ hỏi rồi sắp H kết quả, chi phí xấp xỉ O(D × số từ hỏi + H log H) với tiêu đề ngắn cố định. Tra thẳng quét D tiêu đề. Hàng đợi theo hạn dùng đống nhị phân. Đây là lịch khả thi, chưa có chứng minh lịch tối ưu.

**Tự kiểm một giả định.** Chạy lại yêu cầu 78 bằng rerank rồi đổi thành dict_stop. Xác định ai có quyền lúc bắt đầu, lúc trả lời và lúc đến hạn. Nếu muốn chuyển sang yêu cầu đọc lại, chỉ tính một đoạn đã đọc khi nó còn được phép suốt lượt. Nếu có thay đổi, hủy bản đang đọc, lọc lại rồi xếp một lượt mới có tính đủ công. So sánh lại việc trễ hạn và thời gian chờ của các câu khác trước khi tuyên bố cải thiện.

**Giới hạn.** Bộ sinh luôn có loại ngày. Lúc thiếu thông tin chỉ mô phỏng bổ sung kênh và thời điểm. Không dùng trình lập lịch hiện tại cho một câu còn thiếu loại ngày. Công kiểm, chất lượng từ điển, việc người kiểm phát hiện hết lỗi và việc mọi yêu cầu bổ sung đều được trả lời sau 20 phút là giả định. Chưa có phép đo thời gian đọc thực tế hoặc thẩm định bên ngoài. Một hệ thống thật còn cần đối chiếu phân quyền, quản trị phiên bản, nhật ký không tiết lộ tài liệu và cơ chế dừng, quay lại kiểm thủ công nếu xảy ra sự cố.
