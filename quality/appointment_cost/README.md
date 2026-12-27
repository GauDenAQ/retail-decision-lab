# P07 · Khi nào nên giữ lịch hẹn dù điểm tiền thấp hơn?

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Nên giữ quyền chọn lịch đối chứng.** Trong 30 ca mô phỏng có nhân viên nghỉ, áp dụng lịch ứng viên cho mọi ca tăng điểm tiền trung bình 19.881 đồng nhưng làm tăng 46 hẹn bất lợi. Khi mỗi hẹn ấy bị trừ thêm 14.000 đồng, lợi thế chuyển thành **−1.585 đồng/ca**. Quy tắc thận trọng chọn giữa bốn lịch có sẵn đạt **+8.000 đồng/ca** sau khoản trừ, với 774 hẹn bất lợi thay cho 775. Mức giảm một hẹn chưa đủ để khẳng định cải thiện dịch vụ.

Đây là hậu kiểm trên [mẫu phát triển P07](../../research/shift_assignment/PROTOCOL.md). [Giao thức riêng](PROTOCOL.md) ghi rõ những kết quả đã biết trước khi tính kỳ vọng giữ hẹn. Chưa đánh giá ngoài mẫu. Các số tiền là giá trị trong mô hình. Hệ số 6.000 và 14.000 chỉ dùng thử độ nhạy, có thể tính trùng tổn thất với phí đã có. Không đề xuất thu thêm tiền.

## Thử trên một ca

Từ gốc kho với môi trường theo `requirements.lock`, xem hai phía của ngưỡng chuyển lịch. Lệnh chỉ đọc dữ liệu giả lập đã khóa.

```shell
python -B -X utf8 -m quality.appointment_cost --case 19710 absence --delay 30 --fee 4548
python -B -X utf8 -m quality.appointment_cost --case 19710 absence --delay 30 --fee 4549
python -B -X utf8 -m quality.appointment_cost --case 19725 absence --delay 30 --fee 14000
```

**Hạt 19710.** Có 60 hẹn chưa bắt đầu, với ngưỡng chậm 30 phút. Từ tín hiệu đã biết, quy tắc R chọn ứng viên ở mức 4.548, giữ lịch đối chứng từ mức nguyên 4.549. Mốc hòa chính xác là 955.886.885 / 210.147 ≈ 4.548,66 đồng. Khi mở kết quả, lịch ứng viên tăng điểm tiền từ 6.040.139 lên 6.071.517 đồng nhưng số hẹn bất lợi tăng từ 26 lên 30. Tại phí bổ sung 14.000, chênh lệch trở thành 31.378 − 4 × 14.000 = −24.622 đồng. Mốc tính từ kết quả sau ca là 31.378 / 4 = 7.844,50. Dùng mốc đó để quyết định ở phút 125 sẽ nhìn trước kết quả.

**Hạt 19725.** Quy tắc chọn P07 gốc. Theo mô hình độc lập, lịch này giảm điểm tiền kỳ vọng 1.231,33 đồng nhưng giảm 1,38112 hẹn bất lợi kỳ vọng, cho lợi thế 18.104,35 đồng sau điều chỉnh. Theo nhiễu vùng, lợi thế là 17.001,40 đồng. Thực hiện trên đường đã lưu, điểm tiền giảm 2.095 đồng, bớt một hẹn bất lợi, chênh lệch sau điều chỉnh là **+11.905 đồng**.

**Hạt 19719 cho thấy giới hạn.** Quy tắc chọn ứng viên vì lợi thế kỳ vọng sau phí là +34.757 đồng và +10.775 đồng dưới hai giả định. Kết quả thực hiện cùng điểm tiền nhưng phát sinh thêm ba hẹn bất lợi. Ca này thua 42.000 đồng.

## Dữ liệu nào được phép dùng?

Một ca có 144 hồ sơ, 12 người tại bốn vùng, dài 360 phút. Đến phút 125, bốn lịch cho phần chưa bắt đầu đã có sẵn. `reference` là lịch danh nghĩa có giới hạn giải. `candidate` dùng kỳ vọng thời lượng. `p07` dùng mục tiêu của bài P07 gốc. `baseline` cố giữ hẹn rồi vá. Bộ chọn lấy **trọn một lịch**, không ghép theo từng người, tối ưu lại hồ sơ hay thay thông số của bộ giải.

