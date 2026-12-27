# P01 · Giá trị tăng thêm và khoảng cận khi xử lý theo khối

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Bảng và số đo dưới đây giữ phạm vi 33 ca của hai mốc đầu. [Báo cáo đủ 34 ca](../../reports/scale_study/README.md) bổ sung một ca đo tải 10 triệu hồ sơ sau khi duyệt mốc. Đọc [bảng mở rộng](extended_cases.csv) và [kết quả kiểm](extended_claims.json) khi cần so từng ca.

**Kết luận cho nhóm 100.000.** Có 30/30 ca đạt điều kiện đăng ký. Khoảng cận thô giảm trung bình **93,5088%** theo ca. Cận dưới của mục tiêu mô hình tăng trung bình **6.242,57 đồng/ca**, tương ứng **0,0036371%** nếu lấy trung bình tỷ lệ. Chữ “giảm” ở số thứ nhất chỉ khoảng cách giữa hai cận. Lịch được đánh giá trên giá trị dự kiến của các lựa chọn. Thí nghiệm này không đo lợi nhuận phát sinh hoặc KPI ẩn.

Đọc [bảng 33 ca](cases.csv) theo `stage` và `position` đếm từ **1**. [Bảng tổng hợp](claims.json) có tử và mẫu của kiểm định, thống kê mô tả, cực trị và vị trí. Đối chiếu [đăng ký trước](../../research/scale_trial/PROTOCOL.md) và [mã kiểm số học](audit.py). Dữ liệu thô là gói đã qua kiểm riêng, không kèm trong thư mục này.

## Ba câu hỏi cần tách riêng

| Câu hỏi | 100.000 khách × 30 | 1.000.000 khách × 3 |
|---|---:|---:|
| Bao nhiêu ca đạt điều kiện thô? | 30/30 | 3/3, kiểm tải |
| G₀ → G₁ trung bình (đồng) | 14.489,83 → 709,30 | 147.698,33 → 5.319,00 |
| Trung bình tỷ lệ thu hẹp G | 93,5088% | 95,1126% |
| Tỷ lệ thu hẹp tính từ tổng G | 95,1048% | 96,3987% |
| Tổng tăng L do lịch mới (đồng) | 187.277 | 257.331 |
| Tổng giảm U do đổi giá chứng nhận (đồng) | 226.139 | 169.807 |
| Trung bình tỷ lệ tăng L | 0,0036371% | 0,0049978% |
| Tỷ lệ tăng L tính từ tổng L | 0,0036372% | 0,0049979% |
| Tăng L nhỏ nhất và lớn nhất (đồng) | 2.095 đến 11.617 | 72.601 đến 100.454 |
| Số ca còn tăng nếu xét sai số làm tròn | 30 | 3 |
| Khoảng cận tiền tố lớn nhất so với L của lịch chọn | 0,00070653% | 0,00041281% |

**① Cải thiện chứng nhận.** Ký hiệu L là cận dưới từ một lịch khả thi và U là cận trên từ giá tài nguyên. So sánh thô cố định G₀ = U₀ − L₀ và G₁ = U_nested − L_pooled **trước** dự phòng. Đạt khi G₀ > 0, 5G₁ ≤ 4G₀ và L_pooled ≥ L₀. G₀ = 0 tính trượt, không tính tỷ lệ. Tỷ lệ từng ca là (G₀ − G₁)/G₀. Tỷ lệ từ tổng cho ca có G₀ lớn trọng số lớn hơn.

**② Cải thiện giá trị lịch.** Theo đồng nguyên, G₀ − G₁ = (U₀ − U_nested) + (L_pooled − L₀). Tại mốc đầu, 187.277/413.416 ≈ 45,30% phần thu hẹp đến từ tăng cận dưới. Phần còn lại đến từ hạ cận trên. Tỷ lệ tăng mục tiêu dùng mẫu số L₀. Cả hai phép chia đều có trong bảng.

