# P02 · Kiểm chéo bài tự học về biểu phí

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Đối chiếu được 6.120 sổ tiền trên 102 đề.** Cả lựa chọn theo nhóm, từng khoản thu chi, giới hạn quỹ, giá trị tăng thêm và hai mục tiêu đều khớp. Đã nộp thử đủ 900 cặp quyết định đúng cấu trúc cho mỗi đề 42 và 0. Không phát hiện sai khác với quy tắc chấm đã nêu trong [đề P02](../../training/labs/p02/README.md).

Người đang tự học nên làm bài trước khi đọc tiếp. Dưới đây có đáp số. Mọi khoản tiền trong bảng và ví dụ đều bằng **đồng trên 12 tháng cho cả danh mục**, trừ khi ghi khác.

## Cách kiểm lại

Từ gốc kho, dùng Python 3.10 trở lên. Ba lệnh đầu chỉ cần thư viện chuẩn. Lệnh cuối chạy cùng bộ kiểm bằng pytest.

~~~sh
python -B -S -m quality.p02_education --check
python -B -S -m quality.p02_education --seed 42
python -B -S -m unittest quality.p02_education.test_p02_education
python -B -m pytest -q -p no:cacheprovider quality/p02_education
~~~

- `--check` tính lại toàn bộ và so với [evidence.json](evidence.json), kể cả dấu SHA-256 gộp từ mã đề và sổ tiền của từng hạt. Mã 0 khi khớp. Gặp chênh lệch thì dừng, không ghi đè bằng chứng.
- `--seed` xuất 30 biểu và sổ của cả hai kịch bản. Phạm vi của bộ kiểm này là 0 đến 100 và 2.147.483.647. Hạt 101 vẫn hợp lệ ở bài học gốc nhưng nằm ngoài tập kiểm ở đây.
- [Phép tính riêng](oracle.py) chỉ dùng thư viện chuẩn. Ghi trực tiếp các bậc A và C ghép được với từng bậc B, rồi xét cả trường hợp bỏ C. Có 8 biểu hai bậc, 21 biểu ba bậc và KEEP. So sánh ích lợi bằng phân số và phá hòa theo thứ tự đề bài. Đóng sổ cũ và mới từ số khách còn giữ từng dịch vụ, thu phí và chi phí theo nhóm. Đổi nghìn đồng sang đồng đúng một lần.
- [Phần đối chiếu](audit.py) lấy đề từ bộ sinh công khai, tính trước sổ riêng rồi mới so từng trường với [bộ chấm](../../training/labs/p02/grading.py). Kiểm cả tập ứng viên khả thi của [lời giải](../../training/labs/p02/answers/solution.py) và điểm từng phần khi nộp qua hàm `grade`. [Bộ thử](test_p02_education.py) phát hiện cả trường hợp sửa một dòng phí nhưng giữ nguyên tổng.
- Kết quả trên Windows, Python 3.10.7 một luồng, `--check` trả 0 và pytest qua 12/12. Phép đối chiếu không chạy mô hình P02 của báo cáo thực nghiệm và không đụng tới bất kỳ hạt xác nhận nào.

## Tránh nhầm điểm 79 với 80

Với mỗi biểu phải kiểm cả hai kịch bản. Hai lựa chọn nộp cùng lúc là hai phương án để so, không triển khai đồng thời. Trong 3.060 lượt biểu × đề, 2.544 lượt vừa quỹ. Các số đếm dưới đây là duyệt hết cặp biểu, không phải tỷ lệ học viên đạt.

| Đề | Biểu vừa quỹ | Cặp bị loại vì quỹ | Đạt trong 900 cặp | Đúng 79 | Đúng 80 | Đúng 100 |
|---|---:|---:|---:|---:|---:|---:|
| 42 | 28 | 116 | 32 | 2 | 4 | 1 |
| 0 | 24 | 324 | 23 | 3 | 2 | 1 |

Đề 42, nộp `A1+B3+C3` cho cơ sở và `A3+B2+C2` cho mức thấp nhất. Giá trị đạt lần lượt là 119.587.800 và 54.175.000. Điểm chưa lấy phần nguyên là 40 × 119.587.800 / 193.351.800 ≈ 24,73994 và 60 × 54.175.000 / 58.783.000 ≈ 55,29660. Cộng hai số thô ra 80,03654. Quy tắc lấy phần nguyên **riêng từng phần** nên chỉ được **24 + 55 = 79**. Nếu đổi riêng biểu cơ sở thành `A1+B1+C2` thì đạt 25 + 55 = 80.

