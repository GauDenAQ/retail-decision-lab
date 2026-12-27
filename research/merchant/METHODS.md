# P11 mở rộng · Mô hình, thuật toán và giới hạn

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

[Đọc kết quả](README.md) · [Giao thức trước khi đo](PROTOCOL.md) · [Nguồn và phần đã đọc](sources.csv)

## 1. Biên quan sát

Đơn vị tiền trong mã và CSV là nghìn đồng. Hạt `seed` sinh 640 hồ sơ qua [bộ sinh chung](../../src/retail_lab/world.py). Ghép theo cặp liền kề, lấy hồ sơ chẵn làm đại diện duy nhất của mỗi hộ. Tính theo toàn tổ chức nên luân chuyển nội bộ còn có tài khoản đối ứng ngoài danh mục. Không giả định mọi giao dịch nội bộ đều diễn ra giữa 320 hộ được xét.

Ngày 0 là ngày cuối có dữ liệu. [world.prepare](world.py) trả riêng bảng quan sát `Panel` và đối tượng ẩn `Hidden`. Bảng có vùng r, phân khúc g từ 0 đến 2, mức quen kênh số d, mức hoạt động a, đồng ý liên hệ, số lần liên hệ, trạng thái hoạt động 91 ngày và 90 cặp dấu vết. Ngày t từ −89 đến 0 ghi tiền nội bộ, hai ô tiền đến từ ngoài và nếu có đối soát thì hai ô tiền đi ngày t − 1. Mỗi ô lưu 16 lần số bội 50 nghìn cộng mã đối tác từ 0 đến 15, ô trống bằng 0. Sắp tăng dần để vị trí ô không chỉ loại tiền. Hai khoản bằng tiền và mã có thể khác nguồn.

[allocator.plan](allocator.py) nhận riêng bảng quan sát, không nhận hạt, lớp ẩn hay tình huống. [trial.make_record](trial.py) băm bảng, tạo một bộ quyết định cho tám cách, kiểm lại bảng rồi băm quyết định. Chỉ sau đó [world.reveal](world.py) dùng luồng ngẫu nhiên khác để rút một đường tương lai chung. Sau khi chấm, kiểm dấu quyết định lần nữa. Băm nhằm phát hiện thay đổi vô ý. Người chủ động sửa mã vẫn có khả năng thay cả mã băm.

### Thế giới dòng tiền

Hệ số mùa vụ, xác suất tự nhiên và phản ứng danh nghĩa kế thừa [cấu trúc P11](../../projects/P11/flows.py). Phần mô phỏng theo từng hộ, dòng tiền quay về, ghép lịch sử và bộ kiểm sổ được xây riêng cho thí nghiệm này. Với t nguyên, phần dư không âm như toán tử `%` trong Python.

```text
s(t,r) = 1 + 0,16 sin(2π(t+3r)/30) + 0,09 cos(2π(t+r)/7) + 0,12 I(t mod 30 ≤ 3)
p₀     = 0,07 + 0,40 d + 0,15 a
quy mô = (5 thu nhập + 3 chi tiêu) / 30
```

Quy mô nhân s(t,r), một nhiễu chung ngày và một nhiễu riêng hộ-ngày. Hai nhiễu lognormal có trung bình 1, độ lệch chuẩn trên thang log lần lượt 0,11 và 0,21. Lớp ẩn nhiều luân chuyển chiếm xác suất 28%. Trong bảng, mỗi ô là hệ số tiền nhân với xác suất xuất hiện độc lập khi hoạt động. Các nguồn dùng chung quy mô đã nhiễu.

| Lớp | Mua thật | Chuyển nội bộ | Rút rồi trả |
|---|---:|---:|---:|
| Nhiều luân chuyển | 0,10 × 82% | 0,90 × 78% | 1,80 × 65% |
| Còn lại | 0,72 × 82% | 0,32 × 78% | 0,35 × 12% |

Tương lai còn nhân số tiền rút với độ nhạy ẩn của hồ sơ. Làm tròn nửa lên đến bội 50 nghìn. `cycling` nhân số đã làm tròn với 0,8 và 1,7 tương ứng cho mua và rút, rồi làm tròn cùng quy tắc một lần nữa. `switch` chuyển toàn bộ tiền sẽ rút của ngày đó thành mua mới cùng ngày. Không mở vòng ngày 90. Sổ bắt đầu với phần chênh lệch bằng 0. Tồn trước ngày 1 nếu có là như nhau ở hai nhánh.

### Ước lượng trước quyết định

Dấu vết tiền ra gồm khoản vòng và khoản chi đối tác giả lập, mục đích là tạo nhiễu khi ghép. Khoản chi có 6% cơ hội sao chép đúng dấu vết ô mua ngày sau kể cả khi ô trống. Xác suất nhìn thấy nguồn đối soát của hộ là π = 0,45 + 0,20d, độc lập giữa các ngày có điều kiện theo hồ sơ. Biết π là giả định thuận lợi. Với mỗi cặp ngày, lấy giao hai đa tập dấu vết. Nếu hai khoản đến cùng khóa mà chỉ một khoản đi phù hợp, khấu trừ đúng một. Khoản về hôm nay có thể xuất hiện khi hôm nay hộ không bán hàng.

