# RDL-72 · Kiểm chéo RDL-56 về cam kết hoàn tiền

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Kết luận.** Tính lại khớp cả 120 hồ sơ phát triển, 1.080 sổ và 4.320 sao kê, kể cả các tử số nguyên trong phân tích điều kiện. Chưa thấy sai lệch ảnh hưởng kết quả hoặc việc sử dụng tương lai trong mã lập lịch đã rà. Bằng chứng hiện có ủng hộ kết luận thận trọng của [nhóm tác giả](../../research/cashback_cycles/README.md). Chưa đủ căn cứ thay lịch phẳng hiệu chỉnh trên mọi thị trường. Có hai lưu ý về khả năng kiểm tra cây và độ chính xác số, cùng một phản ví dụ bổ sung dưới đây. Đây là kiểm chéo trên cùng hạt phát triển, chưa có mẫu xác nhận mới.

## Chạy lại tại gốc kho

```powershell
$env:PYTHONUTF8 = $env:PYTHONDONTWRITEBYTECODE = "1"
$env:OPENBLAS_NUM_THREADS = $env:OMP_NUM_THREADS = $env:MKL_NUM_THREADS = $env:NUMEXPR_NUM_THREADS = "1"
.venv/Scripts/python.exe -B -m quality.cashback_review.review
.venv/Scripts/python.exe -B -m pytest -q -p no:cacheprovider quality/cashback_review --tb=short
```

CLI chỉ đọc, in JSON ra màn hình, trả 0 khi khớp và 1 khi kiểm sai. Pytest có mã thoát riêng. [Kết quả đã lưu](result.json) được so lại trong [bộ kiểm thử](test_cashback_review.py). CLI và pytest đều đã chạy thành công. Có 36 kiểm thử. Khi đo lại bằng pytest trong tiến trình Python một luồng, thời gian kiểm 10,99 giây và bộ nhớ đỉnh 61,37 MiB trên máy chạy. Lần thử ban đầu đã dừng do tạo tích Descartes quá lớn trong bài kiểm nhỏ. Bản hiện tại vét 730 cây cho từng nhánh sau tín hiệu đầu. Khi chưa dùng quyền duy nhất ở gốc, ba nhánh loại trừ nhau nên cực đại của tổng bằng tổng ba cực đại. So thêm với phương án mở ngay ở gốc. Không cần giữ đồng thời 730³ tổ hợp.

## Phạm vi và tính độc lập

- Đối chiếu [giao thức](../../research/cashback_cycles/PROTOCOL.md), [chẩn đoán](../../research/cashback_cycles/SUPPLEMENT.md), [công thức](../../research/cashback_cycles/METHODS.md), [phụ lục điều kiện](../../research/cashback_cycles/CONDITIONAL.md), [mã P06 cũ](../../projects/P06/model.py) và các tệp trong [development](../../research/cashback_cycles/development). Chỉ dùng hạt 5101–5130 và ca kiểm nhỏ. Không dùng dữ liệu ngoài. Không ghi vào nguồn gốc.
- [review.py](review.py) giữ SHA-256 của manifest, nội dung điều kiện và tài liệu liên quan. Manifest khóa setup, tập quyết định nén và hai bảng kết quả. Setup khóa nguồn chính. Chuẩn hóa CRLF thành LF với văn bản, giữ nguyên byte gzip. Kiểm trước và sau lượt chạy, từ chối trùng khóa JSON, sai thứ tự hạt, thiếu hoặc dư hồ sơ. Bản kiểm gắn với đúng phiên bản này.
- Phần dùng chung là [make_world](../../src/retail_lab/world.py), môi trường `lab` và NumPy. [cash.py](cash.py) tự tạo lại đầu vào P06 từ hồ sơ nền, dựng lại luồng ngẫu nhiên, 123 phương án V1 và danh mục nhiều kỳ. [belief.py](belief.py) lập lại bảng dự báo và giải cây trên đầu vào công khai. Bộ kiểm chính không nhập mã của nhóm tác giả. Riêng kiểm thử ranh giới thông tin chạy API gốc với biến ẩn bị thay bằng vật đánh dấu tới thời điểm bắt đầu chấm.
- Đối chiếu toàn bộ quyết định với cây, sau đó dùng **chính quyết định lưu** để tính sổ. Kiểm bằng nhau tuyệt đối với số nguyên, kể cả kiểu dữ liệu, toàn bộ trường tiền và số lượng, ký quỹ, lịch truy thu, dự báo V1, kết quả từng cặp và tử số điều kiện. Dung sai tuyệt đối khi đối chiếu số thực tổng hợp là 0,00001 đơn vị, riêng xác suất lỗ là 10⁻¹². Tính lại thống kê của cả chín phương pháp và các so sánh trong hai tệp tổng hợp. Kiểm tra các con số chính trong tài liệu sau làm tròn. Chưa kiểm chứng nguồn tham khảo bên ngoài, thời điểm chốt ban đầu hay tính đại diện của giả định hành vi.

