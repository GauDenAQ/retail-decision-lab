# Vì sao mỗi lần xem đúng vẫn có thể dẫn tới báo nhầm?

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

[Thiết kế chốt trước](PROTOCOL.md) · [Bộ chọn](design.py) · [Mô phỏng](trial.py) · [Đối chiếu riêng](checks.py)

## 1. Mẫu ở cấp cặp, quyết định ở cấp phân khúc

Trong một nhóm, mỗi cặp cho chênh lệch giữa hai kết quả độc lập, cùng độ lệch chuẩn kế hoạch σ. Gọi δ là hiệu ứng thật, s là tỷ số độ lệch chuẩn thực trên kế hoạch. Với các cặp độc lập có phân phối chuẩn, trung bình chênh lệch của 20 cặp sau chuẩn hóa bằng σ√(2/20) cho quan sát

**Xᵢ = δ√10/σ + s εᵢ**, với εᵢ độc lập chuẩn tắc.

Sau k khối, tích lũy Zₖ = (X₁ + … + Xₖ)/√k. Dưới δ = 0 và s = 1, mỗi Zₖ chuẩn tắc. Với i < k, do có i số hạng chung, tương quan bằng √(i/k). Vì vậy không thể tính xác suất báo nhầm của nhiều lần xem tích lũy bằng công thức cho nhiều phép thử độc lập.

Cả ba nhóm thử một phía H₀ là δ ≤ 0. Chỉ cần một trong các nhóm thật sự không dương được chọn là đã mắc sai lầm loại I trong họ phép thử. Nếu cả ba dương thì biến cố này rỗng ngay cả khi bỏ sót cả ba. Cờ chọn sai rộng hơn, bằng 1 nếu chọn bất kỳ nhóm không dương hoặc bỏ sót ít nhất một nhóm dương. Cờ chọn có hại chỉ tính δ < 0. Ví dụ với δ = (0, 1,70, −1,90), không chọn nhóm nào làm cờ chọn sai bằng 1 nhưng cờ loại I bằng 0.

## 2. Phản ví dụ hai lần xem, không cần mô phỏng

Xét ba nhóm độc lập, mọi δ = 0, s = 1. Đặt a = 0,05/3 = 1/60, z = Φ⁻¹(1−a) ≈ 2,128045. Một lần xem ở mỗi nhóm cho FWER bằng 1−(1−a)³ ≈ 4,9171%.

Cho phép xem ở một và hai khối, mỗi lần dùng lại z. Viết X và Y là hai quan sát khối độc lập. Hai biến cố rời nhau sau đây đều cho báo thắng trong cùng nhóm.

1. X > z. Quy tắc dừng ở mốc đầu.
2. 0 ≤ X ≤ z và Y > √2 z. Mốc đầu không dừng kể cả có ngưỡng dưới −1,5. Ở mốc hai, (X+Y)/√2 > z.

Vì vậy xác suất báo thắng một nhóm ít nhất bằng a + (Φ(z)−1/2) Φ(−√2 z) ≈ 0,01729903. Xác suất có báo nhầm ở ba nhóm **ít nhất 5,10045%**, đã vượt 5%. Cận này dùng cho ví dụ có hai mốc cách đều, không lấy thay số đo của các lưới khác.

V1 hai đợt xử lý khác. Mỗi đợt dùng dữ liệu mới và a = 0,05/6. Chỉ khi −z ≤ X ≤ z mới có phép thử thứ hai. Xác suất thắng sai của một nhóm lúc toàn không bằng a + (1−2a)a. Với ba nhóm đều thử hai đợt độc lập, FWER bằng 1−[1−a−(1−2a)a]³ ≈ 4,8768%.

## 3. Cận cho quy tắc xem tích lũy đã đăng ký

Chốt trước các mốc k₁ < … < kᴸ = B, tỷ lệ tⱼ = kⱼ/B và t₀ = 0. Ở mỗi nhóm, chia ngân sách a = 1/60 thành aⱼ = a(tⱼ²−tⱼ₋₁²). Mốc muộn được nhận nhiều hơn khi khoảng thông tin bằng nhau. Quy tắc `bonf` đặt uⱼ = Φ⁻¹(1−aⱼ). Bất đẳng thức hợp đủ để khống chế xác suất vượt ít nhất một mốc.