Gọi E là tổng ghi có từ ngoài, M là tổng tiền ghép thấy, H là tổng nội bộ. Đặt D là tổng mùa vụ của các ngày hoạt động −89 đến 0, L tương tự cho ngày −90 đến −1. Với lượng vòng ước tính Q, lấy mức mua chuẩn (E − Q)/D và mức rút chuẩn Q/L. Mẫu số bằng 0 cho ước tính 0. Hai mẫu số khác nhau vì ngày rút và ngày về lệch một ngày.

| Quy tắc | Mức mua | Mức rút |
|---|---:|---:|
| Cộng ghi có | (E + H)/D | 0 |
| Loại nội bộ | E/D | 0 |
| Đối soát trực tiếp | (E − M)/D | M/L |
| Ước tính phần thiếu | (E − min(E, M/π))/D | min(E, M/π)/L |
| Ngày có đối soát | (E′ − M)/D′ | M/L′ |

Dấu phẩy trên chỉ tổng theo ngày có đối soát. Ý tưởng M/π xuất phát từ [ước lượng tổng Horvitz–Thompson, mục 3.3](https://online.stat.psu.edu/stat506/Lesson03). Nếu ngày j ghép đúng số tiền cố định Qⱼ khi quan sát và cờ Iⱼ có kỳ vọng π > 0, kỳ vọng của Σ Iⱼ Qⱼ/π bằng Σ Qⱼ. Điều kiện này không bảo đảm trong thực nghiệm. Ghép nhầm ghi có thật có thể làm tăng ước lượng. Phép chặn có thể làm giảm nó. Ví dụ hai khoản vòng 400 và 500, π = 1/2 độc lập. Bốn ước lượng trước chặn là 0, 800, 1.000 và 1.800. Trung bình 900. Nếu E = 900, trung bình sau chặn chỉ 650. Trong trường hợp mất đối soát có liên quan đến số tiền, biết tỷ lệ phủ chung cũng chưa đủ.

## 2. Quyết định có giới hạn quỹ

Gói k = 1 là QR, k = 2 thêm dịch vụ đối soát trong tương lai. Không dùng dịch vụ tương lai để hoàn thiện lịch sử. Độ dài h thuộc {15, 30, 45}. Mã gói tăng theo k rồi h. Mã 0 bỏ qua. Gói có chi phí kh nghìn cả kỳ, dùng kh/15 đơn vị quỹ. Chọn tối đa 192 đơn vị. Chỉ đại diện có đồng ý và dưới hai liên hệ mới được chọn.

Trên ngày t từ 1 đến 90, dùng chung số đều U của hộ-ngày cho toàn bộ gói, mọi chính sách và cả trường hợp tự nhiên. Hộ hoạt động nếu U < p. Khi bỏ qua, p = p₀. Khi hỗ trợ, tính

```text
v₁  = 0,17 + 0,16 d
v₂  = 0,19 + 0,28 a + 0,12 g
b   = (1 − p₀) [1 − exp(−λ vₖ h / 15)]
f   = 0,22 + 0,115 g + 0,07(k − 1)
p   = p₀ + b [ f + (1 − f) exp(−max(0,t − h) / τ) ]
```

Dự báo dùng λ = 1 và τ = 18. Chấm dùng λ là mức đáp ứng ẩn từ bộ sinh chung. Kịch bản quay vòng tăng đặt f còn một nửa và τ = 9. Mô hình giả định ưu đãi không thể giảm xác suất hoạt động, không có hiệu ứng lấn át giữa các hộ. [Tóm tắt nghiên cứu về đăng ký thanh toán tại Kenya](https://www.imf.org/-/media/files/news/seminars/2018/financial-inclusion/buras-etal-2018.pdf) gợi ý nên phân biệt sử dụng ban đầu và duy trì. Mọi hệ số ở đây là giả định riêng.

Với ρ = 0,66 + 0,05g, một đơn vị mua tăng ngày t tạo 1 + ρ + … + ρ^(90−t) đơn vị số dư-ngày, ký hiệu Aₜ. Gọi u và w là mức mua và rút chuẩn ở trên. Dự báo đóng góp ròng của gói là

```text
V = Σₜ (p − p₀) s(t,r) [u (0,0015 + 0,04 Aₜ / 365) − w I(t < 90) 0,04 / 365] − kh.
```

Mỗi hộ là một nhóm trong [bài toán ba lô nhiều lựa chọn, mục 5.2](https://www.mdpi.com/2227-7390/13/7/1097). Mã bỏ qua có chi và giá trị bằng 0. Đặt F(i,b) là giá trị lớn nhất của i hộ đầu khi dùng tối đa b đơn vị. Trạng thái ban đầu bằng 0. Với tập gói hợp lệ Cᵢ và chi phí cⱼ theo đơn vị quỹ,

```text
F(i,b) = max { F(i−1,b−cⱼ) + Vᵢⱼ  |  j ∈ Cᵢ, cⱼ ≤ b }.
```

Sau khi cố định lựa chọn cuối, phần trước phải tốt nhất ở dung lượng còn lại, vì thay bằng phương án tốt hơn sẽ cải thiện toàn bộ. Ngược lại, mọi lựa chọn trong phép lấy lớn nhất ghép thành một nghiệm hợp lệ. Quy nạp cho giá trị tối ưu, với dung sai số thực của mã. Ưu tiên bỏ rồi mã nhỏ khi hòa ở hộ xét cuối. Thời gian O(7nB), bộ nhớ O(nB) để truy vết, B = 192. Đây là độ phức tạp giả đa thức. Tối ưu dự báo không bảo đảm tối ưu trên dòng tiền tương lai.

## 3. Sổ thực hiện và cận

Ký hiệu Sₜ, Jₜ, Qₜ lần lượt là tiền mua, chuyển nội bộ, rút rồi trả của ngày t, sau khi nhân với chênh lệch cờ hoạt động có và không hỗ trợ. Mọi đại lượng đều tăng thêm so với tự nhiên. Nội bộ ghi nợ và ghi có đối ứng như mô tả của [Bank of England, trang thứ 7 trong PDF](https://www.bankofengland.co.uk/-/media/boe/files/ccbs/resources/understanding-the-central-bank-balance-sheet#page=7). Thời hạn rút, lãi trên số dư và phí dịch vụ là quy ước riêng của thí nghiệm.

```text
Ghi có Cₜ     = Sₜ + Jₜ + Qₜ₋₁
Ghi nợ Dₜ     = Jₜ + Qₜ
Chi ra Rₜ     = (1 − ρ) (Bₜ₋₁ + Qₜ₋₁)
Cuối ngày Bₜ  = Bₜ₋₁ + Cₜ − Dₜ − Rₜ
              = ρ (Bₜ₋₁ + Qₜ₋₁) + Sₜ − Qₜ
Lãi ròng      = Σₜ (0,0015 Sₜ + 0,04 Bₜ / 365) − chi phí gói.
```

B₀ = Q₀ = Q₉₀ = 0. Có dự trữ sẵn ngoài phần tăng thêm để rút. Bₜ âm chỉ biểu thị vốn giảm so với tự nhiên. Tiền chuyển nội bộ triệt tiêu cùng ngày. Mỗi khoản Q làm mất một ngày vốn vì hoàn lại trước lần rút kế tiếp. Do đó Σ Bₜ = Σ (Aₜ Sₜ − Qₜ). [books.py](books.py) dùng công thức này để tính nhanh mọi gói khi biết tương lai và lấy cận riêng cho từng tình huống, rồi lập lại sổ theo lịch cho các kế hoạch được chọn. Không ghi giá trị sau ngày 90.

[Kiểm độc lập](audit.py) giữ nguyên bộ sinh và bảng quan sát để tái tạo thế giới. Bộ kiểm viết riêng phép ghép, chuỗi dự báo, kiểm điều kiện tối ưu của từng tiền tố, kể cả giá trị cận. Khi chấm, bộ kiểm tính hai chuỗi số dư tuyệt đối theo nguồn mua cho từng gói và trạng thái tự nhiên, trừ khoản tạm rút rồi mới lấy chênh lệch hai chuỗi. Kiểm từng trường từng ngày với dung sai 10⁻⁶ nghìn. Hai cách dùng chung bộ sinh nên vẫn có thể cùng chịu thiên lệch từ giả định của bộ sinh.

## 4. Suy luận và khả năng kiểm tra

Lấy điểm phương án mới trừ đối soát trực tiếp theo từng tình huống. Dùng trung bình ba hiệu làm một quan sát D trên mỗi hạt. Theo [NIST, mục 7.3.1.1](https://www.itl.nist.gov/div898/handbook/prc/section3/prc311.htm), kiểm t trên các hiệu đã ghép. Với 100 hạt, sai số chuẩn là SD mẫu của D chia 10. Khoảng hai phía 95% dùng 99 bậc tự do. Đây là xấp xỉ khi phân phối D khác chuẩn. Ba tình huống không độc lập do dùng chung đường mô phỏng. Kết quả phụ không hiệu chỉnh đa kiểm định và chỉ dùng mô tả.

`evaluation.csv` lưu từng phương pháp, hạt, tình huống. Cột `offer_0` đến `offer_6` đếm số hộ mỗi mã. `plan_hash` băm 320 byte mã gói theo thứ tự hộ. `regret` là cận trừ điểm. `evaluation_clusters.csv` lưu hiệu gốc, dấu bảng quan sát, bộ quyết định và bản ghi đầy đủ. `evaluation_days.csv` là trung bình danh mục theo **từng ngày**, gồm ghi có, ghi nợ, chi ra, rút, hoàn, số dư tăng, số ngày-hộ có mua thật trong ngày, lợi ích và phần sau ưu đãi. `gain` và `post_gain` chưa trừ chi, không cộng hai cột này với nhau. Các tệp `development*` dùng cùng định dạng và được tách riêng.

