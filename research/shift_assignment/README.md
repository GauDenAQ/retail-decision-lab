# P07 · Khi một chuyên viên xin nghỉ giữa ca, nên chuyển hồ sơ nào?

**Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận**

**Chưa đủ căn cứ thay cách xếp theo thời lượng danh nghĩa.** Trong 30 ca phát triển có người nghỉ, cách xếp theo kỳ vọng hơn trung bình 19.881 đồng mô phỏng mỗi ca, nhưng thua 8 ca. Khoảng t 95% mô tả chênh lệch từ −40 đến +39.803 đồng. Cộng cả 30 ca chỉ có thêm một hồ sơ đúng hạn. Phân tích bổ sung còn phát hiện 46 cuộc hẹn bị hủy hoặc trễ trên 30 phút nhiều hơn.

[Thiết kế trước đo](PROTOCOL.md) · [Mô hình và chứng minh](METHODS.md) · [API và CSV](CONTRACT.md) · [Kiểm chéo](audit.py) · [Sổ điểm](development/observations.csv) · [Độ nhạy sau đo](posthoc/README.md) · [Bài tập](EXERCISE.md)

## Xem một ca trong hai phút

Từ gốc kho đã cài [môi trường dự án](../../README.md), dùng Python 3.10. Nếu chưa kích hoạt môi trường, thay `python` bằng `.\.venv\Scripts\python.exe` trên PowerShell.

~~~powershell
python -B -m research.shift_assignment example spill
python -B -m research.shift_assignment stored --seed 19727 --scenario absence --out runs/ca19727
python -B -m research.shift_assignment verify runs/ca19727/record.json
~~~

`stored` mở quyết định đã lưu, không giải lại. `--out` cần tên thư mục mới, lệnh không ghi đè. Trong `record.csv`, lọc `id=26` và so hai hàng `reference`, `candidate`. Tất cả số tiền là đồng trên ca. Phút 0 là đầu ca. Ô trống nghĩa là không có người hoặc không có giờ tương ứng.

| Hồ sơ 26 ở hạt 19727 | Danh nghĩa | Theo kỳ vọng |
|---|---:|---:|
| Người đã hẹn, giờ hẹn | 3, phút 230 | 3, phút 230 |
| Người dự kiến nhận sau khi người 3 xin nghỉ | 11 | 11 |
| Giờ dự kiến mới | 200–220 | 335–355 |
| Thực hiện | 200–220 | Còn 20 phút, cần bảo đảm 25 phút |
| Giá trị nhận | 63.727 | 0 |
| Chi phí đổi hẹn | 6.000 | 6.000 |
| Phí tồn | 0 | 8.000 |
| Điểm ròng | 57.727 | −14.000 |

Cả hai lịch có điểm danh nghĩa phần còn lại bằng 2.991.365 đồng. Lịch theo kỳ vọng dự báo cao hơn 9.421 đồng. Khi chấm, người số 11 thực sự rảnh từ phút 340 ở lượt cuối. Không được bắt đầu hồ sơ 20 phút vì có thể mất tới 25 phút. Riêng việc này giải thích toàn bộ khoản **thua 71.727 đồng**. Có thể đối chiếu với hạt 19707, nơi lịch mới hơn 191.182 đồng.

## Chạy thật và kiểm lại

~~~powershell
python -B -m research.shift_assignment run --profile smoke --seed 19701 --scenario absence
python -B -m research.shift_assignment run --profile small --seed 19701 --scenario slowdown
python -B -m pytest research/shift_assignment -q -p no:cacheprovider
python -B -m research.shift_assignment check
python -B -m research.shift_assignment.posthoc.derive
~~~

