# P13 · Khi nào nên giữ tiền cho lần sửa lịch sau?

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Lịch mới phục vụ tốt hơn ở hai hướng cầu quan trọng nhưng chưa đủ ổn định để triển khai.** Lịch chính đạt mục tiêu trong 26/32 kỳ cầu gốc và 23/32 kỳ giảm rồi bật tăng. Lịch bỏ cả hai điều chỉnh đạt 20/32 ở mỗi hướng. Mức cải thiện đến chủ yếu từ việc tính giá trị lượng tiền còn lại khi bước sang ngày 4. Khi đã tính giá trị ấy, lập một lịch chung cho hai hướng ở ngày 7 giúp giảm chi phí nhưng không tăng số kỳ đạt.

Không phương án nào trong 23 phương án đạt ít nhất 29/32 ở cả ba hướng như ngưỡng dừng [đặt trước](PILOT.md). **Cả 23 kỳ bật tăng đạt mục tiêu của lịch chính đều có ít nhất một máy phục vụ dưới 90%.** Ưu tiên kiểm soát rủi ro cục bộ trước khi xem xét thử nghiệm lớn hơn.

## Chạy lịch thật của một kỳ mô phỏng

Từ gốc kho, dùng Python trong môi trường dự án. Ví dụ tính lại các chuyến **được phép thực hiện** trong kỳ 1. Lệnh trả JSON. `planned` là danh sách chuyến, mỗi chuyến có mã máy `id`, ngày `day` và mức tồn đích `target`, tính bằng bó. Các ngày đánh số từ 0. Tham số `--scene` chọn nguồn để tái tạo giao dịch đã qua. Bộ lập lịch chỉ nhận những quan sát đã đóng cùng hồ sơ ban đầu.

```shell
python -B -X utf8 -m research.contingent_refill --dispatch 1 --day 7 --scene shift
python -B -X utf8 -m research.contingent_refill --dispatch 1 --day 7 --scene reversal
python -B -X utf8 -m research.contingent_refill --dispatch 1 --day 10 --scene shift
python -B -X utf8 -m research.contingent_refill --dispatch 1 --day 10 --scene reversal
```

Ở kỳ này, tuần đầu thấp giống hệt nhau. Hai lệnh ngày 7 cùng có 454 chuyến còn lại, chốt đúng 170 chuyến cho ngày 7–9. Chưa biết đường cầu nào sẽ xảy ra. Sang ngày 10 còn 284 suất. Tín hiệu từ ngày 7–9 ước bằng 0,4798 khi cầu vẫn thấp và 1,4930 khi bật tăng. Lúc này hai lịch mới tách, một lịch dùng 6 chuyến, lịch kia dùng 284. Câu trả lời ngày 7 mà thay đổi theo nhãn hai đường là dấu hiệu cần dừng kiểm tra.

Một kỳ gồm 180 máy và 14 ngày, tối đa 604 chuyến cho cả mạng. Ghé máy thì tăng tồn đến mức đích nếu còn thấp hơn. Vẫn mất phí và suất chuyến khi không cần nạp thêm. Một bó tương ứng 5 triệu đồng giả định. Chỉ tiêu 98% được tính theo **tổng lượng yêu cầu được phục vụ trong kỳ**. Chỉ cần 50 × tổng số bó thiếu lớn hơn tổng yêu cầu là kỳ đó trượt. Một kỳ trượt vẫn được tính đầy đủ trong mọi chi phí.

## Ai được biết điều gì?

- Đầu ngày 0, dùng lịch sử công khai 42 ngày có ô khuyết, mức tồn ban đầu và sức chứa. Chốt cả ngày ghé lẫn lượng đích của bốn ngày đầu. Không thay đổi giữa các mốc.
- Đầu ngày 4, biết lượng khả dụng và số đã giao các ngày 0–3. Khi cạn máy, chỉ biết cầu ít nhất bằng số đã giao. Chốt ngày 4–6.
- Đầu ngày 7, chốt ngày 7–9. Nếu tuần đầu thấp, chưa thể phân biệt đường tiếp tục thấp và đường bật tăng. So sánh lịch chỉ phòng hướng cao với lịch tối ưu chi phí có trọng số của cả hai hướng. Cả hai cách đều bị buộc hành động giống nhau trong hai đường có cùng quan sát.
- Đầu ngày 10 mới được dùng kết quả ba ngày đầu tuần hai. Chốt hết kỳ. Đánh giá chi phí theo hồ sơ nhu cầu đầy đủ ở phía quyết toán.

