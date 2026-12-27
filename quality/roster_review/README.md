# P09 · Khi nào nên đổi bảy người sang ca muộn?

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Trong 20 ngày phát triển, chưa có lịch dẫn đầu ở mọi mức dịch giờ.** Khi hồ sơ đến sớm hai giờ, lịch cố định dẫn đầu. Trong bốn tình huống còn lại, lịch tối ưu theo dự báo ban đầu dẫn đầu. Lịch cân bằng đứng giữa cả năm lần so sánh, nhưng có điểm bình quân cao nhất khi năm tình huống được đặt trọng số bằng nhau. Câu hỏi ra quyết định là mức ưu tiên dành cho rủi ro dồn việc đầu ngày.

Đã tính lại **300/300 nhật ký** và **80/80 dòng EDF ở nghiên cứu cũ**, gồm dấu dữ liệu lẫn nhật ký. Hai đường tính chính xác độc lập cùng chọn số nhân sự ca sớm theo nhóm **(3, 8, 8, 8)**. Chứng minh tối ưu áp dụng cho số phút dự báo có thể chia nhỏ. Hồ sơ thực thi đòi hỏi đủ phút **liên tục**, đúng người và kịp hạn.

[Đăng ký phân tích phát triển](../../research/roster_balance/PROTOCOL.md) · [Kết quả kiểm độc lập](review.json) · [Từng ngày](../../research/roster_balance/evidence/days.csv) · [Bảng cũ](../../research/p09_followup/days.csv)

## Đọc kết quả theo ngày

Có ba lịch và một luật nhận việc chung. EDF ưu tiên hạn gần nhất trong những hồ sơ đã đến, đúng kỹ năng và kịp hoàn tất trước khi hết ca. Mỗi ngày phát sinh 750 hồ sơ. Hai ca dài 360 phút bắt đầu ở phút 0 và 240, dùng cùng 68 nhân sự. Mỗi hàng là trung bình của 20 ngày, ghép cùng hạt trong mọi phép so. P95 là trung bình của phân vị 95% chờ từng ngày.

| Dịch giờ | Đúng hạn cố định | Theo dự báo | Cân bằng | Cân bằng trừ dự báo | Tồn cân bằng | P95 chờ cân bằng (phút) |
|---:|---:|---:|---:|---:|---:|---:|
| −2 | **734,10** | 454,15 | 686,15 | +232,00 | 1,00 | 130,17 |
| −1 | 614,95 | **710,90** | 708,15 | −2,75 | 24,20 | 110,98 |
| 0 | 545,75 | **692,70** | 630,50 | −62,20 | 111,90 | 107,26 |
| +1 | 504,00 | **600,90** | 552,20 | −48,70 | 194,60 | 69,30 |
| +2 | 432,90 | **500,85** | 468,60 | −32,25 | 279,50 | 48,61 |
| Trung bình đều | 566,34 | 591,90 | **609,12** | +17,22 | | |
| Trung bình thấp nhất theo tình huống | 432,90 | 454,15 | **468,60** | | | |

- Ở −2, lịch cân bằng thắng dự báo cả 20 ngày. Chênh lệch 232 hồ sơ đúng hạn khớp với giảm 232,50 hồ sơ xong muộn và tăng 0,50 hồ sơ tồn. Cân bằng vẫn kém lịch cố định 47,95 hồ sơ.
- Ở −1, lịch cân bằng thắng 9 ngày, hòa 2 và thua 9 so với dự báo, bình quân kém 2,75 hồ sơ. Khoảng t mô tả 95% là [−15,81, 10,31] hồ sơ/ngày. Tại 0, cân bằng thua dự báo cả 20 ngày, do tăng 59,55 hồ sơ tồn và 2,65 hồ sơ xong muộn. P95 chờ tăng 35 phút.
- Ở +2, lịch cân bằng **không có hồ sơ chờ quá 120 phút** nhưng tồn bình quân 279,50 hồ sơ. Lượng hồ sơ đến rất muộn làm thời gian chờ đo đến phút 600 bị cắt ngắn. Với 130,95 hồ sơ/ngày, ngay cả lượt đầu cũng không đủ thời gian hoàn thành nếu bắt đầu tức thì. Cận trên số đúng hạn là 596,90 khi giả sử không ai phải xếp hàng, tính cả thời lượng sửa và 12 phút chờ chuẩn bị của những hồ sơ cần sửa. Đây là chẩn đoán sau chấm, dùng thông tin ẩn về sửa việc để giải thích trần vật lý. Không có thông tin đó trong quyết định trước ngày.
- Trường hợp thấp nhất cho từng lịch lần lượt là 418 hồ sơ (cố định, 2218, +2), 331 (dự báo, 2209, −2), 450 (cân bằng, 2211, +2). Lấy trung bình trước rồi xét tình huống xấu nhất khác với xét tình huống xấu nhất của từng ngày rồi mới trung bình. Riêng lịch dự báo cho 454,15 và 443,15 theo hai cách này.

