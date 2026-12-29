# P13 • Bổ sung ngân sách hay thêm một lần quan sát?

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Giữ ở mức diễn tập.** Trên 32 kỳ mới, lịch chính giúp thêm ba kỳ cầu thường và hai kỳ bật tăng đạt mục tiêu. Tuy nhiên, khi nhu cầu bật tăng, chỉ 15/32 kỳ đạt mức giao 98%, cách ngưỡng 29/32 tới 14 kỳ. Cả 15 kỳ đạt đều còn máy phục vụ dưới 90%. Khi cú sốc đến đúng lúc khóa lịch cuối, lịch chính trượt cả 32 kỳ. Lịch dự phòng cứu được 29 kỳ trong tình huống này nhưng phải trả nhiều tiền cho những chuyến thừa nếu nhu cầu vẫn thấp.

[Quy tắc đã khóa](PROTOCOL.md) · [Sổ phát triển](development.json) · [Sổ kiểm tra](holdout.json) · [Chi phí dự phòng tối thiểu](bounds.json) · [Thử thêm một lần quan sát](OBSERVATION.md)

**Kết quả bổ sung khi đổi quy trình.** Nếu cho phép sửa thêm đầu ngày 11, phương án chỉ cập nhật tồn và giữ dự phòng 10% đạt 31–32/32 kỳ trên bốn đường cầu thấp hoặc tăng muộn trong [mẫu kiểm tra riêng](reserve_stock.json). Cần tách kết quả này khỏi phép so lịch bốn mốc dưới đây. Tình huống thường và bật tăng từ ngày 7 vẫn chưa có phương án vượt cổng.

**Theo dõi 10% máy yếu nhất.** [Một thử nghiệm riêng](FAIRNESS.md) giữ nguyên số chuyến của lịch sửa ngày 11. Nhóm máy yếu nhận thêm 0,21–0,31 điểm phần trăm ở ba hướng tăng, với chi phí tăng 0,29–0,31% tại ba hướng đó. Khi nhu cầu vẫn thấp, chi phí tăng 0,26% mà tỷ lệ phục vụ không đổi. Số kỳ đạt không đổi.

## Quyết định dùng dữ liệu nào?

Một kỳ gồm 14 ngày ở 180 máy, tổng cộng tối đa 604 lượt, kể cả ghé mà không nạp. Mỗi ngày, nếu có chuyến, tồn đầu ngày được nâng đến tối đa giữa tồn hiện có và đích đã chốt. Sức chứa của từng máy là giới hạn cứng. Chốt ngày 0–3, 4–6, 7–9 và 10–13 ngay trước mỗi đoạn. Chỉ quan sát được số bó khả dụng và số đã giao trong những ngày đã khép lại. Số yêu cầu không được đáp ứng thuộc phía chấm.

Một bó đại diện 5 triệu đồng giả định. Chi phí chính của toàn mạng, tính theo nghìn đồng trong một kỳ, gồm 25 mỗi lượt, 1 mỗi bó tồn cuối mỗi ngày, 12 mỗi bó thiếu và 300 cho ba lần sửa lịch. Chỉ số bổ sung `full_k` cộng 12 mỗi bó hụt sàn cuối kỳ. Mức giao là số bó đã giao chia cho số bó khách muốn rút. Kỳ đạt nếu 50 lần tổng số bó thiếu không vượt tổng yêu cầu.

## Kết quả kiểm tra theo cặp

Chọn đối chứng `p360-w50-c1-s1` đứng đầu [23 chính sách cũ](../../research/contingent_refill/README.md). Tạo lại toàn bộ lịch của nó theo cùng mốc và ngân sách với phương án mới. Tất cả cột trong một hàng dùng chung 32 kỳ. Không cộng các hàng để tăng cỡ mẫu.

| Hướng cầu | Đối chứng p360 | Bỏ cập nhật riêng từng máy | Lịch chính | Dự phòng | Mức giao chính | Chi phí chính trừ p360 |
|---|---:|---:|---:|---:|---:|---:|
| Thường | 21 | 22 | 24 | 24 | 98,458% | −101,88 |
| Giảm rồi bật tăng từ ngày 7 | 13 | 15 | 15 | 15 | 97,884% | −179,44 |
| Giảm kéo dài | 32 | 32 | 32 | 32 | 99,709% | +681,69 |
| **Tăng muộn từ ngày 10** | 0 | 0 | 0 | **29** | 79,306% | +10,16 |
| Chuyển nhu cầu giữa nhóm máy | 15 | 12 | 19 | 19 | 98,139% | −328,41 |

Mức giao là trung bình theo kỳ. Các cột lịch đếm kỳ đạt, cột cuối là chênh chi phí bình quân, nghìn đồng. `base`, `reversal` và `shift` dùng bộ sinh P13 cũ. `late` đổi từ 40% lên 160% vào ngày 10. `transfer` chuyển phần nguyên của một phần ba yêu cầu mỗi ngày từ 36 máy sang 36 máy khác, giữ nguyên tổng toàn mạng từng ngày. Đây là hai thử thách giả định thêm.