Nhà thiết kế biết mốc có thể đổi chế độ và các mức cầu giả lập 40%, 100%, 160%. Không đưa nhãn đường cầu, hạt hay lượng khách muốn rút nhưng chưa được đáp ứng vào bộ chọn. Giả định trước cấu trúc cú sốc là lợi thế trong mô phỏng. Chưa chứng minh lịch xử lý được biến động bất chợt vào ngày khác.

## Chọn đối chứng có sức cạnh tranh

Đã tái sử dụng **32 kỳ phát triển cũ** của [lần thử trước](../early_service/README.md). Bốn kỳ đầu được xem để sửa mã và chọn tham số. [Lưới chốt](GRID.md) có 14 lịch đối chứng cũ và 9 lịch mới. Lịch cũ được lấy nguyên từ hồ sơ quyết định rồi chấm lại. Các cột dưới đây ghi số kỳ đạt mục tiêu trên 32 kỳ, sau dấu chấm giữa là chi phí chính bình quân, làm tròn đến nghìn đồng cho **toàn mạng 14 ngày**.

| Lịch | Gốc | Giảm rồi bật tăng | Giảm kéo dài |
|---|---:|---:|---:|
| `premium` cũ | 0 · 46.117 | 0 · 59.937 | 32 · 39.514 |
| `locked-180-150`, khóa bốn ngày | 12 · 49.348 | 12 · 51.824 | 32 · 51.182 |
| `menu-72-150`, tối ưu riêng bốn ngày | 19 · 48.134 | 4 · 51.190 | 32 · 49.781 |
| `full-180-150`, nạp đầy đúng ngày cũ | 19 · 50.676 | 14 · 54.728 | 32 · 53.969 |
| `joint-180-150`, lập từ đầu cho 14 ngày | **29 · 50.297** | 12 · 55.790 | 32 · 54.600 |
| `p180-w75-c0-s0`, bỏ cả hai | 20 · 51.474 | 20 · 52.872 | 32 · 52.427 |
| `p180-w75-c1-s1`, lịch chính | **26 · 51.594** | **23 · 55.519** | 32 · 54.108 |
| `p360-w50-c1-s1`, đứng đầu theo quy tắc | 26 · 52.343 | 23 · 56.070 | 32 · 54.447 |

Lịch cũ `joint-180-150` vượt lịch chính khi cầu gốc cả về số kỳ đạt lẫn chi phí. Khi bật tăng, lịch chính giúp thêm 11 kỳ đạt với chi phí thấp hơn 271,47 nghìn đồng mỗi kỳ so với `joint-180-150`. Nếu cầu luôn thấp, `premium` đạt đủ 32 kỳ và rẻ hơn lịch chính 14.594,13 nghìn mỗi kỳ. Không được dùng kết quả nhìn lại để tự chọn một hàng khác cho từng đường cầu.

Quy tắc xếp hạng ưu tiên số kỳ đạt nhỏ hơn giữa gốc và bật tăng. Khi hòa, so tỷ lệ phục vụ bình quân trên hai đường này, sau đó mới so chi phí, số chuyến trống và tên. Lịch giá 360 trọng số 50% đứng đầu nhờ tỷ lệ 98,430% so với 98,389% của lịch chính dù số kỳ đạt giống hệt. Giá 360 tốn thêm bình quân 546,36 nghìn đồng khi cân đều ba hướng. Lịch chính đứng thứ ba và được giữ làm phép so sánh chính. Biên hai tiêu chí riêng từng hướng có trong `efficient_by_pass` và `efficient_by_fill` của [summary.json](summary.json).


## Tách hai thay đổi

Giữ giá tìm 180 cho hướng gốc và bật tăng. Dùng trọng số 75% cho hướng bật tăng trong dự báo ghép với hướng thấp. Trọng số là giả định mô hình. Đơn giá phạt trong quyết toán vẫn là 12 nghìn đồng mỗi bó thiếu. `c1` tính giá trị tồn chuyển sang mốc 4. `s1` lập lịch chung xét hai hướng ở ngày 7 nếu tuần trước thấp. Cả bốn tổ hợp tuân theo cùng quy tắc hạn mức và chỉ thay lựa chọn tại mốc được phép.

| Tổ hợp | Kỳ đạt gốc | Kỳ đạt bật tăng | Bó thiếu bình quân khi bật tăng | Chi phí khi bật tăng | Chi phí nếu tiếp tục thấp |
|---|---:|---:|---:|---:|---:|
| `c0-s0` | 20 | 20 | 222,97 | 52.871,78 | 52.427,44 |
| `c0-s1` | 20 | 19 | 222,91 | 52.740,72 | 51.894,72 |
| `c1-s0` | 26 | 23 | 209,34 | 55.605,41 | 54.499,63 |
| `c1-s1` | 26 | 23 | 209,81 | 55.518,78 | 54.108,19 |

