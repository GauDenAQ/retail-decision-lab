# Từ cú sốc vùng đến hai cận có thể kiểm tra

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

[Đề bài](README.md) · [Mã chọn danh mục](robust.py) · [Phép đối chiếu riêng](verify.py)

## 1. Tập bảo vệ

Hành động tăng j có số tiền Δⱼ, xác suất dùng uⱼ và phần rút khi dùng qⱼ. Khi xác suất bị nhân bởi a, vốn tăng thêm được ước lượng theo

**Kⱼ(a) = 0,12 Δⱼ (0,31 + 0,69 qⱼ min(1, a uⱼ)).**

Vốn rà soát luôn bằng 0. Quyết định xⱼ là 0 hoặc 1. Tổng xⱼ theo một hồ sơ không quá 1. Đặt Bᵣ là tổng Kⱼ(1+s) xⱼ trong vùng r, Dᵣ là tổng [Kⱼ(1+2s) − Kⱼ(1+s)] xⱼ trong cùng vùng. Vì K không giảm, Dᵣ ≥ 0. Bộ giải lấy tỷ số với Kⱼ(1), bộ kiểm dựng lại trực tiếp từ Δⱼ và xác suất.

Một mô hình cho phép các vùng cùng xấu đi và thêm một phần tập trung là

**U(x) = {y ≥ 0 ∣ tồn tại z ∈ [0,1]⁴, Σ zᵣ ≤ Γ và yᵣ ≤ Bᵣ + Dᵣzᵣ với mọi r}.**

Ở cấu hình chính s = 0,16 và Γ = 1. Một vùng có thể dùng hết ngân sách, hoặc nhiều vùng chia nhau. Từng hồ sơ vẫn có thể khác dự báo, miễn tổng từng vùng nằm dưới biên thích hợp. Đây là giả định trực tiếp trên vốn tổng hợp. Ví dụ nếu u = 0,8 thì hai đầu cho xác suất 0,928 và 1. Nội suy đều cho 0,964, còn nhân u với 1,24 rồi chặn cho 0,992. Vì vậy phép bảo vệ không bao phủ mặc nhiên mọi đường nội suy hệ số sử dụng.

**Cận trong tập.** Khi Γ nguyên từ 0 tới 4, tổng lớn nhất là ΣBᵣ cộng Γ giá trị Dᵣ lớn nhất. Thật vậy, nếu Dᵢ > Dⱼ mà zᵢ < 1 và zⱼ > 0, chuyển min(1−zᵢ,zⱼ) từ j sang i không làm giảm tổng. Lặp theo thứ tự giảm dần rồi dùng hết ngân sách còn lại cho các D không âm. Từng vùng riêng đạt Bᵣ + Dᵣ khi Γ ≥ 1 và Bᵣ khi Γ = 0. Do đó với Γ = 1 chỉ cần bốn dòng ΣB + Dᵣ ≤ C và bốn dòng Bᵣ + Dᵣ ≤ R. Mỗi dòng phải đúng cho cùng danh mục, dù các vùng có thể đạt đỉnh trong những thế giới khác nhau. Thêm EL và số lượt rà soát tạo 10 dòng tài nguyên. Chúng cũng bảo đảm trần vốn danh nghĩa vì Kⱼ(1) ≤ Kⱼ(1+s).

Tăng s hoặc Γ làm miền khả thi co lại nên tối ưu nguyên của cùng mục tiêu danh nghĩa không thể tăng. Điều này không buộc điểm sau biến động hoặc chính giá trị nghiệm gần đúng phải biến thiên cùng chiều. Mô hình không đặt giới hạn cho EL sau biến động.

## 2. Cận ngoài tập

Dùng [a]₊ = max(a, 0). Phần thiếu E(y) = max([Σyᵣ−C]₊, Σ[yᵣ−R]₊) là hàm lồi và không giảm theo từng thành phần. Với Γ = 1, mọi y thuộc tập đều nằm dưới một tổ hợp lồi của bốn đỉnh vⁱ = B + Dᵢ eᵢ, vì có thể phân bổ ngân sách dư. Do đó **W = maxᵢ E(vⁱ)** là giá trị lớn nhất trên tập, kể cả đối với danh mục của đối chứng có thể vi phạm biên bảo vệ. Bộ kiểm tính riêng cực đại của từng hạng trong E.

Mỗi hạng tăng tối đa Σ[yᵣ−wᵣ]₊ khi đi từ w đến y. Hàm max vẫn giữ tính chất này. Chọn w gần nhất trong U theo chuẩn tổng trị tuyệt đối, có thể giảm từng wᵣ xuống min(wᵣ,yᵣ) vì tập đóng xuống. Suy ra

**E(y) ≤ W + dist₁(y,U).** Đối với phương án mới, W bằng 0 trong dung sai. Nếu sai số nằm ngoài tập thì phần thiếu có thể vẫn bằng 0.

Để tính khoảng cách, đặt nᵣ = [yᵣ−Bᵣ]₊. Với Dᵣ > 0 dùng cᵣ = min(1,nᵣ/Dᵣ), nếu không đặt cᵣ = 0. Từ tổng Σnᵣ trừ phần có thể che phủ lớn nhất ΣDᵣtᵣ trên 0 ≤ tᵣ ≤ cᵣ và Σtᵣ ≤ 1. Bộ chấm rót ngân sách theo D giảm dần. Bộ kiểm dùng công thức độc lập cho phần che phủ

