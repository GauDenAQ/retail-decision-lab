# P07 · Kiểm tra lịch hẹn trên 256 ca mới

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Bản sửa đạt bốn điều kiện đã đăng ký ở cả hai tình huống.** Khi giờ đến thay đổi độc lập trong ±15 phút, số hẹn bất lợi giảm từ 9.640 xuống 9.486 trên 16.576 hẹn. Khi tất cả cùng trễ 15 phút, số này giảm từ 10.523 xuống 10.379. Không ghi nhận hẹn tốt chuyển xấu, mất lượt phục vụ hoặc chờ lâu hơn ở người được cả hai cách phục vụ. Cận dưới của mức tăng điểm sau phí dương trong từng tình huống.

[Giao thức](PROTOCOL.md) · [Đăng ký trước](evidence/registration.json) · [Niêm phong lịch](evidence/seal.json) · [Từng ca](evidence/shifts.csv) · [Tổng hợp](evidence/summary.json)

## Vì sao phải có lô này?

Trong [vòng trước](../service/README.md), nhân viên có thể bỏ một lượt vì khách sẽ đến quá muộn dù tại thời điểm quyết định chưa thể biết điều đó. Nhóm đã sửa đồng hồ và phát lại các lịch cũ. Lô này thử [đúng bản đã sửa](../service/causal.py) trên dữ liệu mới, giữ nguyên tham số. Cùng một quy tắc quan sát được áp dụng cho R30 và phương án mới.

Tại phút 125, nhân viên chỉ biết một người có hẹn có thể đến sớm hoặc muộn tối đa 15 phút, theo bước 5 phút. Bản sửa thử tranh thủ khoảng trống trước giờ khách có thể đến sớm nhất. Mỗi thay đổi phải vượt kiểm tra tác động lên các việc sau. Tới lượt một người chưa có mặt, nhân viên chờ đến khi khách tới hoặc qua mốc cuối có thể nhận việc. Khách tới đúng mốc vẫn được phục vụ. Dùng thời lượng dự kiến cộng 5 phút để xét còn đủ giờ, chỉ biết việc thực sự kết thúc khi có tín hiệu hoàn tất.

## Đổi lịch giúp ai?

| Chênh lệch so với R30 | Đến lệch độc lập | Tất cả cùng trễ 15 phút |
|---|---:|---:|
| Điểm sau phí tăng trung bình mỗi ca | 41.339,83 | 42.639,63 |
| Khoảng t 95% của mức tăng | 33.424,14 đến 49.255,51 | 34.830,74 đến 50.448,52 |
| Điểm gốc tăng trung bình mỗi ca | 32.917,95 | 34.764,63 |
| Ca thắng / hòa / thua về điểm sau phí | 115 / 141 / 0 | 116 / 140 / 0 |
| Hẹn bất lợi chuyển tốt | 154 | 144 |
| Lượt hủy giảm | 102 | 110 |
| Việc phục vụ thêm, gồm cả việc chưa hẹn | 111 | 119 |
| Lượt chờ ngắn hơn trong nhóm cùng được phục vụ | 121 | 102 |
| Lượt phục vụ xa giờ hẹn hơn | 2 | 0 |

Điểm tính bằng đồng mô phỏng. Một hẹn còn chờ tại phút 125 bị tính bất lợi nếu hủy hoặc bắt đầu trễ trên 30 phút. Phí quy ước là 14.000 cho mỗi hẹn bất lợi. Ở tình huống độc lập, 154 hẹn cải thiện đóng góp 2.156.000 trong tổng mức tăng 10.582.996. Phần còn lại là tăng điểm gốc. Đây là kết quả theo mô hình chi phí giả định.

**Chờ ít hơn vẫn có thể xa giờ hẹn hơn.** Hạt 28709082, việc 125 có hẹn 330, khách đến 315. Phương án mới phục vụ ngay, R30 bắt đầu lúc 320. Hạt 28709235, việc 106 có hẹn 320, khách tới 310. Bản mới bắt đầu 310 còn R30 bắt đầu 325. Hai trường hợp này có độ lệch tuyệt đối tăng dù khách không phải chờ. Nếu khách muốn được phục vụ sát giờ hẹn kể cả khi đã có mặt, cần điều kiện bảo vệ bổ sung.

## Cách giữ phép thử độc lập với dữ liệu phát triển

- [Đăng ký 18859a1](https://github.com/GauDenAQ/retail-decision-lab/commit/18859a1) cố định 256 hạt 28709001–28709256, phiên bản thuật toán, hai tình huống và điều kiện nghiệm thu. [Lần khóa 4e92fbe](https://github.com/GauDenAQ/retail-decision-lab/commit/4e92fbe) lưu [các phương án đã chọn](evidence/schedules.ndjson.gz) trước bước chấm.
- Cả hai tình huống dùng lại cùng 256 ca, cùng đội nhân viên, giờ hẹn và thời lượng. Mỗi ca là một đơn vị ghép cặp. Khoảng t hai phía 95% áp dụng riêng từng cột. Không nhân đôi cỡ mẫu. 119 ca có tuyến khác R30. Có 247 ca với trạng thái P07 OPTIMAL và 9 ca FEASIBLE chưa có chứng nhận tối ưu, đều được giữ lại.
- Kiểm độc lập bằng đồng hồ theo phút và cách tính theo khoảng. Đối chiếu cả thời điểm bỏ lượt lẫn kết quả từng việc. Các nhãn `mixed` và `late15` chỉ dùng khi chấm. Nhánh đầu rút đều một trong bảy mốc cho mỗi mã việc, nhánh sau dùng chung độ trễ. Không thay phương án theo từng nhánh.
- Kết luận giới hạn ở cấu hình small, absence và miền giờ đến đã thử. Hai tình huống chưa bao phủ khách không đến, thời lượng thay đổi theo thứ tự, độ trễ vượt 15 phút hoặc kết quả tại ngân hàng thật. Việc chạy lại trên dữ liệu giả lập mới là kiểm tra ngoài mẫu trong dự án, chưa có thẩm định bên ngoài.

## Tái kiểm

Từ gốc kho, dùng Python theo [môi trường khóa](../../requirements.lock). Lệnh đầu kiểm điều kiện bác bỏ, dấu băm, dữ liệu từng ca và ví dụ sửa lịch trái phép. Lệnh thứ hai kiểm lại toàn bộ 256 lịch trên cả hai tình huống và so kết quả từng byte CSV sau chuẩn hóa xuống dòng.

```sh
python -m unittest improvements.arrival_check.check
python -m improvements.arrival_check verify
```

Để chạy lại cả khâu lập lịch, chọn đường dẫn mới. Thời gian giới hạn của bộ giải có thể khiến lịch khác lần lưu, nhất là khi chưa có chứng nhận tối ưu. Lệnh `verify` trên bộ đã lưu dùng bốn lịch gốc để chọn lại R30 và áp dụng bản sửa, không giải lại bài toán gốc.

```sh
python -m improvements.arrival_check register .cache/arrival-independent
python -m improvements.arrival_check seal .cache/arrival-independent
python -m improvements.arrival_check score .cache/arrival-independent
python -m improvements.arrival_check verify .cache/arrival-independent
```
