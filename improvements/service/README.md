# P07 · Xếp lại lịch mà vẫn giữ quyền lợi từng người

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Giờ khách có mặt làm thay đổi cách chọn lịch.** Với 256 ca mới khi khách tới đúng hẹn, phương án `idle` phục vụ thêm 364 việc, giảm 357 lượt hủy và giảm 524 hẹn bất lợi so với [R30](../../reports/appointment/README.md). Không ai được cả hai cách phục vụ phải đợi lâu hơn. Khi cho giờ đến sai lệch ngẫu nhiên trong ±15 phút, chính phương án này tạo 6 hẹn bất lợi mới. Bản `robust` giữ được điều kiện bảo vệ trong miền thử đó, đổi lại mức tăng điểm thấp hơn.

## Nên chọn phiên bản nào trong mô phỏng?

| Điều biết được ở phút 125 | Phương án | Điều kiện cần kiểm |
|---|---|---|
| Khách đến đúng giờ hẹn | [idle](idle.py) | Khoảng chờ đủ để làm một việc khác dù việc đó kéo dài nhất |
| Giờ đến sai lệch tối đa 15 phút, theo bước 5 phút | [robust](idle.py) với `radius=15` | Mọi giờ đến trong tập bảy mốc phải cùng thỏa điều kiện |
| Tất cả đã sẵn sàng | [aligned](policy.py) | Giữ độ lệch tuyệt đối từng hẹn, vẫn có thể chuyển từ sớm sang trễ |
| Tất cả đã sẵn sàng và không chấp nhận tăng phút trễ | [punctual](arrivals.py) | Gạt mọi cách đổi có thể làm tăng phần trễ dương |
| Chưa biết giờ đến hoặc có thể vắng mặt | Giữ lịch đối chứng để rà soát | Chưa có bằng chứng cho miền này |

Đơn vị là **đồng mô phỏng trên ca**. Tính một hẹn bất lợi nếu tại phút 125 việc còn chờ và cuối cùng bị hủy hoặc bắt đầu trễ hơn 30 phút. Bắt đầu trễ đúng 30 phút vẫn trong ngưỡng. Điểm sau phí bằng điểm gốc trừ 14.000 cho mỗi hẹn bất lợi. Đây là trọng số giả định. Chênh lệch tính theo cặp trong cùng ca, cùng giờ đến và cùng thời lượng từng việc. Mỗi khoảng t hai phía 95% dưới đây chỉ mô tả bất định giữa các ca giả lập.

## Kết quả kiểm tra mới với giờ đến

[Đăng ký](ARRIVAL_PLAN.md) · [niêm phong 256 lịch](evidence/arrival/seal.json) · [từng ca](evidence/arrival/idle.csv) · [toàn bộ đối chứng](evidence/arrival/summary.json)

Trong 16.713 hẹn, R30 có 9.452 hẹn bất lợi, gồm 6.822 lượt hủy. Khi khách tới đúng hẹn, `idle` còn 8.928 hẹn bất lợi và 6.465 lượt hủy. Điểm gốc tăng bình quân 111.113,43. Sau phí tăng **139.769,68** với khoảng t **[122.675,73 đến 156.863,63]**, thắng 208 ca, hòa 48, thua 0. Có 506 lượt được phục vụ sớm hơn trong số những lượt hai cách đều phục vụ. Việc phục vụ thêm gồm 357 cuộc hẹn và 7 việc chưa hẹn.

| Đến đúng hẹn | Điểm sau phí tăng mỗi ca | Hẹn xấu chuyển tốt | Hẹn tốt chuyển xấu | Mất lượt phục vụ | Chờ lâu hơn |
|---|---:|---:|---:|---:|---:|
| Xếp theo giờ đến | 447.455 | 2.811 | 882 | 248 | 2.024 |
| aligned | 92.286 | 437 | 75 | 40 | 216 |
| idle | 139.770 | 524 | 0 | 0 | 0 |
| robust | 33.451 | 127 | 0 | 0 | 0 |

Xếp theo giờ đến đạt điểm bình quân cao nhất. Ở hạt 71844701, việc 63 hẹn phút 230 bị chuyển từ 230 sang 270 ngay cả khi cả ca tăng 421.288 điểm. Điều kiện không tạo hẹn xấu mới loại phương án này.

### Khi thay đổi giờ đến

Các phép thử sau dùng lại cùng 256 ca, không tăng cỡ mẫu. `idle` vẫn dự kiến khách đến đúng giờ. `robust` cho phép từng người đến lệch riêng trong miền đã công bố.