### Đổi trọng số để phản biện kết luận

**Hậu kiểm sau khi nhìn kết quả.** Gán trọng số p cho −2, bốn tình huống khác mỗi tình huống nhận (1−p)/4. Không ước lượng xác suất từ mẫu. Trung bình có trọng số của ba lịch, theo đơn vị hồ sơ đúng hạn/ngày, là

- Cố định nhận 734,10p + 524,40(1−p).
- Dự báo nhận 454,15p + 626,3375(1−p).
- Cân bằng nhận 686,15p + 589,8625(1−p).

Để tìm các giao điểm, bộ kiểm so sánh phân số từ tổng số hồ sơ nguyên. Trong ba lịch có sẵn, **dự báo** dẫn khi p < 1459/10739 ≈ 13,586%. **Cân bằng** dẫn khi 13,586% < p < 57,721%. **Cố định** dẫn khi p > 5237/9073 ≈ 57,721%. Tại hai ranh giới chính xác, hai lịch liền kề hòa điểm. Dùng p = 20% cho kết quả bình quân đều ở bảng trên. Nếu bỏ lần lượt mỗi hạt cùng cả năm mức dịch, ngưỡng dưới biến thiên từ 13,16% đến 14,01% và ngưỡng trên từ 56,78% đến 59,04%. Các khoảng dao động đo độ nhạy trên mẫu phát triển. Không diễn giải chúng thành khoảng tin cậy. Đặt trọng số bốn tình huống còn lại khác nhau sẽ thay đổi ranh giới.

Đối chiếu theo cách khác, lấy khoảng cách giữa điểm trung bình của lịch và điểm cao nhất trong ba lịch tại từng δ, rồi lấy giá trị lớn nhất. Khoảng cách lần lượt là 146,95, 279,95 và 62,20 hồ sơ. Đây chỉ là đánh giá lại trên ba lịch có sẵn, không chứng minh lịch cân bằng tối ưu theo số hồ sơ trong toàn bộ không gian lịch.


## Kiểm tối ưu lập lịch

Lịch sớm kéo dài sáu giờ, trùng với lịch muộn trong giờ 4 và 5 nếu đánh số từ 0. Mỗi nhóm có 17 nhân sự. Nhu cầu ngày lịch sử lần lượt là 7.680, 7.776, 6.576 phút cho ba kỹ năng. Tải dịch từ giờ h đến giờ min(9,max(0,h+δ)), cộng dồn ở hai đầu. Lưới chính xác dùng đơn vị 0,01 phút.

| Chính sách | Nhân sự sớm nhóm 0, 1, 2, đa năng | Đổi ca thực tế so cố định | Mất lớn nhất (phút) | Tổng mất (phút) |
|---|---|---:|---:|---:|
| Cố định | 9, 8, 9, 8 | 0 | 2.815,20 | 7.278,72 |
| Dự báo | 4, 4, 4, 5 | 35 | 3.329,28 | 5.312,16 |
| Cân bằng | 3, 8, 8, 8 | 7 | 1.555,20 | 5.300,64 |

### Tính lại bằng hai đường

**1. Lát cắt theo giờ và tổng tích lũy.** Tại một giờ, ký hiệu dᵢ là tải kỹ năng i, aᵢ là phút chuyên viên nhóm i và F là phút đa năng. Một tập kỹ năng S bất kỳ thiếu ít nhất tổng (dᵢ−aᵢ) trên S trừ F. Duyệt bảy tập khác rỗng và chặn dưới bằng 0 cho số thiếu chính xác. Tập gồm các kỹ năng có dᵢ > aᵢ đạt tổng dôi lớn nhất. Phân chuyên viên trước rồi dùng phút đa năng cho phần dư đạt đúng cận đó. Không cho chuyển việc sang giờ khác.