Mẫu hẹn gồm các việc có trong lịch cũ và chưa bắt đầu tại mốc. Hẹn cũ lấy từ tổng thời lượng gốc của các việc đứng trước, không cộng chậm hệ thống sau này. Hẹn i bất lợi nếu không phục vụ cuối ca hoặc bắt đầu sau giờ hẹn cộng h phút. Đúng ngưỡng được chấp nhận. Việc mới và việc đã khóa không thuộc mẫu. Bắt đầu chậm so với giờ hẹn khác với hoàn tất trễ hạn nghiệp vụ.

[Hàm quyết định](choice.py) chỉ có `problem` và bốn danh sách `routes` cùng tham số đánh giá. Dữ liệu từng ca được [tách thành hai lượt](study.py). Lượt đầu chiếu về hai trường công khai và chốt cả đường bao. Lượt sau đối chiếu nguồn, chấm và tính chênh lệch. Tệp gốc có cả kết quả, ranh giới này được kiểm bằng giao diện hàm, từ chối trường lạ, thay nhãn giả và so cặp cùng đầu vào. Đây không phải môi trường cách ly dữ liệu. Tín hiệu chậm thêm 5 phút ở `slowdown` và `cluster` giống nhau, nên cả bốn lịch và mọi lựa chọn phải giống nhau. Đã kiểm đủ 30 cặp.

## Cách tính chính xác

Gọi S là điểm cả ca sau các khoản trễ nghiệp vụ, chuyển chủ, thay hẹn và tồn. Gọi Nₕ là số hẹn bất lợi, c là khoản trừ bổ sung mỗi hẹn. Với lịch j và luật m, điểm điều chỉnh kỳ vọng là

```text
Uₘⱼ(c,h) = Eₘ[Sⱼ | thông tin khi chốt] − c × Eₘ[Nₕⱼ | thông tin khi chốt].
```

**Từ hồ sơ sang tổng số hẹn.** Với mỗi hẹn chưa bắt đầu, đóng góp kỳ vọng bằng một trừ xác suất được phục vụ và bắt đầu không quá ngưỡng. Tính tuyến tính của kỳ vọng cho phép cộng các đóng góp ngay cả khi thời lượng có tương quan. Một hẹn bị chặn giữ nguyên đóng góp một, không vừa tính hủy vừa tính trễ. Hẹn không được xếp cũng đóng góp một.

**Phân phối giờ rảnh.** Hết việc trước hoặc đúng mốc thì rảnh từ phút 125. Nếu còn dở, cộng lần lượt −5, 0, +5 vào thời lượng gốc với trọng số 1, 3, 1. Chỉ giữ khả năng kết thúc sau mốc, rồi chia lại cho tổng trọng số còn lại. Điểm của việc đang làm được lấy kỳ vọng theo cùng hậu nghiệm. Phần đã khóa giống nhau giữa mọi lịch, vẫn cần cộng lại để ra điểm cả ca.

**Chuyển trạng thái.** Xét một người có thể rảnh lúc t với khối lượng xác suất p. Nếu t + thời lượng dự kiến + 5 vượt cuối ca, việc này bị chặn và trạng thái vẫn là t. Nếu đủ, ghi p cho khả năng được phục vụ, thêm p vào số hẹn trễ khi t vượt ngưỡng và chuyển sang từng giờ kết thúc. Cùng phép chuyển cho biết tiền sau trừ phí, bao gồm phạt trễ làm tròn xuống đồng. Quy nạp theo số việc đã xét cho thấy phân phối giờ rảnh sau mỗi bước đúng với mọi đường thời lượng hợp lệ, nên kỳ vọng tiền và số hẹn đều chính xác.

