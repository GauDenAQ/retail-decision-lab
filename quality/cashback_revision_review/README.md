# RDL-85 · Kiểm chéo P06 sau sửa

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Tái lập được con số chính của [RDL-79](../../research/cashback_revision/README.md)** trên Windows Python 3.10.7 và 3.13.17. Không phát hiện sai lệch trọng yếu ở điểm, quỹ, mã phương án hoặc quyền nhìn tương lai trong tập đã giao. Có một lỗi chạy lệnh trực tiếp trong môi trường Python 3.13 đóng gói cũ, nêu ở cuối. Giới hạn kết luận ở 30 hạt phát triển 5101–5130, 1.000 thẻ mỗi hạt, bốn bối cảnh. Chưa xác nhận ngoài mẫu hoặc nghiệm thu bản đóng gói.

## Đọc đúng con số chính

Mỗi hạt lấy lãi sau quyết toán trừ lịch phẳng hiệu chỉnh trong reversal. Sắp riêng từng phương pháp theo hiệu tăng dần.

| Lịch | Ba hạt thấp nhất, theo thứ tự | Ba hiệu, đồng | Trung bình, đồng |
|---|---|---|---:|
| legacy | 5107, 5129, 5110 | −17.668.437, −16.578.277, −15.190.165 | −16.478.959,67 |
| candidate | 5113, 5117, 5122 | −561.148, −518.702, −413.894 | −497.914,67 |

Chênh hai trung bình là **+15.981.045 đồng**. Không có hạt chung giữa hai bộ ba. Đây là cải thiện phần đuôi tương đối theo [giao thức](../../research/cashback_revision/PROTOCOL.md). Tính trên cả 30 hạt, candidate vẫn thua phẳng ở 26 hạt, hòa 3 và thắng 1 khi đảo chiều. Trên base, hạt 5125 lỗ 21.026.888 đồng. Nếu mục tiêu là tránh lỗ tuyệt đối thì chỉ tiêu này chưa đủ.

## Phép kiểm mới

- [Sổ giao dịch](cashflow.py) chỉ lấy bộ sinh dân số chung và thứ tự luồng ngẫu nhiên. Dựng lại đầu vào, quét lưới P06 một kỳ, xác nhận phẳng hiệu chỉnh cũng là tối ưu V1 ở cả 30 hạt. Đếm chuyển ví bằng điều kiện mua từng hóa đơn trong tám vị trí. Tính hiệu lực trước và sau hủy riêng, không dùng tiền thu hồi để tăng quỹ. So khớp từng trường của 120 bản ghi, 1.080 sổ và năm mốc hạch toán. Ví dụ 5109 shift, thu hồi cuối là +1.971.970 đồng nhưng bút toán cuối −690.272 đồng. Dùng nhầm sẽ nâng lãi 2.662.242 đồng.
- [Kiểm cây](branching.py) dùng phân số cho dãy đảo chữ số, cộng trực tiếp 81 đường trạng thái và 27 lịch sử tín hiệu hữu ích. Kiểm lại bốn mức rào kể cả không rào, toàn bộ 40 nút mỗi cây, cả lịch tĩnh và Bayes toàn quỹ bằng tối ưu hai khối có chuyển quỹ. Tính các tử số nguyên cho bảy cơ chế tín hiệu và chuyển trạng thái. Mẫu số 640.000.000.000. Đường con dùng chung nhiễu thẻ trong từng hạt.
- [Kiểm hồi quy](test_rdl85.py) ghim dấu nguồn và bằng chứng, so năm lịch kế thừa với kho gốc, tính lại các bảng và phụ lục, thử đổi nhánh chưa đi kèm băm lại, đảo một đồng giữa hai kỳ, bỏ mốc cuối và thay tín hiệu cuối. Kế hoạch chỉ nhận đúng đầu vào công khai trước khi mở đường chấm. Tín hiệu thứ tư thay đổi không ảnh hưởng bất kỳ quyết định hay khoản tiền nào.
- Cách tính số thực cũ hụt một đơn vị ở 18/52.000 tọa độ, đều thuộc cơ số 5. Giải lại đối chứng legacy và static bằng cả hai cách không đổi nút nào trên mẫu này. Ca hai thẻ mỗi thẻ có hai hóa đơn chuyển ví 401 đồng và một lần hủy muộn. Mỗi thẻ bị đảo 1 đồng, thực thu lại 0 đồng. Làm tròn sau cộng nhóm sẽ thu thừa 1 đồng. Cả sổ độc lập và sổ gốc đều trả lãi −2.070 đồng.

## Ba phép thử độ nhạy sau khi xem kết quả