- Ở hướng thường, lịch chính cứu ba kỳ và không làm mất kỳ đạt nào. Ở hướng bật tăng, hai con số là hai và không. Kiểm nhị thức hai phía trên cặp khác trạng thái cho p bằng 0,25 và 0,50. Chưa đủ căn cứ kết luận xác suất qua ngưỡng tăng.
- Chênh mức giao trung bình trên hai hướng lần lượt là +0,138 và +0,176 điểm phần trăm. Khoảng t ghép cặp 95% lần lượt là từ 0,082 đến 0,195 và từ 0,090 đến 0,261 điểm. Các khoảng chỉ để thăm dò, không hiệu chỉnh nhiều phép so sánh. Lợi ích về số bó giao có thể xuất hiện cả ở kỳ vẫn trượt.
- Khi chuyển cầu giữa nhóm máy, bỏ cập nhật riêng làm số kỳ đạt giảm từ 19 xuống 12. Số máy dưới 90% tăng từ bình quân 6,41 lên 8,03. Khi bật tăng, bản cập nhật giữ nguyên 15 kỳ đạt và bớt bình quân 19,31 bó thiếu so với bản bỏ cập nhật. Nhóm 10% máy yếu nhất vẫn chỉ nhận trung bình 89,49% yêu cầu.
- Ở 32 kỳ **phát triển** trước đó, lịch chính đạt lần lượt 28, 25 và 32 kỳ trên ba hướng cũ. Đối chứng đạt 26, 23 và 32. Sụt giảm trên mẫu kiểm tra xuất hiện ở cả hai bên. Không thay hạt, bỏ kỳ khó hay chọn lại lịch sau khi xem kết quả.

## Các thay đổi trong cách lập lịch

1. **Ước lượng nhu cầu cục bộ.** Lấy trung bình 42 ngày và bảy ngày gần nhất theo trọng số 75% và 25%, bỏ ô chưa có số liệu. Nhân với hệ số mùa vụ học từ lịch sử cả mạng. Cách pha trọng số và giả thuyết đổi chế độ gần với cấu trúc mô phỏng đã biết. Lợi thế này có thể mất khi đổi môi trường.
2. **Sửa sai lệch do cạn quỹ.** Khi máy giao hết a bó đang có, biết cầu ít nhất là a. Theo mô hình Poisson với mức m, dùng kỳ vọng có điều kiện m + a × P(D=a)/P(D≥a). Ngày không có tiền để giao bị loại khỏi phần ước lượng. Sáu lần cập nhật luân phiên tách hệ số ngày chung khỏi hệ số từng máy. Dùng thêm 55 bó giả định ở mức trung tính để hạn chế phản ứng quá mạnh với lịch sử ngắn.
3. **Định giá lượt giữ lại.** Dùng phân phối nhị thức âm có tham số hình dạng 12 như bộ lập lịch cũ. Tính riêng chi phí tiếp diễn của từng hướng. Khi tính gần đúng phần tương lai, mỗi lượt phục hồi đầy máy. Nhờ đó sau một lần ghé, chi phí từ đó đến lần ghé sau chỉ còn phụ thuộc hai ngày ghé. Quy hoạch động lùi tìm phương án tốt nhất trong lớp lịch nạp đầy. Dò phụ phí khan hiếm riêng từng nhánh bằng mười lần chia đôi khi dự báo vượt ngân sách. Dự tính này không đảm bảo tối ưu toàn kỳ.
4. **Chốt quyết định.** Khi triển khai đoạn hiện tại, dùng [bộ chọn mức đích nguyên](../../research/contingent_refill/kernel.py) với mức đích có thể thấp hơn sức chứa. Trừ phụ phí ước lượng của lượt ghé hiện tại trước khi phân bổ theo hạn mức cứng. Lựa chọn tối ưu trong tập lịch ứng viên đã làm tròn chi phí dự báo tới một phần triệu nghìn đồng. Giá thiếu 360 trong tìm kiếm chỉ là trọng số ưu tiên phục vụ.
5. **Xử lý tín hiệu thấp.** Ngày 4 và 7 coi hướng bật tăng là rủi ro cần bảo vệ. Ngày 10 nếu tín hiệu vẫn thấp, lịch chính dùng riêng hướng thấp. Lịch dự phòng đặt trọng số 10% lên khả năng bật tăng ở bốn ngày cuối. Cả hai phải dùng cùng lịch trong hai đường cầu giống nhau đến hết ngày 9.

## Vì sao không tiếp tục tăng mức dự phòng?

Cần so với chính bản vừa cải tiến. Trên mẫu kiểm tra, bật dự phòng so với lịch chính khi tăng muộn làm chi phí giảm từ 69.545 xuống 57.379, tiết kiệm 12.166 nghìn mỗi kỳ. Khi giảm kéo dài, chi phí tăng từ 54.462,56 lên 62.691,59. Số lượt trống tăng từ 2,88 lên 74,78. Với giả định chỉ có hai hướng này, chi phí chính hòa vốn khi tỷ trọng tăng muộn vào khoảng **40,35%** theo phép tính 8.229,03 / (8.229,03 + 12.166). Đây là phân tích độ nhạy của hai lịch cố định. Không có số liệu về xác suất cú sốc thực hay giá trị kinh tế của một kỳ đạt.