## Kiểm tiền, hoàn đơn và nghĩa vụ

Mỗi thẻ có hai giao dịch nền, một hóa đơn cố định và tối đa tám giao dịch chuyển ví. Ma trận vé đánh dấu yêu cầu dựa trên số dư **trước từng vé**. Chỉ áp cờ hủy sau khi đã quyết định chuyển ví và dồn. Biên thu bằng phần nguyên của 9/500 giá trị chuyển ví còn hiệu lực. Hóa đơn dồn từ kỳ chẵn sang kỳ lẻ phải mất đi ở kỳ chẵn, kể cả khi dừng chương trình. Tổng tăng về số lượng và giá trị bốn kỳ phải bằng đúng chuyển ví sau hủy.

Gọi P là thưởng sau hủy sớm, D là quyền lợi tính lại theo điều khoản kỳ gốc sau hủy muộn. Với C là trần, kiểm 0 ≤ D ≤ P ≤ C. Tổn thất trên từng thẻ là ⌈(P−D)/5⌉. Do đó chi ròng bằng D cộng tổn thất và phải bằng P trừ truy thu. Giá trị truy thu ghi sang kỳ sau, kể cả mốc thứ năm. Lãi cuối bằng biên thu trừ chi ròng, trừ 600 đồng mỗi thẻ mỗi kỳ mở, 120 đồng mỗi vé chuyển ban đầu và 200 đồng mỗi thẻ phải điều chỉnh trong kỳ. Làm tròn từng thẻ trước cộng.

Ví dụ tay với nền 1.350.000 đồng, hóa đơn dồn 135.000 đồng, một vé chuyển 15.000 đồng, ngưỡng 1.500.000 đồng và mức thưởng 25 điểm cơ bản. Thiếu vừa đúng 9% ngưỡng nên được dồn. Nếu vé đó hủy muộn, P = 3.750, D = 0, thu lại 3.000, mất 750. Biên thu bằng 0 và phí bằng 920, lỗ 1.670 đồng. Kỳ tiếp dù tắt vẫn chỉ còn 1.215.000 đồng nền nếu không có hủy khác và cùng hệ số chi. Hạ vé một đồng thì cả chuyển và dồn đều bị từ chối. Các mốc hủy 149, 150, 249 và 250 đã có kiểm thử.

Kiểm 27 đường tín hiệu hữu ích mỗi cây, kể cả đường chưa hiện thực. Tổng số thẻ nhân tổng trần không vượt 140 triệu đồng, kể cả khi mọi người đều đạt trần. Không cộng chi phí vận hành vào quỹ thưởng và không tái cấp quỹ theo khoản truy thu. Ở hạt 5109 `shift`, lãi tạm 12.149 đồng đổi thành lỗ 763.965 đồng. Truy thu cuối là 1.898.571 đồng. Bỏ mốc cuối hoặc dùng lãi tạm đều sai.

## Bayes, chống nhìn trước và kiểm tối ưu