**Phương án `adjacent`.** Khi chưa từng vượt ngưỡng trên mà vượt lần đầu ở mốc j > 1, chắc chắn mốc liền trước chưa vượt. Vì vậy chỉ cần kiểm soát các xác suất sau dưới δ = 0, s = 1, tạm bỏ dừng dưới.

- Ở mốc đầu, P(Z₁ > u₁) ≤ a₁, ký hiệu Z₁ ở đây chỉ thống kê của mốc đầu.
- Ở mốc tiếp theo, P(Z trước ≤ u trước, Z hiện tại > u hiện tại) ≤ aⱼ.

Cộng các cận vì mọi quỹ đạo có vượt đều có lần vượt đầu. Từ mốc ba, một quỹ đạo đã vượt, tụt xuống rồi vượt lại có thể nằm trong nhiều biến cố dùng làm cận. Đây là lý do mức thực tế có thể nhỏ hơn ngân sách. Dừng sớm khi Z < −1,5 chỉ loại bớt quỹ đạo thắng. Ngưỡng này không chứng nhận có hại.

Gọi ρ = √(k trước / k hiện tại), v là ngưỡng trước và u là ngưỡng cần tìm. Có thể biểu diễn thống kê trước, có điều kiện trên thống kê sau bằng y, dưới dạng ρy + √(1−ρ²) ε. Từ đó xác suất cần chặn là

**I(u) = ∫ từ u tới ∞ của φ(y) Φ((v−ρy)/√(1−ρ²)) dy.**

Đặt h(y) bằng thừa số Φ trong tích phân. Vì h giảm, lấy yᵢ = u + i/128 với i = 0,…,512, thay h trong từng đoạn bằng giá trị trái và giữ phần đuôi. Cận trên là

**U(u) = Σ từ i = 0 tới 511 của h(yᵢ) [Φ(−yᵢ)−Φ(−yᵢ₊₁)] + h(y₅₁₂) Φ(−y₅₁₂).**

Khi u ≥ 0, khối lượng chuẩn của từng đoạn và h tại đầu trái đều không tăng khi dịch sang phải. Vì vậy U giảm. [Mã đặt ngưỡng](design.py) chia đôi 50 lần trên [0,9], dùng đầu phải đạt điều kiện U ≤ (1−10⁻⁸)aⱼ. Mốc đầu dùng trực tiếp đuôi chuẩn, cũng giữ phần dự trữ số học. Các lập luận bất đẳng thức là trên số thực. Mã tính dấu phẩy động và có kiểm tra chéo, không tuyên bố chứng minh làm tròn từng bit.

Ví dụ với bốn khối, kiểm tích phân độc lập bằng cách đổi sang điều kiện trên mốc **trước** và tích phân từ âm vô cùng đến v.

| Mốc | Ngưỡng trên | Ngân sách | Xác suất dùng trong cận |
|---|---:|---:|---:|
| 1 | 3,078088 | 0,001041667 | 0,001041667 |
| 2 | 2,700495 | 0,003125000 | 0,003122798 |
| 3 | 2,462856 | 0,005208333 | 0,005197515 |
| 4 | 2,279609 | 0,007291667 | 0,007266766 |

Tổng các xác suất trước làm tròn là 0,016628745, dưới 1/60. Đây là cận trên, không cộng các tỷ lệ có điều kiện trên việc đã đến mốc thành xác suất thực.

### Phạm vi bảo đảm

Ghép đường quan sát cùng ε. Với δ ≤ 0, s dương không quá 1 và u > 0, nếu Zₖ = δ√(10k)/σ + s Zₖ⁰ > u thì Zₖ⁰ > u. Vì vậy có thắng trong nhóm không dương kéo theo đường chuẩn tắc vượt một mốc. Lập luận này áp cho **hợp** các lần vượt. Không cần từng biến cố hai mốc riêng lẻ lớn nhất ở δ = 0. Với `guard`, thay u bởi 1,5u cho phép s ≤ 1,5 nếu tỷ số cố định trong nhóm. Mỗi nhóm không dương có xác suất thắng sai tối đa 1/60. Dùng bất đẳng thức hợp lần nữa cho tối đa ba nhóm, được **FWER ≤ 5% trong mọi cấu hình dấu**. Bước hợp giữa nhóm không cần độc lập. Tích phân tính xác suất đồng thời và mô phỏng ở đây dùng các nhóm độc lập.