**③ Mức tăng mục tiêu trước khi làm tròn.** Một đồng bằng 10⁶ tick. Mỗi lựa chọn bị lấy sàn một lần. Với T tick cộng dồn và c lựa chọn, tổng điểm mô hình chưa làm tròn nằm trong [T, T+c] tick. Với lịch 0 và lịch mới p, hiệu nằm trong [Tₚ − T₀ − c₀, Tₚ − T₀ + cₚ]. Tỷ lệ tăng nằm trong [Tₚ/(T₀+c₀) − 1, (Tₚ+cₚ)/T₀ − 1]. Khoảng này dùng chính giá trị máy đã sinh trước khi lấy sàn, với giả thiết dữ liệu từng lựa chọn được ghi đúng. Các cột `model_delta_*_pct` làm tròn ra ngoài đến 10⁻⁹ điểm phần trăm. Tỷ lệ từ tổng điểm chưa làm tròn nằm trong **[0,003637278%, 0,003637311%]** và **[0,004997921%, 0,004997954%]**. Tỷ lệ từ tổng L nguyên đồng có thể nằm ngoài vì còn một bước lấy sàn sau khi cộng tick mỗi ca.

## Phản ví dụ và ràng buộc ngân sách

- **Ca 12** có tỷ lệ thu hẹp thấp nhất ở mốc 100.000. Từ 7.445 xuống 1.196 đồng, tức 83,9355%. **Ca 20** còn G₁ lớn nhất, 1.210 đồng.
- **Ca 18** cho thấy giá mới có thể làm cận trên xấu đi. U₀ = 171.438.645, U_nested = 171.439.392, cao hơn 747 đồng. L tăng 10.418 đồng, đủ để kéo G từ 10.771 xuống 1.100. Chọn cận nhỏ nhất hợp lệ sau dự phòng thì còn 353 đồng. Dùng 353 thay 1.100 trong kiểm định sẽ sai.
- **Ca 24** có mức tăng L thấp nhất. L₀ = 171.891.712, L_pooled = 171.893.807, tăng 2.095 đồng. Trước khi làm tròn, hiệu nằm trong [2.094,087164, 2.094,143153] đồng. Lịch chỉ chịu trần cuối vượt ngân sách tạm thời 9/10 lần quan sát, nhiều nhất 1.444.600 đồng. Ràng buộc tiền tố khiến giá trị tối ưu giảm trong khoảng [5.702, 7.886] đồng khi so với chỉ áp trần cuối.
- Ở mốc một triệu, lần 3 có tỷ lệ thu hẹp thấp nhất 93,0563%, G₁ lớn nhất 7.081 đồng và thời gian tính phí cao nhất 326,350 giây. Mức tăng L nhỏ nhất thuộc lần 1 với 72.601 đồng.

Trần tại cuối khối b là (600b, 1.500b, 2.200b, 25.000.000b), gồm ba kênh liên hệ và số đồng. Mỗi khối có 10.000 vị trí khách và danh mục 50 sản phẩm. Số cạnh là số lựa chọn ghép với kênh qua lọc. Trần tiền tố được kiểm **tại ranh giới khối**, không suy ra bảo đảm ở từng vị trí trong khối. Lịch `v0` và `pooled` tuân thủ mọi trần. Lịch `free` chỉ phải đạt trần cuối. Một lần vượt trần tiền tố làm lịch đó không đủ điều kiện xét cho bài tiền tố, kể cả khi sau này chi dưới trần.

| Chẩn đoán `free` | 100.000 | 1.000.000 |
|---|---:|---:|
| Ca có ít nhất một lần vượt tiền tố | 28/30 | 3/3 |
| Số mốc vượt tiền tố | 135/300 | 178/300 |
| Mức vượt tiền lớn nhất | 1.444.600 đồng | 4.050.300 đồng |
| Số lần vượt trần kênh | 0 | 0 |
| `free` được chọn khi áp trần cuối | 26/30 | 3/3 |
| Ca chứng minh được giảm tối ưu do tiền tố | 19/30 | 2/3 |

