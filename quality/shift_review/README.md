# P07 · Kiểm chéo lịch đang thực hiện

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Chưa đủ cơ sở đề xuất đổi quy tắc vận hành.** Khi mỗi vùng có một người nghỉ sau việc đang làm, lịch ứng viên ghi thêm trung bình 19.881,47 đồng mô phỏng mỗi ca so với lịch tối ưu theo thời lượng danh nghĩa có giới hạn tính toán. Khoảng t 95% mô tả từ −40,45 đến +39.803,39 đồng vẫn chứa 0. Trong 14 ca thắng về điểm, 10 ca có thêm hẹn bị hủy hoặc bắt đầu chậm hơn lịch hẹn trên 30 phút.

Đây là phản biện trong cùng dự án. Bộ kiểm được viết riêng, dùng chung bộ sinh thế giới tổng hợp. [Giao thức](../../research/shift_assignment/PROTOCOL.md) giữ hạt đã thử khô 19701 trong 30 hạt phát triển. Mỗi hạt cho một ca qua bốn tình huống. Không cộng bốn bản của cùng ca thành bốn quan sát độc lập. Các kiểm tra tương quan và giữ hẹn là **hậu kiểm trên lịch đã khóa**.

## Chạy từ gốc kho

Dùng môi trường Python theo `requirements.lock`. Mỗi lệnh giới hạn thư viện số ở một luồng. Bộ kiểm đọc bằng chứng có sẵn trong kho và không giải lại bài toán nguyên trên mẫu phát triển.

```shell
python -B -X utf8 -m pytest -p no:cacheprovider -q quality/shift_review
python -B -X utf8 -m quality.shift_review --check
python -B -X utf8 -m quality.shift_review --case 19727 absence
python -B -X utf8 -m quality.shift_review --case 19721 cluster
```

- `--check` kiểm [manifest](../../research/shift_assignment/development/manifest.json), 21 tệp nguồn, danh mục và nội dung 128 bản ghi trong [records.zip](../../research/shift_assignment/development/records.zip), thời gian, [600 dòng điểm](../../research/shift_assignment/development/observations.csv), [bảng tổng hợp](../../research/shift_assignment/development/summary.json) và [phụ lục](../../research/shift_assignment/posthoc/summary.json). Dấu của manifest chuẩn hóa LF được cố định trong [check.py](check.py). Lệnh trả mã khác 0 nếu sai. Khi thay nguồn hoặc đo lô mới, cần lập biên bản mới.
- `--case` kiểm một bản ghi cỡ `small`, in các hồ sơ có **điểm ròng thay đổi**. Nhiều giờ bắt đầu có thể đổi mà điểm không đổi. Tùy chọn này dành cho hạt 19701–19730, với `base`, `absence`, `slowdown` hoặc `cluster`.
- Đầu ra đã đối chiếu gồm [findings.json](findings.json), [cluster.csv](cluster.csv) và [appointments.json](appointments.json). Mã kiểm không tự ghi đè bằng chứng. Kiểm thử nhanh dùng cả API tác giả để thử lỗi. Trình chấm toàn lô không nhập mô-đun xếp hay chấm của tác giả.

## Kết quả tính lại

Chênh lệch là `candidate − reference`, đồng mô phỏng cả ca. Mỗi hàng gồm 30 cặp. Ca chính có 144 hồ sơ, 12 người, bốn vùng và 360 phút. Giới hạn tính toán riêng cho P07 gốc và mô hình danh nghĩa được ghi tại giao thức.

| Tình huống | Trung bình | Khoảng t mô tả 95% | Thắng / hòa / thua | Thấp nhất |
|---|---:|---:|---:|---:|
| Nghỉ sau việc dở · chính | +19.881,47 | −40,45 đến 39.803,39 | 14 / 8 / 8 | −71.727 |
| Bình thường | +47.041,10 | 20.361,95 đến 73.720,25 | 20 / 1 / 9 | −67.244 |
| Chậm thêm 5 phút | +39.751,20 | 12.180,38 đến 67.322,02 | 19 / 3 / 8 | −88.139 |
| Cùng chậm, nhiễu chung trong vùng | +18.508,77 | 4.928,78 đến 32.088,75 | 16 / 6 / 8 | −48.420 |

