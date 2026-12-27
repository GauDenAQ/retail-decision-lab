# RDL-56 · Giao thức P06 trước khi tính kết quả

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

## Câu hỏi và phạm vi

Đâu là lý do P06 một kỳ từng hòa chính sách phẳng hiệu chỉnh? Nếu có thể thay lời hứa ở kỳ chưa mở, liệu tín hiệu trễ có giúp khi phản ứng và trả hàng cùng biến động? Toàn bộ quy tắc dưới đây là giả định D để thử phương pháp. Chỉ dùng 30 hạt phát triển 5101–5130, thêm ví dụ nhỏ tự tạo. Không chọn lọc hạt. Không dùng dữ liệu thật. Chốt giao thức trước khi chấm dãy này.

Tái tạo P06 V1 đúng mô hình small 1.000 thẻ mặc định. Chạy baseline, best_flat, solve của mã gốc, kiểm sổ riêng, so dự báo và chấm một kỳ bằng dữ liệu ẩn cũ. Đếm trùng chính sách. Đo phương án áp ngưỡng dương tốt nhất cùng tỷ lệ và trần với best_flat, tách thay đổi biên thu và tiền thưởng. So thêm ngưỡng dương tốt nhất toàn lưới. Không thay kết quả V1 bằng thí nghiệm sau.

## Thí nghiệm nhiều kỳ

Bốn kỳ sao kê, thêm một mốc xử lý trả hàng muộn sau kỳ cuối. Tại đầu mỗi kỳ chọn một bộ ngưỡng, tỷ lệ, trần cho toàn nhóm hoặc không hứa. Tổng quỹ bằng 4 lần 35.000 đồng mỗi thẻ nhân số thẻ. Mỗi lần hứa giữ ngay toàn bộ số thẻ nhân trần. Không tái sử dụng phần chưa chi hay phần truy thu trong cùng thí nghiệm. Không giảm quyền kỳ đã mở. Trả thưởng trên toàn số đủ điều kiện khi đạt ngưỡng, tính đồng nguyên, làm tròn xuống.

Có ba trạng thái chung lần lượt là đáp ứng mạnh, yếu và làn sóng hoàn đơn. Xác suất đầu (0,5 / 0,3 / 0,2). Mỗi bước giữ nguyên với xác suất 0,7, nếu không rút lại theo phân phối đầu. Tín hiệu ba mức chỉ đến sau sao kê, từ một nhóm khảo sát giả lập ngoài nhóm nhận thưởng. Tín hiệu trùng trạng thái với xác suất cơ chế 0,75, nếu không rút lại theo phân phối đầu. Đây là tín hiệu nhiễu ngoại sinh. Không đưa trạng thái thật, hạt, nhãn tình huống, lượng chi tăng phản thực, hủy muộn chưa đến hay dữ liệu tương lai cho chính sách. Xây cây quyết định trước khi mở đường chấm. Số trả hàng riêng của người dùng không được dùng để phân loại họ. Các phương pháp dùng cùng số ngẫu nhiên nền.

| Kịch bản | Quy tắc sau kỳ 1 |
|---|---|
| base | Chuỗi tương quan như trên |
| shift | Kỳ 2–4 cùng là làn sóng hoàn đơn |
| reversal | Chuyển sang yếu sau mạnh và mạnh sau trạng thái khác, lặp lại |
| iid | Rút độc lập từng kỳ với cùng xác suất biên để đối chiếu |

Thứ tự trạng thái như trên. Hệ số chi (1 / 1,1 / 1,2), hệ số chuyển ví (1,3 / 0,25 / 0,5), xác suất hủy sớm theo điểm cơ bản (150 / 200 / 400), hủy muộn (100 / 300 / 3.000). Mỗi thẻ có hai giao dịch nền thông thường, một hóa đơn nền có thể chuyển thời điểm nhưng không hủy, và tối đa tám giao dịch thật sự chuyển từ ví khác. Mô phỏng mức chi và nhạy riêng từ biến ẩn V1 và nhiễu chi từng kỳ. Chỉ cho phép dồn một hóa đơn từ kỳ 2 sang 1 và từ kỳ 4 sang 3, giá trị bằng phần nguyên 10% nền công khai, trần 150.000 đồng. Cần có chuyển ví, còn thiếu tối đa 9% ngưỡng và hóa đơn đủ bù trước khi biết hoàn đơn. Kỳ sau trừ đúng hóa đơn đó, kể cả khi không mở chương trình. Không tính dồn là giá trị tăng. Có thể mất điều kiện sau hủy.