Giữ ba số người ca sớm chuyên môn cố định. Trước khi dùng đa năng, gọi rₕ là độ thiếu không âm tại giờ h. Các giờ cùng đoạn đầu, giữa hoặc cuối có chung F. Sắp rₕ và cộng dồn, tổng chưa phủ bằng tổng các rₕ > F trừ F nhân số phần tử đó. Từ đây tính đủ 18⁴ = 104.976 bộ cho năm mức dịch bằng số nguyên. Cực đại từng δ theo thứ tự −2 đến +2 là 19.616,64 / 18.294,72 / 18.188,64 / 18.629,28 / 16.091,52 phút. Độ mất là khoảng cách tới cực đại tương ứng, từng cực đại được phép chọn lịch khác.

**2. Tìm kiếm lồi rời rạc.** [Mã kiểm](oracle.py) tính độc lập tải giờ từ hiệu hai tổng tích lũy sau dịch. Với ba số chuyên môn đã cố định, mức thiếu mỗi giờ là phần dương của một hàm bậc nhất theo f, số người đa năng ca sớm. Do đó tổng thiếu từng δ là hàm lồi theo f. Tìm cực tiểu riêng từng δ bằng dấu của hiệu liên tiếp. Từ đó suy ra các mốc tối ưu. Mức mất theo δ khác tổng thiếu một hằng số. Giá trị lớn nhất của các hàm mất, tổng các hàm mất và số đổi ca tối thiểu cũng lồi theo f.

Gọi M là mất lớn nhất, S là tổng mất, C là tổng chênh tuyệt đối số người ca sớm từng nhóm với lịch cố định, I là chỉ số từ điển bắt đầu bằng 0, T là tổng tải ngày theo đơn vị 0,01 phút. Nhỏ nhất hóa

`(((M × (5T + 1) + S) × 69 + C) × 104976 + I)`.

Vì S ≤ 5T, C ≤ 68 và I < 104.976, mỗi tiêu chí ưu tiên cao hơn lấn át toàn bộ các tiêu chí sau. Với ba số người chuyên môn cố định, I tuyến tính theo f. Hàm trên vẫn lồi, tìm cực tiểu bằng chia đôi thay vì quét cả trục f. Tính theo số nguyên Python. Hai đường đều cho (M,S,C) = (155520,530064,7).

### Phá hòa có hệ quả

- Sau khi lần lượt giảm M, S, C còn 656 → 600 → 84 bộ. Cả 84 bộ cuối cho cùng dãy mức phủ lịch sử và cùng 27 người sớm. Lấy bộ nhỏ nhất từ điển, giữ nguyên phân ca cũ ở mức tối đa, đổi bảy mã 25, 33, 41, 49, 57, 65, 67 sang muộn. Để mảng ca theo mã người nhỏ nhất từ điển, đổi các mã lớn nhất khi chuyển từ 0 sang 1, đổi mã nhỏ nhất khi chuyển ngược lại.
- Có 392 bộ tối ưu danh nghĩa ở δ = 0, tổng ca sớm 17 hoặc 18. Chúng cho hai dãy phủ với mức mất lớn nhất từ 3.149,28 đến 3.329,28 phút. Lịch dự báo so sánh ở đây đúng nghiệm lưu của P09. Thuật toán cũ ưu tiên người mã thấp trong mỗi nhóm, có thể đổi 35 người dù số người sớm chỉ giảm 17. Không đủ bằng chứng để gán kết quả EDF cho tất cả nghiệm đồng hạng. Bản kiểm yêu cầu khớp 80 dòng lịch cũ kể cả dấu nhật ký.
- Phản ví dụ trong [kiểm thử](test_review.py) dùng hai nhân sự, một chuyên viên 0 và một người đa năng. Lịch sử chỉ có việc kỹ năng 0 vào giờ 0 và 7. Đổi ai đến sớm vẫn giữ nguyên độ phủ cả năm δ. Ngày chấm có việc kỹ năng 1 đến phút 0, hạn 30 và việc kỹ năng 0 đến phút 240, hạn 260, mỗi việc cần 20 phút. Nếu đa năng đến sớm có hai việc đúng hạn. Nếu chuyên viên đến sớm chỉ có một.

## Phạm vi và tái lập

Từ thư mục gốc dự án với Python của môi trường đã khóa, chạy lần lượt

