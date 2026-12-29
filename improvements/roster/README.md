# P09 · Điều phối hồ sơ khi tín hiệu cao điểm có thể biến mất

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Kết quả chính.** Khi chia trọng số đều cho ba tình huống, chính sách mới đạt **602,65 điểm/ngày**, cao hơn đối chứng mạnh nhất 2,66 điểm. Khoảng tin cậy đồng thời 95% cho mức tăng là **1,47 đến 3,85**. Đề xuất thắng về điểm trước cả 11 đối chứng đã chốt. Tuy vậy, số hồ sơ đã biết phải sửa và còn tồn tăng từ 6,38 lên 6,87 mỗi ngày so với đối chứng mạnh nhất. Theo [tiêu chí đã khóa](PROTOCOL.md), **chưa đạt điều kiện cải thiện đồng thời chất lượng phục vụ**.

## Thử một ngày cụ thể

Từ thư mục gốc với Python và [các thư viện đã khóa](../../requirements.lock), chạy

```powershell
python -m improvements.roster.day 4302 reversal --against guard110 --out .cache/day4302.json
```

Ở ngày phát triển này, 13 hồ sơ chuyển từ trễ sang đúng hạn và 11 hồ sơ đi chiều ngược lại. Hồ sơ 23 được nhân viên 49 xử lý từ phút 585 đến đúng phút 600. Với guard110 hồ sơ này còn tồn. Hồ sơ 196 thì mất lượt phục vụ dù guard110 hoàn tất lúc 591, trước hạn 594. Điểm tăng 449,52 lên 451,58 trong khi số hồ sơ chờ trên 120 phút cũng tăng 32 lên 35. Tệp xuất có các ca, quyết định điều động, lịch từng lượt và các hồ sơ đổi trạng thái. Thêm `--stress` để thử xác suất sửa 28%.

## Từ điểm yếu đến quyết định

P09 gốc so lịch trước ngày. [Lịch cân bằng](../../research/roster_balance/README.md) giảm độ nhạy với sai giờ cao điểm. [RDL-22](../../studies/queueing/PROTOCOL.md) cho phép điều động một lần và bảo vệ hồ sơ chờ lâu. [RDL-40](../../pilots/shifts/PROTOCOL.md) bổ sung nghỉ bắt buộc, phí, hai mốc xem xét và tình huống đảo chiều. Vòng này giữ toàn bộ quyền, thời gian và hàm điểm của RDL-40. Không so trực tiếp điểm giữa các giao thức khác nhau.

Mỗi ngày có 750 hồ sơ, 68 nhân viên và 23.460 phút làm việc sau nghỉ. Mỗi người làm một ca liên tục, mỗi lượt xử lý cần đúng kỹ năng và phải kết thúc trước giờ nghỉ hoặc hết ca. Lượt sửa chỉ lộ sau khi xong lượt đầu, chờ chuẩn bị 12 phút rồi đổi kỹ năng và giữ nguyên hạn. Hồ sơ tồn vẫn nằm trong mẫu số. Điểm là số đúng hạn sau khi trừ phí gọi người, chờ lâu, tồn và sửa theo giả định trong giao thức.

**Tín hiệu mới nhất.** Trong 30 ngày phát triển đảo chiều, delayed gọi ca sớm 18 lần, chính sách mới 14 lần. Ở cả bốn ngày khác quyết định, lượng đến phút 60–89 bằng 0. Tổng giờ vừa qua vẫn vượt ngưỡng của delayed do nửa giờ trước còn đông. Vì vậy, giữ quyền gọi 24 người, đợi đến phút 90 và chỉ gọi vào phút 120 khi có ít nhất 23 lượt trong 30 phút đầu và 20 lượt trong 30 phút gần nhất. Nếu dòng đến đảo chiều sau phút 90, hai chính sách có thể cùng nhận tín hiệu sai.