Khi có người nghỉ, mức cải thiện là +654.266 đồng so với giữ lịch rồi vá, +49.968,60 đồng so với P07 gốc và +19.881,47 đồng so với lịch danh nghĩa. Trong con số cuối, chọn lịch ban đầu theo từng vùng đóng góp +4.160,17 đồng, tìm kiếm cục bộ góp +15.721,30 đồng. Đây là phân rã theo đúng thứ tự thao tác. Chấm lại riêng từng phí bằng 0 giữ nguyên lịch, chênh lệch bình quân còn từ +19.081,47 đến +20.681,47 đồng. Một quyết định tối ưu lại theo phí mới có thể khác.

**Ca thua 19727.** Hai phương án cùng điểm danh nghĩa phần dư 2.991.365 đồng, đều dưới cận 33.295 đồng. Ứng viên tăng kỳ vọng 9.420,54 đồng. Ở lịch đối chứng, nhân viên 11 nhận hồ sơ 26 thay người 3, làm từ phút 200 đến 220. Ròng 63.727 − 6.000 = 57.727 đồng. Ứng viên dời hồ sơ đến cuối, dự kiến bắt đầu phút 335. Đến lượt thực tế là phút 340, chỉ còn 20 phút, trong khi cần đủ 25 phút an toàn. Hồ sơ chuyển vào hàng chờ, ròng −6.000 − 8.000 = −14.000 đồng. Mỗi hồ sơ khác có cùng điểm ròng ở hai lịch. Toàn bộ chênh lệch −71.727 đồng đến từ một lần chặn này.

## Rủi ro bị che bởi điểm trung bình

**Giữ hẹn.** Từ lịch công bố ban đầu, loại đúng các việc đã bắt đầu trước phút 125. Mẫu cố định còn 1.959 hẹn trên 30 ca có người nghỉ. Một hẹn bị tính bất lợi nếu không phục vụ hoặc bắt đầu muộn hơn giờ hẹn **trên** 30 phút. Bắt đầu trễ đúng 30 phút không tính. Trễ hẹn này khác với hoàn tất quá hạn nghiệp vụ.

| Trạng thái cuối ca | Lịch danh nghĩa | Ứng viên |
|---|---:|---:|
| Hủy | 538 | 535 |
| Đã phục vụ nhưng bắt đầu trễ trên 30 phút | 237 | 286 |
| Tổng bất lợi | 775 | 821 |

Ghép theo từng hẹn cho thấy 697 hẹn bất lợi ở cả hai phương án, 78 hẹn được khắc phục, 124 hẹn mới bất lợi. Số bất lợi tăng ở 20 ca, giảm ở 5 và giữ nguyên ở 5. Tần suất tăng thêm tính trên toàn bộ hẹn là 46 / 1.959 ≈ 2,35 điểm phần trăm. Khi cho mỗi ca trọng số bằng nhau, tỷ lệ bình quân tăng từ 39,7758% lên 42,0938%. Hai cách lấy trung bình có mẫu số khác nhau. Phân vị 95 của thời gian chờ tính cả tồn bằng 360 phút ở cả hai phương án.

**Độ nhạy giả định.** Nếu trừ thêm cùng một chi phí mô phỏng cho mỗi hẹn bất lợi, kể cả hủy, tổng chênh lệch còn `596.444 − 46 × phí` đồng. Ngưỡng đổi dấu là 12.966,17 đồng mỗi hẹn, tính trên lịch cũ giữ nguyên. Đây là phép thử đánh đổi sau khi xem dữ liệu. Chưa có cơ sở gán mức phí đó cho khách hàng hay dùng làm quy tắc triển khai.

