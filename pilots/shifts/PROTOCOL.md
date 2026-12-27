# RDL-40 · Giao thức trước đo phát triển · bản 1

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

## Câu hỏi và mẫu

Khi số hồ sơ đầu ngày tăng mạnh, điều chuyển cả tổ ngay có đáng giá nếu tín hiệu có thể biến mất? So sánh chính là candidate trừ reference trên base, kèm từng tương phản trên shift và reversal. Không thay thước đo hoặc chọn lại đối chứng sau khi mở kết quả. Chỉ dùng 30 hạt phát triển 4301–4330, mỗi hạt ghép ba kịch bản. Một đơn vị độc lập là một hạt, không gộp thành 90 ngày độc lập. Các ca nhỏ dựng tay.

- Giữ P09 chuẩn, 750 hồ sơ, 68 người gồm chuyên môn 0, 1, 2 và đa kỹ năng 3. Cùng hạt có cùng kỹ năng, thời lượng, hạn danh nghĩa, cờ sửa và lịch ban đầu. Dùng lịch P09 tối ưu theo tải lịch sử, 17 người vào phút 0 và 51 người vào phút 240. Ca liên tục 360 phút, nghỉ bắt buộc 15 phút từ phút thứ 150, 165, 180 hoặc 195 của ca theo chỉ số tổ bốn người luân phiên. Không gián đoạn một việc hoặc làm trong giờ nghỉ. Đóng cửa ở phút 600.
- Base theo P09. Shift dời giờ đến sớm hai giờ, chặn giờ ở 0, giữ phút lẻ. Reversal giống hệt shift cho các lượt đến trước mốc 30, 60, 90 hoặc 120 phút (chọn đều từ luồng giả lập riêng). Phần còn lại trở về giờ base và trễ thêm phần nguyên của một phần mười hai thời gian từ lúc đến base đến đóng cửa, tạo tải dồn về cuối ngày. Giữ hạn danh nghĩa tính từ lúc đến mới và chặn ở 600. Không cấp mốc đổi chế độ, hạt, nhãn kịch bản hay cờ sửa cho chính sách.
- Lần sửa chỉ lộ khi hoàn tất lượt đầu, quay lại sau 12 phút, giữ hạn, đổi sang kỹ năng tiếp theo và cần nửa thời lượng làm tròn lên. Chờ cộng dồn hai lượt, loại thời gian đang xử lý và chuẩn bị sửa, đo cả hồ sơ tồn đến phút 600.

## Quyền điều động và điểm

Có 24 người ca muộn đã đồng ý tham gia theo 6 tổ bốn người từ mã 17 đến 40, đủ mỗi nhóm kỹ năng. Các phương pháp có quyền giữ chỗ từ trước ngày và được phép chuyển một lần mỗi người, báo trước 30 phút. Chọn x người ở phút 30 vào phút 60, y người ở phút 90 vào phút 120, theo thứ tự tổ. x và y là bội của 4, tổng không quá 24. Không thay ca đã bắt đầu. Giữ nguyên số phút ca và nghỉ. Baseline không mua quyền điều động. Chỉ đếm lượt đến gốc trước mốc xem xét, không đếm lượt sửa.

Điểm quy đổi theo hồ sơ đúng hạn tương đương mỗi ngày, lớn hơn tốt hơn. Số hoàn tất đúng hạn Y tính sau tất cả lượt bắt buộc. Trừ 0,50 cho mỗi hồ sơ chờ trên 120 phút, 0,25 cho mỗi tồn cuối ngày, 0,01 cho mỗi phút xử lý lại thực hiện và 0,50 cho mỗi lượt sửa đã lộ còn tồn. Trừ phí mua quyền 0,10 trên mỗi người dự phòng (24 người nếu mua), cộng phí thực hiện 0,50 trên người vào phút 60 và 0,30 trên người vào phút 120. Các khoản phạt có thể cùng phát sinh, là sở thích giả định, không diễn giải thành tiền. Báo riêng SLA trên 750 hồ sơ, tồn, hoàn tất muộn, p95 chờ, chờ lâu, làm lại, phút công, số người chuyển và các phí.

## Chính sách cố định trước khi chạy

