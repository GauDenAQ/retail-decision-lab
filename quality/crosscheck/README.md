# Đối soát 1.500 bản ghi quyết định

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Kết luận nội bộ.** Đã đối soát 8.700 điểm thuộc 500 cụm, 100 hạt mỗi nhóm, ba tình huống trên một hạt. Không tìm thấy vi phạm cứng trong các quyết định đã giữ lại. Sai lệch tuyệt đối lớn nhất giữa điểm tính lại và điểm lưu là 2,41 × 10⁻¹⁰ khi làm tròn lên, dưới ngưỡng 10⁻⁷. Các phép kiểm dùng quyết định sẵn có, không gọi lại bộ giải hoặc hàm kiểm của nhóm phát triển.

Bốn nhóm dùng [mã đợt đầu](../../pilots/freeze.json). Riêng P03 dùng [mã sửa](../../pilots/revision.json) và 100 hạt thay thế [đã cam kết](../../pilots/plan-2.sha256). Không tính trung bình từ bất cứ bản ghi nào của P03 đợt đầu.

## Kết quả tính lại

Điểm cao hơn tốt hơn. Mỗi hạt cho một hiệu chính bằng trung bình ba hiệu ứng viên trừ đối chứng chính. Cột “Hai đáy” lấy điểm thấp nhất của mỗi phương pháp qua ba tình huống trên cùng hạt, rồi trừ và lấy trung bình. Đơn vị tiền là nghìn đồng mỗi thị trường 12 tháng ở P02, toàn kỳ hạn ở P03, 12 tháng ở P04 và 14 ngày ở P13. P09 đo số hồ sơ đúng hạn tương đương mỗi ngày. Không gộp điểm khác đơn vị.

| Nhóm | Cơ sở | Dịch chuyển | Đảo chiều | Hiệu chính | Khoảng t 95% riêng | Thắng / hòa / thua | Hai đáy |
|---|---:|---:|---:|---:|---:|---:|---:|
| P02 · Biểu phí | −454,34 | +1.857,37 | −3.186,18 | **−594,38** | −1.110,63 đến −78,14 | 34 / 1 / 65 | +1.857,37 |
| P03 · Tái tục | +3.247,88 | +1.587,00 | +15.040,29 | **+6.625,06** | +5.942,44 đến +7.307,67 | 98 / 0 / 2 | +15.040,29 |
| P04 · Vốn | −556,28 | +1.705,04 | −376,72 | **+257,35** | +140,60 đến +374,09 | 65 / 0 / 35 | −376,72 |
| P09 · Dời ca | +1,17 | −26,07 | +107,40 | **+27,50** | +23,73 đến +31,27 | 98 / 0 / 2 | +107,35 |
| P13 · Tiếp quỹ | +2.448,15 | +17.034,39 | +7.744,77 | **+9.075,77** | +8.862,04 đến +9.289,50 | 100 / 0 / 0 | +7.744,77 |

Theo [quy ước thống kê](../adaptive/README.md), p hai phía sau Holm cho năm hiệu chính lần lượt xấp xỉ 0,02447, 1,19 × 10⁻³⁴, 6,04 × 10⁻⁵, 1,03 × 10⁻²⁵ và 2,86 × 10⁻⁹³. Cả năm đều dưới 0,05, riêng P02 có chênh lệch âm. Gán ba trọng số bằng nhau là thiết kế giả lập. Kết luận phụ thuộc thiết kế ấy.


### Những điểm dễ diễn giải sai

