# RDL-45 · Kiểm tra độc lập ca làm việc và tiếp quỹ

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

## Phạm vi

Kiểm tra 30 hạt P09 (4301–4330) và 30 hạt P13 (4401–4430), đủ ba tình huống cho từng hạt. Toàn bộ 180 bản ghi thuộc vòng phát triển. Các hạt cùng một bài là đơn vị so sánh. Ba tình huống của mỗi hạt dùng chung thông tin ban đầu. Kết quả dưới đây không phải kiểm định trên mẫu mới.

Từ thư mục gốc, trong môi trường dự án một luồng, chạy hai lệnh sau.

```powershell
.venv/Scripts/python.exe -m pytest -p no:cacheprovider quality/field -q
.venv/Scripts/python.exe -m quality.field.review
```

Lệnh đầu qua 19 ca kiểm. Lệnh sau tạo lại [bảng số liệu](reviewed.json). Cả hai thoát mã 0 sau sửa F01. SHA-256 của bảng số liệu giữ nguyên so với trước sửa. [review.py](review.py) chỉ gọi API của nhóm thực hiện để tạo bản ghi JSON. Khi đối soát, mã dựng riêng luồng đầu vào từ bộ sinh chung, không dùng hàm chấm, bộ giải hoặc hàm kiểm của từng nhóm. [Các ca thử sai lệch](test_field.py) còn gọi trực tiếp bộ kiểm của nhóm để xác minh bản sửa.

## Đối chiếu định lượng

Bảng ghi trung bình từng phương án và chênh lệch ứng viên trừ tham chiếu. Điểm lớn hơn tốt hơn. P09 đo theo hồ sơ đúng hạn tương đương mỗi ngày. P13 đo theo âm chi phí, nghìn đồng trong 14 ngày.

| Bài | Tình huống | Cơ sở đơn giản | Tham chiếu | Ứng viên | Hiệu | Thắng / hòa / thua |
|---|---|---:|---:|---:|---:|---:|
| P09 | Bình thường | 623,99 | 621,59 | 621,59 | 0,00 | 0 / 30 / 0 |
| P09 | Dồn sớm | 106,96 | 663,71 | 633,83 | −29,88 | 2 / 0 / 28 |
| P09 | Đảo chiều | 526,82 | 323,43 | 440,70 | +117,27 | 30 / 0 / 0 |
| P13 | Bình thường | −51.909,60 | −48.837,97 | −46.257,83 | +2.580,13 | 30 / 0 / 0 |
| P13 | Giảm cầu | −50.615,57 | −54.989,27 | −38.066,13 | +16.923,13 | 30 / 0 / 0 |
| P13 | Đảo chiều | −77.101,47 | −71.035,70 | −62.645,93 | +8.389,77 | 30 / 0 / 0 |

**P09.** Ở ngày thường, ứng viên và tham chiếu cùng mất phí dự phòng 2,40 điểm so với lịch không giữ chỗ. Khi tải dồn sớm, hạt 4320 cho ứng viên 572,12 điểm và tham chiếu 639,67 điểm. Khi đảo chiều, phương án giữ lịch ban đầu và phương án đợi tín hiệu lần hai đạt trung bình 526,82 và 490,60, đều cao hơn ứng viên. Các phương án linh hoạt có cùng phí và cùng quyền. Lịch cố định không phải mua quyền. Kết quả phát triển chưa cho lý do chọn duy nhất ứng viên.

**P13.** Tham chiếu chốt cả kỳ. Bốn phương án có quyền sửa lịch tương lai đều bắt đầu từ cùng lịch và được cập nhật miễn phí ba lần. Phần lợi ích so với lịch cố định bao gồm giá trị của quyền này. Trên ngày thường, chỉ cập nhật tồn (`state`) tốt hơn ứng viên 203,80. Khi giảm cầu kéo dài, cách đơn giản (`simple`) tốt hơn 196,33. Khi đảo chiều, ứng viên tốt hơn `state` trung bình 1.850,50, song ở hạt 4420 thua 2.918. Chưa có bằng chứng cần dùng bộ ước lượng cầu phức tạp trong mọi tình huống. Nếu giữ nguyên các lịch đã chạy, phí cố định trên mỗi lần cập nhật từ 860,05 nghìn đồng sẽ triệt tiêu lợi ích trung bình khi cầu bình thường so với lịch tham chiếu.

