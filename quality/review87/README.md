# Biên bản kiểm tra ca 87 của bài điều phối liên thông

**Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận**

Nhóm kiểm tra nội bộ chỉ mở bản ghi `shift` của cặp 87 trong vòng đầu đã rút. Đơn vị dự báo là nghìn đồng mỗi 30 ngày. Bản ghi này phục vụ chẩn đoán và kiểm thử hồi quy. Không đưa lại vào mẫu xác nhận.

## Kết luận đối với ca đã kiểm

[Biên bản máy đọc](check.json) ghi đúng một lỗi `invalid termination` ở bản cũ. Phép so sánh trong [audit.py](../../studies/coordination/audit.py) dùng ngưỡng lớn hơn giữa 10⁻⁷ tuyệt đối và 10⁻¹¹ tương đối. Ở mức dự báo này, ngưỡng tuyệt đối chi phối. Trạng thái kết thúc thành công của bộ giải chưa đủ để qua bước đó.

| Chỉ tiêu | Bản cũ | Sau khi đặt thêm `mip_abs_gap=0.0` |
|---|---:|---:|
| Dự báo từ chính sách đã chọn | 1492,021182277472 | 1492,021182277472 |
| Cận do bộ giải nguyên báo | 1492,0211829787934 | 1492,021182277472 |
| Chênh so với dự báo | 7,013213689788245 × 10⁻⁷ | 0 |
| Kết quả kiểm bằng cùng quy tắc | Từ chối | Đạt cho ca này |

Giữ nguyên cả mã băm đầu vào, mã băm đối chứng, từng quyết định và từng chỉ tiêu chấm. Khi thay riêng cận mới bằng cận cũ, phép kiểm tiếp tục từ chối. Cận trên từ giá đối ngẫu vẫn cách dự báo 0,03426400185117018. Cột `absolute_gap` đo khoảng cách đến cận đối ngẫu này, khác với khoảng cách giữa cận do bộ giải nguyên báo và dự báo.

## Phép đối chiếu không gọi bộ giải

[exact.py](exact.py) dùng bản chụp thị trường với đúng bốn chuyên viên, mỗi vùng một người. Mỗi đề xuất dùng phí, dự báo và khoản giữ chỗ sau phép tính nhị phân 64 bit ban đầu. Từ đó quy về một mẫu số chung lũy thừa của hai. Tất cả phép cộng, nhân, so thứ tự và cắt nhánh sau bước này đều bằng số nguyên. Để bao cả sai số khi kiểm sổ ở trần 1.650, phép tìm cận nới trần thêm 1,001 × 10⁻⁸. Phương án được đối chiếu phải thỏa cả trần ban đầu.

Với mỗi khách, có thể bỏ qua hoặc chọn một đề xuất. Lấy dự báo trừ các khoản quy đổi từ giá không âm của ngân sách, kênh và suất chuyên môn. Gọi phần còn lại là giá trị điều chỉnh. Cộng các giá trị điều chỉnh lớn nhất theo khách, giá trị trần ngân sách và kênh, cùng giá trị suất chuyên môn lớn nhất của từng nhân viên để được cận trên U. Thành phần cuối được tính theo từng phút bằng quy hoạch động. Vì từng lượng dùng không vượt trần, với mọi phương án khả thi, U trừ dự báo luôn lớn hơn hoặc bằng tổng phần hụt giá trị điều chỉnh của các khách so với mức lớn nhất riêng.

Gọi F là dự báo của phương án đã có. Khi tìm đối thủ đạt ít nhất F, tổng hụt nói trên phải không vượt U − F. Cận này loại các lựa chọn không thể cải thiện. Trong 656 khách có lựa chọn, 593 khách còn một lựa chọn và 63 khách còn nhiều lựa chọn. Với cùng số lượt từng kênh và số phút từng người, có thể loại phương án tốn hơn mà dự báo không cao hơn. Mọi cách hoàn tất của nó đều có thể ghép với phương án ít tốn hơn. Phép duyệt xét 797.853 lượt chuyển và lưu nhiều nhất 92.597 trạng thái. Mức cải thiện lớn nhất bằng đúng 0 trên thang số nguyên.

Kết quả xác nhận dự báo cao nhất trong danh mục đề xuất đã chụp theo các quy ước trên. Không chứng minh tính tối ưu của khâu tạo đề xuất, mức thu thực hiện, các hạt khác hoặc một thị trường có nhiều chuyên viên mỗi vùng. Đối chiếu lựa chọn của thuật toán kiểm bằng vét cạn trên 20 thị trường nhỏ tự tạo, cả khi bắt đầu từ phương án rỗng và khi đã biết nghiệm tốt nhất.

## Điều kiện đề nghị trước khi nhận vòng thay thế

- Lưu dấu bản ghi và lý do dừng. Không sửa cận bằng cách chép dự báo đè lên cận. Giữ nguyên quy tắc hậu kiểm, phân biệt hết thời gian với kết thúc có chứng nhận. Dung sai chặt hơn có thể tăng thời gian tìm kiếm hoặc số lượt hết giờ. Cần báo số lượt hết giờ và dự phòng khi tổng kết.
- Cam kết lại cả 100 hạt liên thông trước khi chấm. Hạt mới phải rời toàn bộ 600 hạt ban đầu. Giữ đúng thứ tự mảng hạt của năm nhóm còn lại. Ghi rõ lý do dùng lại năm nhóm và lưu lịch sử khóa mã. Tập đã rút chỉ dùng chẩn đoán. Không trộn một phần vòng đầu vào nhóm thay thế.
- Chạy [kiểm ghép cặp](../paired/README.md) trên bộ bằng chứng cuối để kiểm cả hai kế hoạch, đúng nguồn và đủ cặp khi tính lại hiệu ứng dịch chuyển cùng Holm. Các mã băm trên đĩa không tự chứng minh thời điểm cam kết. Cần lưu nhật ký thứ tự thao tác. Nếu phát sinh lỗi mới, giữ dấu lỗi và đánh giá ảnh hưởng trước khi chấm lại.

## Tái hiện

Tại gốc kho, lệnh đầu dùng riêng [bản ghi bị loại](../../evidence/round1/repro87.json) có mã SHA-256 đã ghim trong [verify.py](verify.py). Lệnh thứ hai chỉ dùng dữ liệu tự tạo.

```powershell
.venv/Scripts/python.exe -B -m quality.review87.verify
.venv/Scripts/python.exe -B -m pytest quality/review87/test_exact.py tests/test_independent_pairs.py -q -p no:cacheprovider
```

Đã chạy hai lệnh trên và so JSON thu được với [check.json](check.json). Bộ thử có 21 ca kiểm số nguyên và 51 ca kiểm ghép cặp. Chưa mở kết quả của các cặp xác nhận còn lại.