Một bẫy khác là `A3+B2+C1`. Mức thấp nhất đạt 66.845.080, cao hơn mức tốt nhất hợp lệ. Chi quỹ cơ sở là 56.773.800 nhưng kịch bản xấu cần 83.177.720. Vượt trần 78 triệu ở một kịch bản khiến **cả bài nhận 0**, ngay cả khi biểu còn lại tối ưu. Vì vậy số cặp bị loại ở đề 42 đúng bằng 900 − 28² = 116.

## Từ 90 ngày đã biết đến hai sổ 12 tháng

- Ba quãng đều dài 30 ngày, nên bình quân 90 ngày của A là 10.000 nghìn đồng, vừa đủ miễn A1. B chỉ đạt 29.999 / 3 nghìn đồng. Làm tròn B hoặc chỉ dùng tháng cuối sẽ miễn nhầm. Giữ nguyên quyền miễn suốt năm.
- KEEP vẫn tạo 73.584.000 đồng từ danh mục hiện hữu ở đề 42. Giá trị **tăng thêm** bằng 0, chi quỹ bằng 0. Nhóm I không đủ điều kiện. H giữ dịch vụ lẻ khi hòa với bỏ hẳn. Trong biểu mở, 481 người đủ điều kiện đều phát sinh tiền mời một lần, kể cả khi họ không đổi gói.
- Với `A3+B3+C3` ở cơ sở, 288 người đổi gói. Mất phí OLD của 85 người và phí SINGLE của 155 người, còn 48 người trước đó không trả phí. Phần mất OLD đã nằm trong tổng phí mất. Chi vận hành cũ tiết kiệm được phải cộng lại.

| Khoản đối chiếu | Đồng |
|---|---:|
| Phí thực thu sau miễn | +183.408.000 |
| Thu từ sử dụng | +134.940.000 |
| Phí cũ mất đi, gồm 30.600.000 của OLD | −47.340.000 |
| Vận hành cũ tiết kiệm | +11.700.000 |
| Vận hành theo người dùng gói mới | −37.104.000 |
| Quyền lợi tiêu dùng | −43.729.200 |
| Cố định cả ba gói | −7.080.000 |
| Tiếp cận | −1.443.000 |
| **Tăng thêm** | **+193.351.800** |

Kiểm lại bằng 266.935.800 sau mở trừ 73.584.000 trước mở. Khoản miễn 55.224.000 đã được loại trước khi ghi thực thu. Quỹ 52.252.200 gồm đúng ba khoản cuối trước hàng tổng. Không trừ cả quỹ thêm lần nữa. Vận hành theo người dùng đã ghi chi nhưng không tính vào hạn mức này.

## Vì sao đổi C3 thành C2 tăng mức thấp nhất?

Giữ A3 và B3. Ở cơ sở, F, J và K cùng có 42 + 68 + 57 người trả phí bậc C, G được miễn cả hai biểu. Hạ phí 8.000 đồng làm lãi giảm 167 × 8.000 × 12 = **16.032.000**.

Khi bất lợi, J đã về dịch vụ lẻ với cả hai biểu. Nhóm K so ích lợi 7 của dịch vụ lẻ với 96 − 1,25 × 76 = 1 của C3 hoặc 96 − 1,25 × 68 = 11 của C2. Chuyển sang C2 thu hút thêm 57 người. Mỗi người đóng góp 68 + 33 × 70% − 12 − 30 × 87% = 53 nghìn đồng/tháng, hơn dịch vụ lẻ 47 nghìn. Nhóm F vẫn trả phí nên mất 8 nghìn/người/tháng. Chênh lệch bằng (57 × 47.000 − 42 × 8.000) × 12 = **28.116.000**. Mức thấp nhất tăng từ 30.667.000 lên 58.783.000.

## Giới hạn của kết luận

Sáu thay đổi ở [bài mở rộng](../../training/labs/p02/answers/README.md) cũng khớp khi tính lại số biểu vừa quỹ và mức thấp nhất tối ưu. Riêng kịch bản chỉ còn 10% thu từ sử dụng, tăng độ nhạy phí 80 điểm phần trăm và tăng sử dụng quyền lợi 90 điểm phần trăm, `A3+B3+C3` mất 49.217.000 đồng. KEEP đạt mức thấp nhất tối ưu bằng 0. Đây là phép thay giả định ngoài đề chấm chính.

Bộ kiểm dùng chung đầu vào từ [domain.py](../../training/labs/p02/domain.py). Tính độc lập nằm ở lưới, lựa chọn, sổ và điểm. Kết quả không kiểm chứng quy luật sinh dữ liệu, hành vi thực, phân phối xác suất hay toàn bộ miền hạt. Hai bảng được chốt trước khi biết kịch bản. Không chọn lại theo kết quả đã quan sát và không cộng hai lợi ích với nhau.