Cho bài trần cuối F và tiền tố P, hiệu giá trị tối ưu F* − P* nằm trong [max(0, L_F − U_P), U_F − L_P]. Cận dưới bằng 0 chưa đủ kết luận hai tối ưu bằng nhau. Khi áp tiền tố, lịch `pooled` thắng cả 33 lần. Với bài áp trần cuối chỉ được lấy giá hằng `v0`, `shared` để chặn trên. Giá lồng `nested` có thể dùng thêm cho bài tiền tố vì giảm dần theo từng tài nguyên. Với trần Cᵢ và giá pᵢ, tổng pᵢ·(Cᵢ − Cᵢ₋₁) bằng p_B·C_B cộng tổng (pᵢ − pᵢ₊₁)·Cᵢ cho i < B. Các hệ số của Cᵢ đều không âm. Dùng đẳng thức này để kiểm lại độc lập tổng chi phí tài nguyên trước khi cộng phần dư. Chứng nhận chỉ bảo đảm một khoảng. Không có tuyên bố tối ưu toàn cục.


## Cỡ mẫu và ý nghĩa kiểm định

Ba ca lớn dùng lại ba vị trí đầu trong 30 lần rút. Cả 30 bản ghi khối đầu tương ứng (10 mỗi ca) trùng nội dung hoàn toàn ở lượt đầu. Lượt sau có thể đổi lịch do quy mô và giá thay đổi. Tổng khối xử lý là 600, tương ứng 6.000.000 vị trí và 107.252.494 cạnh, mỗi đầu vào khối chỉ đếm một lần cho một ca. Trừ phần lặp có 570 khối theo cặp vị trí rút và chỉ số khối, tương ứng 5.700.000 vị trí và 101.885.326 cạnh. Các số này không đếm người thật, không cộng các lần giải lại.

Phép kiểm chính dùng đúng 30 lượt đầu tại mốc 100.000. Nếu rút đồng đều không hoàn lại từ N = 2⁶² vị trí và kết quả của từng vị trí cố định, xác suất đuôi dưới giả thuyết không quá nửa vị trí đạt lớn nhất tại K = N/2. Cộng C(K,j) C(N−K,30−j) với j từ số đạt đến 30 rồi chia C(N,30). Đuôi tại 19 là 0,1002442, tại 20 là 0,0493686. Với 30 đạt, 0 trường hợp G₀ bằng 0, p một phía xấp xỉ 9,31323 × 10⁻¹⁰. Mã kiểm dùng số nguyên cho quyết định. Kiểm được miền, thứ tự, tính phân biệt, quan hệ lồng và cam kết. Dấu băm không chứng minh được cách lấy mẫu đồng đều hay việc công bố đúng thời điểm. Thay môi trường, lời giải phụ thuộc giới hạn thời gian, chọn lại sau quan sát hoặc mở thêm mẫu để gộp vào phép kiểm có thể làm hỏng diễn giải. P không đo xác suất sinh lợi.

## Thời gian và tài nguyên theo nhật ký

| Chỉ tiêu | 100.000 | 1.000.000 |
|---|---:|---:|
| Tổng đến DONE, gồm đo v0 riêng (giây) | 589,667 | 534,943 |
| Kiểm bổ sung, gồm phát lại (giây) | 413,343 | 432,366 |
| Tổng tính vào hạn ca (giây) | 1.003,009 | 967,309 |
| Trung bình mỗi khối theo tổng (giây) | 3,343 | 3,224 |
| Ca chậm nhất / hạn ca (giây) | 36,915 / 180 | 326,350 / 600 |
| CPU cộng các lượt ghi nhận (giây) | 975,313 | 946,031 |
| Đỉnh tiến trình lớn nhất / trần (MiB) | 128,340 / 512 | 127,723 / 768 |
| Byte logic lớn nhất gồm tệp v0 tạm / trần | 362.981 / 16 MiB | 3.593.914 / 32 MiB |

`CHECKED.elapsed_s` đã gồm `DONE.elapsed_s` và `recheck_s`. Cộng hai trường elapsed sẽ đếm lặp. Tổng tính vào hạn của 33 ca là 1.970,318 giây. Điểm chụp đỉnh RAM có thể kế thừa đỉnh trước trong cùng tiến trình. Lấy lớn nhất, không cộng. Tệp tạm v0 có số byte ghi nhận, không có trong ZIP để đo lại. Thời gian kiểm độc lập bên ngoài sổ, chờ duyệt, đóng và mở ZIP cũng như thời gian trọn lệnh không suy ra từ hai tệp. Số giây mỗi khối là thương của hai tổng. Không có dấu thời gian tách cho từng khối. Mã dừng tìm giá cục bộ `2` xuất hiện 41/14/7 lần ở nhóm đầu và 47/3/2 ở nhóm sau theo thứ tự v0/pooled/free. Không diễn giải mọi lần tìm giá là hội tụ. Cận được kiểm theo giá đã ghi.