| Giờ đến thực hiện | Tăng sau phí của idle | Hẹn xấu mới | Tăng sau phí của robust | Hẹn xấu mới |
|---|---:|---:|---:|---:|
| Sớm 15 phút | 129.776 | 8 | 31.986 | 0 |
| Muộn 15 phút | 122.300 | 17 | 33.907 | 0 |
| Độc lập trên bảy mốc | 130.267 | 6 | 33.480 | 0 |

Với giờ ngẫu nhiên, `robust` chuyển 126 hẹn xấu thành tốt và giảm 90 lượt hủy. Với 2 lượt, giờ phục vụ xa giờ hẹn hơn do được phục vụ sớm sau khi đã đến. Bảo vệ thời gian đợi kể từ lúc đến khác với bảo vệ độ lệch tuyệt đối. Chưa kiểm tra khách đến ngoài miền, hủy đột xuất, đổi quầy hoặc thay đổi thời lượng theo thứ tự phục vụ.

## Vì sao cần thử lại

[Thí nghiệm đầu](PROTOCOL.md) có 64 ca phát triển, 512 ca chính mới, 128 ca riêng với nhiễu chung theo vùng. Giả định ban đầu cho mọi người sẵn sàng tại phút 125. Trên 32.896 hẹn ở 512 ca chính, `aligned` giảm số hẹn bất lợi từ 13.119 xuống 12.493. Điểm gốc giữ nguyên trong cả 512 ca. Toàn bộ **17.117,19** điểm tăng bình quân sau phí đến từ 626 hẹn cải thiện, khoảng t **[15.521,48 đến 18.712,90]**, thắng 325, hòa 187, thua 0. Nếu đặt trọng số hẹn bằng 0 thì lợi thế quan sát này bằng 0.

| Điều kiện của phép hoán vị | Tăng sau phí | Hẹn tốt chuyển xấu | Lượt có độ lệch tuyệt đối tăng |
|---|---:|---:|---:|
| free · tối đa điểm kỳ vọng | 45.324 | 232 | 1.402 |
| late · bảo vệ hẹn tốt và hạn hoàn tất | 29.805 | 0 | 641 |
| window · bảo vệ thêm hai phía ngoài cửa sổ và việc chưa hẹn | 25.184 | 0 | 175 |
| aligned · bảo vệ thêm độ lệch tuyệt đối | 17.117 | 0 | 0 |
| bounded · giới hạn thay đổi 60 phút | 12.168 | 0 | 0 |

[Chi tiết từng ca](evidence/aligned.csv) và [tổng hợp](evidence/summary.json) còn có bốn lịch gốc. Khi ép mọi việc mới chậm 5 phút hoặc nhanh 5 phút, `aligned` lần lượt giảm 689 và 457 hẹn bất lợi. 128 ca có nhiễu vùng giảm 187 hẹn. Các phép thử đều dựa trên giả định mọi người sẵn sàng.

**Điểm yếu sau lần thử đầu** nằm ở [1.132 lượt bắt đầu muộn hơn](evidence/arrivals.json). Có 900 lượt vẫn sớm, 88 đúng giờ và 144 chuyển thành trễ, tổng trễ mới 1.295 phút. Hạt 71842413, việc 69 hẹn 190 đổi từ 155 sang 215. Hạt 71842314, việc 6 hẹn 290 đổi từ 140 sang 280, khách có mặt từ sớm phải chờ thêm 140 phút. Nếu tính phí mỗi phút đợi tăng mà không bù trừ lượt được làm sớm, tổng lợi thế 8.764.000 chia cho 43.725 phút cho ngưỡng khoảng 200,43 đồng mô phỏng/phút.

Bản `punctual` thăm dò giữ 399 hẹn cải thiện và chặn toàn bộ chuyển từ sớm sang trễ. Trên 256 ca tách riêng sau đó, cùng giả định mọi người sẵn sàng, bản này cải thiện 225 hẹn, không tăng trễ dương, nhưng vẫn khiến 397 lượt bắt đầu muộn hơn. Trên cùng mẫu, `aligned` cải thiện 351 hẹn nhưng có 58 lượt chuyển sang trễ.

Khi đổi giả định để khách đến đúng hẹn ở 512 ca đầu, `aligned` tạo 162 hẹn xấu mới. Ở hạt 71842103, việc 16 hẹn 275 chuyển từ đúng giờ sang hủy. Chỉ cho đổi việc trước lần đầu có thể phải chờ khách giữ được an toàn nhưng mức tăng bằng 0. Phát hiện này dẫn đến phép thử độc lập với 256 ca ở trên. Không gộp hai mẫu.

## Kiểm tra thuật toán