- Luật I rút nhiễu độc lập cho mỗi việc. Mỗi bước nhân khối lượng theo 1, 3, 1 và tăng mẫu số năm lần, kể cả khi bị chặn.
- Luật C rút một nhiễu cho toàn vùng đối với các việc chưa bắt đầu. Giữ cố định nhiễu này dọc lộ trình rồi lấy trung bình ba trường hợp. Mỗi người chỉ làm trong một vùng. Cộng các kỳ vọng theo người là đúng với tổng tiền và số hẹn, nhưng không tạo được phân phối của cả ca nếu giả sử các người độc lập.
- Tính với số nguyên và phân số tới khi xuất bảng. Trình kiểm [oracle.py](oracle.py) đi ngược từ giờ rảnh để tính lại các số đếm, dùng bộ chấm riêng của [RDL201](../shift_review/README.md) cho điểm tiền. Mẫu nhỏ được duyệt mọi lịch và mọi đường thời lượng tương thích.

**Quy tắc chọn.** I và C lần lượt chọn lịch tối đa hóa U theo luật mình giả định. Quy tắc R chọn j tối đa hóa phần lợi thế thấp nhất so với lịch đối chứng r.

```text
R(c,h) = argmaxⱼ minₘ [ Uₘⱼ(c,h) − Uₘᵣ(c,h) ].
```

Lịch đối chứng luôn có lợi thế 0. Vì vậy lợi thế kỳ vọng của lịch R dưới cả hai luật đều không âm. Với hỗn hợp hai luật, lợi thế là tổ hợp lồi của hai số không âm nên kết luận vẫn đúng. Điều này đòi hỏi cùng thông tin khi chốt, một trong hai luật hoặc hỗn hợp đã nêu và đúng các hệ số điểm. Không có bảo đảm cho từng lần thực hiện hoặc riêng số hẹn. Thứ tự ưu tiên khi hòa là `reference`, `candidate`, `p07`, `baseline`.

**Đường bao.** Khi giữ h cố định, U là đường thẳng theo c. Với R, mỗi lịch có hai đường lợi thế, lấy đường thấp hơn trước rồi lấy lịch cao nhất. Giữa hai giao điểm liên tiếp, thứ tự tất cả đường giữ nguyên. Do đó xét riêng 0, mọi giao điểm dương, một điểm trong mỗi khoảng và phần vô hạn cuối là đủ. Giữ cả trường hợp chỉ thắng tại một điểm hòa. Một mốc có thể chỉ đổi luật gây thiệt nhất mà vẫn chọn cùng lịch.


## Kết quả trên các ca đã biết

Chênh lệch luôn trừ `reference`, đơn vị đồng mô phỏng mỗi ca, làm tròn tới đồng. Bảng đầu dùng tín hiệu `absence`, ngưỡng 30 phút và phí bổ sung 14.000. Cột kỳ vọng dùng luật của bộ sinh ca này là I. Cột hẹn là tổng thay đổi qua 30 ca so với 775 hẹn bất lợi trên 1.959 hẹn ban đầu còn chịu tác động.

| Cách chọn | Kỳ vọng sau điều chỉnh | Tiền thực hiện trước điều chỉnh | Hẹn bất lợi tăng thêm | Thực hiện sau điều chỉnh | Thắng / hòa / thua |
|---|---:|---:|---:|---:|---:|
| Giữ đối chứng | 0 | 0 | 0 | 0 | 0 / 30 / 0 |
| Luôn lấy ứng viên | +4.850 | +19.881 | +46 | −1.585 | 12 / 1 / 17 |
| Chọn theo I | +14.794 | +13.100 | +7 | +9.834 | 11 / 13 / 6 |
| Chọn theo C | +10.750 | +6.236 | +1 | +5.770 | 9 / 15 / 6 |
| Chọn theo R | +11.719 | +7.534 | −1 | +8.000 | 8 / 19 / 3 |

