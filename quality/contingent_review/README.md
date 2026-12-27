# P13 · Chi phí của việc giữ tiền trước đợt tăng nhu cầu

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Giữ ở mức diễn tập.** Lịch chính đạt mục tiêu nhiều kỳ hơn phương án bỏ cả hai thay đổi, nhưng chi phí tăng ở cả ba đường cầu. Không lịch nào trong 23 lịch đạt ít nhất 29/32 kỳ ở cả ba đường. Khi cầu bật tăng, **cả 23 kỳ đạt của lịch chính vẫn có máy dưới 90%**. Mức bình quân của mạng có thể che thiếu hụt ở từng máy.

Đây là kiểm chéo nội bộ, cùng nhóm với [nghiên cứu gốc](../../research/contingent_refill/PILOT.md). Người viết bộ kiểm triển khai lại phép tính tách khỏi bộ tối ưu của tác giả. Chỉ dùng 32 kỳ phát triển đã biết từ [thử nghiệm mở đầu](../../research/early_service/README.md), trong đó bốn kỳ đầu dùng để chọn tham số. Ba đường dùng chung hồ sơ của từng kỳ. Mỗi kỳ 14 ngày, 180 máy, tối đa 604 chuyến cho cả mạng. Ngày đánh số từ 0. Mỗi bó giả định 5 triệu đồng. Chi phí tính bằng **nghìn đồng trên toàn mạng trong 14 ngày**.

## So sánh chính

Giữ cùng giá tìm 180 và giả định trọng số bật tăng 75% sau tuần thấp. So `p180-w75-c1-s1` với `p180-w75-c0-s0` theo [lưới chốt trước](../../research/contingent_refill/GRID.md). Biến `c` bật định giá tồn chuyển sang ngày 4. Biến `s` bật tối ưu một lịch chung cho hai hướng ở ngày 7 khi tuần đầu thấp. Cả hai lịch phải giữ nguyên quyết định đã chốt đến hết đoạn. Mỗi kỳ đạt nếu 50 × số bó phục vụ ≥ 49 × số bó yêu cầu.

| Đường cầu | Đạt trước → sau | Đạt trên 28 kỳ còn lại | Chênh số bó thiếu bình quân | Chênh chi phí chính bình quân | Chênh khi tính hụt sàn cuối |
|---|---:|---:|---:|---:|---:|
| Gốc | 20 → 26 | 16 → 22 | −58,781 | +119,59 | +84,72 |
| 40% rồi 160% từ ngày 7 | 20 → 23 | 16 → 19 | −13,156 | +2.647,00 | +2.552,13 |
| 40% suốt kỳ | 32 → 32 | 28 → 28 | −2,063 | +1.680,75 | +1.690,88 |

Chênh lệch lấy sau trừ trước. Số kỳ đạt tăng thêm lần lượt 6, 3 và 0. Không có kỳ đi ngược trong cặp này. Bốn kỳ đầu cả hai lịch đều đạt ở cả ba hướng. Đọc riêng 28 kỳ còn lại để thấy kết quả sau chọn tham số, vẫn là dữ liệu phát triển.

**Tách hai thay đổi.** Khi cầu bật tăng, bốn tổ hợp `c0-s0`, `c0-s1`, `c1-s0`, `c1-s1` lần lượt đạt 20, 19, 23 và 23 kỳ. Bật riêng định giá tồn giúp thêm 3 kỳ, bật riêng lịch chung mất 1 kỳ. Phần tương tác là 23 − 23 − 19 + 20 = 1 kỳ. Khi đã định giá tồn, ghép hai hướng giảm chi phí bình quân 86,625 nghìn, đồng thời tăng mức thiếu bình quân 0,469 bó. Khi cầu tiếp tục thấp, thay đổi này tiết kiệm 391,438 nghìn, tăng mức thiếu 0,125 bó và giữ nguyên 32 kỳ đạt. Với đường gốc, nhánh xử lý tuần thấp không được kích hoạt.

Theo quy tắc xếp hạng đã định trước, `p360-w50-c1-s1` đứng đầu và lịch chính đứng thứ ba. Cả hai đạt 26/23/32 theo ba đường. Ở hướng bật tăng, lịch đứng đầu đắt hơn lịch chính 550,72 nghìn và mất thêm 5 bó bình quân. Vì quy tắc xếp hạng ưu tiên dịch vụ trung bình gốc và bật tăng sau khi hòa số kỳ đạt thấp nhất, vị trí thứ nhất không bảo đảm ưu thế từng hướng hay chi phí thấp hơn.

## Chi phí phát sinh ở ngày nào?

[days.csv](days.csv) ghi 42 dòng, mỗi dòng là **tổng hiệu trên 32 kỳ** cùng đường cầu và ngày. Các cột `opening`, `loaded`, `served`, `lost`, `closing` tính bằng bó. `visits` và `empty` đếm chuyến đặt và chuyến đến nơi nhưng không nạp. Phí chính mỗi ngày bằng 25 × chuyến + tồn cuối ngày + 12 × thiếu + phí sửa. Cả hai lịch chính trả 100 mỗi mốc 4, 7, 10 nên hiệu phí sửa bằng 0. Phí phụ hụt sàn chỉ tính ngày 13. Lịch `reference` tĩnh không trả phí sửa.

