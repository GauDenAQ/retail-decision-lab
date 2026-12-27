# Nên dành nguồn lực xem xét hạn mức cho hồ sơ nào trong một danh mục giả lập?

Chạy `python lab.py run P04 --profile small --seed 42`. Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**[Bài tự chấm · Kiểm tra vốn và tổn thất](../../training/labs/p04/README.md)**

## Kiến thức cần biết

Hội đồng chính sách giả lập chốt một lần ở cuối tháng, đánh giá dòng tiền 12 tháng tiếp theo. Chỉ xét khách đã có hạn mức, có dòng tiền còn dư và xác suất vỡ nợ dự báo (PD) không quá ngưỡng tự đặt. Không gán kết quả trả nợ cho người chưa từng được cấp. Mặc định giữ nguyên. Hai phương án tăng theo bậc và một phương án chuyển người xem xét loại trừ nhau. Mọi con số chỉ là giả định, không đủ để phê duyệt hay tư vấn cho người thật.

Doanh thu tăng thêm tính theo xác suất sử dụng u, phần hạn mức tăng ΔL và tỷ lệ rút khi sử dụng q. Dư nợ kỳ vọng bằng u q ΔL. Dư nợ khi vỡ nợ (EAD) gồm dư nợ và phần có thể rút thêm trước khi vỡ nợ. Tổn thất kỳ vọng EL = PD × EAD × LGD, với LGD là tỷ lệ mất khi vỡ nợ. Vốn quy ước K = 12% EAD. Thu ròng = dư nợ × biên sau giá vốn − chi phí vốn chủ sở hữu − vận hành − EL. Ví dụ nếu dư nợ 500, EAD 600, PD 2%, LGD 50%, biên 8%, K 72 chịu chi phí 10%, vận hành 5, thu ròng là 40 − 7,2 − 5 − 6 = 21,8 nghìn đồng. Mô hình biên chỉ tính phần tăng, giả định phần hạn mức cũ không đổi.

Chuyển người xem xét là mua thêm thông tin. Phương án này ghi giá trị kiểm tra hồ sơ ước tính trừ chi phí xử lý, không giải ngân hay cộng lợi nhuận cho vay. Mỗi chuyên viên chỉ có số lượt hữu hạn. Không dùng vùng, phân khúc hay đặc điểm nhạy cảm cho điều kiện đủ của cá nhân. Vùng hư cấu chỉ dùng để chặn tập trung ở cấp danh mục.

## Đề bài giao cho kỹ sư

Cho bảng đề xuất có mã hồ sơ, vùng, lợi ích, vốn, tổn thất và loại hành động. Trả danh sách cặp `id,offer` và tổng giá trị mục tiêu. Gọi xᵢⱼ ∈ {0,1} là chọn đề xuất j cho khách i. Cực đại hóa Σ netᵢⱼ xᵢⱼ, mỗi khách tối đa một hành động, Σ Kx ≤ vốn, Σ ELx ≤ trần lỗ, tổng vốn từng vùng không quá trần riêng và số lượt xem xét không quá công suất. Tất cả đều cứng. Không chọn ai luôn khả thi với đầu vào hợp lệ. So với bảng bậc theo PD và quy tắc lợi ích trên vốn. Quy tắc theo bậc ưu tiên bậc, PD thấp rồi thu ròng cao. Quy tắc trên vốn xếp giảm dần theo net/max(50, K). Nếu các tiêu chí này hòa, từng đối chứng lấy chỉ số đề xuất nhỏ hơn trước. Bộ giải có thể chọn một trong các nghiệm cùng giá trị. Nộp tệp quyết định và kiểm tra bằng `python lab.py audit runs/<lượt>/P04`.

## Bài giải tham khảo

[Mô hình và chấm điểm](model.py) · [Kiểm tra độc lập công thức](audit.py) · [Kiểm thử](test_p04.py). Với bài nhỏ dùng quy hoạch nguyên nhị phân. Với bài lớn, giải bài toán thư giãn tuyến tính. Duyệt theo giá trị x giảm dần, sau đó theo thu ròng dự báo giảm dần rồi chỉ số đề xuất tăng dần. Chỉ thêm đề xuất còn khả thi. So tổng thu ròng dự báo của lịch đã siết về số nguyên với cả hai đối chứng và giữ phương án tốt nhất. Giá trị thư giãn là cận trên, không gắn nhãn tối ưu cho phép làm tròn. Bảng thưa có O(m) phần tử khác 0 với m đề xuất. Nhánh cận có thể tăng theo hàm mũ. Tham lam O(m log m) không thấy chi phí cơ hội của vốn vùng. Hai khoản cùng vùng dùng vốn 4 và 6, sinh 8 và 9 có thể thay khoản dùng 10 sinh 16. Khi PD thực tăng mạnh, cùng một quyết định khả thi theo dự báo có thể vượt mức rủi ro thực tế.

## Thí nghiệm tự làm

- Thử bỏ EL hoặc trừ hai lần rồi xác nhận bộ kiểm tra từ chối. Chạy `python -m pytest projects/P04`.
- Chạy `python lab.py benchmark P04 --profile standard --seed 42`, sau đó đổi `--set pd_shock=2` và đối chiếu chênh lệch dự báo với giá trị chấm. Tăng tải theo n, ghi cận, thời gian, rủi ro và số lượt xem xét.
- Bảo vệ cách tính EAD và lý do không thể lấy tỷ lệ trả nợ ở nhóm đã duyệt để suy rộng. Đạt khi mọi giới hạn giữ nguyên, điểm tính lại khớp và giải thích được ít nhất một tình huống đối chứng thắng.

### Hai bộ bằng chứng cần đọc riêng

[Bảng phát triển](study.csv) có 39 dòng dùng để so phương pháp và thử độ nhạy. Trong [10 danh mục đánh giá riêng](../../research/p04_audit/README.md), có **6 lần** vốn sau biến động vượt dự toán. Đạt giới hạn vốn lúc ra quyết định chưa đủ để khẳng định chịu được cú sốc. Hãy đối chiếu vốn dự báo với vốn được tính lại trước khi xếp hạng phương án.

## Triển khai thực tế

Cần lịch sử đề nghị, phê duyệt, sử dụng, tổn thất đã đủ kỳ, chi phí vốn, dữ liệu bỏ sót và luồng phản hồi của con người. Kiểm tra hiệu chỉnh PD theo thời gian và sai lệch chọn mẫu. So sánh nhóm mô phỏng chỉ mô tả khác biệt. Chưa chứng minh công bằng hay tuân thủ. Chạy song song không tác động khách, dừng nếu dữ liệu trễ, tổn thất vượt ngưỡng hoặc xuất hiện phân biệt đối xử. Khi lỗi quay về giữ nguyên và đánh giá thủ công. Tích hợp chỉ phát sinh yêu cầu xem xét, không phát sinh quyền chào tín dụng.