**Nhiễu vùng.** So cùng hai lịch tại hai mô hình thời lượng, với từng việc đang làm giữ đúng phân phối sau khi biết chưa xong. Trong mô hình chung, mỗi vùng rút một nhiễu −5, 0 hoặc +5 phút với xác suất 1/5, 3/5, 1/5 cho tất cả việc chưa bắt đầu. Hai phương án dùng cùng thời điểm rảnh và cùng nhiễu vùng. Bộ kiểm cộng xác suất bằng phân số, điều kiện theo nhiễu vùng, ghép các nhân viên rồi ghép hai nửa của tập vùng. Đã khớp từng phân số thắng/hòa/thua và ngưỡng hòa vốn với [bảng tác giả](../../research/shift_assignment/posthoc/correlation.csv). Kỳ vọng cũng khớp bằng một đường tính khác cộng các giá trị kỳ vọng từng người.

- Bình quân chênh lệch theo mô hình độc lập là +37.546,95 đồng. Khi dùng nhiễu chung, chênh lệch kỳ vọng còn +24.998,02 đồng. Điểm từ một lần rút đã lưu cho mỗi ca là +18.508,77 đồng bình quân. Các kỳ vọng dùng giá trị chính xác trước khi làm tròn tới đồng.
- Xác suất thua có điều kiện bình quân là 25,91%. Bảy ca có xác suất thua trên 50%, bốn trong số đó vẫn có kỳ vọng dương. Bình quân phần hụt `E[max(0, −Δ)]` là 4.844,97 đồng, tính cả trường hợp không hụt.
- 19712, 19721 và 19730 đảo dấu kỳ vọng. Với 19721, độc lập cho +42.552,24 đồng, nhiễu chung cho −25.734,76 đồng và xác suất thua 77,04576%. Cặp thực hiện đã lưu thua 48.420 đồng. Chênh lệch gồm −20.384 tiền gộp, +1.964 tiết kiệm phí trễ, −36.000 phí chuyển chủ, +6.000 tiết kiệm đổi hẹn và 0 phí tồn tăng thêm.


## Cách kiểm và giới hạn chứng minh

[Đầu vào](source.py) được dựng lại từ bộ sinh nền, lịch ban đầu dùng tỷ số lợi ích trên phút dưới dạng phân số. Việc kết thúc ở phút 125 đã xong. Việc còn dở chỉ công bố người, mã và thời điểm vào. Bộ kiểm loại mọi khả năng đã phải kết thúc trước hoặc đúng mốc. Không cấp đường thời lượng tương lai cho [bộ kiểm quyết định](audit.py). Hai kịch bản có cùng tín hiệu chậm phải giữ y hệt cả lịch, cận và nhật ký. Có 32 cặp như vậy, kể cả hai cỡ đo tải.

[Sổ](ledger.py) kiểm tính duy nhất, khóa việc, vùng, kỹ năng, người nghỉ và tổng phút kế hoạch theo thời điểm rảnh muộn nhất trừ biên 5 phút. Khi đến lượt, phải còn đủ thời lượng lớn nhất trước khi mở thời lượng thật. Nếu phải chặn, nhân viên xét tiếp việc kế tiếp. Hạch toán theo từng hồ sơ rồi cộng lại cả ca. Kỳ vọng phần chưa bắt đầu được tính bằng đệ quy ngược. [Nhật ký](local.py) được dựng lại bằng số nguyên trên mẫu số chung, xét đúng thứ tự thay đổi và cách phá hòa. Xét riêng 96 lần lập lịch có 169.207 phương án lân cận được xem, 769 bước được nhận, không lượt nào chạm giới hạn cắt 2.000. Giới hạn bốn vòng mỗi vùng vẫn có thể dừng khi còn cách cải thiện.

**Kiểm cận.** Gọi `B` là điểm để toàn bộ phần chưa bắt đầu trong hàng chờ. Mỗi việc i có giá không âm `pᵢ` ở đơn vị 1/1.000 đồng. Với từng người j, [bound.py](bound.py) tính mức tăng tốt nhất `Vⱼ` trên lịch danh nghĩa riêng, bằng điểm tăng so với bỏ chờ nhân 1.000 rồi trừ giá các việc nhận. Nới quyền mỗi việc chỉ được nhận một lần cho phép tính riêng từng người. Mọi lịch khả thi thỏa

