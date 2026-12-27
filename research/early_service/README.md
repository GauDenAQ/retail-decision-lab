# Đổi bốn ngày đầu có giúp P13 đạt 98%?

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Giữ ở mức diễn tập.** Lập lại cả ngày ghé và lượng nạp giúp mạng phục vụ tốt hơn khi sức rút tiền bình thường. Cách mở đầu mới lại làm hụt thêm ba kỳ khi tuần thứ hai bật tăng. Khoản tiết kiệm nhỏ trong trường hợp này đổi dấu nếu tính thiếu tồn cuối kỳ. Chưa nên thay lịch mặc định hay cam kết mức phục vụ.

Mỗi kỳ gồm 180 máy, 14 ngày, tối đa 604 chuyến toàn mạng. Ngày đánh số từ 0. Một kỳ đạt khi tổng số bó đã giao bằng ít nhất 98% tổng số bó được yêu cầu. Một máy vẫn có thể thiếu thường xuyên trong kỳ đạt. Mỗi kỳ có ba đường cầu ghép cặp trên cùng dữ liệu đầu vào. Đơn vị tiền trong mọi bảng là **nghìn đồng cho toàn mạng trong 14 ngày**, đơn vị phục vụ là bó. Lấy trung bình từng kỳ, mỗi kỳ có cùng trọng số. Đếm kỳ đạt bằng số nguyên trước làm tròn.

## Một thay đổi, hai kết quả trái chiều

Đối chiếu chính giữ cùng giá tìm 72 và mức dự phòng 150%, chỉ thay đoạn ngày 0–3. `locked` giữ bốn ngày của `reference`. `menu` chọn từ 137 lịch mỗi máy, có cả đoạn cũ, không tăng số chuyến trong bốn ngày. Từ ngày 4 trở đi cả hai cùng dùng số còn trong máy, số đã phục vụ và số chuyến còn lại để lập lại lịch vào đầu các ngày 4, 7 và 10.

| Đường cầu | Kỳ đạt, khóa → mới | Tỷ lệ bình quân, khóa → mới | Máy dưới 90%, khóa → mới | Chi phí chính, khóa → mới |
|---|---:|---:|---:|---:|
| Gốc | 9 → 19 | 97,470% → 97,986% | 9,09 → 6,50 | 47.882,56 → 48.134,13 |
| Giảm còn 40% rồi lên 160% | 7 → 4 | 97,190% → 96,815% | 12,22 → 15,13 | 51.307,03 → 51.189,97 |
| Giảm còn 40% suốt kỳ | 32 → 32 | 99,848% → 99,816% | 0,41 → 0,31 | 49.746,75 → 49.781,28 |

Ở cầu gốc, bốn ngày đầu tránh mất 88,84 bó. Qua 14 ngày chỉ còn tránh mất 60,13 bó. Có 10 kỳ từ trượt sang đạt và không có kỳ ngược lại. Với cầu bật tăng, bốn ngày đầu chỉ giúp giảm 1,41 bó thiếu. Riêng các ngày 7–9, số bó thiếu bình quân đã tăng từ 149,50 lên 171,50. Cả kỳ mất thêm 44,56 bó. Ba kỳ từ đạt sang trượt, không có kỳ ngược lại.

**Mẫu bị dùng để phát triển.** Đã xem kết quả cũ và đã dùng bốn kỳ đầu để điều chỉnh thiết kế. Trên bốn kỳ đó, số kỳ đạt của lịch mới so với khóa lần lượt là 4/1 khi cầu gốc và 1/2 khi bật tăng. Trên 28 kỳ còn lại, các cặp là 15/8 và 3/5. Chi phí chênh bình quân trên 28 kỳ là +280,46 và −137,96. Đây là hai phần của cùng tập 32 kỳ. Không coi chúng là mẫu xác nhận. Trong thử nhỏ đã phát hiện bộ nhớ đệm dùng lại lịch `block` khi đổi giá tìm. Đã sửa khóa theo kiểu mở đầu và giá, bỏ kết quả lỗi, thử lại trước lần chạy đủ. Có kiểm thử hồi quy trong [test_opening.py](test_opening.py).