**Thứ tự nhận việc.** Với mỗi việc đã sẵn sàng, lấy mốc gấp hơn giữa hạn xử lý có điều chỉnh thời lượng và ngân sách chờ cộng dồn. Việc chắc chắn trễ được xếp theo thời gian chờ. Khi cùng hạn đóng cửa, ưu tiên việc ngắn có tính đến số phút đã chờ. [Quy tắc](policy.py) không đọc nhãn tình huống, lượt đến tương lai hay cờ sửa chưa lộ. [Đồng hồ mô phỏng](engine.py) xét nhân viên chuyên môn hẹp trước, sau đó đến người đa kỹ năng.

### Thử loại từng thành phần trên dữ liệu phát triển

| Cách làm | Điểm | Đúng hạn | Chờ trên 120 phút | Sửa còn tồn |
|---|---:|---:|---:|---:|
| Hai lần xét theo hối tiếc, candidate RDL-40 | 565,37 | 630,52 | 38,34 | 6,52 |
| delayed, tốt nhất trong bảy phương án RDL-40 | 568,74 | 630,18 | 38,59 | 6,68 |
| Chỉ đổi điều động, giữ hạn gần trước | 572,99 | 633,07 | 38,09 | 6,91 |
| Chỉ đổi xếp việc, giữ điều động delayed | 598,56 | 644,13 | 7,88 | 6,72 |
| Điều động mới và bảo vệ chờ 110 phút | 599,48 | 644,78 | 9,68 | 6,48 |
| Gọi trước bốn người khi đạt ngưỡng đầu | 601,03 | 647,57 | 8,17 | 6,86 |
| **Đề xuất** | **602,17** | **646,99** | **8,67** | **6,79** |

Đổi xếp việc đóng góp phần lớn mức tăng. Gọi bốn người sớm tăng nhẹ số đúng hạn nhưng làm tồn cuối ngày tăng từ 69,46 lên 74,69. Chờ đến 120 phút mới kích hoạt bảo vệ tăng số đúng hạn lên 649,89 nhưng đẩy số chờ lâu lên 48,92. Các tham số được thử trên hạt 4301–4330 nên bảng này mô tả quá trình chọn phương án. [Dữ liệu phát triển](development.csv) và [tổng hợp](development.json) giữ 18 phương án để kiểm tra.

## Kết quả trên 80 hạt mới

Khóa trước bằng [giao thức](PROTOCOL.md) và [dấu vân tay](lock.json). Mỗi hạt trong 287000001–287000080 dùng cùng bộ hồ sơ cho ba luồng. Lấy trung bình ba hiệu điểm của từng hạt, sau đó tính khoảng t ghép cặp với điều chỉnh Bonferroni cho 11 so sánh. Đơn vị độc lập là hạt. Điểm không quy ra tiền.

| Chính sách | Điểm | Đúng hạn (%) | Việc dài đúng hạn (%) | Tồn | Chờ trên 120 phút | P95 chờ (phút) | Sửa còn tồn |
|---|---:|---:|---:|---:|---:|---:|---:|
| **Đề xuất** | **602,65** | 86,40 | 78,63 | 70,80 | 8,61 | 107,18 | 6,87 |
| guard110 | 599,99 | 86,11 | 77,32 | 71,23 | 9,72 | 110,55 | 6,38 |
| guard115 | 599,88 | 86,50 | 77,51 | 70,67 | 16,12 | 112,80 | 6,37 |
| guard90 | 585,15 | 83,90 | 75,62 | 72,26 | 5,65 | 98,08 | 6,48 |
| delayed | 571,94 | 84,39 | 76,00 | 73,65 | 38,17 | 114,23 | 6,60 |

Việc dài có lượt đầu trên 30 phút. Tỷ lệ của nhóm tính trên tổng hồ sơ nhóm này. P95 là trung bình các phân vị từng ngày, chờ của hồ sơ tồn chỉ đo đến lúc đóng cửa. Các số đếm khác là trung bình ngày.