- `run` sinh ca, lập lịch, thực hiện và kiểm từ đầu. `example` nhận `deadline` để thấy đổi thứ tự, `locked` để thấy người nghỉ vẫn hoàn tất việc dở, `spill` để thấy tối ưu kỳ vọng có thể thua sau chấm. Có thể thêm `--out` để lưu JSON và CSV. Mã 0 khi thành công, 1 nếu lỗi dữ liệu hoặc ghi tệp, 2 khi sai cú pháp.
- `check` kiểm dấu mã và dữ liệu, mở [128 bản ghi](development/records.zip), tính lại điểm, cận và bảng so sánh. Kiểm lại lịch đã lưu không đòi bộ giải trả cùng một nghiệm khi hòa hay khi đạt giới hạn thời gian. Quy trình chấm lại vẫn dùng bộ sinh dữ liệu P07 của kho.
- Để đo lại toàn bộ mẫu phát triển, dùng `python -B -m research.shift_assignment panel --out runs/p07_development` và `python -B -m research.shift_assignment check --folder runs/p07_development`. Không dùng đường dẫn của bộ sổ đã khóa. Giữ riêng kết quả mới nếu hai lần chạy khác nhau. [Manifest](development/manifest.json) dùng LF cho dấu nguồn, giữ nguyên byte ZIP.

## Người điều phối biết những gì?

Mỗi ca chính có 144 hồ sơ, 12 chuyên viên và bốn vùng. Từ P07 gốc, giữ lịch công bố chung theo giá trị mỗi phút. Phút 125 trong ca 360 phút, khóa việc đã xong và việc còn dở. Chỉ biết việc dở đã bắt đầu lúc nào. Người xin nghỉ làm nốt việc này rồi ngừng nhận hồ sơ. Có thể chuyển phần chưa bắt đầu cho người cùng vùng có đúng kỹ năng, đổi thứ tự hoặc đưa vào hàng chờ. Việc đang làm không thể chia đôi.

| Mã | Cách xếp |
|---|---|
| baseline | Giữ các hẹn có thể giữ theo thứ tự rồi xếp tiếp hồ sơ hẹn bị thiếu chỗ, sau cùng mới lấy thêm việc chờ |
| p07 | Giải lại phần chưa bắt đầu bằng [P07 gốc](../../projects/P07/model.py), theo giá trị trừ phí tiếp quản rồi xếp theo hạn |
| reference | Chọn cả người và tập việc dự kiến kịp hạn bằng quy hoạch nguyên, có chi phí hủy hoặc đổi hẹn và phí tồn. Giữ lại đối chứng tốt hơn theo điểm danh nghĩa của từng vùng nếu cần |
| screen | Chỉ ghép các vùng từ ba lịch trên theo kỳ vọng. Đây là bước trung gian để đo riêng tác dụng của tìm kiếm |
| candidate | Từ bước ghép vùng, thử xóa, chèn, đổi vị trí và đổi người. Chỉ nhận thay đổi tăng kỳ vọng dưới mô hình thời lượng độc lập |

Điểm cả ca bằng giá trị đã phục vụ trừ 40% giá trị của việc trễ, phí bàn giao khi phục vụ khác chủ quan hệ, phí thay đổi hẹn khi đổi người hay hủy và chi phí của mọi việc tồn. Xem [phương trình và quy tắc làm tròn](METHODS.md). Việc đã xong và việc dở đều có trong sổ sau chấm, nhưng khi sửa lịch chỉ so phần việc còn lại. Phí thay hẹn chỉ tính theo thay đổi người thực hiện hoặc không phục vụ, chưa tính phiền hà do dời giờ.

## 30 ca có người nghỉ

Mỗi vùng có một người đa kỹ năng xin nghỉ. Các số dưới đây là bình quân từng ca, gồm cả người phải chờ. Điểm và phí được làm tròn tới đồng gần nhất.

| Cách xếp | Điểm | Đúng hạn | Xong muộn | Tồn | Đổi người hẹn | Hủy hẹn | Tải đỉnh |
|---|---:|---:|---:|---:|---:|---:|---:|
| Giữ rồi vá | 5.989.888 | 89,50 | 4,17 | 50,33 | 11,10 | 24,53 | 97,13% |
| P07 gốc | 6.594.185 | 98,20 | 1,97 | 43,83 | 27,50 | 18,20 | 97,78% |
| Danh nghĩa | 6.624.273 | 99,27 | 1,07 | 43,67 | 26,93 | 17,93 | 97,73% |
| Chỉ ghép vùng | 6.628.433 | 99,27 | 1,10 | 43,63 | 27,20 | 17,90 | 97,59% |
| Theo kỳ vọng | 6.644.154 | 99,30 | 1,13 | 43,57 | 27,17 | 17,83 | 97,64% |