| Khi cầu bật tăng | Δ chuyến | Δ tổng tồn cuối các ngày, bó-ngày | Δ thiếu, bó | Δ phí chính, nghìn đồng |
|---|---:|---:|---:|---:|
| Ngày 0–3 | +836 | +35.417 | −3 | +56.281 |
| Ngày 4–6 | −224 | +63.545 | −80 | +56.985 |
| Ngày 7–9 | −901 | −11.338 | −108 | −35.159 |
| Ngày 10–13 | +289 | +2.132 | −230 | +6.597 |
| **Cộng** | **0** | **+89.756** | **−421** | **+84.704** |

Kiểm tay ngày 3 từ bảng chi tiết. Thêm 1.164 chuyến, tồn cuối tăng 24.208 bó, bớt thiếu 8 bó, phí tăng 25 × 1.164 + 24.208 − 12 × 8 = 53.212 nghìn. Trong 14 ngày hai lịch dùng cùng tổng chuyến. Chi phí tăng chủ yếu do thời gian giữ tiền. Chia 84.704 cho 32 được 2.647 nghìn mỗi kỳ. Có 24/32 kỳ ở đường bật tăng vừa bớt thiếu vừa tốn thêm tiền.

Hai đường tuần đầu thấp có cùng lịch cho tới hết ngày 9. Số chuyến từng ngày cũng trùng đến đó. Số bó thiếu và tồn trên hai đường có thể khác từ ngày 7 do nhu cầu thực hiện thay đổi. Việc nhìn thấy hai kết quả khác nhau chưa chứng minh lịch đã xem trước tương lai.

## Phản ví dụ có thể kiểm tay

```shell
python -B -X utf8 -m quality.contingent_review.case
```

Lệnh [case.py](case.py) chỉ đọc kết quả kỳ 1, đường bật tăng, lịch chính từ kho phát triển. Đầu ngày 7 tín hiệu tuần trước là 0,4244 và chỉ chốt các ngày 7–9 theo hai giả thuyết. Đầu ngày 10 mới có tín hiệu 1,4930 từ ba ngày đã thực hiện để chọn hướng tăng.

- Toàn mạng phục vụ 11.453/11.683 bó, đạt 98,031%. Phí chính 15.100 + 37.766 + 12 × 230 + 300 = 55.926 nghìn đồng. Hụt sàn cuối thêm 1.776 nghìn.
- Máy 65 có 28 bó lúc mở kỳ. Đầu ngày 9 còn 4 bó, chuyến duy nhất nâng tồn lên 33 nên chỉ nạp thêm 29. Máy giao 28 + 29 = 57 bó trên 77 yêu cầu, bằng 74,026%. Ngày 12 yêu cầu 15, chỉ giao 2. Ngày 13 yêu cầu 7, không còn tồn. Khi tính tín hiệu, bộ lập lịch chỉ được quan sát khả dụng và số đã giao trong các đoạn đã kết thúc.
- Trong 23 kỳ đạt ở đường bật tăng, 18 kỳ có ít nhất một máy thiếu từ ba ngày trở lên. Khi cầu gốc, 24/26 kỳ đạt có ít nhất một máy dưới 90%. Đây là lý do nên báo phân bố mức phục vụ theo máy cùng tỷ lệ toàn mạng.

## Kiểm lại từ gốc kho

Dùng môi trường Python của dự án, một luồng. Tách lệnh kiểm dài khỏi bộ thử mặc định.

```shell
python -B -X utf8 -m pytest -p no:cacheprovider -q quality/contingent_review
python -B -X utf8 -m quality.contingent_review --check
python -B -X utf8 -m quality.contingent_review --solve --verbose
```