| Luồng | Đề xuất | guard110 | delayed | Đối chứng cao nhất từng luồng |
|---|---:|---:|---:|---|
| Thông thường | 627,87 | 625,12 | 622,54 | guard115 đạt 625,71 |
| Đỉnh sớm hai giờ | 659,58 | 656,16 | 602,06 | old_candidate đạt 675,40 |
| Đỉnh sớm rồi đảo chiều | 520,51 | 518,70 | 491,22 | Giữ lịch và không mua quyền đạt 520,56 |

Trước delayed, đề xuất hơn 30,71 điểm với khoảng đồng thời từ 26,03 đến 35,40 và thắng cả 80 cặp. Trước guard110, đề xuất thắng 64 cặp, thua 16. Cặp yếu nhất là hạt 287000013, giảm 12,01 điểm. Riêng luồng đảo chiều ở hạt này giảm 20,95 điểm, số đúng hạn giảm từ 546 xuống 526 và tồn tăng 183 lên 192. Bình quân 240 ngày, có 10,81 hồ sơ chuyển sang đúng hạn nhưng 8,61 hồ sơ mất đúng hạn so với guard110.

**Mặt trái.** Trong luồng thông thường, số việc dài đúng hạn thấp hơn delayed ở 64/80 ngày, P95 chờ cao hơn ở 68/80 ngày. Nếu bỏ phạt chờ trên 120 phút, đề xuất kém guard115 khoảng 0,98 điểm. Nếu chỉ có hai luồng bất thường, old_candidate có lợi thế về điểm trung bình khi tỷ trọng đỉnh sớm thực sự vượt khoảng 91,69%. Đây là phép đổi trọng số cho các lịch đã chạy, không phải dự báo tần suất.

**Thử tải.** Trên 20 hạt đầu khi tăng xác suất sửa từ 16% lên 28%, điểm đề xuất là 541,80 so với 539,84 của guard110. Khoảng t mô tả 95% cho hiệu điểm từ −0,24 đến 4,16 còn chứa 0. Sửa còn tồn tăng từ 12,13 lên 13,27. Đây là phép thử bổ sung dùng lại hạt, cần thận trọng khi khái quát. Xem [từng ngày](stress.csv) và [tổng hợp](stress.json).

## Có nên giành lượt cuối cho hồ sơ sửa?

Trên [90 ngày phát triển](repair_development.csv), 611 hồ sơ cần sửa đã biết còn tồn. Trong đó, 287 lượt sẵn sàng sau giờ đóng cửa và 212 lượt không đủ thời gian hoàn tất dù được nhận ngay. Chỉ 112 lượt còn đủ phút theo đồng hồ, chưa xét kỹ năng và nhân viên trống. Do đó, chỉ đẩy ưu tiên khi hồ sơ sửa quay lại sẽ không cứu được cả 611 lượt nếu giữ nguyên lịch xử lý trước đó.

Sau khi thử tăng ưu tiên ở các khoảng từ 5 đến 20 phút dự trữ và đổi thứ tự việc cùng hạn, nhóm khóa riêng [hai biến thể](REPAIR.md). Khi một lượt sửa có thể xong ở phút 598, 599 hoặc 600 nếu bắt đầu ngay, trừ 120 hoặc 240 phút quy đổi khỏi khóa xếp việc. Đây là điều chỉnh ưu tiên, không cấp thêm phút công. Giữ đề xuất ban đầu làm đối chứng. Dùng 60 hạt mới 287001001–287001060, tách khỏi vòng chính.

| Chính sách | Điểm | Đúng hạn | Sửa còn tồn | Khoảng đồng thời 95% của hiệu điểm | Khoảng đồng thời 95% của hiệu tồn sửa |
|---|---:|---:|---:|---:|---:|
| Đề xuất ban đầu | 605,809 | 650,428 | 6,450 | Mốc so sánh | Mốc so sánh |
| repair120 | 605,703 | 650,111 | 5,933 | −0,266 đến 0,055 | −0,703 đến −0,330 |
| repair240 | 605,585 | 649,861 | 5,517 | −0,445 đến −0,002 | −1,184 đến −0,683 |

