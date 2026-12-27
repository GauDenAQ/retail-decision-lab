# Khi nào được nói đã kiểm soát nguy cơ vượt vốn?

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

## Biến cố và điều kiện

Gọi X là sổ đầu kỳ của danh mục giả lập, x là bộ lựa chọn đã chốt. [Bộ sinh](../../src/retail_lab/world.py#L90) cho một nhiễu chung D có độ lệch chuẩn 0,095 và nhiễu chuẩn riêng Zᵢ. Với σ = 0,27, đặt

$$
W_i=\operatorname{clip}\big(\exp(D-\sigma^2/2+\sigma Z_i),0.3,2\big),\qquad
K_j(w)=0.12\,\Delta_j\big[0.31+0.69q_j\min(1,u_j w)\big].
$$

Đây là vốn trên **kỳ vọng dùng đã dịch chuyển** ở P04. Không bốc biến Bernoulli sử dụng thực, không có quá trình tiền trong từng tháng và không mô hình hóa vốn của số dư cũ. Vì thế báo cáo chỉ nói về xác suất một đại lượng giả lập vượt ngưỡng. Nếu đổi sang vốn khi từng hộ thực sự rút tiền thì phải thay cả cách sinh, giả định phụ thuộc, phép chấm và thí nghiệm.

Khi giả sử vùng h tăng mạnh, đặt hệ số 1,45 cho vùng h và 1,20 cho vùng khác. Nhân vào W sau khi chặn, rồi mới chặn uᵢ lần cuối. Gọi yᵣ(h) là tổng K của vùng r. Với C = 165.000 và R = 51.150 nghìn đồng, đặt

$$
E_h=\max\left\{\left[\sum_r y_r(h)-C\right]_+,\ \sum_r [y_r(h)-R]_+\right\},\quad
L=\mathbf1\{\max_{h=1}^4 E_h>10^{-7}\}.
$$

Mốc 10⁻⁷ nghìn dành cho sai số tính toán trên **phần thiếu**. Hai vùng cùng vượt ít hơn mốc nhưng tổng vượt mốc cũng được tính. Mỗi nhiễu là một quan sát nhị phân. Khác với cộng tần suất vượt tổng và từng vùng, phép hợp tránh đếm lặp. Hợp qua mọi h bảo vệ cả khi cách chọn h phụ thuộc vào nhiễu. Do K không giảm, base và reversal đều bị chặn trên theo cùng nhiễu. Phép suy này chỉ áp dụng cho vốn. Mức thiếu ở vị trí xấu nhất mỗi lần còn chặt hơn lấy cực đại bốn mức thiếu trung bình.

Ví dụ tay có bốn vùng, chỉ vùng đầu có một khoản tăng 1.000, q = 0,6, u = 0,5, W = 1. Đặt C = 240, R = 74,4. Vốn khi vùng đầu thường là 67,008, khi nóng là 73,218. Để thấy trường hợp chỉ vượt vùng, thay R bằng 70. Vẫn dưới C nhưng xác suất vượt khi chọn đều vùng nóng là 1/4, biến cố hợp bằng 1. Chỉ nhìn tổng bỏ lọt cả hai. Đây là ví dụ thu nhỏ.

## Tạo hai dãy ứng viên

Hai dãy dùng cùng mục tiêu danh nghĩa G₀ − 0,02H, với H là vốn kế hoạch còn dư và G₀ đã trừ EL một lần. Mỗi hồ sơ tối đa một hành động. Giữ các trần tổng, vùng, EL 15.000 và 60 lượt rà soát khi chốt. Không có rà soát nào làm tăng vốn. Dùng quy hoạch tuyến tính thư giãn và sửa nghiệm của [RDL-39](../../pilots/reserves/robust.py). Luôn cộng lại giới hạn sau sửa, đối chiếu giá đối ngẫu và cận ngay trên ma trận đề xuất. Cận chỉ thuộc bài toán tuyến tính đang giải. Giá trị tối ưu nguyên của bài toán ràng buộc xác suất chưa biết.

* Dãy đệm đều dùng cùng tỷ lệ trên C và R rồi giải lại ở từng mức. Giải lại có thể thay thành phần danh mục, nên tần suất vượt không buộc phải đơn điệu.
* Dãy có điều kiện dùng 21 giá trị d quy ước của D. Tại mỗi d, thay hệ số vốn bằng kỳ vọng theo Zᵢ, tính riêng cho vùng nóng và thường. Áp trần tổng ở từng vị trí nóng và trần vùng khi chính vùng đó nóng. Giữ thêm các trần danh nghĩa. Dãy này phản ánh sự bão hòa của xác suất dùng theo từng khoản. Giá trị d không phải dự báo cú sốc sẽ xảy ra.
* Phương án dự phòng chung thay mọi xác suất sử dụng bằng 1 khi tính trần. Từ tính đơn điệu, bất kể W và h thế nào vốn không thể cao hơn. Bảo đảm này phụ thuộc các q, Δ và hệ số vốn vẫn đúng trong mô hình.

Với a là u nhân hệ số vùng, đặt μ = d − σ²/2, b = clip(1/a, 0,3, 2), l = (log 0,3 − μ)/σ, v = (log b − μ)/σ. Ký hiệu Φ là hàm phân phối chuẩn. Khi a = 0 trả 0, khi 0,3a ≥ 1 trả 1. Trường hợp còn lại có

$$
\mathbb E[\min(1,aW)\mid D=d]
=0.3a\Phi(l)+a e^d[\Phi(v-\sigma)-\Phi(l-\sigma)]+ab\Phi(-v).
$$

Tách tích phân tại l và v. Ở giữa, nhân mật độ chuẩn với exp(σz) rồi hoàn thành bình phương được mật độ dời σ nhân exp(σ²/2). Hai đuôi là hằng. Kiểm riêng bằng tích phân số trực tiếp. Kỳ vọng có điều kiện chỉ để soạn danh mục. Bản thân nó không bảo vệ trước phần dư hoặc cú sốc chung.

## Chứng minh kiểm hữu hạn mẫu

Giữ X cố định. Tạo hết hai dãy trước khi xem mẫu hiệu chỉnh. Mỗi ứng viên j có rủi ro pⱼ = P(L = 1 | X, xⱼ) dưới đúng luật sinh đã nêu. Để bác giả thuyết pⱼ ≥ α, lấy đuôi trái của Bin(m, α) tại số lần vượt quan sát được. Nếu pⱼ tăng, có thể ghép từng lần với cùng biến đều để biết số vượt chỉ tăng, nên xác suất bác nhầm lớn nhất tại α. Thủ tục này tương đương đảo kiểm nhị thức một phía kiểu Clopper–Pearson, với quy ước biên bác khi p-value ≤ δ. Bài gốc trình bày đai tin cậy hai phía, xem [Clopper và Pearson, 1934, tr. 404–410](https://barestatistics.nl/uploads/1/1/7/9/11797954/clopper__pearson_1934.pdf). Đã đọc phần dựng đai và ví dụ, chứng minh một phía ở đây dùng trực tiếp ghép biến đều.

Trong mỗi dãy, dừng ở lần đầu **không đủ bằng chứng** để bác. Nếu có bất kỳ chứng nhận sai nào, giả thuyết đúng đầu tiên trong dãy cố định cũng phải đã bị bác. Xác suất này không quá δ cho cả dãy. Không cần độc lập giữa ứng viên, không cần dãy rủi ro đơn điệu. Với δ = 0,025 mỗi dãy, bất đẳng thức hợp cho sai số không quá 0,05 trên hai dãy, có điều kiện theo **một** X. Chọn theo giá trị trong các ứng viên qua vẫn hợp lệ. Tham khảo [Angelopoulos và cộng sự, Learn then Test, Định lý 1, §2.3.1, Thuật toán 1 và Mệnh đề 3–4](https://arxiv.org/pdf/2110.01052#page=5). Đã đọc các mục trên và phần mô tả kiểm nhị thức cho tổn thất nhị phân ở tr. 8.

Phản ví dụ vét cạn có hai ứng viên cùng xác suất lỗi 1/2 nhưng lỗi loại trừ nhau. Hiệu chỉnh hai lượt, α = 1/2, δ = 1/4. Chỉ 0 lỗi mới qua. Dừng đúng thứ tự cho xác suất chứng nhận sai 1/4. Thử tiếp ứng viên kia sau khi trượt cho 2/4. Đổi thứ tự sau khi xem tần suất cũng mắc lỗi tương tự.

Giới hạn quan trọng là xác suất trên **ngẫu nhiên của mẫu hiệu chỉnh** để tuyên bố sai một phương án. Sau một lần chạy, đây không phải xác suất hậu nghiệm rằng phương án đã đạt. Cũng không có bảo đảm đồng thời trên 30 danh mục. Nếu cần bảo vệ cả B danh mục, có thể thay δ mỗi dãy bằng 0,05/(2B) trước khi chạy. Nếu tính cả thất bại hiệu chỉnh, cận thô xác suất vô điều kiện cho một dãy là 0,05 + 0,95 × 0,025 = 0,07375. Muốn cận vô điều kiện 5% thì phải thu nhỏ α hoặc dùng tiêu chí khác. [Conformal Risk Control, Định lý 1, tr. 3](https://arxiv.org/pdf/2208.02814#page=3) cho một bảo đảm theo kỳ vọng với giả thiết đơn điệu. Đã đọc phần phân biệt ở tr. 2 và giả thiết, kết luận định lý. Không áp trực tiếp vì các phương án tái tối ưu không lồng nhau.

## Độ lớn khi vượt và sai số mô phỏng

Mỗi danh mục có mẫu chẩn đoán riêng. Đo E lớn nhất qua bốn vị trí nóng, trung bình E và trung bình 5% đuôi xấu nhất của E. Với 2.048 lần, lấy 102 giá trị lớn nhất cộng 0,4 lần giá trị thứ 103 rồi chia 102,4. Không bỏ số 0 khi ít lần vượt. Cách chia khối tại phân vị theo [Rockafellar và Uryasev, Conditional Value-at-Risk for General Loss Distributions, Mệnh đề 5 và tr. 12 PDF](https://sites.math.washington.edu/~rtr/papers/rtr187-CVaR2.pdf#page=9). Đã đọc phần khối xác suất ở phân vị và diễn giải chia khối. Trung bình các đuôi có điều kiện không phải đuôi của phân phối trộn.

Với xác suất gần 5%, sai số chuẩn nhị thức của tỷ lệ 2.048 lượt trên một danh mục xấp xỉ 0,48 điểm phần trăm. Quan sát nhỉnh hơn 5% chưa bác được phương pháp. Giữa hai phương án dùng chung nhiễu, tính chênh trên cùng lần và gộp theo danh mục. Thay đổi luật sinh, phụ thuộc giữa các lượt mô phỏng, bỏ danh mục khó, đổi chính sách dựa trên mẫu hiệu chỉnh hoặc dùng lại chính mẫu đó để đánh giá có thể làm mất giá trị suy luận.