Chỉ có bảo đảm cho mốc đã chốt, đúng cấu trúc nhiễu, không đổi định nghĩa sau khi xem. Nhãn trễ tất định chỉ dời ngày xem. Chọn mốc bằng kết quả đang có, chọn lọc nhãn theo dấu, tương quan giữa khối, phương sai chưa biết thay đổi theo thời gian, kiểm thêm chỉ tiêu hoặc nhân số nhóm đều cần lập luận khác. Đây không phải phép xem tùy ý vào bất kỳ lúc nào.

## 4. Tích phân kiểm tra toàn bộ đường đi

[checks.py](checks.py) có hai phép đối chiếu số học. `crossing` tính I theo biến trước, đối chiếu từng ngưỡng ở cả 12 cỡ mẫu. `integrate_arm` giữ mật độ nhiễu còn hoạt động qua nhiều mốc, có dừng dưới. Với nhóm đang xét, trừ kỳ vọng rồi chia s để đưa Z về nhiễu chuẩn tắc T. Ở mốc tiếp, T mới có phân phối có điều kiện N(ρT cũ, 1−ρ²). V1 dùng ρ = 0 vì khối độc lập.

Tích phân xác suất thắng và dừng dưới trên mật độ cũ. Phần giữa hai ngưỡng đã chuẩn hóa cho mật độ tiếp tục mới bằng cách tích phân nhân chuyển chuẩn. Tại mốc cuối mọi quỹ đạo còn lại đều kết thúc. Dùng Gauss–Legendre 48 và 80 nút, đối soát tổng khối lượng tại từng bước và sai khác hai độ phân giải. Đây là kiểm tra số, không thay thế chứng minh ở phần 3.

Với pᵍ là xác suất chọn của nhóm g từ tích phân, FWER = 1 − tích (1−pᵍ) trên nhóm không dương. Xác suất bỏ sót là 1 − tích pᵍ trên nhóm dương. Xác suất chọn đúng mọi nhóm là tích của hai xác suất không phạm lỗi tương ứng. Thời gian chốt cả danh mục lấy kỳ vọng của cực đại ba ngày chốt bằng cách liệt kê các tổ hợp thời điểm cuối. Không lấy cực đại của ba kỳ vọng.

## 5. Phân bổ ngân sách theo phương sai

Khi thử đủ nᵍ cặp trong mỗi nhóm, chênh lệch trung bình có phương sai 2σᵍ²/nᵍ theo tham số dự báo. Trung bình danh mục với trọng số wᵍ là tỷ trọng lưu lượng có phương sai V = Σ 2(wᵍσᵍ)²/nᵍ. Với phí tuyến tính cᵍ mỗi cặp, bất đẳng thức Cauchy–Schwarz cho

**V Σ cᵍ nᵍ ≥ (Σ √(2cᵍ) wᵍσᵍ)².**

Đẳng thức khi nᵍ tỷ lệ với wᵍσᵍ/√cᵍ. Phí ngày làm tròn lên, trần ngày và lô 20 cặp phá vỡ cách làm tròn đơn giản. [Bộ phân bổ](design.py) xếp hạng bằng phân số chính xác trên tối đa 12³ bộ ba. Mỗi nhóm phải có mẫu để V xác định. [Chuẩn đối chiếu](checks.py) dùng mẫu số chung 554.400 của 20,40,…,240. Ưu tiên chi phí thấp hơn khi V bằng nhau, sau đó bộ ba nhỏ hơn theo thứ tự từ điển. Tối ưu áp cho chỉ tiêu V ở cỡ mẫu cam kết. Việc dừng theo tín hiệu có thể gây thiên lệch trong ước lượng hiệu ứng, không dùng V này làm sai số chuẩn hậu chọn.