Chi ngay trên số ròng sau hoàn sớm. Hoàn muộn sau một kỳ làm tính lại tiền đáng hưởng của chính kỳ gốc. Thu hồi phần nguyên 80% chênh lệch, phần còn lại tổn thất, kể cả khi dừng mở mới. Thu biên 180 điểm cơ bản chỉ trên chuyển ví còn lại sau mọi hủy, làm tròn xuống từng thẻ mỗi kỳ. Trừ tiền thưởng sau thu hồi, chi mở 600 đồng/thẻ mỗi kỳ hoạt động, 120 đồng mỗi giao dịch chuyển ví ban đầu, 200 đồng mỗi thẻ có điều chỉnh thưởng kỳ đó. Không bằng chứng thực tế về các hệ số. Điểm cao là tốt. Báo riêng giao dịch và giá trị tăng thêm trên thẻ sau hủy, dồn, chi thưởng, thu hồi, chi phí, cam kết, lỗ và vi phạm.

## Phương pháp và chỉ tiêu

Giữ chính sách gốc lặp lại từ baseline phẳng 1%, best_flat tối ưu phẳng và solve V1 trên đúng đầu vào V1, cùng đối chứng không làm. Thêm ngưỡng cố định 3 triệu, 50 điểm cơ bản, trần 25 nghìn để thấy dồn chi, và đối thủ đơn giản mở best_flat kỳ đầu rồi chỉ mở nếu tín hiệu gần nhất mạnh. Tất cả được chấm lại theo cùng thế giới mới.

Ứng viên tối đa hóa kỳ vọng mô hình đại diện bằng quy hoạch động Bayes trên cây tín hiệu, số tiền còn được hứa, và hiệu ứng một hóa đơn chuyển kỳ từ hành động trước. Dùng chính sách phẳng 25 điểm cơ bản các trần 15/25/35/60 nghìn, phẳng 50 điểm cơ bản trần 25/35 nghìn, phẳng V1 và hai nghiệm hiệu chỉnh V1. Thêm ngưỡng 1/3/5/8 triệu với tỷ lệ 25/50 điểm và trần 15/35 nghìn, ngưỡng cố định nêu trên, và không mở. Tính kỳ vọng bằng mô phỏng đại diện xác định trên hồ sơ công khai, không dùng đường chấm. Khi hòa ưu tiên trần nhỏ, ngưỡng thấp rồi tỷ lệ thấp. Hai đối chứng cùng quy hoạch động là chỉ phẳng có tín hiệu và toàn menu không quan sát tín hiệu. Đối chứng không tín hiệu có quyền tối ưu số kỳ mở và cách chia quỹ.

Hiệu chính là ứng viên trừ best_flat lặp trên base, theo lợi nhuận sau toàn bộ chi phí. Tách đóng góp của tín hiệu và ngưỡng qua các đối chứng cùng thuật toán. Báo mọi phương pháp và tình huống, không gộp các kịch bản cùng hạt. Báo hiệu trung bình, trung vị, P10, độ lệch chuẩn mẫu, khoảng t mô tả 95% khi không suy biến, cực trị và thắng/hòa/thua bằng VND nguyên. Nêu các ca thua và nguy cơ nhầm chi chuyển kỳ thành tăng trưởng. Không đổi cấu hình theo kết quả.

Kiểm tổng cả nghĩa vụ đồng thời đạt trần trên mọi nhánh, cân bằng từng thẻ giữa kỳ, sao kê trễ, tín hiệu cùng tiền tố, biên chênh một đồng, vét cạn cây nhỏ và sổ kiểm riêng không gọi bộ giải. Lưu chứng cứ phát triển và lệnh tái lập. Chỉ chạy cục bộ một luồng. Chưa nghiệm thu.