| Tên | Quyết định |
|---|---|
| baseline | Lịch cũ và EDF, không mua quyền |
| reference | adaptive_edf của nghiên cứu trước, quyết định phút 30 theo dự báo bốn kịch bản, chọn không bổ sung ở phút 90 |
| threshold | Từ 23 lượt trong 30 phút đầu thì chuyển 24 ngay, EDF |
| old_candidate | Cùng dự báo của reference, giữ ưu tiên bảo vệ chờ 90 phút của nghiên cứu trước |
| staged | Từ 23 lượt thì chuyển 12 ngay, thêm 12 nếu 60 phút tiếp theo có ít nhất 60 lượt, EDF |
| delayed | Chỉ chuyển 24 ở mốc hai nếu cả hai điều kiện của staged thỏa, EDF |
| candidate | Tối thiểu hóa hối tiếc của mô hình tải hai giai đoạn, EDF |

EDF chọn hạn gần nhất, hòa thì phút sẵn sàng và mã hồ sơ. Chuyên môn hẹp nhận trước người đa kỹ năng, rồi ca kết thúc sớm và mã người. Các chính sách đều làm việc nếu có việc tương thích. Tất cả đều chịu cùng quy tắc nghỉ.

Candidate chỉ mở điều động từ 23 lượt đầu. Mô hình 20 khoảng nửa giờ với 0,9 việc mỗi người mỗi khoảng khi đang trong ca, xấp xỉ đã dự phòng giờ nghỉ, kỹ năng và sửa. Phân bổ số lượt kỳ vọng còn lại trong ngày (dự báo lịch sử 750 trừ số đã thấy) theo hai đường tải giả định. Trọng số từ khoảng thứ hai, lần lượt là

- Dồn sớm — 15, 11, 11, 10, 10, 8, 8, 17, 17, 19, 19, 14, 14, 6, 6, 0, 0, 0, 0.
- Dồn muộn — 1, 3, 5, 5, 7, 7, 11, 11, 10, 10, 8, 8, 17, 17, 19, 19, 14, 14, 6.

Mất mát L bằng 0,25 lần tổng các mức tồn cuối khoảng cộng 2 lần tồn cuối ngày và phí thực hiện. Tồn chuyển tiếp không âm. Mỗi đường có chuẩn tốt nhất trong 28 cặp x,y. Ở phút 30, với mỗi x, lấy mức mất mát nhỏ nhất có thể nếu được chọn y riêng theo đường, trừ chuẩn từng đường, rồi tối thiểu hóa giá trị xấu nhất. Đây là xấp xỉ lạc quan về thông tin lần hai. Ở phút 90 cập nhật ba khoảng đã thấy. Nếu hai khoảng mới cộng lại dưới 30 thì giữ đường muộn, từ 66 thì giữ đường sớm, còn lại giữ cả hai. X đã cố định, chọn y tối thiểu hóa hối tiếc lớn nhất so với y tốt nhất có cùng x trên từng đường còn lại. Hòa chọn ít người hơn. Không tuyên bố cận hối tiếc trên dòng hồ sơ thực.

## Kiểm chứng và diễn giải

- Kiểm từng dòng phân công, tính lại điểm qua đồng hồ phút độc lập, kiểm điều động bằng chứng nhận chi phí riêng. Cố tình sửa quyết định, điểm, dữ liệu. Thay tương lai, kiểm biên nghỉ, thay cờ sửa, đối chiếu ví dụ nhỏ và nghiệm vét cạn.
- Đo thêm 28 lịch chuyển kết hợp EDF mỗi ngày phát triển, chỉ dùng sau khi chốt quyết định để đo hối tiếc nhìn lại trong họ lịch có quyền. Không đưa lịch biết trước vào bảng phương pháp triển khai. Tách hối tiếc dự báo và hối tiếc nhìn lại.
- So các chênh lệch ghép cặp bằng trung bình, độ lệch chuẩn mẫu, trung vị, phân vị 10%, cực trị, thắng/hòa/thua với sai số 1e-8 và khoảng t 95% nếu không suy biến. Không kiểm định đa bài. Báo ngày thua và ngưỡng hòa vốn khi nhân mọi phí điều chuyển với hệ số không âm, khi thay giá chờ lâu và khi trộn ngày shift với reversal. Chỉ định giá lại lịch đã khóa. Tách tập xác nhận mới khỏi dữ liệu phát triển.
