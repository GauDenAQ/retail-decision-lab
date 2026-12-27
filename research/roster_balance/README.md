# P09 · Xếp ca khi chưa biết hồ sơ sẽ đến sớm hay muộn

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Lịch 27 người sớm và 41 người muộn giảm thiệt hại khi hồ sơ đến sớm hai giờ, nhưng có giá phải trả vào ngày thường.** Giữ nguyên cách nhận việc theo hạn gần nhất (EDF), lịch này giúp thêm trung bình 232 hồ sơ đúng hạn mỗi ngày đến sớm hai giờ so với lịch dự báo 17 + 51. Lịch cố định 34 + 34 vẫn hơn lịch mới 47,95 hồ sơ trong tình huống đó. Ngày thường, lịch mới thua lịch dự báo 62,20 hồ sơ, trong đó 59,55 do tăng tồn và 2,65 do tăng số xong muộn.

Đây là **nghiên cứu phát triển**, dùng lại 20 hạt 2201–2220 của [phân tích trước](../p09_followup/README.md). Đã biết điểm yếu của lịch dự báo trước khi đề xuất phương pháp. [Giao thức](PROTOCOL.md) cố định tiêu chí, cách phá hòa, dữ liệu và phép so trước khi tính lịch mới. Chưa có xác nhận ngoài mẫu. Không thay điểm P09 đã công bố.

## Một quyết định trước ngày làm việc

Cả ba lịch dùng đúng 68 người cho 750 hồ sơ, mỗi người làm 360 phút. Ca sớm chạy từ phút 0 tới 360, ca muộn từ phút 240 tới 600. Có 17 người cho mỗi nhóm kỹ năng 0, 1, 2 và 17 người đa năng thuộc nhóm 3. Lịch được tính một lần trước khi sinh các ngày rồi giữ nguyên cho mọi hạt và tình huống.

| Lịch | Người ca sớm theo nhóm 0, 1, 2, 3 | Sớm + muộn | Số người đổi ca so với cố định | Tiêu chí |
|---|---|---:|---:|---|
| Cố định (`fixed`) | 9, 8, 9, 8 | 34 + 34 | 0 | Luân phiên trong từng nhóm |
| Dự báo (`roster`) | 4, 4, 4, 5 | 17 + 51 | 35 | Phủ nhiều phút nhất nếu không dịch giờ |
| Cân bằng (`balanced`) | 3, 8, 8, 8 | 27 + 41 | 7 | Giảm mức mất phủ lớn nhất khi chưa biết giờ đến |

Lịch dự báo giữ nguyên [hàm xếp ca P09](../../projects/P09/model.py), kể cả việc lấy các mã đầu tiên trong từng nhóm cho ca sớm. Vì vậy số người thực sự đổi ca là 35 dù tổng ca sớm chỉ giảm 17. Lịch cân bằng giữ phân công cũ khi có thể. Số người đổi ca chỉ tham gia phá hòa cho lịch mới. Với cả ba lịch, đánh giá đều dùng EDF, tương ứng với `fixed_edf` và `roster_edf` của nghiên cứu trước. Không trộn số của FIFO hay Slack vào phép so này.

[Hàm chọn lịch](policy.py) chỉ nhận `history` và `staff`. Lịch sử ở đây là bảng phút kỳ vọng dựng theo [công thức của bộ sinh](../../projects/P09/model.py). Bảng tính cả tải làm lại trung bình theo kỹ năng nhưng đặt tải đó ở giờ gốc. Không biết ngày mai, độ dịch thật, hạn, số rút làm lại hay hồ sơ cụ thể. Mỗi giờ nguồn $h$ chuyển cả tải sang $\min(9,\max(0,h+\delta))$, cộng dồn ở hai đầu. Trong ngày mô phỏng, vẫn giữ phút lẻ của mỗi hồ sơ, tính lại hạn từ lúc đến và chặn ở phút 600. Do đó $\delta=+2$ vừa dồn việc cuối ngày vừa làm ngắn thời gian còn lại.