## Bài toán có nghiệm đến đâu?

Bảng sau đếm số kỳ trong 32 kỳ mà **vẫn còn một cách** đạt 98% ở trần 604 chuyến. Giả sử từ mốc đang xét biết toàn bộ cầu chưa xảy ra và có thể nạp đầy máy. Chỉ dùng cận hậu nghiệm để phân loại thất bại. Không đưa đường cầu này vào bất kỳ chính sách nào.

| Phần đã làm và giữ nguyên | Gốc | Bật tăng | Giảm kéo dài |
|---|---:|---:|---:|
| Chưa làm gì | 32 | 32 | 32 |
| Bốn ngày của lịch khóa | 22 | 31 | 32 |
| Bốn ngày của `menu` | 31 | 31 | 32 |
| Bảy ngày của `menu` | 28 | 31 | 32 |
| Mười ngày của `menu` | 24 | 21 | 32 |
| Thực tế cả kỳ của `menu` | 19 | 4 | 32 |

Nếu biết trước từ ngày 0, số chuyến ít nhất để đạt ngưỡng nằm trong 374–538, 386–578 và 129–192 tùy đường cầu tương ứng. Mười kỳ gốc đã trượt sau bốn ngày khóa **dù bỏ trần chuyến phần còn lại**. Sau bốn ngày mới, một kỳ gốc và một kỳ bật tăng vướng trần chuyến nhưng có thể cứu nếu bỏ trần. Khoảng cách từ 21 kỳ còn khả thi sau ngày 9 đến 4 kỳ đạt khi cầu bật tăng còn phản ánh bất định tương lai và chất lượng chính sách. Không quy tất cả cho ngày mở đầu.

**Tự kiểm kỳ thứ 23** theo cột `position` của [observations.csv](observations.csv). Với cầu gốc 13.060 bó, cho phép mất tối đa 261. Bốn ngày đầu của `menu` dùng 151 chuyến và mất 226 bó. Dù 453 chuyến còn lại được xếp tốt nhất theo toàn bộ cầu tương lai, vẫn mất tối thiểu 311 bó cả kỳ, vượt dung sai 50. Muốn đạt phải có ít nhất 628 chuyến cả kỳ nếu giữ nguyên bốn ngày. Cùng kỳ khi bật tăng, bốn ngày đầu chỉ mất 2 bó nhưng cần đến 650 chuyến cả kỳ. Các cận này có trong [limits.json](limits.json) tại phần tử thứ 23, các trường `base.menu4` và `reversal.menu4` bên trong `hindsight`.


## Biên chi phí và mức phục vụ

So hai đại lượng là chi phí bình quân thấp và số kỳ đạt cao. Cùng trần 604, có lịch cho phép dùng thêm chuyến trong bốn ngày đầu bằng cách giảm phần sau. Mỗi hàng dưới đây dùng một quy tắc định trước. Không được chờ biết đường cầu để chọn hàng.

| Lịch | Chuyến bốn ngày | Gốc, số đạt và chi phí | Bật tăng, số đạt và chi phí | Giảm kéo dài, số đạt và chi phí |
|---|---:|---:|---:|---:|
| `premium` cũ | 152,59 | 0 · 46.117 | 0 · 59.937 | 32 · 39.514 |
| `shield` cũ | 152,59 | 8 · 47.609 | 0 · 59.143 | 32 · 40.622 |
| `reserve` cũ | 152,59 | 0 · 46.117 | 0 · 56.693 | 32 · 45.212 |
| `locked-72-150` | 152,59 | 9 · 47.883 | 7 · 51.307 | 32 · 49.747 |
| `menu-72-150` | 152,59 | 19 · 48.134 | 4 · 51.190 | 32 · 49.781 |
| `block-72-150` | 152,59 | 20 · 48.373 | 6 · 51.965 | 32 · 50.529 |
| `joint-72-150` | 166,38 | 26 · 48.669 | 8 · 54.535 | 32 · 52.586 |
| `full-72-150` | 152,59 | 15 · 49.178 | 12 · 54.278 | 32 · 52.806 |
| `joint-180-150` | 170,78 | 29 · 50.297 | 12 · 55.790 | 32 · 54.600 |
| `full-180-150` | 152,59 | 19 · 50.676 | 14 · 54.728 | 32 · 53.969 |