1. **Cận dự báo có thể vỡ khi chấm.** Giữ nguyên hồ sơ 5101, độ nhạy, nhiễu từng kỳ, hủy và cây đã chốt. Tự đặt hệ số cầu ẩn của mọi thẻ bằng 0,30, đúng đáy của bộ sinh. Chọn bốn kỳ trạng thái mạnh và ba tín hiệu đầu đều báo yếu. Đây là ca biên tất định, không phải một quan sát bổ sung. Candidate dùng ngưỡng 1 triệu cả bốn kỳ, tỷ lệ 25 điểm cơ bản, trần 35.000. Lãi 6.851.123 đồng so với phẳng 9.164.225 đồng. Mức hụt **2.313.102 đồng** vượt 2B, vẫn đủ quỹ. Cả hai sổ đều cho kết quả này. Không mâu thuẫn với chứng minh vốn chỉ áp dụng cho bảng đại diện. Thống kê cực trị có điều kiện giữ nhiễu cũ nên không bao phủ ca này.
2. **Cách gán điểm đại diện có ảnh hưởng.** [Bảng dự báo](../../research/cashback_revision/policy.py) ghép thẻ theo vị trí. Tương quan giữa hai dãy tọa độ chi theo cơ số 2, cách nhau 2.000 vị trí, xấp xỉ 0,9931. Đảo thứ tự gán hồ sơ cho các điểm, giữ nguyên dân số và ghép lại đúng nhiễu khi chấm. Cây candidate đổi ở 17/30 hạt, tổng 24/1.200 nút, kể cả 6 quyết định mở đầu. Điểm đổi ở 7 hạt base, 7 shift, 7 reversal, 8 iid. Ba hiệu thấp nhất khi đảo chiều đổi trung bình từ −497.915 thành −455.788 đồng. Đây là sai khác của phép xấp xỉ theo thứ tự hồ sơ. Chưa tách riêng tác động của tương quan với tác động của cách ghép.
3. **Đối chứng đơn giản bổ sung.** Mở với ngưỡng 1 triệu. Các kỳ sau đặt ngưỡng 0 nếu tín hiệu vừa qua mạnh, còn lại giữ ngưỡng 1 triệu. Mọi kỳ cùng tỷ lệ 25 điểm và trần 35.000, dùng đúng quỹ và cùng quyền quan sát. Đây là phép thử hậu kiểm về giá trị của lịch sử dài hơn. Không ép luật này qua phép lọc đại diện của candidate. Hiệu trung bình candidate trừ luật đơn giản, đồng mỗi nhóm, như sau.

| Bối cảnh | Hiệu | Thắng / hòa / thua |
|---|---:|---:|
| base | −15.219,30 | 3 / 22 / 5 |
| shift | −23.347,80 | 2 / 22 / 6 |
| reversal | −8.254,73 | 4 / 22 / 4 |
| iid | +918,07 | 3 / 22 / 5 |

Không chọn lại tham số hoặc lịch sau các phép thử này. Chưa có bằng chứng độc lập để quy toàn bộ lợi thế so với legacy cho việc dùng lịch sử dài.

## Tái kiểm từ gốc kho

```powershell
$env:PYTHONUTF8 = $env:PYTHONDONTWRITEBYTECODE = "1"
$env:OPENBLAS_NUM_THREADS = $env:OMP_NUM_THREADS = $env:MKL_NUM_THREADS = $env:NUMEXPR_NUM_THREADS = "1"
& '.venv/Scripts/python.exe' -B -m pytest -q -p no:cacheprovider --tb=short research/cashback_revision
& '.venv/Scripts/python.exe' -B -m pytest -q -p no:cacheprovider --tb=short quality/cashback_revision_review
$exe = '.cache/Win Desk 00/.local/win313/python.exe'
& $exe -B -m pytest -q -p no:cacheprovider --tb=short research/cashback_revision
& $exe -B quality/cashback_revision_review/local_check.py verify
& $exe -B quality/cashback_revision_review/local_check.py extra
& $exe -B quality/cashback_revision_review/local_check.py test
```

| Windows | Kiểm gốc | Kiểm chéo |
|---|---|---|
| Python 3.10.7 trong .venv | 39/39, mã 0 | 11/11, mã 0 |
| Python 3.13.17 đóng gói | 38/39, mã 1 khi gọi trực tiếp | 11/11, mã 0 qua trình chạy cục bộ |

[Ca gốc bị lỗi](../../research/cashback_revision/test_cashback_revision.py#L37) mở tiến trình con với `-m research.cashback_revision.cli`. Python 3.13 đóng gói có `sys.flags.isolated = 1` và `python313._pth` trỏ tới gốc Win Desk cũ. Chạy trực tiếp cùng lệnh con tái hiện `ModuleNotFoundError`. [Trình chạy cục bộ](local_check.py) đặt gốc kho hiện tại và src vào đầu đường tìm mô đun chỉ cho tiến trình kiểm. Hai lệnh verify và extra đều trả 0. Tùy chọn sample phát lại hạt 5107 reversal, được kiểm nguyên hồ sơ trong bộ 11 ca. Không sửa bộ đóng gói hoặc bỏ qua lỗi lệnh gốc. Phần Linux để Leader kiểm riêng.