**min theo τ ≥ 0 của τ + Σ cᵣ[Dᵣ−τ]₊.**

Mọi τ cho cận trên bằng cách tách Dᵣ = τ + (Dᵣ−τ). Chọn τ bằng D cuối cùng nhận ngân sách nếu dùng hết, hoặc 0 nếu còn dư, thì các vùng có D lớn hơn đã đầy và vùng có D nhỏ hơn không nhận thêm. Khi ấy cận đạt bằng. Chỉ cần thử 0 và bốn độ rộng. Ví dụ n = (3,5,9,0), D = (4,8,0,0) cho 5 + 4 × 3/8 = 6,5 được che phủ, khoảng cách là 17 − 6,5 = 10,5.

## 3. Cận trên của tối ưu nguyên tại lúc chốt

Đặt gⱼ = thu ròng dự báo + 0,02Kⱼ(1), A là ma trận các dòng tài nguyên, b là trần và Jᵢ là các hành động của hồ sơ i. Tối đa hóa Σgⱼxⱼ − 0,02C. Với **bất kỳ** vectơ giá p ≥ 0,

**Uₚ = pᵀb − 0,02C + Σᵢ max(0, max theo j ∈ Jᵢ của gⱼ − pᵀAⱼ)**

chặn trên cả nghiệm nguyên lẫn thư giãn tuyến tính. Thực vậy, cộng pᵀ(b−Ax) ≥ 0 vào mục tiêu, sau đó mỗi hồ sơ được lấy nhiều nhất phần dư tốt nhất hoặc giữ nguyên. Giá lấy từ đối dấu đạo hàm biên của bài toán cực tiểu hóa âm mục tiêu, chặn dưới tại 0. [Bộ kiểm](verify.py) nhận 10 giá theo thứ tự bốn trần tổng, bốn trần vùng, EL rồi công suất, tự dựng tất cả phần dư và so với cận. Tính hợp lệ của cận không đòi hỏi tin vào tuyên bố tối ưu của bộ giải. Giá rất lỏng vẫn cho cận hợp lệ.

**Cận khác với thiệt hại do làm tròn.** Hai đề xuất của hai hồ sơ, mỗi đề xuất cần 6 vốn và cho thu 5, trần 10, s = 0, trần vùng và EL đủ rộng. Chỉ lấy được một, giá trị 5 − 0,08 = 4,92. Thư giãn có thể lấy 5/3 đề xuất, điểm 25/3. Dù tìm được tối ưu nguyên, chênh tới cận vẫn dương.

## 4. Quy trình tính

1. Giải thư giãn tuyến tính với ràng buộc nhóm từng hồ sơ, biến không âm. Chuẩn bị sẵn nghiệm tham lam theo g chia cho số lớn hơn giữa 1 và hệ số tài nguyên lớn nhất của từng cột. Đây chỉ là quy tắc xếp thứ tự.
2. Giữ phần nguyên xⱼ ≥ 1 − 10⁻⁸ nếu khả thi. Mở lại từng hồ sơ, ưu tiên hồ sơ có biến phân số rồi đến chi phí cơ hội nhỏ theo giá đối ngẫu. Với một hồ sơ đang chọn, chi phí là phần dư tốt nhất trừ phần dư tốt nhất còn lại kể cả 0. Với hồ sơ trống, xét đối của phần dư tốt nhất. Bỏ các hành động có g ≤ 0 vì mọi hệ số tài nguyên đều không âm.
3. Liệt kê tối đa 4.096 tổ hợp của các hồ sơ mở lại, có lựa chọn giữ nguyên. Chọn tổ hợp khả thi tốt nhất trong lân cận. Bổ sung theo phần dư giảm dần, sau đó theo mật độ và thứ tự chỉ số. So giá trị khả thi của lõi, tham lam từ đầu, bổ sung lõi và bổ sung sau mở lại. Luôn giữ phương án giá trị lớn nhất. Đây là tìm kiếm cục bộ có cận, chưa chứng minh tối ưu nguyên toàn cục.
4. Nếu LP hết hạn, dùng tham lam khả thi, báo `TIME_LIMIT_FEASIBLE` và để trống giá cùng cận. Mốc 1 giây áp cho LP mới, không giới hạn cứng toàn API. Đây là trạng thái chẩn đoán nội bộ. Sau [RDL-46](REVIEW46.md), API chặn lượt hết hạn trước chấm, chỉ nhận trạng thái khả thi đủ cận. Các lỗi khác dừng và báo lỗi.

Với m đề xuất, h dòng tài nguyên và L tổ hợp độ dài tối đa k, phần ngoài LP cần O(m log m + hm + hLk) thời gian và O(hm + Lk) bộ nhớ cho số vùng cố định. Ma trận nhóm thưa có m phần tử khác 0. Chi phí LP phụ thuộc dữ liệu và số vòng lặp. Nếu tăng số vùng r, liệt kê mọi tập kích thước Γ cần số dòng bằng tổ hợp chập Γ của r. Có thể thay bằng biến phụ τ ≥ 0 và wᵣ ≥ max(0,Dᵣ−τ), ràng buộc ΣBᵣ + Γτ + Σwᵣ ≤ C. Lập luận ngưỡng như phần 2 chứng minh tương đương. Bản hiện tại chỉ dùng bốn vùng.