## Kết quả trên hồ sơ

Trung bình theo ngày của 20 cặp cùng hạt tại mỗi độ dịch. Đúng hạn, xong muộn, tồn và chờ trên 120 phút đều đếm hồ sơ. Hai cột p50 và p95 là trung bình của các phân vị **từng ngày**, đơn vị phút. Bảng làm tròn đến hai chữ số thập phân. [Sổ ngày](evidence/days.csv) giữ cả số cần làm lại, số đã làm lại và tổng phút thực làm. [Tổng hợp](evidence/summary.json) có mọi hiệu ghép và cực trị.

| δ (giờ) | Lịch | Đúng hạn | Xong muộn | Tồn | p50 | p95 | Chờ > 120 phút |
|---:|---|---:|---:|---:|---:|---:|---:|
| −2 | Cố định | 734,10 | 15,65 | 0,25 | 11,40 | 109,01 | 21,65 |
| −2 | Dự báo | 454,15 | 295,35 | 0,50 | 79,28 | 156,56 | 172,55 |
| −2 | Cân bằng | 686,15 | 62,85 | 1,00 | 42,08 | 130,17 | 62,00 |
| −1 | Cố định | 614,95 | 63,15 | 71,90 | 3,50 | 146,15 | 67,00 |
| −1 | Dự báo | 710,90 | 37,55 | 1,55 | 21,53 | 100,44 | 17,10 |
| −1 | Cân bằng | 708,15 | 17,65 | 24,20 | 7,98 | 110,98 | 24,70 |
| 0 | Cố định | 545,75 | 34,95 | 169,30 | 5,90 | 136,73 | 58,95 |
| 0 | Dự báo | 692,70 | 4,95 | 52,35 | 5,78 | 72,26 | 0,60 |
| 0 | Cân bằng | 630,50 | 7,60 | 111,90 | 5,00 | 107,26 | 20,15 |
| +1 | Cố định | 504,00 | 4,15 | 241,85 | 4,70 | 93,48 | 4,90 |
| +1 | Dự báo | 600,90 | 3,60 | 145,50 | 2,20 | 47,64 | 0,00 |
| +1 | Cân bằng | 552,20 | 3,20 | 194,60 | 2,40 | 69,30 | 0,05 |
| +2 | Cố định | 432,90 | 1,95 | 315,15 | 10,53 | 56,87 | 0,00 |
| +2 | Dự báo | 500,85 | 2,10 | 247,05 | 2,10 | 42,06 | 0,00 |
| +2 | Cân bằng | 468,60 | 1,90 | 279,50 | 5,05 | 48,61 | 0,00 |

**Chênh lệch số đúng hạn mỗi ngày.** Mỗi ô là trung bình của vế trái trừ vế phải, sau đó là số ngày thắng/hòa/thua của vế trái. Hai cột cuối chỉ xét cân bằng trừ dự báo.

| δ | Cân bằng − dự báo | Cân bằng − cố định | Dự báo − cố định | Khoảng t mô tả 95% | Hiệu thấp nhất (hạt) |
|---:|---:|---:|---:|---:|---:|
| −2 | +232,00 · 20/0/0 | −47,95 · 0/0/20 | −279,95 · 0/0/20 | [210,75 đến 253,25] | +163 (2218) |
| −1 | −2,75 · 9/2/9 | +93,20 · 20/0/0 | +95,95 · 20/0/0 | [−15,81 đến 10,31] | −58 (2210) |
| 0 | −62,20 · 0/0/20 | +84,75 · 20/0/0 | +146,95 · 20/0/0 | [−65,76 đến −58,64] | −72 (2205) |
| +1 | −48,70 · 0/0/20 | +48,20 · 20/0/0 | +96,90 · 20/0/0 | [−51,26 đến −46,14] | −59 (2217) |
| +2 | −32,25 · 0/0/20 | +35,70 · 20/0/0 | +67,95 · 20/0/0 | [−34,31 đến −30,19] | −41 (2201) |

