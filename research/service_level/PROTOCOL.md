# RDL-74 · Mức phục vụ tối thiểu trong P13

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Chốt 27/12/2026 trước lần tính đầu tiên trên các hạt mới.** Câu hỏi từ trang 15 của [bản trình bày 2.1](../../reports/adaptive/slides/Adaptive_Brief.pptx) là khi cầu còn 40%, lịch nào giảm chi phí mà vẫn đáp ứng một mức phục vụ tối thiểu, và thay đổi mức nào thì phải đổi lựa chọn? Câu hỏi phụ là máy nào chịu rủi ro khi chỉ kiểm tổng mạng. Không sử dụng dữ liệu vận hành, tuyến đường hay ngưỡng do tổ chức thực cung cấp. Mức phục vụ, phí sửa lịch và xác suất là giả định nghiên cứu.

## Mẫu và thời gian

Rút 182 hạt không hoàn lại từ [2⁴¹, 2⁴²) qua nguồn ngẫu nhiên hệ điều hành. Chia trước 32 hạt phát triển và 150 hạt đánh giá, lưu [danh sách](cohort.json), SHA-256 UTF-8 chuẩn LF `891e4c696d01857785b0748d78b084adf9db94adc0b726c069ad690a9456686f`. Hai phần rời nhau và rời cả 100 hạt `refill` của [bản 2.1](../../adaptive/pilot-plan.json). Chỉ phát triển và thử trên mẫu đầu hoặc ca nhỏ. Khóa mã, lựa chọn theo quy tắc dưới đây và dấu vân tay trước khi chạy phần sau. Giữ cả kết quả xấu. Nếu có lỗi ảnh hưởng kết luận sau khi mở mẫu đánh giá thì giữ biên bản và không gọi mẫu đó là xác nhận cho thuật toán đã sửa.

Dùng đúng thế giới [pilots/refill](../../pilots/refill/README.md) và cấu hình chuẩn 180 máy giả lập. Từng hạt có 42 ngày lịch sử với dữ liệu thiếu do mô phỏng, sau đó chấm 14 ngày từ 0 tới 13. Cùng hạt dùng chung lịch sử, cú sốc và cùng dãy cầu cho mọi cách trong mỗi tình huống. `shift` là phép thử chính, cầu bằng 40% trong cả kỳ. `base` giữ mức gốc. `reversal` giữ chính xác các số rút tiềm năng của tuần đầu `shift` rồi dùng mức 160% trong tuần cuối. Hai tình huống sau chỉ để kiểm tra sức chịu đựng. Không cộng chúng làm ba quan sát độc lập hay gán xác suất thị trường.

Mỗi máy được ghé tối đa một lần mỗi ngày, không có giới hạn số chuyến riêng từng ngày. Mỗi chuyến nạp đến đích nguyên dương trong sức chứa, không lấy bớt khi tồn cao hơn đích. Mọi lịch được tối đa 604 chuyến trong kỳ, tính cả lượt không nạp thêm bó nào. Với tồn I, đích y (0 nếu không ghé), cầu ẩn D, có A = max(I,y), S = min(D,A), tồn sang ngày tiếp là A − S. Thiếu L = D − S mất ngay. Chỉ bộ chấm biết D,L. Khi S = A, không biết còn thiếu bao nhiêu hay vừa đủ. A = 0 không mang thông tin mới về D.

## Các lịch cùng khả năng sửa

Ba lịch cố định là `periodic` của P13 (chu kỳ gần đều chọn pha, nạp đầy), `baseline` dự báo điểm tối ưu một lần và `reference` nhiều kịch bản cố định. Các lịch thích nghi đều dùng đủ kế hoạch `reference` lúc đầu và khóa chung ngày 0–3. Đầu ngày 4, 7, 10 được sửa phần còn lại. Cửa sổ nhìn lại bắt đầu ngay mốc trước và kết thúc hôm qua. Chỉ nhận lượng A,S, dự báo lịch sử, lịch dự kiến và quỹ chưa dùng. Sau lần sửa, chốt đến ngay trước lần sau, cuối cùng đến hết ngày 13. Không có nhãn tình huống. Lịch `shift` và `reversal` phải trùng hết ngày 9. Phải trả phí cả khi cập nhật mà không đổi chuyến.

| Mã | Chính sách sau mốc 0 |
|---|---|
| `simple` | Đối chứng chính đã có, tỷ số rút làm trơn, tối ưu điểm rồi tăng đích 2 bó trong sức chứa |
| `candidate` | Lịch thích nghi cũ của 2.1, ước lượng Poisson từ dữ liệu bị che, tính trên 128 đường |
| `state` | Như 2.1, chỉ cập nhật tồn và quỹ, giữ hệ số bằng 1 |
| `premium` | Cùng hệ số đã xử lý kiểm duyệt và 128 đường, khi tìm lịch tính mỗi bó thiếu thực 30 thay vì 12 |
| `shield` | Tương tự với 72 thay vì 12 |
| `reserve` | Mức 30, hệ số dùng để lập lịch được nâng lên tối thiểu 0,75 tại mọi mốc sửa để dự phòng cầu bật tăng |

Giữ chi phí hụt tồn cuối 12 mỗi bó khi lập lịch ở cả ba biến thể. Các giá 30, 72 chỉ được dùng khi tìm kế hoạch, không thay biểu phí chấm. Mỗi biến thể dùng quy hoạch động theo đoạn để đề xuất một lịch mỗi máy cho mỗi số lượt, sau đó tính lại chi phí từng đường có tồn chuyển tiếp và thêm lịch chưa làm từ mốc trước. Phân bổ số lượt bằng quy hoạch động chính xác trên tập đề xuất. Không khẳng định tối ưu toàn bộ chính sách thích nghi. Cận biết trước tối đa hóa số bó phục vụ dùng để chẩn đoán, không xếp cạnh lựa chọn khả thi trước quyết định.