## Chạy lại bằng Python 3.10 trở lên

Đứng tại thư mục gốc của bản mã. Hai đường dẫn trong ví dụ là tệp đã tải riêng, không cần đặt vào kho mã.

```sh
python -B -S -X utf8 -m unittest quality.scale_claims.test_claims -v
python -B -S -X utf8 -m quality.scale_claims --archive scale-1m.zip --compare scale-1m.json --check
```

Lệnh hai đọc ZIP bằng thư viện chuẩn, không giải nén ra đĩa, không nhập mô-đun tối ưu hóa. Mặc định chỉ nhận SHA-256 `ab1ba8846c8cead555b37a4f4a9c1f8b0ee41c9f90ae52c7cc17ae3a8a2d7256`. Bỏ `--compare` và `--check` để chỉ dựng kết quả từ ZIP trong RAM. `--check` đối chiếu cả hai bảng trong thư mục này sau khi kiểm tệp bàn giao. Thay bằng `--write` để tạo bảng khi chưa có, không ghi đè. Chỉ sau khi có phê duyệt và dấu tin cậy riêng cho gói đủ các mốc mới thêm `--extended-sha256` kèm dấu đó và chỉ định hai tệp tương ứng. Nhánh mở rộng buộc khớp sổ qua mốc một triệu, dùng tên `extended_claims.json` và `extended_cases.csv`. Nhánh này đã chạy với `scale-10m.zip` sau khi chốt mốc thứ ba. [Lệnh kiểm](../../reports/scale_study/README.md) dùng dấu của riêng gói đó.

### Phạm vi kiểm

1. Đối chiếu SHA gói, 2.671 thành viên, 1.299 bản ghi cùng biên nhận, 72 sự kiện, chuỗi trước sau và cam kết thứ tự. Sổ chứa định danh phục vụ phép kiểm. Các bảng đầu ra chỉ xuất vị trí.
2. Từ lượt đầu và chứng cứ LP, dựng lại hỗn hợp cột, mục tiêu gốc và đối ngẫu giới hạn, trần đã làm tròn và giá nguyên. So sánh cấu trúc và số liệu rời rạc chính xác. Khi đối chiếu riêng số thực chẩn đoán LP với bên giao, cho sai khác tối đa 10⁻⁶ ở đơn vị nghìn đồng hoặc số lượt, tương đương 10⁻³ đồng cho phần dư tiền. Tự kiểm chứng thư LP theo ngưỡng giao thức. LP trên cột giới hạn không phải cận toàn bài.
3. Lượt sau kiểm chỉ số trong miền và không trùng, chênh tồn tài nguyên, số liên hệ, sàn điểm v0 khớp tổng cũ trong sai số mỗi lựa chọn, trần từng mốc, cộng dồn phần dư và giá. Phần dư phải ít nhất đủ chặn từng lịch và từng cột đã lưu. Cộng tiền, giá, cận, chọn lịch và kiểm định bằng số nguyên. Sau khi tính mới đối chiếu bản ghi tổng, DONE và CHECKED, cuối cùng mới đọc JSON bàn giao.
4. Không tái tạo từng cạnh hoặc giải lại. Gói thiếu ma trận giá trị, khách sở hữu cạnh và chi phí riêng để độc lập xác minh lựa chọn tốt nhất từng khách, điều kiện đủ hoặc mọi tổng phần dư. Không thể khẳng định lịch thỏa điều kiện từng khách chỉ từ chỉ số cạnh không trùng. Phần kiểm này bổ sung cho lượt kiểm trên dữ liệu tái tạo. Các nhận định về chất lượng lịch và giá trị tối ưu có điều kiện theo tính đúng của dữ liệu gốc cùng phần dư.