**Tối ưu đoạn đủ giờ.** Với mỗi nhân viên, lấy tối đa 12 việc đầu có tổng thời lượng lớn nhất vẫn vừa thời gian còn lại. Mọi hoán vị của đoạn này đều phục vụ cùng tập việc, kết thúc cùng thời điểm trên từng đường thời lượng. Phần đuôi do đó giữ nguyên. Quy hoạch động dùng tập việc đã phục vụ làm trạng thái. Thêm một việc được tính bằng phân phối giờ bắt đầu dưới cả nhiễu độc lập và nhiễu vùng. Chỉ phần tập trước khác nhau tác động đến chênh lệch giờ giữa hai lịch. Dùng cận trên và dưới cho phần này để kiểm điều kiện của từng người. Có tối đa n × 2ⁿ chuyển trạng thái cho n việc, tối ưu trong tập phép đổi đã lọc.

**Tận dụng khoảng chờ.** Thời lượng ước tính cộng 5 phút phải vừa trước lúc đến sớm nhất của người đang chờ. Việc được chèn xong thì người ấy vẫn bắt đầu ở cùng thời điểm. Tại vị trí cũ của việc vừa chèn, hai lịch có thể đi tiếp với hai đồng hồ khác nhau. [idle.py](idle.py) duyệt cặp đồng hồ qua các khả năng đến và thời lượng chung. Cần kiểm đến cuối vì giải phóng thời gian có thể khiến nhân viên nhận một việc dài từng bị bỏ và lỡ việc tiếp theo. Từ chối phép đổi nếu bất kỳ đường nào làm mất việc đã phục vụ, tăng thời gian chờ, giảm điểm từng việc hay tạo hẹn quá sớm. Từng bước giữ điều kiện nên chuỗi bước cũng giữ điều kiện. Đây là tìm kiếm cục bộ với tối đa hai lần số việc trên tuyến, chưa chứng minh tối ưu toàn cục.

**Chi phí tính toán.** [Đo sau khi có bốn lịch](evidence/latency.json) trên 512 ca, luân phiên cách chọn đầu tiên. R30 có p50/p95 là 16,73/28,11 ms. R30 kèm `aligned` là 20,31/35,84 ms, tăng trung bình 4,053 ms. Nếu mỗi giây tính thêm chịu phí tuyến tính thì điểm hòa vốn theo trung bình quan sát khoảng 4.223.183 đồng mô phỏng/giây. Thời gian phụ thuộc máy, chưa gồm khâu sinh bốn lịch và chưa đo độ trễ phục vụ thực tế.

## Chạy và xác minh

Từ gốc kho với môi trường theo [requirements.lock](../../requirements.lock). Trên Windows thay `python` bằng `.venv\Scripts\python.exe`. Lệnh đầu kiểm nhanh, bốn lệnh tiếp phát lại kết quả đã lưu.

```sh
python -m improvements.service.checks -v
python -m improvements.service.grade verify
python -m improvements.service.latency verify
python -m improvements.service.arrivals verify
python -m improvements.service.arrival_grade verify
```

Để tự lập lịch và đo lại, dùng hai thư mục đầu ra mới. Các bước ghi từ chối ghi đè.

```sh
python -m improvements.service.trial register .cache/service-new
python -m improvements.service.trial lock .cache/service-new
python -m improvements.service.grade score .cache/service-new
python -m improvements.service.latency measure .cache/service-new
python -m improvements.service.arrivals score .cache/service-new
python -m improvements.service.arrival_trial register .cache/arrival-new
python -m improvements.service.arrival_trial lock .cache/arrival-new
python -m improvements.service.arrival_grade score .cache/arrival-new
```

Hai lô lưu [đăng ký đầu](evidence/registration.json) và [đăng ký giờ đến](evidence/arrival/registration.json) cùng dấu SHA-256 nội dung lịch đã giải nén. Giai đoạn chấm dựng lại ca, xác nhận dấu đầu vào, đọc nguyên quyết định rồi đối chiếu hai sổ độc lập từng việc. Lệnh `verify` còn tính lại các lựa chọn từ bốn lịch gốc. Nó không giải lại các bài tối ưu gốc bị giới hạn thời gian. [Lô đầu](evidence/seal.json) có 6/704 ca chạm giới hạn giải nguyên theo vùng và 138 lịch P07 ghi FEASIBLE. Ở lô giờ đến có 16/256 lịch P07 ghi FEASIBLE. Chạy lại bộ giải trên máy khác có thể chọn lịch khác khi chạm giới hạn.

Các tệp CSV giữ số nguyên và khóa hạt. Trong JSON, trường `new_bad` đếm hẹn tốt chuyển xấu, `rescued` đếm chiều ngược lại, `bad_delta` là hiệu của hai số. Khi đổi giờ đến, điểm gốc chỉ cộng phần chưa bắt đầu vì phần đã khóa giống nhau. Các kết quả chỉ có ý nghĩa theo cặp trên cùng giả định và cùng ca.