Cả hai giảm tồn sửa nhưng mất trung bình 0,317 và 0,567 hồ sơ đúng hạn mỗi ngày. **Giữ phương án ban đầu** ở phí gốc 0,50. Chênh lệch điểm của repair120 chưa rõ chiều. repair240 có điểm thấp hơn. Đẩy ưu tiên mạnh hơn nữa chưa có cơ sở khi chỉ còn bình quân 0,328 lượt sửa tồn mỗi ngày có cửa sổ đủ dài theo đồng hồ ở repair240. Một hướng khác cần thay giả định nghiệp vụ là rút ngắn 12 phút chuẩn bị sửa, sau đó đo lại cả chi phí lẫn tỷ lệ sai. Xem [ngày thử bổ sung](repair_confirmation.csv), [kết quả](repair_confirmation.json) và [phân rã phát triển](repair_development.json).

**Giá nào làm đổi lựa chọn?** Gọi p là phí mỗi hồ sơ sửa còn tồn. Từng phương án được định giá lại bằng điểm gốc cộng (0,50 − p) nhân số sửa còn tồn. Trong sáu phương án của vòng bổ sung, đề xuất ban đầu có điểm cao nhất đến khoảng p = 0,7041, sau đó repair120 dẫn đến p = 0,7836 và repair240 dẫn ở mức cao hơn. Ngay tại điểm giao, hai phương án hòa. Mức 0,7396 là giao điểm riêng của repair240 với đề xuất ban đầu, khi đó repair120 vẫn cao hơn cả hai. Trong 12 phương án của vòng chính, chưa có hai biến thể này, lựa chọn đầu tiên thay đổi ở p ≈ 5,9555, từ đề xuất sang guard110. Các mốc tính trực tiếp từ CSV của từng vòng, tránh trộn hai mẫu hoặc làm tròn trung gian. Chúng phụ thuộc vào giả định phí và lựa chọn đã cố định.

## Cách kiểm tra

```powershell
python -m unittest improvements.roster.check
python -m improvements.roster
python -m improvements.roster development --out .cache/rebuilt-roster
python -m improvements.roster confirmation --out .cache/rebuilt-roster
python -m improvements.roster stress --out .cache/rebuilt-roster
python -m improvements.roster.repair development --out .cache/rebuilt-roster
python -m improvements.roster.repair confirmation --out .cache/rebuilt-roster
python -m improvements.roster.sensitivity
```

Mỗi dòng trong [bảng xác nhận](confirmation.csv) chứa hạt, luồng, phương pháp, mã băm đầu vào và lịch. Hai cột `gained` và `lost` ghi số hồ sơ được hoặc mất đúng hạn khi đổi từ phương pháp trên dòng sang đề xuất. [Bảng tổng hợp](confirmation.json) có khoảng, ngày bất lợi, cực trị và mã băm CSV. [Kiểm tra theo từng nhân viên và hồ sơ](../../quality/field/review.py) tính lại các chỉ số cho toàn bộ 2.880 lịch xác nhận. [Kiểm tra thứ hai](audit.py) dựng lại từng quyết định mới bằng đồng hồ từng phút và tìm trực tiếp việc hợp lệ ưu tiên nhất. Kiểm thử còn đối chiếu toàn bộ lịch với RDL-40 khi cả hai đồng hồ chạy cùng quy tắc.

Trong 240 lượt mô phỏng của đề xuất, thời gian thực trung vị 26,09 ms, phân vị 95 là 66,75 ms và CPU trung bình 20,90 ms. Với guard110 các số lần lượt là 28,12 ms, 66,62 ms và 22,07 ms. [Thời gian đo](confirmation_timing.json) gồm toàn bộ mô phỏng một ngày, chạy giới hạn một CPU trên máy dùng chung, tách khâu sinh, kiểm tra và ghi kết quả. Chưa đo trên hạ tầng ngân hàng.