Tải đỉnh là số phút làm việc nhiều nhất trên một người chia cho ca gốc 360 phút, sau đó lấy trung bình 30 ca. Trong 600 dòng phương pháp và kịch bản, **không ghi nhận vi phạm giờ hay ràng buộc**. Điều này phụ thuộc cận trên của thời lượng là số phút dự kiến cộng 5. Kịch bản chính vẫn tồn bình quân hơn 43 hồ sơ và p95 thời gian chờ chạm 360 phút. Đó là mốc dừng ghi nhận, chưa biết người còn tồn sẽ phải chờ tổng cộng bao lâu.

**Đối chứng quyết định kích thước lợi ích.** Ứng viên thắng quy tắc giữ rồi vá ở cả 30 ca, hơn trung bình 654.266 đồng, nhưng số việc đổi người hẹn bình quân tăng từ 11,10 lên 27,17. So với P07 gốc còn +49.969 đồng, thắng 22, hòa 5, thua 3. So với phương án danh nghĩa còn +19.881 đồng. Riêng chọn lịch theo vùng đóng góp bình quân +4.160 đồng, bước tìm kiếm tiếp theo +15.721 đồng.

**Kiểm tiền.** So với phương án danh nghĩa, cả 30 ca có thêm 613.791 đồng giá trị trước phí. Trừ thêm 17.347 đồng do trễ hạn, thêm 24.000 đồng phí cập nhật lịch, tiết kiệm 24.000 đồng phí tồn và giữ nguyên tổng phí bàn giao. Còn 596.444 đồng, chia 30 được 19.881,47. Khi lần lượt bỏ từng khoản trừ lúc chấm và giữ nguyên lịch, Δ còn từ +19.081 đến +20.681 đồng/ca. Bảng [summary.json](development/summary.json) có đủ từng phép tính.

## Đổi biến cố, giữ nguyên cách chấm

So `candidate − reference` theo cặp trên cùng 30 ca. Mỗi dòng là một tình huống riêng. Phút làm việc công bố và nhiễu thật được tạo trước cho từng hồ sơ. Những lịch so sánh chịu cùng một đường thực hiện bên trong từng tình huống.

| Tình huống | Δ bình quân, đồng/ca | Khoảng t 95% mô tả | Thắng / hòa / thua | Tệ nhất | Δ số đúng hạn |
|---|---:|---:|---:|---:|---:|
| Thông thường | +47.041 | +20.362 đến +73.720 | 20 / 1 / 9 | −67.244 | 0,00 |
| **Nghỉ đột xuất** | **+19.881** | **−40 đến +39.803** | **14 / 8 / 8** | **−71.727** | **+0,03** |
| Thêm 5 phút, nhiễu độc lập | +39.751 | +12.180 đến +67.322 | 19 / 3 / 8 | −88.139 | +0,30 |
| Thêm 5 phút, nhiễu chung theo vùng | +18.509 | +4.929 đến +32.089 | 16 / 6 / 8 | −48.420 | 0,00 |

Mỗi khoảng lấy trung bình ± 2,04523 lần độ lệch chuẩn mẫu của chênh lệch chia căn 30. Chưa hiệu chỉnh nhiều phép so sánh. Hạt 19701 đã được xem lúc phát triển. Bốn dòng ghép theo ca, không gộp thành 120 ca độc lập và không suy ra lợi ích thật. Giao thức chốt nghỉ đột xuất là trường hợp chính. Bình quân ứng viên giảm 7.313 đồng theo cách chấm danh nghĩa nhưng tăng 23.067 đồng theo kỳ vọng mô hình trong tình huống đó.

[Phụ lục hậu nghiệm](posthoc/README.md) giải thích hai rủi ro mà điểm ròng chưa thể hiện đầy đủ. Khi chậm chung theo vùng, có ba trạng thái đổi dấu kỳ vọng so với chậm độc lập dù lịch và phân phối biên từng việc đều giữ nguyên. Khi có người nghỉ, 821 trong 1.959 hẹn chưa bắt đầu bị hủy hoặc bắt đầu trễ trên 30 phút, so với 775 của phương án danh nghĩa. Giả sử có khoản bồi hoàn bổ sung riêng cho người thực sự được phục vụ trễ hẹn trên 30 phút, mức từ 12.173 đồng mỗi lần đã đủ để đảo dấu chênh lệch trung bình ở các lịch này.