Trọng số đầu là (5,3,2)/10. Ba hàng chuyển lần lượt là (85,9,6), (15,79,6), (15,9,76) chia 100. Ba hàng tín hiệu là (35,3,2), (5,33,2), (5,3,32) chia 40. Xác suất cơ chế báo đúng 0,75 đi kèm xác suất rút lại cũng trùng. Nếu tín hiệu đầu là yếu thì hậu nghiệm kỳ vừa đóng là (5,33,2)/40. Nhân ma trận chuyển cho xác suất kỳ tới (95,267,38)/400. Xác suất mạnh chỉ 23,75% theo mô hình cơ sở. Khi đảo chiều, nếu trạng thái thật vừa yếu thì kỳ sau lại mạnh chắc chắn.

Bộ kiểm cộng khối lượng 81 đường trạng thái × 27 chuỗi tín hiệu có ích trên mẫu số 640.000.000.000. Tại mỗi tiền tố, lấy tổng trọng số nguyên trên các đường tương thích. Kỳ lẻ cần trạng thái hiện tại, kỳ chẵn cần đồng thời trạng thái trước và hiện tại để tính hóa đơn đã dồn. Nhân đôi bảng lợi nhuận đại diện để giữ chính xác nửa đồng. Với mỗi ngân sách còn lại, cộng lợi nhuận đã nhân trọng số vô điều kiện của nút với giá trị lớn nhất của từng cây con sau khi trừ trần. Cách này tránh chia số thực cho xác suất tiền tố. Mọi trần trong dãy đều chia hết cho 5.000 nên dùng đơn vị ngân sách ấy không loại lịch hợp lệ. Khi hòa giữ luật đầu theo trần, ngưỡng rồi tỷ lệ. Kiểm cả ba cây tối ưu và sáu quy tắc cố định hoặc đơn giản trên đủ 40 nút mỗi cây. Giá trị gốc bằng giá trị cộng trực tiếp trên cây đã chọn.

Ở hạt 5101, thử cả bốn tình huống với dữ liệu ẩn chỉ được mở sau khi lập cây. Thử đủ 81 chuỗi gồm cả tín hiệu cuối trên từng phương pháp. Quyết định kỳ t chỉ dùng tiền tố dài t−1. Toàn dãy cho cùng cây ở mọi tình huống cùng hạt, trùng cây tự dựng từ dữ liệu công khai. Đây là bằng chứng về phiên bản mã và dữ liệu này. Không suy ra tính bí mật của hạt phát triển hoặc thời điểm khóa từ mã băm.

**Hai lưu ý kỹ thuật**

1. Tái hiện giới hạn đã nêu trong METHODS. Trên bản sao hạt 5101 `base`, đổi hành động ứng viên ở nhánh `222` chưa đi từ chỉ số 18 thành 0 rồi tính lại dấu vân tay cây. `api.audit` gốc trả `[]` vì lịch vẫn khả thi và sổ đường đã đi còn nguyên. Bộ kiểm mới từ chối tại `policies.candidate.222` nhờ giải độc lập. Khi cần chứng minh đúng phương pháp, phải giữ bản khóa tin cậy hoặc kiểm lại tối ưu.
2. [policy.py](../../research/cashback_cycles/policy.py) tính tọa độ đảo chữ số bằng số thực máy. Với 146 = (1041)₅, giá trị đúng là 1/5 + 4/25 + 1/625 = 0,3616. Phép cắt trên máy cho 3615 thay vì 3616. Có 18 tọa độ khác một đơn vị trong khối đầu. Tính lại bằng tử và mẫu nguyên trên cả dãy không làm thay đổi cây hoặc dự báo của bất kỳ phương pháp nào. Đề nghị mô tả quy ước này khi tái lập trên nền tảng khác.

## Kết quả âm và giới hạn kết luận