Trên cầu gốc, `joint` giá 72 lập lại từ đầu với tầm nhìn 14 ngày. So với `menu`, lịch ấy sử dụng thêm bình quân 13,78 chuyến đầu kỳ, tốn thêm 534,78 và giúp tăng tổng số kỳ đạt thêm bảy. Khi bật tăng, nạp đầy đúng ngày cũ ở giá 180 đạt nhiều kỳ nhất trong lưới, chỉ 14/32. Khi cầu giảm kéo dài, `premium` cũ đạt cả 32 kỳ với chi phí thấp nhất trong số phương pháp đạt đủ. Danh sách đầy đủ nằm ở `all32.scenarios.<cảnh>.efficient_by_pass` của [summary.json](summary.json). Thay số kỳ đạt bằng tỷ lệ phục vụ bình quân tạo một biên khác, trường `efficient_by_fill`. Cả hai chỉ mô tả 30 chính sách đã thử.

### Bao nhiêu tiền thì hòa vốn?

Với quyết định giữ nguyên, chi phí chính bằng số chuyến nhân 25, cộng tồn cuối ngày cộng dồn, 100 cho mỗi lần sửa và 12 cho mỗi bó mất. Lịch mới và khóa đều chịu ba lần sửa. Phần chênh sau đây bằng **mới trừ khóa** cho 14 ngày. Số dương là tốn thêm.

| Đường cầu | Chênh trước phạt | Bó thiếu tránh được | Chênh ở đơn giá 12 | Chênh nếu phạt thêm hụt sàn cuối kỳ |
|---|---:|---:|---:|---:|
| Gốc | +973,0625 | +60,125 | +251,5625 | +527,1875 |
| Bật tăng | −651,8125 | −44,5625 | −117,0625 | +176,5625 |
| Giảm kéo dài | +16,90625 | −1,46875 | +34,53125 | +33,03125 |

- Cầu gốc hòa vốn khi một bó không phục vụ bị phạt khoảng 16,184 nghìn đồng. Đắt hơn mức này mới có lợi cho `menu`. Ở giá 12, lịch này không còn dư cho phí triển khai.
- Bật tăng hòa vốn ở 14,627 nghìn đồng. Vì lịch mới làm hụt **nhiều hơn**, nó rẻ hơn ở mức phạt dưới ngưỡng. Ở giá 12, phần dành được cho phí phát sinh chỉ là 117,0625 nghìn đồng mỗi kỳ. Khi phạt hụt sàn tồn cuối, phần dư biến mất.
- Nếu cầu giảm cả kỳ, chênh trước phạt dương và lượng phục vụ giảm. Không có giá phạt không âm nào giúp hòa vốn. Các mức trên đều là hệ số giả lập.

### Chi phí khi dự phòng sai

Hai đường giảm và bật tăng có chung tuần đầu. Chốt chuyến các ngày 7–9 khi chưa phân biệt được hai đường. Với `menu`, giữ giá tìm 72 và tăng dự phòng từ 110% lên 150%, ở đường bật tăng số kỳ đạt tăng từ 0 lên 4, chi phí bình quân tăng 16,72. Nếu cứ giảm, cả hai đều đạt 32 kỳ nhưng tăng dự phòng tốn thêm 4.292,81. Chỉ riêng chi phí chính không biện minh được cho bước tăng này trong bất cứ hỗn hợp nào của hai đường trên.