- [audit.py](audit.py) đối chiếu dấu SHA-256 sau giải nén của [hồ sơ 32 kỳ](../../research/contingent_refill/development.json.gz) với `2584480f9fa1ad0a1be03dc0f0e50519f6d7efff8b4cb548db4b572a8d940fe9`. Dùng lại [bộ đọc và hàm dựng đường cầu đã kiểm](../early_review/review.py) cho đúng danh sách này. Đối chiếu 14 lịch đối chứng với lịch cũ đã khóa. Không giải lại bộ tối ưu của các đối chứng.
- [cash.py](cash.py) kiểm lịch theo ngày và mã máy, cấm trùng, kiểm giới hạn, hạch toán từ tồn đầu, mức nạp, lượng rút và tồn cuối. Chuyến nạp 0 vẫn trừ một suất và 25 nghìn. Đối soát từng chữ ký chốt tại ngày 0, 4, 7, 10 và thời điểm sớm nhất các lịch được phép khác nhau. Ngày 0 không có quan sát mới. Mỗi lần sau chỉ dùng bản sao của các cột đã thực hiện.
- [signal.py](signal.py) ước lượng mùa vụ từ 42 ngày công khai, bỏ ngày khuyết và tính tuần gần nhất hai lần. Khi rút cạn máy có a bó, chỉ biết cầu ≥ a. Tính tỷ số đuôi Poisson trên khối lượng tại a bằng chuỗi dương, kiểm số hạng cuối và tìm nghiệm điểm số. Mốc 10 tách tín hiệu ngày 7–9 khỏi tuần đầu. Không đưa số bó mất hay nhãn đường cầu vào bộ chọn.
- [compare.py](compare.py) dựng lại bảng cho 4, 28 và 32 kỳ, từng đối chứng, tác động riêng, tương tác, thứ hạng, biên chi phí, [CSV](../../research/contingent_refill/observations.csv), [tổng hợp](../../research/contingent_refill/summary.json), [hiệu theo ngày](days.csv) và [các ca đánh đổi](findings.json). Kiểm số nguyên chính xác ở sổ gốc. Các mức sai khác tuyệt đối tối đa cho phép là 2 × 10⁻¹¹ ở tỷ lệ và tín hiệu, 2 × 10⁻¹⁰ ở bảng tổng.
- Chỉ `--solve` chạy [replica.py](replica.py). Mô đun này không nhập bộ tối ưu gốc. Tính xác suất nhị thức âm trực tiếp bằng tổ hợp, dùng tổng tích lũy hai lần cho tồn kỳ vọng. Dựng lại các tập ngày ghé, giá trị chuyển tiếp, dãy dò phụ phí, phân phối tồn trước chuyến và hai lượt sửa mức nạp ngược ngày. Dùng quy hoạch động theo **hạn mức tối đa** và ghép số chuyến làm khóa phụ sau chi phí đã làm tròn. So chính xác từng ngày, máy, mục tiêu, hạn mức và chi phí dự báo nguyên ở độ phân giải 10⁻⁶ nghìn đồng. Cho phép chênh tối đa 2 × 10⁻⁸ ở số chuyến kỳ vọng do thứ tự tính số thực.

## Kết quả chạy và điểm đã sửa

Windows, CPython 3.10.7, một luồng. Bộ thử nhanh đạt 14/14 trong 2,80 giây. Lệnh `--check` đối chiếu 2.208 lượt, 5.564.160 ngày-máy và 8.832 mốc trong 12,076 giây thực, 11,172 giây CPU. Lệnh `--solve --verbose` khớp cả 3.456 đoạn của chín lịch mới trong 354,65 giây thực, 318,906 giây CPU. Trong từng hồ sơ, các bài có cùng tồn, hạn mức, mốc, nhánh và tham số đang hoạt động dùng chung kết quả. Tổng cộng giải 1.984 bài phân biệt. Cả ba lệnh và ví dụ máy 65 trả mã 0. Đây là số đo một lần, không dùng làm cam kết tốc độ.

Hai phát hiện khi thử đầu vào sai đã được phản hồi và kiểm lại sau khi tác giả sửa.

1. Kỳ 1 ở đường gốc, không ghé trong bốn ngày đầu, chỉ có 538 ô ngày-máy với lượng khả dụng dương. Khai đã dùng 539 chuyến vẫn được phiên bản đầu chấp nhận. Vì mọi mục tiêu ít nhất một bó, một ô khả dụng bằng 0 không thể có chuyến. Phiên bản sau bác trường hợp đó. Khi biết lịch thực, bộ kiểm vẫn đếm chính xác từng chuyến kể cả chuyến trống.
2. Với kỳ 1 bật tăng, thay giá dự báo sau sửa thành −1 hoặc thêm một giá dò trùng rồi băm lại dấu mốc trong bộ nhớ, hàm kiểm từng ca ban đầu vẫn nhận. Phiên bản sửa bác cả hai. Nếu tăng giá trước sửa đúng một đơn vị làm tròn, số vẫn hợp lệ về miền. Tái giải mốc bằng `verify.dispatch` của tác giả mới phát hiện khác biệt này. Dấu của kho nguyên vẹn vẫn chặn thay đổi tệp. Không ghi biến thể lỗi vào dữ liệu nguồn.

**Giới hạn.** Việc khớp lịch kiểm được quy tắc đã mô tả trên các đường đã lưu. Nó không chứng minh tính tối ưu toàn mạng với mọi mức nạp và quyết định liên thời gian, độ đúng của mô hình nhu cầu thật hay khả năng giữ cam kết khi đổi phân phối. Lịch chọn trong tập ứng viên với hạn mức từng đoạn do một thủ tục tìm gần đúng đề xuất. Các so sánh theo ngày ghi chênh lệch thực hiện của hai chính sách trọn kỳ. Tồn chuyển tiếp làm các ngày phụ thuộc nhau, nên không suy ra tác động nhân quả của việc hủy hay thêm riêng một chuyến.