- **P02.** Ở tình huống bất lợi, ứng viên hơn đối chứng trung bình 1.857,37 nhưng lỗ cả 100 lần. Điểm trung bình là −16.327,16. Lưới biểu phí buộc mở ít nhất hai bậc.
- **P03.** Khi đảo chiều, ứng viên lỗ 35/100 hạt. Phương án ưu đãi đồng loạt chỉ lỗ 9/100 và đạt trung bình 3.576,97 so với 2.351,89 của ứng viên. Các đường mô phỏng trong một hạt có liên hệ với nhau.
- **P04.** Ứng viên kém đối chứng về chênh hai đáy ở cả 100 hạt. Khi dịch chuyển, vốn sử dụng vượt trần tổng ở 43/100 lượt dù kế hoạch thỏa ràng buộc. Đối chứng chính vượt 76/100 lượt, phương án đệm 10% vượt 13/100 và đạt điểm trung bình cao hơn ứng viên ở riêng tình huống đó. Đây là hệ quả sau cú sốc.
- **P09.** Lịch mới hòa đối chứng 98/100 lượt cơ sở và thua 89/100 lượt khi dồn sớm. Khi đảo chiều, ứng viên được 425,55. Giữ lịch gốc được 514,63, chờ tín hiệu lần hai được 473,93.
- **P13.** Điểm là âm tổng chi phí. Cả 100 cụm cải thiện so với lịch cố định. Lợi thế này gồm quyền đổi lịch ba lần không mất phí. Khi cầu bình thường, chỉ cập nhật tồn rẻ hơn ứng viên 341,56. Khi giảm cầu kéo dài, cách đơn giản rẻ hơn 212,12.

### Phản ví dụ P03 đã loại

Đọc [bản ghi hỏng](../../pilots/round1/invalid.json) của lần chạy dừng ở hạt thứ 63. Đưa danh mục đối chứng và danh mục ứng viên đã lưu về **cùng mục tiêu danh nghĩa** cho 56.190,62 và 60.248,80. Danh mục thứ hai khả thi, hơn 4.058,18. Chỉ một đối thủ như vậy là đủ để bác kết luận tối ưu của đối chứng. Phép thử không tìm nghiệm tối ưu mới, không cần đổi thiết lập trình giải và không dùng kết quả tương lai. Xem thêm [biên bản loại đợt P03](../../pilots/round1/README.md).

## Cách chạy lại

Từ thư mục gốc trong môi trường đã khóa, dùng các lệnh bên dưới. Tệp ZIP được đọc từng thành viên, không giải nén ra đĩa. Có thể truyền thêm `--archive-sha256` cùng mã băm nguồn tin cậy của toàn tệp khi cần kiểm bản phân phối.

```powershell
.venv/Scripts/python.exe -B -m pytest quality/crosscheck -q -p no:cacheprovider
.venv/Scripts/python.exe -B -m quality.crosscheck --source .cache/adaptive-1500.zip --plan adaptive/pilot-plan.json --check-latest
```

Nếu giữ thư mục các lượt chạy trên máy, thay lệnh thứ hai bằng lệnh dưới. Bốn nhóm cũ chỉ lấy từ đợt đầu. P03 chỉ lấy từ đợt thay thế.

```powershell
.venv/Scripts/python.exe -B -m quality.crosscheck --source runs/adaptive01 --amended runs/adaptive02 --plan adaptive/pilot-plan.json --check-latest
```

Lệnh kiểm trả mã thoát 0 khi khớp, 1 khi dữ liệu hỏng. Mỗi lần chạy đều dựng lại kết quả. `--check-latest` đối chiếu thêm với [biên bản máy đọc được](verified.json). Tùy chọn `--first-four` chỉ dùng với thư mục thứ nhất để khảo sát bốn nhóm giữ nguyên, không tạo kết luận cho năm nhóm. Tránh `-O` vì một số kiểm tra dùng `assert`. `--write` chỉ tạo tệp khi chưa có bản lưu.

## Truy vết và giới hạn

Đã chạy `--check-latest` trên cả hai thư mục ghép và trên bản ZIP gồm 11.828.421 byte. Dấu SHA-256 của bản ZIP đã kiểm là `3a3e3d02df59454751101fc9ec3da8632a41f3727314b99e4c5328d85ca0b1c6`. Một bản thử đảo thứ tự thành viên, đổi giờ ghi và số đo hiệu năng vẫn cho cùng mã nhận diện quyết định và kết quả thống kê. Bản thử có mã băm toàn tệp riêng.

[Phép thử đối chiếu](test_summary.py) với [bảng tổng hợp](../../adaptive/summary.json) khớp cả 87 điểm trung bình, 72 so sánh theo tình huống và 435 chỉ tiêu phụ tính lại. Chênh lệch lớn nhất ở đầu mút khoảng t là 1,52 × 10⁻⁷ khi làm tròn lên, do hai cách tính phân vị. Sai số tương đối của các giá trị p dưới 10⁻¹². Các chỉ tiêu ngoài phạm vi tính lại chưa qua phép thử này.

