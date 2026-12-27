# P10 · Tăng quỹ có giúp giữ thêm khách?

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Tăng quỹ bảo toàn mức tối ưu dự báo của từng mô hình. Số người được liên hệ và lợi ích khi chấm đều có thể giảm.** Trên 32 danh mục phát triển ở quỹ gốc 3.072.000 đồng, T thuộc nhóm có lợi ích kỳ vọng cao nhất trong 24 danh mục cơ sở. Khi hiệu quả hỗ trợ giảm, không liên hệ tốt hơn T ở cả 32 danh mục.

[Thử trên giao diện](https://gaudenaq.github.io/retail-decision-lab/impact/) · [Giao thức trước khi quét](PROTOCOL.md) · [Toàn bộ 1.537 mức quỹ](frontier.csv) · [Phản ví dụ theo hạt](report.json) · [Thuật toán và kiểm chứng](METHODS.md)

![Lợi ích của T trong hai chế độ và khoảng cách với R, tỷ số](frontier.png)

Mỗi điểm là trung bình trên 32 danh mục. Đường cận giả sử biết xác suất ẩn lúc lập lịch, một giả định chỉ dùng để chấm trong mô phỏng. Chênh lệch ở biểu đồ dưới nhỏ hơn nhiều so với tác động đổi môi trường ở biểu đồ trên. Trục trên dùng triệu đồng, trục dưới dùng nghìn đồng.

## Kiểm ngay trên giao diện

Mở danh mục **8801**, chọn T, giữ quỹ gốc và bấm **Ghim mốc so sánh**. Nhấn **+4.000**, kiểm số hiển thị **3.076.000 đồng** rồi chọn **Xem hồ sơ thay đổi**. Chốt lịch và xem **Cơ sở**. Tải CSV để đối chiếu với mốc ghim. Các số dưới đây tính theo đồng cho cùng một kỳ 90 ngày, đã trừ phí.

| Chỉ tiêu | 3.072.000 | 3.076.000 | Sau trừ trước |
|---|---:|---:|---:|
| Số người liên hệ | 744 | 745 | +1 |
| Tối ưu dự báo của T | 9.868.596 | 9.870.217 | +1.621 |
| Kỳ vọng theo xác suất ẩn | 13.228.659,66 | 13.217.242,48 | −11.417,18 |
| Một lượt mô phỏng | 14.551.592,98 | 14.547.592,98 | −4.000 |

Chỉ hồ sơ **41030** chuyển từ không hỗ trợ sang hướng dẫn số. [Dữ liệu đầu vào](../../docs/impact/examples/8801.json) cho giá trị đóng góp 90.583,09 đồng và hai xác suất dự báo khoảng 0,336330 và 0,398386. [Kết quả mô phỏng](../../docs/impact/examples/8801-outcomes.json) cho hai xác suất ẩn tương ứng 0,279267 và 0,197384. T dự báo hỗ trợ có lợi, trong khi tác động ẩn âm. Với số ngẫu nhiên chung 0,421564 cao hơn cả hai xác suất ẩn, lượt mô phỏng cho kết quả giống nhau ở hai hành động. Chênh lệch trong lượt này chỉ còn phí 4.000 đồng.

**Ít người hơn dù quỹ cao hơn.** Ở hạt 8811, cùng bước tăng quỹ chuyển hai người 41175 và 43968 từ gói 1 sang không hỗ trợ, đồng thời cấp gói 2 cho 41635. Lịch đổi từ 612 gói rẻ và 52 gói đắt thành 610 gói rẻ và 53 gói đắt. Số người giảm từ 664 xuống 663. Dự báo T tăng 1.459 đồng, kỳ vọng cơ sở giảm 2.521,39 đồng. Hạt 8811 dùng bản API cục bộ. Bản tĩnh có sẵn 8801–8803.

**Đổi người chấm có thể đảo dấu ngay ở dự báo.** Ở hạt 8813, tăng quỹ như trên làm điểm lịch T theo T tăng từ 8.509.457 lên 8.511.616 đồng. Khi cùng hai lịch được định giá bằng R, điểm lại giảm từ 7.715.949 xuống 7.714.720 đồng. Nếu tối ưu lại bằng R, điểm theo R được bảo đảm không giảm.

## Có nên luôn chọn T?

Ở quỹ gốc, so cùng danh mục và cùng môi trường. Bảng ghi trung bình số người liên hệ và **giá trị kỳ vọng ròng**, đơn vị đồng, làm tròn khi trình bày. T học xác suất từng nhánh. R học chênh lệch bằng phần dư. Tỷ số xếp lợi ích dự báo T trên phí. Nguy cơ xếp người dễ rời đi nhất trước rồi cấp gói rẻ.

| Phương án | Liên hệ | Cơ sở | Hiệu quả giảm | Không tác động |
|---|---:|---:|---:|---:|
| T | 715,13 | 10.916.727 | −6.682.603 | −3.072.000 |
| R | 718,31 | 10.812.648 | −6.798.445 | −3.072.000 |
| Tỷ số | 717,69 | 10.896.555 | −6.756.953 | −3.072.000 |
| Nguy cơ | 768,00 | −1.250.877 | −14.613.631 | −3.072.000 |
| Không liên hệ | 0 | 0 | 0 | 0 |
| Cận biết xác suất ẩn | — | 12.367.052 | 1.633.935 | 0 |

- Trong môi trường cơ sở, R hơn T ở 7 danh mục. Tỷ số hơn T ở 4 và hòa ở 8. Có 3 danh mục cả hai cùng hơn T, nên tổng cộng 8 danh mục T bị vượt. Hạt 8802 cho R hơn T khoảng 14.165 đồng. Hạt 8806 cho tỷ số hơn T khoảng 16.521 đồng, dù dự báo T của lịch tỷ số thấp hơn 2.309 đồng.
- Với cùng hai lịch T và R, mô hình T định giá lịch T cao hơn trung bình 75.870 đồng. Mô hình R định giá lịch R cao hơn 67.835 đồng. Khi chấm bằng xác suất ẩn cơ sở, T cao hơn 104.079 đồng. Ba phép trừ dùng ba thước đo khác nhau. Không trừ hai điểm do hai mô hình khác nhau tự chấm để kết luận.
- Khi hiệu quả hai can thiệp giảm 0,8 trên thang log-odds, không liên hệ thắng T tại quỹ gốc ở cả 32 danh mục. Cận vẫn dương vì một số người còn có lợi nếu được xác định đúng. Với quỹ nhỏ 256.000 đồng, kỳ vọng của T trong môi trường này còn dương trung bình 218.350 đồng, nhưng có 5 danh mục T thua không liên hệ. Môi trường bất lợi cũng không cho phép kết luận mọi người đều nên bị loại.
- Trong 1.536 mức quỹ dương, T có kỳ vọng **trung bình** cơ sở cao hơn R ở 1.535 mức. Quỹ 1.128.000 đồng là ngoại lệ duy nhất. R cao hơn trung bình 1.134,56 đồng dù chỉ thắng 15/32 danh mục. Số lần thắng không đo độ lớn hiệu. Trên cùng lưới, phương án tỷ số có trung bình cơ sở cao hơn T ở 33 mức. T thuộc nhóm trung bình cao nhất trong năm lịch tại 1.502 mức. Các điểm quỹ phụ thuộc nhau, không dùng làm cỡ mẫu thống kê.

## Khi tăng quỹ từng bước

Mỗi lịch có 32 × 1.536 = 49.152 bước so sánh liền nhau. Bảng đếm số bước làm **giảm** chỉ tiêu. Dự báo dùng T để chấm T, tỷ số và nguy cơ, dùng R để chấm R. Kỳ vọng và một lượt ở đây đều thuộc môi trường cơ sở.

| Lịch | Dự báo | Số liên hệ | Chi | Kỳ vọng | Một lượt |
|---|---:|---:|---:|---:|---:|
| T | 0 | 3.432 | 0 | 8.094 | 32.471 |
| R | 0 | 3.627 | 0 | 9.510 | 34.080 |
| Tỷ số | 0 | 2.981 | 0 | 7.686 | 31.599 |
| Nguy cơ | 15.386 | 0 | 0 | 18.176 | 38.930 |
| Không liên hệ | 0 | 0 | 0 | 0 | 0 |

Cả 32 danh mục đều có bước giảm số liên hệ của T và bước giảm kỳ vọng cơ sở của T. Nếu lấy trung bình trước rồi mới so 1.536 bước, số liên hệ trung bình của T giảm ở 23 bước và kỳ vọng trung bình giảm ở 258 bước. Hai phép đếm khác nhau. Ở quỹ tối đa 6.144.000 đồng, lịch T chỉ chi trung bình 4.595.875 đồng. Trần quỹ không buộc phải dùng hết.

**Giới hạn quyết định.** Kỳ vọng ẩn chỉ biết trong mô phỏng. Không dùng các điểm trên đường cong này để chọn quỹ mới rồi gọi đó là kết quả ngoài mẫu. Cần kiểm lại tác động bằng một thử nghiệm có nhóm không hỗ trợ, theo dõi chi phí và hiệu ứng bất lợi, đặt tiêu chí dừng trước khi xem dữ liệu mới. Kết quả chỉ mô tả 32 danh mục phát triển của bộ sinh này.

## Tự kiểm tra

Từ gốc dự án với Python trong môi trường đã cài [phụ thuộc](../../requirements.lock) và Node. Hai lệnh chỉ đọc đầu ra.

```powershell
$env:OPENBLAS_NUM_THREADS = $env:OMP_NUM_THREADS = $env:MKL_NUM_THREADS = '1'
python -B -m pytest -p no:cacheprovider -q quality/impact_frontier
python -B -m quality.impact_frontier --check
```

[Phương pháp, câu lệnh kiểm ảnh và giới hạn tái lập](METHODS.md) · [Kết quả đầy đủ](report.json) · [Dấu nguồn và đầu ra](manifest.json)