Chi phí vét cạn tăng theo 12 mũ số nhóm. Nếu mở rộng, có thể cập nhật quy hoạch động theo chi phí nguyên với mỗi lựa chọn thêm lượng phương sai tương ứng, giữ trạng thái có phương sai nhỏ nhất theo mức chi. Cần quy định vai trò nhóm không thử vì đặt n = 0 làm công thức V mất nghĩa. Số phép xem tối đa bốn, chi phí xử lý quyết định tuyến tính theo số lần thử và số khối trên mỗi nhóm. Mô phỏng chỉ giữ một hạt và các mảng so theo cặp cần thiết tại một thời điểm.

## 6. Chi phí, chờ và chọn sai

Với mỗi nhóm, gọi A là lưu lượng, δ là hiệu ứng thật, n là số cặp đã nhận, d là ngày chốt và R là cờ chọn. Tác động trong thử là nδ do chỉ một nhánh nhận tác động. Lợi ích sau chốt là (90−d)AδR. Lãi trừ cả phí cặp và ngày tuyển. So với biết trước dấu và chọn mọi nhóm dương từ ngày đầu, tổn thất bằng tổng của ba phần.

1. Phí đã chi.
2. Phần mất trong thử, d A max(δ,0) − nδ. Với nhóm âm, khoản này tính cả tác động bất lợi trong thời gian đo.
3. Phần mất sau chốt, (90−d) A |δ| nhân cờ quyết định sai ở nhóm.

Cộng đại số cho đúng 90 A max(δ,0) trừ lãi. Bản thân chọn sai ở nhóm có δ = 0 không chịu tổn thất sau chốt. Vì vậy điểm tiền không đủ để đánh giá kiểm soát báo nhầm.

## 7. Bất định Monte Carlo

Ở lịch r, một lần thử cho một biến X gồm kết quả cả ba nhóm, hoặc hiệu của hai cách tính trên cùng lần thử. Với R = 10.000 và J = 30, gọi sᵣ² là phương sai mẫu trong lịch. Trung bình mục tiêu là trung bình đều của J kỳ vọng có điều kiện. Các chuỗi độc lập giữa lịch cho sai số chuẩn ước lượng

**SE = √(Σ sᵣ² / (J²R)).**

Dùng khoảng xấp xỉ trung bình ± 1,96 SE khi SE dương. Không coi hai chính sách hoặc hai thế giới đã ghép nhiễu là độc lập. Độ lệch chuẩn của 30 trung bình quan sát báo riêng, có lẫn dao động mô phỏng. Không dùng để gán độ tin cậy cho môi trường thật.

Với biến chỉ báo độc lập giữa các lần thử, cận Hoeffding hai phía 95% cho bán kính √[log(40)/(2JR)] ≈ 0,248 điểm phần trăm. Có thể kiểm cận này trực tiếp. Cho X nhận 0 hoặc 1 và đặt f(t) = log E exp(t(X−EX)). Khi đó f(0) = f′(0) = 0. Lấy hai đạo hàm cho f″(t) = q(1−q) ≤ 1/4 với q = p exp(t)/(1−p+p exp(t)) và p = EX. Do đó f(t) ≤ t²/8. Nhân các kỳ vọng nhờ độc lập, dùng bất đẳng thức Markov cho hàm mũ của tổng đã trừ trung bình, chọn t = 4ε và t = −4ε cho hai phía. Xác suất sai lệch ít nhất ε bị chặn bởi 2 exp(−2JRε²). Đặt bằng 0,05 cho bán kính trên.

Với biến hiếm không ghi nhận lần nào, không trả khoảng chuẩn suy biến. Nếu xác suất từng lần là pᵢ, thì xác suất không thấy biến cố là tích (1−pᵢ), tối đa (1−p trung bình) mũ JR theo bất đẳng thức trung bình nhân và cộng. Cận trên một phía 95% khi quan sát 0 lần là 1−0,05 mũ (1/JR), khoảng 0,000999%. Đây là cận từng ô, không có bảo đảm đồng thời cho toàn bộ bảng.