Khi đến sớm một giờ, hiệu trung bình gần 0 nhưng cân bằng tăng tồn 22,65 và giảm số xong muộn 19,90. Khoảng t ghép ở đây chứa 0. Từng khoảng dùng $\bar d \pm 2{,}093024054408263\,s_d/\sqrt{20}$ với 19 bậc tự do. Năm tình huống dùng lại cùng nhiễu của 20 ngày. Không có 100 ngày độc lập, không hiệu chỉnh nhiều so sánh và không tính bất định do chọn đề sau khi đã thấy kết quả cũ.

| Lịch | Trung bình thấp nhất theo δ | Ngày đơn thấp nhất (hạt, δ) | Trung bình nếu năm tình huống ngang nhau |
|---|---:|---:|---:|
| Cố định | 432,90 (+2) | 418 (2218, +2) | 566,34 |
| Dự báo | 454,15 (−2) | 331 (2209, −2) | 591,90 |
| Cân bằng | 468,60 (+2) | 450 (2211, +2) | 609,12 |

Mức thấp nhất của các trung bình tăng 14,45 so với dự báo. Hai mức thấp nhất này thuộc **hai tình huống khác nhau**. Không có độ dịch nào mà lịch cân bằng đứng đầu về trung bình đúng hạn. Trọng số đều là một phép thử độ nhạy. Chưa biết tần suất thật của từng kiểu ngày.

### Hai ngày để tự phản biện sau khi xem kết quả

- **Hạt 2209, δ = −2.** Cố định và dự báo đều phục vụ 22.683 phút, cùng tồn một hồ sơ nhưng lần lượt có 718 và 331 hồ sơ đúng hạn. Làm đủ phút không đảm bảo đúng lúc. Cân bằng đạt 618, kém cố định 100 hồ sơ.
- **Hạt 2211, δ = +2.** Cân bằng có 450 đúng hạn, 2 muộn và 298 tồn, gồm 280 chưa bắt đầu cùng 18 chưa xong lượt làm lại. Trong 317 hồ sơ tới giờ cuối, 292 còn tồn. Riêng 132 hồ sơ có giờ đến cộng thời lượng lượt đầu vượt 600 nên kể cả nhận ngay cũng không xong. Dù p95 chỉ 50 phút và không ai chờ trên 120 phút, tồn vẫn lớn vì thời gian chờ chỉ ghi đến lúc đóng cửa. Đây là lý do cần báo cả hai chỉ tiêu.

[Kiểm thử](test_roster_balance.py) dựng lại hai ví dụ. Chúng minh họa cách đọc số, không dùng để lựa chọn lịch.

## Chứng minh cho mô hình phủ phút

Mỗi ô lịch sử được đổi thành số nguyên theo đơn vị 0,01 phút trước phép dịch. Sai lệch lớn hơn $10^{-8}$ phút so với lưới bị từ chối. Mỗi người đóng góp 6.000 đơn vị mỗi giờ trong ca. Chỉ số giờ bắt đầu ở 0. Với bộ số người ca sớm $x=(x_0,x_1,x_2,x_3)$, số đang làm của nhóm $k$ là $x_k$ ở giờ 0–3, 17 ở giờ 4–5 và $17-x_k$ ở giờ 6–9. Trong mô hình này, phút chia nhỏ được và không chuyển giữa các giờ.

Gọi $d_i$ là tải của kỹ năng $i$, $a_i$ là năng lực chuyên viên tương ứng, $f$ là năng lực đa năng cùng giờ, cùng đơn vị. Đặt $S=\sum_{i=0}^2\min(a_i,d_i)$ và $D=\sum_i d_i$. Mọi phương án đều phục vụ tối đa $D$ và tối đa $S+f$. Cấp hết phần chuyên viên làm được rồi bù phần thiếu bằng đa năng cho đúng $S+\min(f,D-S)$, đạt cả cận kết hợp. Giải từng giờ rồi cộng là chính xác vì các giờ không chia sẻ phút. Phép tính này không áp đặt thứ tự nhận việc của mô phỏng.