- **Giá trị tồn.** Khi cầu gốc, bật `c1` làm số chuyến trung bình trong bốn ngày tăng từ 119,75 lên 145,88 dù hạn mức đoạn không đổi. Số bó còn lại cuối ngày 3 tăng từ 1.276,94 lên 2.218,19. Qua cả kỳ, cả hai lịch vẫn dùng 604 chuyến. Số máy phục vụ dưới 90% bình quân giảm từ 8,38 xuống 4,28.
- **Ghép hai hướng ở ngày 7.** Khi đã dùng `c1`, bật `s1` ở đường bật tăng giảm chi phí 86,63 nghìn mỗi kỳ và làm hụt thêm 0,47 bó. Nếu tiếp tục thấp, giảm chi phí 391,44 nghìn và hụt thêm 0,13 bó. Số kỳ đạt không đổi ở cả hai hướng. Không có tín hiệu tuần thấp ở đường gốc nên bật `s1` không thay lịch trên 32 kỳ đó.
- **Tương tác.** Khi chưa dùng `c1`, bật `s1` làm mất một kỳ đạt ở hướng bật tăng. Hiệu ứng cộng thêm khi bật cả hai là 23 − 23 − 19 + 20 = 1 kỳ. Sự thay đổi của mức hụt bình quân và số kỳ đạt có thể khác chiều.
- **Sau bốn kỳ thăm dò.** Trong 28 kỳ còn lại, bỏ cả hai → bật cả hai cho kết quả 16 → 22 khi cầu gốc, 16 → 19 khi bật tăng, 28 → 28 nếu vẫn thấp. Bốn kỳ đầu cả hai phương án đều đạt trong cả ba hướng. Không coi 28 kỳ là xác nhận và không cộng riêng bốn kỳ vào 32.

## Phí giữ tiền có đáng trả?

Bảng ghi chênh bình quân `c1-s1` trừ `c0-s0` ở giá 180 và trọng số 75%. Cộng bốn cột đầu thành chi phí chính, rồi cộng phạt hụt sàn cuối kỳ để có chỉ tiêu bổ sung. Đơn vị nghìn đồng mỗi kỳ.

| Đường | Phí chuyến | Giữ tồn | Thiếu cầu | Sửa lịch | Chi phí chính | Có cả hụt sàn |
|---|---:|---:|---:|---:|---:|---:|
| Gốc | 0 | +824,96875 | −705,375 | 0 | +119,59375 | +84,71875 |
| Bật tăng | 0 | +2.804,875 | −157,875 | 0 | +2.647 | +2.552,125 |
| Giảm kéo dài | −221,875 | +1.927,375 | −24,75 | 0 | +1.680,75 | +1.690,875 |

Chuyến giá 25, giữ một bó cuối một ngày giá 1. Mỗi lần sửa giá 100, tính cả ba lần ở mọi lịch thích nghi. Nếu giữ nguyên quyết định và chỉ thay đơn giá thiếu, mức hòa vốn là chênh chi phí trước phạt chia cho số bó thiếu tránh được. Mức này xấp xỉ 14,03 khi cầu gốc và 213,20 khi bật tăng, đều cao hơn 12. Hướng giảm kéo dài cần đến 826,91 vì chỉ bớt bình quân 2,0625 bó thiếu.

Một cách nhìn khác là quy định lợi ích bổ sung khi vượt ngưỡng phục vụ theo **kỳ**. Ở đơn giá hiện tại, nếu chỉ thưởng thêm cho số kỳ được cứu, cần 119,59375 × 32 / 6 ≈ 637,83 nghìn đồng cho mỗi kỳ gốc được cứu để hòa vốn. Khi bật tăng cần 2.647 × 32 / 3 ≈ 28.234,67 nghìn. Nếu tiếp tục thấp, không thêm kỳ đạt để bù chi phí. Các mức này là ngưỡng giả định cho hai lịch cố định. Không có dữ liệu định giá thiệt hại của một lần trượt mục tiêu ngoài mô phỏng.

## Chuyến trống và phần đuôi theo máy

Toàn bộ số chuyến trống dưới đây cộng 32 kỳ. Các cột số máy và tỷ lệ là trung bình theo kỳ của lịch chính. Chọn 10% máy phục vụ thấp nhất trong các máy có cầu của từng kỳ rồi mới lấy trung bình.