V1 phẳng hiệu chỉnh và toàn lưới đều chọn ngưỡng 0, tỷ lệ 25 điểm và trần 35.000 đồng trên cả 30 hạt. Ngưỡng dương tốt nhất tiết kiệm trung bình 153.290 đồng nhưng mất 352.282 đồng biên thu. Chênh dự báo âm 198.992 đồng mỗi kỳ. Ở thí nghiệm bốn kỳ, bảng sau dùng triệu đồng mỗi nhóm 1.000 thẻ sau quyết toán, ứng viên trừ lịch phẳng hiệu chỉnh. Khoảng t mô tả dùng 29 bậc tự do trên các hiệu ghép cặp.

| Thị trường | Hiệu trung bình | Khoảng 95% | Thắng/hòa/thua | Hiệu kỳ vọng điều kiện |
|---|---:|---:|---:|---:|
| base | +2,146 | [−0,054, +4,346] | 17/2/11 | +1,021 |
| shift | +1,663 | [+1,151, +2,176] | 27/1/2 | +1,634 |
| reversal | −4,773 | [−7,122, −2,424] | 2/3/25 | −3,372 |
| iid | −1,208 | [−3,008, +0,593] | 11/2/17 | −1,610 |

- Ở `base` trung vị chỉ +148.988 đồng. Hạt 5123 bỏ kỳ mạnh sau tín hiệu sai, thiệt 9.538.016 đồng. So với lịch tối ưu tĩnh, hiệu +2,098 triệu nhưng khoảng [−0,038, +4,234] vẫn chứa 0. So với tối ưu động chỉ phẳng, hiệu +0,080 triệu với khoảng [−0,342, +0,503]. Chưa tách chắc lợi ích của ngưỡng. Trong mô hình điều kiện, ứng viên hơn lịch tĩnh 988.769 đồng, tương đương 329.590 đồng mỗi tín hiệu nếu mua đủ ba lần hữu ích. Chỉ là mức hòa vốn dưới các giả định đã nêu.
- Ở `shift`, ứng viên thua quy tắc đơn giản cả 30 lần, bình quân 1,449 triệu. Hạt 5130 ứng viên lỗ 5.714.093 đồng, quy tắc đơn giản lỗ 1.662.873 đồng. Cả hai đều thua dừng hẳn.
- Ở `reversal` hạt 5107, cả bốn báo cáo đều đúng theo chuỗi yếu, mạnh, yếu, mạnh. Ứng viên chỉ hứa kỳ 1 và 3, lỗ 9.821.577 đồng. Lịch phẳng lãi 7.846.860 đồng. Chênh âm 17.668.437 đồng. Khi trạng thái độc lập, hạt 5105 bỏ kỳ mạnh cuối và thiệt tổng cộng 14.671.427 đồng so với lịch phẳng.
- Dự báo đại diện của ứng viên 15,925 triệu cao hơn mức 14,455 triệu khi tích phân điều kiện cơ sở và 12,949 triệu trên đường đã rút. Phân tích điều kiện giữ nguyên nhiễu thẻ, không biến hàng nghìn đường thành hàng nghìn mẫu độc lập. Không thay kết quả chính bằng phân tích bổ sung.

### Phản ví dụ bổ sung riêng của reviewer

Giữ nguyên cây và nhiễu thẻ, đặt chuyển trạng thái theo `reversal`, cho tín hiệu luôn báo đúng trạng thái vừa đóng. Ba đường có khối lượng dương là 0101, 1010, 2010 với xác suất 0,5, 0,3, 0,2. Đã kiểm lại bằng tính sổ trực tiếp cả ba đường cho ứng viên và lịch phẳng.

Ứng viên thua lịch phẳng theo kỳ vọng có điều kiện trên **30/30 hạt**, bình quân 3.677.127 đồng. So với chính ứng viên dưới cơ chế báo nhiễu khi đảo chiều, báo đúng làm giảm lãi trung bình 304.858 đồng, kém ở 23 hạt và tốt hơn ở 7 hạt. Cây vẫn tin vào độ bền của trạng thái trong khi thị trường đảo hướng. Đây là phép thử khám phá chọn sau khi đọc nghiên cứu. Không kết luận thêm thông tin làm giảm giá trị tối ưu của một chính sách được phép học lại hoặc bỏ qua thông tin.