R lấy đối chứng 18 lần, ứng viên 10 lần, P07 gốc 2 lần. I cho điểm bình quân cao hơn trong tình huống này, nhưng có 6 ca kỳ vọng thấp hơn đối chứng nếu thay bằng nhiễu chung. R có 0 ca như vậy theo cấu trúc quy tắc. Kết quả thực hiện của R tăng tổng cộng 240.011 đồng. Riêng hạt 19707 đóng góp 205.182 đồng. Bỏ ca đó để chẩn đoán độ nhạy, bình quân trên 29 ca còn +1.201 đồng. Giữ nguyên cả 30 ca trong báo cáo chính.

**Hai cận khác nhau.** Trong cùng tập bốn lịch, người biết trước luật m có thể tối đa hóa Uₘ. Với `absence`, R kém cận kỳ vọng này trung bình 3.075 đồng/ca. Người biết trước toàn bộ thời lượng sau khi chốt còn có thể chọn điểm thực hiện cao nhất trên từng đường. R kém cận trên đường đã lưu trung bình 13.808 đồng/ca. Cả hai cận chỉ so trong bốn lịch, khác cận tối ưu danh nghĩa của nghiên cứu gốc.

**Độ nhạy theo ngưỡng.** Mỗi ô là điểm thực hiện sau điều chỉnh của R trừ lịch đối chứng, bình quân trên đúng 30 ca. Mỗi cấu hình được tính lại từ thông tin công khai.

| Tình huống và phí | 0 phút | 15 phút | 30 phút | 45 phút | 60 phút |
|---|---:|---:|---:|---:|---:|
| Nghỉ người, 0 | +18.645 | +18.645 | +18.645 | +18.645 | +18.645 |
| Nghỉ người, 6.000 | +14.147 | +8.808 | +6.290 | +9.372 | +9.641 |
| Nghỉ người, 14.000 | +25.016 | +12.283 | +8.000 | +975 | −1.555 |
| Chậm độc lập, 14.000 | +58.693 | +42.295 | +38.316 | +30.851 | +37.599 |
| Chậm chung vùng, 14.000 | +37.673 | +18.392 | +12.486 | +15.460 | +15.786 |

Mỗi lịch cố định có kỳ vọng số hẹn bất lợi không tăng khi nới h. Chênh lệch giữa hai lịch và điểm của quy tắc chọn lại không buộc có tính chất đó. Ở ngưỡng 60 phút và phí 14.000, kỳ vọng theo I vẫn là +8.559 đồng nhưng 30 đường đã lưu cho kết quả −1.555 đồng. Không dùng bảng độ nhạy này để chọn lại ngưỡng hay hứa chắc hiệu quả.

## Kiểm tay và chạy lại

Hai hẹn A rồi B từ phút 0, ca 70 phút. A dài 15 phút, hạn 70, giá trị 100.000. B dài 40 phút, hạn 40, giá trị 20.000. Phạt trễ hoàn tất 40%, các phí khác bằng 0. Theo AB, dù nhanh nhất B cũng xong sau 40 nên chắc chắn mất 8.000 đồng, kỳ vọng 112.000 đồng. Không có hẹn nào bắt đầu trễ trên 30 phút. Đảo BA, B kịp hạn với xác suất 4/5, A luôn kịp hạn nhưng bắt đầu muộn hơn hẹn trên 30 phút. Kỳ vọng tiền là 118.400 đồng với một hẹn bất lợi. Với cả hai luật, c dưới 6.400 thì chọn BA, từ 6.400 trở lên thì giữ AB theo quy tắc phá hòa. [Kiểm thử](test_choice.py) chứa ví dụ này.

```shell
python -B -X utf8 -m pytest -p no:cacheprovider -q quality/appointment_cost
python -B -X utf8 -m quality.appointment_cost --check
python -B -S -X utf8 -m quality.appointment_cost.readback
```

Lệnh `--check` dựng lại toàn bộ kết quả từ gói đã kiểm và đối chiếu từng byte sau chuẩn hóa LF. Lệnh `readback` chỉ cần thư viện chuẩn để kiểm riêng các đường bao, điểm hòa và bảng tổng hợp từ dữ liệu đã xuất. Lệnh này không kiểm lại bộ sinh ca, nên cần cả hai cho một lần rà soát đầy đủ. Tham khảo [biên bản và sơ đồ dữ liệu](HANDOFF.md).