```text
điểm danh nghĩa ≤ B + floor((Σ pᵢ + Σ Vⱼ) / 1.000).
```

Lý do là ở lịch khả thi, phần giá đã trừ không thể lớn hơn tổng giá của mọi việc. Bộ kiểm còn lấy min với cận cho phép mỗi việc chọn độc lập người tốt nhất. Quy hoạch động sử dụng thời gian còn lại và hạn cho nhóm việc đúng hạn, bước 5 phút. Xếp việc đúng hạn trước theo hạn tăng dần vẫn bảo toàn tính đúng hạn vì các việc đều sẵn sàng khi chuyên viên rảnh. Việc gán vào nhóm trễ được định giá bảo thủ. Bộ kiểm dùng số nguyên và kiểm giới hạn trước phép tính. Cận không bao gồm việc dở hoặc đã hoàn tất.

Trên 120 ca chính, lịch danh nghĩa chạm cận một lần và ứng viên không chạm lần nào. Trong 96 lượt lập lịch gồm cả đo tải, có hai lượt bộ giải nguyên báo chạm giới hạn ở `small-19724-slowdown` và `standard-19701-slowdown`. Mỗi lịch đó còn được dùng lại cho `cluster`. Trạng thái thư viện và thời gian trong nhật ký không phải bằng chứng lịch sử thực thi. Trình kiểm xác minh số học của lịch, cận và các bước tìm kiếm kể từ lịch xuất phát, không chứng minh xuất xứ bộ giải gốc. Không có bảo đảm tối ưu cho kỳ vọng hoặc điểm cả ca.

**Đối chứng nhỏ.** [Vét cạn](oracle.py) xét 75 lịch khả thi trên ba đề tay và một đề sáu việc, kể cả để trống, rồi xét mọi đường thời lượng có thể theo cả hai mô hình. Cận danh nghĩa thậm chí có thể thấp hơn kỳ vọng. Với một việc 20 phút, hạn 15, ca 25, giá trị 100.000, phạt trễ 40%, không phí khác, danh nghĩa chỉ đạt 60.000 đồng. Xác suất hoàn tất trong 15 phút là 1/5 nên kỳ vọng đạt 68.000 đồng.

Thử hai việc A và B trong ca 60 phút, thời lượng 25 và 30 phút, hạn 25 và 50, giá trị 100.000 và 105.000 đồng, cùng luật trễ. Đổi BA thành AB tăng kỳ vọng từ 153.000 lên 154.160 đồng theo nhiễu độc lập. Khi hai việc dùng chung nhiễu, kỳ vọng AB là 150.800 đồng và BA vẫn 153.000 đồng. [Kiểm thử](test_review.py) giữ phản ví dụ này, cùng các ca sửa trái phép lịch, nhật ký, giá, phí và thời lượng.

Trước khi đo chính, phản biện đã phát hiện nhật ký từng chấp nhận số bước tìm kiếm sai, trạng thái LP rỗng khi có biến và nhãn nguồn sai lúc hòa điểm. Hàm chấm nội bộ cũng từng chấp nhận thời lượng không thuộc miền cho việc dở. Tác giả đã sửa trước khi khóa. Bộ kiểm hồi quy xác nhận các biến thể đó nay bị từ chối. Không thay lịch hay hiệu chỉnh tham số theo phát hiện hậu kiểm.

Mốc đo chính có 74.496 dòng hồ sơ theo bốn phương pháp và 18.624 dòng chấm thêm cho bước ghép vùng. Kiểm 18.624 giá và 1.568 giá trị chuyên viên, có cả bản dùng lại. 120 ca so sánh và 8 ca đo tải có tổng thời lượng các bước ghi trong sổ 35,1671 giây, đỉnh tiến trình 109,4336 MiB, chưa tính nạp thư viện và ghi ZIP trong thời lượng đó. Thời gian kiểm lại phụ thuộc máy. Các phép đo này chỉ mô tả thí nghiệm phát triển trên dữ liệu giả lập.