## Tài nguyên, tốc độ và cận

Đo cục bộ trên Windows, một luồng số học. [Bảng thời gian](development/timings.csv) tách tạo dữ liệu, quyết định, thực hiện và kiểm. Cột thời gian dưới đây gồm các bước đó, không tính nạp thư viện, ghi tệp và nén. Chỉ tính trung vị và cực đại trên các lượt thực sự lập lịch. Kịch bản nhiễu chung sử dụng nguyên lịch của kịch bản chậm cùng hạt, nên không trộn thời gian nạp lại vào thời gian giải. Bộ nhớ là đỉnh tích lũy của tiến trình tới hết mỗi cỡ.

| Hồ sơ / người | Lượt lập lịch + chấm lại | Trung vị | Chậm nhất | Đỉnh MiB | Lượt MIP dừng do giới hạn |
|---|---:|---:|---:|---:|---:|
| 48 / 8 | 3 + 1 | 0,026 s | 0,037 s | 68,93 | 0 |
| 144 / 12 | 90 + 30 | 0,258 s | 0,835 s | 90,80 | 1 |
| 288 / 24 | 3 + 1 | 2,156 s | 2,680 s | 109,43 | 1 |

Chỉ một hạt cho hai cỡ phụ. Tổng 120 lượt chính mất 28,594 giây, trong đó 14,660 giây lập quyết định và 12,816 giây kiểm kèm chấm phương án ghép vùng. Thời gian CPU tích lũy 28,219 giây. Giá trị này tùy máy và tải lúc đo.

MILP dừng ở chậm hạt 19724 cỡ small và chậm hạt 19701 cỡ standard. Vẫn có lịch khả thi, khoảng cách từ lịch danh nghĩa đến cận lần lượt là 65.585 và 119.843 đồng. Ở ca standard đó ứng viên thua 170.704 đồng sau chấm độc lập theo việc. Chưa tách nguyên nhân dừng giữa giới hạn nút và giờ bằng nhật ký thư viện riêng. Tổng thời gian tính ứng viên gồm cả công chọn đối chứng.

**Khi chạy lại cùng đề có thể nhận lịch khác.** [Kiểm lặp hai ca dừng sớm](reliability/README.md) lưu thêm năm lần giải cho mỗi ca. Một lần ở cỡ standard cho lịch đổi chỗ hai hồ sơ dù cùng điểm danh nghĩa và cận. Sau chấm, ứng viên thua 290.427 đồng thay vì 170.704. Cần dùng lịch đã lưu để kiểm lại một quyết định. Khi so hai cơ chế nhiễu, chấm cùng một lịch cho cả hai.

Trên 33 đề thu nhỏ, vét cạn 731 thứ tự và phương án giao khả thi cho điểm danh nghĩa cao nhất trùng với phương án tham chiếu ở cả 33 đề. Chứng thư nguyên tự khép cận ở 25 đề. Trên 30 ca chính có người nghỉ, cận tự khép cho một lịch danh nghĩa và không khép cho lịch ứng viên. [Cách kiểm cận](METHODS.md) chỉ áp dụng cho phần chưa bắt đầu khi mọi việc mất số phút dự kiến. Cận này không giới hạn điểm thực hiện toàn ca hay chứng minh tối ưu kỳ vọng.

## Điều kiện để nghiên cứu tiếp

Hiện nên giữ phương án danh nghĩa làm đối chứng chính trong mô phỏng. Trước lần thử mới cần khóa ngưỡng giữ hẹn cùng thước đo tiền và đúng hạn, kiểm tính hiện thực của việc phục vụ sớm hơn hẹn và chi phí thông báo. Cần tách khách đổi nhân viên khỏi khách phải đợi quá giờ hẹn. Khi cận trên thời lượng không đáng tin, khi người nghỉ không thể làm nốt, hay khi dữ liệu quyền tiếp nhận đã cũ, phải dừng đề xuất và chuyển trạng thái thực tế cho trưởng ca. [Quy trình thử hạn chế của P07](../../commercial/README.md) là điểm xuất phát. Không có kết nối hay hành động trên hồ sơ thật.