So với `menu-72-0` chỉ dùng ước lượng từ quan sát, chính sách `menu-72-150` tiết kiệm 8.439,78 khi bật tăng và tốn thêm 9.676,06 khi tiếp tục giảm. Hòa vốn ở tỷ trọng bật tăng giả định là 53,41% trong hai trạng thái này, không bao gồm cầu gốc. So sánh này thay cả cách dự phòng bước sang tuần hai và cách xử lý ước lượng quanh 100%, nên không tách riêng tác động mức dự phòng. Không ước lượng được xác suất bật tăng thực tế từ bộ mô phỏng có số trường hợp mỗi loại bằng nhau.

[Chứng minh theo từng máy](METHODS.md) cho một giới hạn chung. Nếu lịch đạt 98% trong cảnh bật tăng, tồn phải mang ở cảnh giảm trên các ngày 7–9 ít nhất bằng cận tính cho cùng kỳ. Trung bình **các cận** là 2.584,91 bó-ngày, phạm vi 2.025–3.345. Đây là điều kiện cần, chưa hẳn chặt. Không diễn giải thành chi phí tăng thêm so với lịch khóa hay chính sách tối ưu.


## Kiểm chứng và tập tin

Đứng ở gốc kho có cả `research/service_level` và `research/early_service`, dùng Python trong môi trường dự án. Lệnh đầu chỉ đọc, dựng lại cầu, các luồng tồn và chi phí, kiểm dấu lịch, quan sát tại mốc đổi, chín chính sách lịch sử và tính lại 768 cận. Lệnh thứ hai chạy 37 kiểm thử. Lệnh cuối tùy chọn, giải lại 32 kỳ, so từng byte JSON sau giải nén rồi mới hậu kiểm.

```shell
python -B -X utf8 -m research.early_service --check
python -B -X utf8 -m pytest -q -p no:cacheprovider research/early_service
python -B -X utf8 -m research.early_service --replay
```

Đã chạy 32 × 3 × 30 = 2.880 bản ghi, 392,53 giây CPU ở lượt tạo với một luồng. Đã đọc lại bằng `--check` trong 38,56 giây CPU và chạy kiểm thử trên Windows CPython 3.10.7. Hai phần nguồn khi thử được nạp từ hai thư mục, cùng dùng phiên bản P13 của nghiên cứu mức phục vụ. Đã tái giải kỳ đầu tiên và khớp toàn bộ 90 bản ghi của kỳ đó. Chưa tái giải toàn bộ 32 kỳ lần thứ hai. Không suy ra khả năng tái lập từng byte trên nền tảng khác.

[Kiểm lại dòng tiền và cận bằng cách tính khác](../../quality/early_review/README.md) cho thấy một bất lợi vận hành. Trong 32 kỳ bật tăng, lịch mới có 335 chuyến tới máy nhưng không nạp thêm, lịch khóa có 19. Riêng ngày thứ tư, 316 trong 667 chuyến mới không nạp. Các chuyến vẫn bị trừ suất và tính phí vì đã đặt trước khi biết lượng rút thực tế.

- [Kế hoạch trước lần chạy đủ](PILOT.md) và [lập luận toán học](METHODS.md) nêu giả định, đối chứng và giới hạn.
- [Kho quyết định](development.json.gz) lưu lịch thực hiện và dấu đề xuất từng mốc. Chỉ lịch thực hiện được giữ đủ từng chuyến. Kiểm lại toàn bộ cách tìm đề xuất cần `--replay`. Mã SHA-256 của JSON giải nén có LF cuối là `83c03c39204d8c10f8a012e1ea8d1516b084d294ffd03789602bb591ea26a677`. Đây là đối chiếu tính toàn vẹn nội bộ.
- [Bảng từng kỳ](observations.csv) ghép theo `seed`, `scene` và `method`. [Bảng cận](limits.json) chỉ dùng hậu kiểm. [Số tổng hợp](summary.json) chia `first4`, `rest28`, `all32`.
- [Điều kiện xem xét vòng sau](DRAFT.md) chưa được khóa. Mục đích trước mắt là đào tạo, phân tích thất bại và thử lại trên dữ liệu phát triển. Giao thức không đưa ra khuyến nghị vận hành với tiền thật.