[Bộ kiểm](certificate.py) tính theo chiều khác. Mọi tập kỹ năng $A$ có lượng không phục vụ tối thiểu bằng một cận dưới $\sum_{i\in A}(d_i-a_i)-f$. Lấy số lớn nhất giữa 0 và bảy cận đó cho đúng phần thiếu vì có thể chọn tập gồm mọi kỹ năng thiếu chuyên viên. Kiểm cả 524.880 giá trị từ 104.976 bộ và năm độ dịch, với thứ tự duyệt ngược.

Gọi $C_\delta(x)$ là tổng phủ cả ngày, $M_\delta=\max_x C_\delta(x)$ và $R_\delta(x)=M_\delta-C_\delta(x)$. Mốc $M_\delta$ dùng **lịch sử đã dịch**, chỉ biết độ dịch. Không có dữ liệu về hồ sơ ngày thật trong mốc này. Duyệt $18^4$ bộ thay cho $2^{68}$ lịch cá nhân vì người cùng nhóm, cùng ca đóng góp như nhau cho mô hình phút. Tính bằng số nguyên 64 bit, tải tối đa được phép là một triệu phút mỗi ô, tổng 30 ô không vượt $3\times10^9$ đơn vị. Lưới lưu theo bộ số và năm độ dịch, thời gian tỷ lệ với số bộ nhân số giờ, số kỹ năng và số độ dịch.

| δ | Mốc tối đa (phút) | Một bộ ca sớm đạt mốc | Mất của cố định | Mất của dự báo | Mất của cân bằng |
|---:|---:|---|---:|---:|---:|
| −2 | 19.616,64 | (5, 9, 10, 17) | 546,72 | 3.329,28 | 1.529,28 |
| −1 | 18.294,72 | (0, 4, 9, 17) | 0,00 | 1.264,80 | 142,56 |
| 0 | 18.188,64 | (0, 0, 2, 15) | 1.436,16 | 0,00 | 596,16 |
| +1 | 18.629,28 | (0, 0, 0, 6) | 2.815,20 | 359,04 | 1.555,20 |
| +2 | 16.091,52 | (0, 0, 0, 6) | 2.480,64 | 359,04 | 1.477,44 |
| Lớn nhất | | | 2.815,20 | 3.329,28 | **1.555,20** |
| Tổng | | | 7.278,72 | 5.312,16 | **5.300,64** |

Theo thứ tự tiêu chí đã chốt, có 656 bộ cùng mức mất lớn nhất thấp nhất. Trong số này 600 bộ đạt tổng mất thấp nhất, 84 bộ chỉ phải đổi ca 7 người. Chọn bộ nhỏ nhất theo thứ tự từ điển, tức (3, 8, 8, 8). Số người phải đổi tối thiểu bằng tổng chênh tuyệt đối với số người sớm cũ của từng nhóm, vì mỗi thay đổi dịch đúng một người trong nhóm đó và có thể giữ lại mọi người còn phù hợp. Ưu tiên giữ người vốn làm sớm rồi ưu tiên mã nhỏ trong mỗi nhóm đồng hạng cho ca sớm để có mảng ca nhỏ nhất từ điển. [Chứng thư](evidence/plans.json) lưu cả mảng ca. Khi δ = 0 có 392 bộ đạt mốc. So sánh hồ sơ dùng đúng nghiệm gốc của P09, không suy rộng cho mọi cách phá hòa.

### Kiểm cận bằng một biến