```sh
python -B -X utf8 -m quality.roster_review --plan
python -B -X utf8 -m unittest quality.roster_review.test_review -q
python -B -X utf8 -m quality.roster_review --check
```

CLI chỉ đọc, không nhận hạt, không gọi HiGHS hay nhập mô-đun giải và chấm P09. `--plan` chỉ kiểm toán rời rạc. Lệnh mặc định tái tạo chỉ số, `--full` in chi tiết, `--check` còn so với [ảnh chụp kết quả](review.json). Mã 0 chỉ khi toàn bộ kiểm tra được yêu cầu khớp. Nếu nguồn hoặc bằng chứng đổi, cần xác minh lại thay vì bỏ kiểm dấu.

- [Dữ liệu và hàng đợi](replay.py) chỉ dùng NumPy để tạo lại hai dòng ngẫu nhiên cũ và orjson để ghép đúng byte dấu đầu vào cùng nhật ký. Giữ cùng phút lẻ, hạn cơ sở, thời lượng, kỹ năng và số rút lại khi dịch giờ. Hạn được tính lại và chặn ở phút 600. Danh sách đợi được sắp theo hạn, phút sẵn sàng và mã việc. Nhân viên chuyên môn đi trước đa năng, rồi ca kết thúc sớm, rồi mã nhỏ. Tại cùng một phút, nhận mọi kết quả và lượt mới trước khi giao việc.
- Chỉ mở cờ sửa sau lượt đầu hoàn tất. Nếu phải sửa, chuyển kỹ năng theo vòng, sẵn sàng sau 12 phút, thời lượng bằng nửa làm tròn lên. Ghi tồn nếu chưa phục vụ lại, kể cả khi chưa đến giờ trở lại. Chờ cộng các đoạn sẵn sàng đến lúc bắt đầu hoặc phút 600. Kết thúc đúng hạn được tính đạt, chờ đúng 120 chưa tính quá ngưỡng. Luôn kiểm đúng hạn + xong muộn + tồn = 750.
- [Sổ kiểm](audit.py) kiểm nguồn, dấu kế hoạch, thứ tự thành viên ZIP, từng bản ghi EDF, số liệu chấm, cặp đầu vào, dấu bằng chứng và khớp dữ liệu trước. [Tổng hợp](report.py) dựng lại từng hiệu, độ lệch chuẩn mẫu, cực trị và hạt liên quan. Hệ số t hai phía với 19 bậc tự do được tính riêng bằng tích phân cos¹⁸ và chia đôi. Các khoảng t chỉ mô tả 20 ngày, chưa hiệu chỉnh nhiều phép so.
- Bảng lịch sử dùng nửa thời lượng cho việc sửa, không dời theo lúc hoàn tất thực tế. Việc sửa thật trong mô phỏng còn làm tròn lên, có độ trễ và phụ thuộc việc hoàn tất lượt đầu. Tỷ lệ trả về 16% là xác suất giả lập. Không dùng dữ liệu hậu nghiệm để lập lịch. Năm tình huống dùng lại 20 hạt 2201–2220. Không coi 100 cặp ngày và độ dịch hay 300 nhật ký là các ngày độc lập. Không có mẫu xác nhận mới.


### Biên bản kiểm tại máy phát triển

- 18 ca kiểm qua, bao gồm vét cạn từng đơn vị hỗ trợ trên bài nhỏ, đổi thứ tự hai việc, sửa điểm, thay người cùng số ca, bỏ hồ sơ quay lại, sửa thứ tự tệp và độ nhạy trọng số.
- `--plan` và `--check` trả mã 0. Một lượt gọi hàm kiểm đầy đủ trong cùng tiến trình mất 5,84 giây, đỉnh bộ nhớ làm việc 57,02 MiB, một lõi và OpenBLAS một luồng. Đây là số đo cục bộ của bộ kiểm. Môi trường dùng Python 3.10.7, NumPy 2.2.6, orjson 3.11.5.
- Dấu SHA-256 của `manifest.json` sau chuẩn hóa LF là `bc9a355d9890144055361fbdd3018336edd96ca1b18ce8aebf313d198d223896`. Dấu nội dung có thứ tự của 300 thành viên ZIP là `b07c8eb6a86eccd875b2b63866317b476d7eafe5923da3823ae6953289fb239c`. Dấu này độc lập cách nén.