| Đường | Chuyến trống / tổng | Máy dưới 90% | Bình quân 10% thấp nhất | Kỳ đạt vẫn có máy dưới 90% |
|---|---:|---:|---:|---:|
| Gốc | 5 / 19.328 | 4,28 | 92,25% | 24 / 26 |
| Bật tăng | 5 / 19.328 | 6,84 | 90,62% | 23 / 23 |
| Giảm kéo dài | 91 / 10.769 | 0,66 | 98,63% | 13 / 32 |

Khi bật tăng, lịch `menu-72-150` trước đây có 335 chuyến trống và lịch chính hiện tại có 5. Không thể gán toàn bộ chênh lệch cho hai thay đổi đang tách vì cả `c0-s0` mới cũng chỉ có 5. Mô hình dự báo, cách phân bổ chuyến và cách chọn đích đều khác so với nghiên cứu cũ.

Ở hướng bật tăng, từ `c0-s0` đến `c1-s1`, tỷ lệ phục vụ trung bình của 10% máy yếu nhất tăng khoảng 0,31 điểm phần trăm. Tuy vậy số bó hụt lớn nhất trên một máy, lấy cực đại từng kỳ rồi tính trung bình, tăng từ 16,72 lên 17,03. Cải thiện tổng mạng không bảo vệ tất cả máy. [Kiểm chéo bên trong dự án](../../quality/contingent_review/README.md) có ví dụ theo một máy, sổ từng ngày và cách tính độc lập.


## Một kỳ trượt từ lúc nào?

Đây là phân tích bổ sung sau khi đã chốt lịch và xem kết quả. [Bộ tính cận](limits.py) giữ nguyên đoạn đã đi rồi cho phép biết trước toàn bộ nhu cầu chưa xảy ra. Khi đó có thể tối đa số bó giao bằng cách nạp đầy mỗi chuyến, không cần tính giá trong bài toán cận. Dùng lại [quy hoạch động theo đoạn](../early_service/oracle.py) từ nghiên cứu trước. Cận này chỉ kiểm tra khả năng đạt 98% nếu biết trước. Không đưa kết quả vào bộ lập lịch.

| Kỳ của lịch chính còn có thể đạt | Ngày 0 | Sau 4 ngày | Sau 7 ngày | Sau 10 ngày | Thực hiện đủ 14 ngày |
|---|---:|---:|---:|---:|---:|
| Gốc | 32 | 30 | 27 | 27 | 26 |
| Bật tăng | 32 | 31 | 31 | 31 | 23 |
| Giảm kéo dài | 32 | 32 | 32 | 32 | 32 |

**Kỳ thứ 23 khi bật tăng.** Trong 13.420 bó được yêu cầu, tối đa có thể mất 268 bó. Sau bốn ngày, lịch đã dùng 148 chuyến và hụt 4 bó. Dù được biết trước tương lai, chỉ còn 456 chuyến nên lượng hụt cả kỳ nhỏ nhất là 327 bó. Giữ đoạn đầu và cho phép tăng tổng số chuyến thì phải có ít nhất 617 chuyến để đạt. Nếu lập lại ngay từ ngày 0 và được biết trước, chỉ cần 578 chuyến. Kết quả thực hiện là hụt 684 bó.

**Kỳ thứ 5 khi bật tăng.** Ngưỡng hụt là 234 bó. Sau mười ngày, cận tốt nhất vẫn chỉ hụt 106 bó cho cả kỳ. Lịch thực lại hụt 348 bó. Trong chín kỳ bật tăng bị trượt, tám kỳ còn một lịch đạt sau mười ngày nếu có thể biết cầu sắp tới. Khoảng cách này có thể đến từ bất định, sai số dự báo và hạn chế của thuật toán. Chưa tách đủ để quy lỗi riêng cho một yếu tố.

### Hướng tiếp theo

1. Với cầu gốc, hai kỳ đã trượt sau bốn ngày dù bỏ trần chuyến phần sau. Cần kiểm mức dự phòng đầu kỳ và tác động của ngày cao điểm.
2. Với cầu bật tăng, ưu tiên kiểm cách phân bổ lượt ghé trong bốn ngày cuối và mức bảo vệ dành cho máy yếu. Có thể dùng dự báo theo máy sau khi biết ba ngày tuần hai, vẫn giữ nguyên mốc chốt.
3. Cần kiểm trên thiết kế có giờ xe, tuyến, mệnh giá và rủi ro an toàn riêng trước khi nghĩ tới dữ liệu thực. Bài này chỉ có trần chuyến toàn mạng và một chuyến mỗi máy mỗi ngày. Chưa có xác nhận ngoài mẫu.


## Kiểm và đọc bằng chứng