Thử cho cả 68 người làm mọi kỹ năng. Với $E$ người ca sớm, mỗi giờ được phủ tối đa bằng số nhỏ hơn giữa tổng tải giờ đó và công suất $60E$, $60\times68$ hoặc $60(68-E)$ tùy đoạn. Cộng các số nhỏ hơn này thành $U_\delta(E)$. Vét 69 giá trị $E$ thu được cực đại đúng bằng từng mốc trong bảng. Các bộ chứng minh ở trên đạt từng mốc kể cả khi áp lại giới hạn kỹ năng.

- Nếu $E\le26$ và $\delta=-2$, cả bốn giờ đầu đều có tải trên 1.560 phút. Tăng $E$ một người đến 26 giúp thêm 240 phút đầu ngày và mất tối đa 120 phút cuối ngày vì hai giờ cuối trống. Do đó phủ không vượt $U_{-2}(26)=17.907,36$ phút. Mất ít nhất $19.616,64-17.907,36=1.709,28$ phút.
- Nếu $E\ge27$ và $\delta=+1$, tải lớn nhất trong bốn giờ đầu là 1.542,24 phút, thấp hơn 1.620 phút. Tăng $E$ nữa không thêm phủ đầu ngày và làm giảm phủ cuối ngày. Phủ không vượt $U_{+1}(27)=17.074,08$ phút. Mất ít nhất $18.629,28-17.074,08=1.555,20$ phút.

Bộ đã chọn đạt cận 1.555,20 phút, đồng thời đạt cả năm $U_\delta(27)$. Số người ca sớm tối ưu theo tiêu chí thứ nhất là duy nhất, cách phân nhóm thì còn nhiều. **Cận chỉ đúng cho phút phủ**, không phải cận trên hay dưới của số hồ sơ đúng hạn.

### Ví dụ tay và phản ví dụ

Một người đa năng, giờ 5 cần 20 phút ở mỗi kỹ năng, các giờ khác trống. Khi dịch từ −2 tới +2, giờ có tải lần lượt là 3, 4, 5, 6, 7. Ca sớm phủ (60, 60, 60, 0, 0) phút, ca muộn phủ (0, 60, 60, 60, 60). Cùng mất lớn nhất 60 phút. Ca muộn thắng nhờ tổng mất 60 thay vì 120 phút.

Xét riêng một ngày nhỏ với một chuyên viên, không làm lại. Việc A tới phút 180 cần 60 phút và hạn 240. B, C cùng tới phút 360, mỗi việc cần 15 phút và hạn 420. Theo tải giờ đến, ca sớm phủ 60 phút, ca muộn 30. Dùng EDF, ca sớm chỉ kịp A. Ca muộn xong A lúc 300, trễ hạn, rồi kịp cả B và C. Thứ hạng đảo chiều.

## Cách chấm, tái lập và giới hạn

[Máy mô phỏng P09](../../projects/P09/queueing.py) chỉ giao việc đã sẵn sàng, đúng kỹ năng và còn đủ phút liên tục. Chuyên viên nhận trước người đa năng, rồi theo giờ kết ca và mã người. Trong số việc hợp lệ, EDF chọn hạn gần nhất rồi đến thời điểm sẵn sàng và mã hồ sơ. Sau khi xong lượt đầu mới mở số rút làm lại với xác suất 16%. Nếu phải làm lại, chờ 12 phút để sẵn sàng, chuyển sang kỹ năng kế tiếp theo vòng, thời lượng bằng nửa lượt đầu làm tròn lên, giữ hạn gốc. Số rút tiềm ẩn giống nhau, số yêu cầu làm lại đã biết có thể khác vì một số lượt đầu chưa xong.

Tổng đúng hạn, xong muộn và tồn luôn bằng 750. Đồng hồ chờ cộng các khoảng từ lúc sẵn sàng đến lúc nhận việc hoặc đóng cửa, không cộng thời gian phục vụ và 12 phút trước khi sẵn sàng làm lại. Nếu lượt sau chưa về trước khi đóng cửa thì vẫn tính tồn. Phân vị nội suy tuyến tính theo vị trí $(750-1)q$ tính từ 0. Chỉ đếm chờ dài khi vượt hẳn 120 phút.