[Trình đọc](storage.py) xác minh dấu của [188 nguồn ban đầu](../../pilots/freeze.json) và [các tệp sửa riêng P03](../../pilots/revision.json). Kế hoạch cuối phải giữ nguyên thứ tự của bốn nhóm và thay toàn bộ hạt P03, không trùng 500 hạt ban đầu. Khi có thư mục, đối chiếu tình trạng hoàn tất, đặc tả và chỉ mục. Khi có ZIP, yêu cầu đủ 3.000 tên tệp, không trùng, kiểm kiểu nén và giới hạn kích thước. Cả hai cách đọc đều kiểm bản ghi chuẩn hóa, SHA-256 trước và sau giải nén, phiên bản và khóa nhận diện. Mã nhận diện của từng nhóm dựa trên dãy tên nhóm, hạt, tình huống và dấu JSON quyết định theo kế hoạch. Mốc thời gian, thời lượng và lựa chọn dạng nén không tham gia mã nhận diện ấy.


Phần tính lại dùng chung bộ sinh hồ sơ `make_world` và một số quy ước mã hóa dữ liệu của nhóm. Những giả định sai từ cùng một nguồn có thể cùng tồn tại qua cả hai đường tính.

| Nhóm | Đường tính và phạm vi |
|---|---|
| [P02](finance.py) | Dùng [sổ biểu phí độc lập](../menu/oracle.py). Xác minh từng cận qua 1.872 biểu và có biểu chạm cận, thứ tự hòa, 208 biểu qua trần, lợi nhuận tương đối với dịch vụ cũ và các chỉ tiêu nhóm. Không chọn lại phương án. |
| [P03](renewal.py) | Dùng [sổ tiền gửi](../funding/deposits.py). Kiểm đối tượng, ngày kỳ hạn, vốn giữ chỗ, giới hạn từng kỳ, giá đối ngẫu và 256 đường tái tục. Đối chiếu mục tiêu với từng phương án có sẵn. Phép kiểm này không chứng minh tối ưu nguyên trên toàn miền. |
| [P04](finance.py) | Dùng [sổ vốn](../funding/reserves.py). Kiểm điều kiện, một hành động mỗi người, dư địa, tổn thất, trần tổng và từng vùng, số lượt duyệt, cận trên, đỉnh bảo vệ, khoảng cách và phí vượt sau cú sốc. Không chứng minh mọi quyết định là tốt nhất. |
| [P09](operations.py) | Dựng lịch đến và cờ sửa rồi dùng [bộ kiểm từng người, từng hồ sơ](../field/review.py) tính lại điểm từ nhật ký. Kiểm ca, nghỉ, kỹ năng, công việc chồng, quyền dời, tín hiệu trước mốc và lịch trùng trước đảo chiều. Tính độc lập lần nữa từ các số đếm đã kiểm. Không chứng minh thứ tự ưu tiên điều phối tại mọi thời điểm. |
| [P13](operations.py) | Dựng lịch sử đã che trễ và nhu cầu từng máy. Kiểm [cân bằng tồn, sức chứa, số chuyến và cam kết](../field/review.py), tính lại chi phí mỗi ngày, kiểm dấu đạo hàm hoặc tỷ lệ tại hệ số đã nộp. Đối chiếu hành động trước khi thông tin có thể lộ. Không tối ưu lại lịch. |

[36 phép thử](test_crosscheck.py) gồm sai phiên bản, khóa trùng, tệp bị cắt, ZIP bất thường, đổi hạt, hồ sơ cũ bị loại và ví dụ tính tay. [7 phép thử thống kê](test_results.py) đối chiếu bằng SciPy và kiểm từng mã nguồn. Còn có 10 phép sửa có chủ đích khi chạy đủ năm nhóm. [Trình kiểm](review.py) sửa điểm rồi sửa chứng nhận hoặc hành động trên bản sao trong bộ nhớ, hai lần mỗi nhóm. Các bản sửa phải bị từ chối. Các bước này bổ sung cho việc giải lại của trình phát hành, không thay thế phép đối chiếu chính xác danh tính thuật toán.

Đây là kiểm tra kỹ thuật của nhóm dự án trên dữ liệu tổng hợp. Chưa có đối chiếu với hành vi khách hàng hay kết quả kinh doanh thật.