```shell
python -B -X utf8 -m research.contingent_refill --check
python -B -X utf8 -m research.contingent_refill.limits
python -B -X utf8 -m pytest -p no:cacheprovider -q research/contingent_refill
python -B -X utf8 -m research.contingent_refill --replay
```

- `--check` kiểm dấu, cấu trúc và liên kết nhật ký, dựng lại các đường cầu, số chuyến, phí, tồn, tín hiệu đã thấy, bảng chi tiết và phép so sánh. Cổng kiểm cục bộ không thể tự khôi phục một giá tìm đã bị thay trong miền hợp lệ từ riêng lịch thực hiện. Có thể kiểm từng đoạn bằng `--dispatch` hoặc giải lại trọn bộ bằng `--replay`. Tất cả lệnh chỉ đọc.
- [development.json.gz](development.json.gz) chứa lịch `[id,day,target]` trong `schedules` và nhật ký bốn mốc trong `traces`. Mỗi thẻ trong `panels[method][scene]` trỏ đến lịch qua `decision_hash` và nhật ký qua `trace`. Xem các mảng dài 14 dưới `daily` để biết số lượt, số chuyến trống, tồn đầu, lượng nạp, số đã giao, số hụt và tồn cuối theo ngày. Đối chứng cũ thiếu dự báo từng mốc giữ dấu thực hiện, để `proposal` bằng null. Dấu SHA-256 của JSON giải nén có LF cuối là `2584480f9fa1ad0a1be03dc0f0e50519f6d7efff8b4cb548db4b572a8d940fe9`.
- [observations.csv](observations.csv) có 2.208 dòng kết quả. Ghép theo `position` và `scene` trước khi so hai `method`. Cột `position` chạy từ 1 đến 32. Trong [summary.json](summary.json), `all32`, `first4` và `rest28` cho ba cách đọc cùng mẫu. Mọi chênh ở `contrasts` lấy lịch chính trừ đối chứng. Trong [diagnostics.json](diagnostics.json) chỉ có phần cận hậu nghiệm cho bốn tổ hợp chính, mốc 14 là kết quả đã thực hiện.
- [Phương pháp](METHODS.md) giải thích mô hình chuyển tồn, lịch ngày cố định, quét sửa đích, phân bổ số chuyến và giới hạn của từng bảo đảm. [Kiểm chéo](../../quality/contingent_review/README.md) do một thành viên khác trong cùng nhóm thực hiện. Đây là bằng chứng trên dữ liệu giả lập, không có dữ liệu hay kết luận thẩm định từ ngân hàng.


### Đọc nhật ký mà không nhầm giá dự báo với chi phí thật

Nhật ký của lịch mới ghi số chuyến còn `remaining`, hạn mức đoạn `quota`, nhóm hướng dự báo `group`, các tín hiệu từ cửa sổ đã khép `signals` và mã băm `committed` của đúng đoạn vừa chốt. Dùng hai trường giá dự báo trước và sau khi sửa mức nạp để kiểm một bất biến của thuật toán. Chúng không được cộng vào `operating_k`. Trên lịch chính, hai lượt quét mức nạp không làm giảm giá dự báo sau làm tròn ở bất kỳ mốc đã ghi nào. Có trường hợp giảm ở các mức trọng số khác. [Ví dụ nhỏ](METHODS.md) giải thích khi nào bước này có thể giúp.

Dữ liệu chi tiết có thể kiểm nhanh trong PowerShell từ gốc kho.

```powershell
$rows = Import-Csv -Encoding UTF8 research/contingent_refill/observations.csv
$rows | Where-Object { $_.position -eq '23' -and $_.scene -eq 'reversal' } |
    Select-Object method, trips, empty_trips, shortage_bundles, below90, operating_k
```

Ở kỳ 23, hàng `p180-w75-c1-s1` có 604 chuyến, 0 chuyến trống, 684 bó thiếu, 29 máy dưới 90% và chi phí chính 56.196 nghìn đồng. Lọc bớt những hàng bất lợi sẽ làm sai kết quả so sánh.


### Kết quả tái lập đã kiểm

Đã chạy 48 kiểm thử trên Windows với Python 3.10.7. Lượt tạo đủ lịch tốn 343,98 giây CPU một luồng. Lượt `--replay` giải lại tất cả lịch mới, lấy lại nguyên lịch đối chứng, so từng byte dữ liệu JSON sau giải nén và kiểm bảng tổng hợp, gồm 2.208 lịch và 8.832 mốc, trong 412,38 giây CPU. Cả hai lượt cho cùng mã băm. Bốn lệnh ví dụ ở đầu trang đã trả đúng 170, 170, 6 và 284 chuyến. Chưa kiểm tính trùng từng byte trên các nền tảng khác.