Chạy từ gốc kho trong môi trường dự án đã cài [phiên bản khóa](../../requirements.lock). Trên Windows có thể thay `python` bằng đường dẫn đến trình thông dịch của môi trường đó.

```powershell
python -B -m research.roster_balance --plan
python -B -m research.roster_balance --case 2211 2 balanced
python -B -m research.roster_balance --case 2209 -2 roster --full
python -B -m research.roster_balance --check
python -B -m pytest research/roster_balance -q -p no:cacheprovider
```

- `--case` chỉ nhận hạt 2201–2220, độ dịch nguyên −2 đến 2 và tên lịch trong bảng. `--full` in cả lịch và nhật ký. `--check` kiểm toàn bộ sổ. `--record` chỉ ghi lần đầu khi chưa có thư mục `evidence`, đọc kiểm lại ở thư mục tạm rồi đổi tên. Cả hai lệnh toàn bộ đều báo số dòng khớp nghiên cứu trước. Nếu phiên bản bộ giải chọn nghiệm đồng hạng khác, không tự thay thế chứng cứ đã lưu.
- [Sổ nén](evidence/traces.zip) chứa 300 tệp `{delta}/{seed}/{policy}.json`. [Dấu kiểm](evidence/manifest.json) bao gồm giao thức, mã dùng để đo, nguồn trước và dữ liệu. Với mỗi thành viên ZIP theo thứ tự hạt, độ dịch, lịch, nối tên ASCII, byte 0 và 32 byte SHA-256 của nội dung giải nén rồi lấy SHA-256 của toàn chuỗi. Đối chiếu văn bản ngoài ZIP sau khi chuyển CRLF thành LF. Đây là dấu nhất quán nội bộ, không phải chứng thực thời điểm từ bên ngoài.
- [Bộ kiểm](archive.py) dựng lại mỗi ngày từ hạt, yêu cầu chung nhiễu, so lịch đã lưu với lịch tính lại và đối chiếu nhật ký với cả máy sự kiện lẫn [đồng hồ từng phút](../p09_followup/trace.py). [Sổ P09](../../projects/P09/audit.py) và [phép cộng độc lập](experiment.py) phải cho cùng số. Khớp 300/300 nhật ký và 80/80 dòng EDF cũ tại −2 và 0, gồm cả dấu đầu vào và nhật ký. [Kiểm thử](test_roster_balance.py) còn vét từng lịch cá nhân và cách chia thời gian trên bài nhỏ, sửa sai nhật ký, thay dữ liệu tương lai và kiểm lại quyết định đã ra.
- Windows, Python 3.10.7, NumPy 2.2.6, SciPy 1.15.3, một luồng. Lượt ghi gồm đọc lại mất 19,628 giây, CPU 19,406 giây, đỉnh 95,32 MiB. Lượt `--check` riêng mất 9,528 giây, CPU 9,438 giây, đỉnh 91,88 MiB. Thời gian không gồm khởi động Python và nạp thư viện. Đây là phép đo cục bộ. Bộ 30 kiểm thử gồm cả đối chiếu năm bảng trong tài liệu này với chứng cứ đã lưu.

**Điều cần đo tiếp.** Cần chốt trước mức tồn và thời gian chờ chấp nhận được, tách yêu cầu chưa được nhận khỏi lượt làm lại tồn, rồi kiểm trên các ngày chưa dùng để chọn phương pháp. Dịch đồng loạt và chặn giờ chỉ là một kiểu sai dự báo. Chưa xét vắng người, nghỉ giữa ca, chi phí đổi ca, tải chuyển sang ngày sau hay thay đổi cơ cấu kỹ năng. Kết quả chưa đủ để đề xuất lịch vận hành thật.