Mỗi hạt lấy trung bình ba hiệu theo [giao thức cấp chương trình](../../pilots/CONTRACT.md) để mô tả. P09 tăng 29,13 nhưng giảm trên 2 hạt. P13 tăng 9.297,68 và không giảm trên 30 hạt. Lấy riêng điểm nhỏ nhất của mỗi phương án qua ba tình huống trên từng hạt rồi trừ cho nhau cho kết quả trung bình +117,27 ở P09 và +8.389,77 ở P13. Hai thước đo trả lời hai câu hỏi khác nhau. Các tình huống có trọng số bằng nhau theo thiết kế, chưa phải tần suất thực.

## Kiểm tra thời điểm và hạch toán

- Với [P09](../../pilots/shifts/PROTOCOL.md), dựng lại từng hồ sơ gốc, cờ sửa, thời điểm đảo chiều và hạn. Ghép lại các khoảng làm việc theo người, kiểm tra kỹ năng, giờ nghỉ, chồng lấn, phê duyệt chuyển tổ, thời gian chờ hai lượt và đóng cửa. Các chi phí dùng số nguyên phần trăm điểm. Kiểm tra lịch sử hai kịch bản trùng trước khi đảo chiều, lượt đến đúng phút xét bị loại, cờ sửa không được tác động sớm. Ca kết thúc lượt đầu đúng phút 600 rồi cần làm lại chịu 0,75 điểm dù chưa bước vào lượt sửa.
- Với [P13](../../pilots/refill/PROTOCOL.md), dựng lại lịch sử thiếu, sức chứa, nhu cầu, tồn mục tiêu và số dư từng ngày. Tính phí đủ cả chuyến không nạp, vốn tồn, thiếu và hụt cuối kỳ. Xác minh hạn mức, cam kết mở đầu, dữ liệu quan sát thuộc từng lịch và các quyết định khóa trước mốc cập nhật. Hai tình huống cầu thấp và đảo chiều phải trùng lịch qua hết ngày 9 vì thay đổi ngày 7 chỉ được dùng ở mốc ngày 10. Khi nâng nhu cầu từ 40 lên 47 tại mọi máy-ngày, mọi máy vẫn cạn như nhau. Quyết định và tín hiệu phải giữ nguyên còn điểm mỗi lịch giảm đúng 211.680.
- Phép kiểm riêng không tính lại toàn bộ ưu tiên điều phối, không ước lượng lại hệ số nhu cầu hoặc chứng minh lịch tối ưu. Đối chiếu này bổ sung cho các bộ kiểm từng nhóm. Mã băm có thể được tính lại nếu tất cả dữ liệu cùng bị thay. Việc so nhiều tình huống phát hiện thêm trường hợp thay riêng một lịch cố định. Chưa có bằng chứng vận hành thực.

## Phát hiện và tái kiểm

**F01, P13.** Tại hạt 4401 đảo chiều, đổi nguyên ba bảng hành động, cập nhật và điểm giữa `reference` (−72.671) và `state` (−65.619), hoặc giữa `simple` (−75.566) và `naive` (−71.144), từng lọt qua kiểm tra. Một khóa thừa cấp bản ghi cũng lọt. Nhóm thực hiện đã gắn nhãn và lịch ban đầu vào `initial_hash` trước khi rút cầu và khóa tập trường. Tái kiểm bắt được cả ba thay đổi. Sau khi tự tính lại tất cả mã mở đầu cho ca đổi `reference`, phép kiểm ba tình huống vẫn phát hiện lịch cố định đổi theo cầu.

**F02, P09.** Thiết kế phát triển lấy ngày bình thường làm so sánh chính, trong khi giao thức cấp chương trình lấy hiệu trung bình ba tình huống cho vòng xác nhận. Nhóm thực hiện đã bổ sung chú thích trong giao thức P09, giữ nguyên tiêu chí phát triển. Báo riêng kết quả hòa ở ngày thường để tránh biến đổi câu hỏi sau khi biết kết quả.