## Chi phí, phục vụ và quy tắc chọn

Gọi V là số lượt ghé, H số bó-ngày tồn cuối, U số bó cầu không đáp ứng, G số bó hụt sàn tồn cuối kỳ, J số lần lập lại kế hoạch (3 nếu thích nghi, 0 nếu cố định). Mọi chi phí theo nghìn đồng cho cả kỳ trên toàn mạng. **Chi phí chính** C = 25V + H + 12U + 100J. Phí tổ chức lại một lần là 100 cho cả mạng. Cộng 12G là phép kiểm độ nhạy, báo riêng bốn thành phần và cả điểm gốc P13 bằng số đối của (25V + H + 12U + 12G). Không giảm chi phí bằng cách bỏ các kỳ hụt phục vụ. Báo thêm chi trực tiếp 25V + H + 100J và các mốc thay đổi khi phí sửa từ 0 tới 2.000 mỗi lần, giữ nguyên lịch.

Mỗi kỳ có tỷ lệ F = tổng bó đã phục vụ / tổng bó có nhu cầu. **Điều kiện chính** đặt trước là F ≥ 98% ở ít nhất 90% số kỳ trong tình huống giảm. Mẫu số bằng 0 để trống tỷ lệ, kỳ không có nhu cầu không bị tính là hụt. Dùng tích chéo số nguyên cho bất đẳng thức. Tính xác suất hụt, kỳ vọng (98% − F)⁺ theo điểm phần trăm, trung bình khi hụt, số bó còn phải phục vụ để chạm ngưỡng, P10, mức nhỏ nhất và tỷ lệ gộp toàn mẫu. Từng máy, dùng tỷ lệ riêng trên 14 ngày và đếm ngày thiếu thật. Báo số máy có cầu nhưng tỷ lệ dưới 90%, số máy thiếu ít nhất ba ngày, tỷ lệ trung bình nhóm 10% máy yếu nhất (làm tròn lên số máy) và xác suất có trên 10% máy có cầu dưới ngưỡng 90% dù mạng đạt 98%. Máy không phát sinh cầu bị loại khỏi tỷ lệ riêng. Máy ở các hạt khác nhau không có cùng danh tính.

**Lựa chọn phát triển.** Xét ba biến thể mới trên đúng 32 kỳ `shift`. Chọn biến thể rẻ nhất theo trung bình C nếu đạt 98% ở ít nhất 95% kỳ phát triển. Nếu không có, ưu tiên số kỳ hụt ít nhất, rồi bình quân hụt thấp nhất, rồi C. Hòa thì ưu tiên `premium`, `shield`, `reserve` theo thứ tự đó. Không học lại hệ số nào khác. Lịch đã chọn được giữ nguyên trong hai kiểm tra sức chịu đựng. Mọi kết quả phát triển chỉ dùng mô tả và chọn chính sách.

**Đánh giá sau khóa.** Đơn vị độc lập xấp xỉ là hạt, 150 kỳ mỗi tình huống. Lấy k lớn nhất sao cho P(Binomial(150,0,10) ≤ k) ≤ 0,05 / 27, với 27 cặp lịch và tình huống. Mỗi lịch đạt chứng cứ mức phục vụ b nếu có không quá k kỳ F < b. Mức cao nhất đạt tiêu chí này là F nhỏ thứ k+1 của nó. Đây là cận dung sai một phía cho độ bao phủ 90%, có điều chỉnh Bonferroni trên 27 cặp. Cùng một cận đó dùng cho mọi ngưỡng b, kể cả khi có hòa. Báo thêm tỷ lệ đạt mẫu và cận dưới nhị thức chính xác một phía tại 98%. Nếu không có lịch đạt, ghi rõ. Không gán lỗi ràng buộc cứng cho thiếu cầu hoặc hụt sàn cuối kỳ.

Trong `shift` so lịch đã chọn với `simple` trước tiên. Nếu chỉ một lịch đạt chứng cứ, ưu tiên lịch đó vì mức phục vụ. Nếu cả hai cùng đạt, chỉ kết luận rẻ hơn khi khoảng t 95% của trung bình hiệu ghép C(`simple`) − C(đã chọn) không chứa 0 và dương. Nếu hai lịch đều không đạt, không chọn. Luôn báo chênh lệch, SD mẫu, khoảng t, số thắng hòa thua, kể cả khi không đạt điều kiện. Chi phí so tất cả **các kỳ**, kể cả kỳ thiếu. Kết quả giữa chín lịch, điểm đổi lựa chọn khi quét mức b theo các cận trên, ảnh hưởng của phí sửa và phạt cuối, mốc phục vụ ở các máy riêng và các ca cụ thể chỉ mang tính mô tả. Không dùng các kết quả đó để thay biến thể đã khóa.

## Kiểm toán và bàn giao

Chạy lại sổ độc lập, tái tạo đường cầu, dấu kế hoạch đầu, cửa sổ quan sát và lịch chốt. Kiểm dữ liệu sau mốc không làm đổi quá khứ, cầu khác nhưng quan sát giống không được làm đổi kế hoạch, giữ cùng quỹ, bắt sửa chi phí hoặc nhãn, so với lịch cũ, kiểm hết một số bài nhỏ cho thuật toán phân bổ và cận biết trước. Cận phục vụ xét cả trường hợp được chọn ngay từ ngày 0 lẫn bị khóa bốn ngày chung. Lưu theo hạt, tình huống, phương pháp, tổng hợp mức phục vụ, lệnh tái lập và số đo một luồng. Phân biệt việc kiểm khả thi, tính đúng chi phí và việc phát lại toàn bộ bộ giải.