Trong khảo sát phát triển với hạn mức mở đầu tự chọn và trọng số bật tăng 60%, thay trọng số dự phòng cuối kỳ từ 2,5% thành 10% nâng số kỳ tăng muộn đạt từ 15 lên 31. Nâng tiếp lên 25% và 75% vẫn chỉ đạt 31. Khi cầu thấp kéo dài, chi phí tăng lần lượt từ 63.145,94 ở mức 10% lên 63.903,53 và 64.391,31. Loại hai mức cao hơn khỏi đề xuất. Sau khi chuyển về cùng 148 lượt mở đầu với lịch chính, mức 10% đạt 31/32 kỳ tăng muộn trên mẫu phát triển.

## Bao nhiêu chi phí dự phòng thực sự bắt buộc?

Trong 29 kỳ tăng muộn mà dự phòng đạt 98%, cùng lịch ấy làm chi phí khi cầu vẫn thấp tăng trung bình **8.209,24 nghìn đồng** so với lịch chính. Sau khi giữ nguyên mười ngày đầu, [phép tính cận](bounds.py) cho thấy để tiếp tục đạt mục tiêu tăng muộn trong từng kỳ này thì mức tăng khi cầu vẫn thấp phải ít nhất **3.647,24 nghìn**, tương ứng **44,4%**. Đây là tỷ số của hai số trung bình trên đúng 29 kỳ. Chênh lệch 4.562 nghìn còn lại là trần phần có thể tiết kiệm trong điều kiện trên. Chưa biết thực tế giảm được bao nhiêu.

Lý do là đến lúc khóa bốn ngày cuối, hai đường cầu giống nhau hệt về dữ liệu đã thấy. Bộ tính cận sau quyết toán giữ cùng lịch cho cả hai đường nhưng cho biết trước cả cặp đường cầu và nới giới hạn tổng lượt. Với một máy, mỗi trạng thái gồm hai mức tồn x và y. Chọn một đích q để chuyển sang max(x,q) và max(y,q), hoặc bỏ chuyến. Quy hoạch động lùi tính chi phí hướng thấp cộng λ lần số bó hụt hướng tăng. Trong trường hợp x ≤ y, chỉ cần xét q ≥ x vì đích thấp hơn không nạp được gì. Lấy giá trị nhỏ nhất từ cuối dãy đích về đầu. Khi y < x, đổi hai vai trò trong quá trình tìm đích.

Gọi L là số bó còn được phép hụt khi tăng muộn để không trượt 98%. Với mọi λ không âm, tổng chi phí tốt nhất vừa tính trừ λ × L cộng chi phí mười ngày đầu là cận dưới chi phí hướng thấp của lịch thỏa yêu cầu. Lấy cận lớn nhất ở các giá 0, 2, 4, 8, 16, 32, 64, 128. Bộ kiểm tra so thuật toán với vét cạn từng bộ đích của bốn ngày trên ví dụ nhỏ, bao gồm tình huống thứ tự tồn hai hướng thay đổi qua ngày. Ba kỳ dự phòng trượt không đưa vào tỷ lệ 44,4%.

Hệ quả cần kiểm tra là liệu có thể đổi mốc quan sát để tránh trả toàn bộ phần tăng này. Xem [phép thử cho phép sửa đầu ngày 11](OBSERVATION.md).

## Kiểm lại số liệu

Chạy từ gốc kho sau khi cài môi trường của dự án. Hai lệnh đầu đọc bảng tổng hợp và xem một lịch đầy đủ. Các lệnh sau tái tạo lịch, so tệp bằng chứng hoặc kiểm thử.

```shell
python -B -X utf8 -m improvements.atm holdout
python -B -X utf8 -m improvements.atm holdout --show 1 --scene late --method guarded
python -B -X utf8 -m improvements.atm development --replay
python -B -X utf8 -m improvements.atm holdout --replay
python -B -X utf8 -m improvements.atm.bounds
python -B -X utf8 -m pytest -q improvements/atm/check.py
```

`--save ketqua.json` ghi một tệp kết quả mới và từ chối ghi đè. Các tệp sổ giữ hạt, dấu kiểm hồ sơ, dấu kiểm đường cầu và lịch ở mỗi mốc, chi phí, số bó thiếu từng đoạn và kết quả theo máy ở dạng tổng hợp. Muốn có từng chuyến, dùng `--show`. [Kiểm thử](check.py) đối chiếu lịch cũ với kho phát triển, so hàm giá trị với vét cạn lịch nhỏ và tính lại luồng tiền bằng vòng lặp độc lập. Sổ mới giữ riêng, không sửa [kết quả cũ](../../commercial/atm_review/README.md).
