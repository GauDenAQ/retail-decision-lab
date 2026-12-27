# Đọc ngược báo cáo lập lịch P01

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Tình huống phỏng vấn.** Người nghe thấy tiết kiệm 74,766 giây ở bước chứng nhận và đề nghị mặc định bật bước kiểm nhanh. Hãy tách các lịch theo tình trạng của phương pháp chuẩn, kiểm rõ thời điểm chọn nhóm rồi mới trả lời. Cũng cần hỏi họ quan tâm thời gian lập lịch, thời gian chứng minh hay toàn bộ lệnh.

[Word](../../reports/scheduling/word/Scheduling_Review.docx) · [PowerPoint](../../reports/scheduling/slides/Scheduling_Brief.pptx) · [Hợp đồng điểm](../../dispatch/CONTRACT.md)

## Kiểm tại thư mục gốc

```powershell
python -B -S -X utf8 -m quality.scheduling_claims --check
python -B -X utf8 -m quality.scheduling_claims --check --rebuild-six
python -B -X utf8 -m pytest -q -p no:cacheprovider quality/scheduling_claims
```

Lệnh đầu dùng thư viện chuẩn Python 3.10 trở lên. Lệnh thứ hai cần môi trường dự án theo [requirements.lock](../../requirements.lock). Nó dựng lại đầu vào cho sáu lịch v3 còn hở cận của nhóm chiến dịch bằng bộ sinh đề xuất `dispatch.market.eligible`, dùng lịch đầu kỳ đã lưu, kiểm dấu đề, tính lại ràng buộc, điểm và đếm khách thay đổi. Cả hai lệnh chỉ đọc, xuất JSON và trả mã 0 nếu khớp. Số giây dạng thập phân được in dưới dạng chuỗi để giữ độ chính xác. Không giải lại toàn bộ 63 đề.

Đã chạy trên Windows, Python 3.10.7, môi trường kiểm riêng, một luồng tính toán. Cả hai lệnh trả 0. Có 23 kiểm thử đạt, gồm sai dấu lịch, tráo mẫu số, sửa thời gian, cận, ghi chú, dữ liệu biểu đồ hay ô bảng tính trong bộ nhớ. Không sửa tệp Office.

## 1. Áp đúng mẫu số cho từng câu hỏi

[measure.py](measure.py) đọc [hồ sơ v3 gốc](../../research/portfolio_components/development.json), ghép [v1 khôi phục](../scheduling_release/recovered_v1.json) theo dấu đề và hồ sơ v2 rồi kiểm từng dòng [CSV](../scheduling_release/comparison.csv). Mức tốt nhất lấy từ chứng thư đã khép, đáp án đề dựng, [kiểm tra cấu trúc](../components_review/evidence.json) hoặc [hậu kiểm sáu lịch](../components_review/residual/certificates.json). Sau đó mới so [bảng tổng hợp](../scheduling_release/summary.json).

| Nhóm | v0 đạt tối ưu | v1 | v2 | v3 | v3 có chứng minh ngay | Còn hở khi đo |
|---|---:|---:|---:|---:|---:|---:|
| 30 đề chiến dịch | 26 | 28 | 28 | 28 | 24 | 6 |
| 33 đề dựng tay | 11 | 10 | 12 | 33 | 23 | 10 |

- Năm hạt 7501–7505, ba cỡ và hai trạng thái tạo 30 đề liên quan nhau. V3 bằng điểm v2 và chậm hơn v2 ở từng đề. So với v0 chỉ có hai lần tăng 1 đồng đã đạt từ v2. Thời gian v3 bao gồm phần gọi v2. Không có lần đo riêng v1.
- Trên nhóm dựng tay, v3 hơn v2 ở 21 đề và hòa ở 12. Cả bốn cách đồng thời đạt tối ưu ở 10 dòng 44–53. Vì thế không thể gọi toàn bộ nhóm này là những ca phiên bản cũ thất bại hay suy ra tần suất thắng ngoài thực tế.
- Cả 63 lịch v3 mang nhãn `FEASIBLE` theo cận giá công khai. Cận bổ sung khép được 25 + 22 = 47 lịch ngay khi đo. Trong 16 lịch còn lại, 14 đã đạt tối ưu. Con số 61/63 dùng cả thông tin hậu kiểm. Không dùng nó như xác suất thành công.
- [residual.py](residual.py) kiểm dấu kế hoạch cũ và mới. Khi dựng lại, hạt 7502 sau biến động cho 14.611.131 → 14.611.133 đồng với 6 khách thay đổi. Hạt 7504 đầu kỳ cho 16.620.572 → 16.620.574 đồng với 7 khách thay đổi. Các con số 6 và 7 đếm trên hai cặp lịch cụ thể. Chưa tối thiểu hóa số thay đổi.

## 2. Vì sao tăng 0,155 giây mà tổng vẫn giảm?

Đọc [240 lượt đo](../../research/certificate_engine/followup/timings.json), ghép từng lịch v0 hoặc v3 theo cỡ, hạt, trạng thái, phiên bản và dấu lịch. Thời gian bằng `proof_s + verify_s` trên từng lượt, loại phần lập lịch. Đối chiếu [phân tích độ nhạy](../certificate_review/review.json) sau khi tính. Dấu dương của cột chênh nghĩa là tiết kiệm thời gian.

| Tầng | Chuẩn, giây | Kiểm giá trước, giây | Chuẩn trừ kiểm trước | Nhanh hơn |
|---|---:|---:|---:|---:|
| 4 lịch còn hở ở chuẩn | 77,2006810 | 2,2795188 | +74,9211622 | 4/4 |
| 56 lịch còn lại | 37,9237627 | 38,0792308 | −0,1554681 | 28/56 |
| Cả đợt | 115,1244437 | 40,3587496 | +74,7656941 | 32/60 |

Bốn lịch được xác định **sau khi xem kết quả**. Đó là v0 và v3 ở hai đề đầu kỳ 10.000 khách, hạt 7501 và 7503. Tất cả đều khép ngay khi kiểm giá. Trong 60 lịch, `screen30` khép 39 lịch ở bước kiểm nhanh, 21 lịch cần tìm trên cây gồm 15 lịch đã tối ưu và 6 lịch tăng điểm thuộc 4 đề. Chỉ 8/20 lịch cỡ lớn nhanh hơn. Tổng theo từng hạt còn tăng ở 7504 và 7505. Chưa đủ cơ sở cam kết tiết kiệm trên chiến dịch mới.

Lấy hiệu trước khi làm tròn thu được 74,766 giây. Trừ hai tổng hiển thị 115,124 và 40,359 cho 74,765 do mỗi số đã làm tròn. Biểu đồ Word trang 7 dùng mili giây nguyên cho hai tầng. Biểu đồ PowerPoint trang 6 dùng giây cho bốn lịch. Thời gian [toàn lệnh](../../scheduling_app/QA.md) trên trang 9 là phép đo khác.

## 3. Kiểm riêng hạt 13603

[examples.py](examples.py) dựng lại biến động từ [ba hồ sơ thực hành](../../scheduling_app/examples), đọc từng lựa chọn và cộng điểm bằng số nguyên đồng dự báo trong 30 ngày. Tiền giữ chỗ dùng kiểm quỹ, không trừ lại. Phí hủy, đổi đề xuất và chuyển người chỉ áp dụng một lần theo thứ tự ưu tiên. Ba hồ sơ nằm ngoài 63 đề trên.

- `combined` có 18 khách cũ, giữ 13, đổi 2, bỏ 3 khách bị chặn miễn phí và thêm 4. Tổng 19 khách dùng 105.546 đồng giữ chỗ. Điểm bằng 133.579 − 400 = 133.179 đồng. Nếu quỹ bằng 0, không còn đề xuất nào vừa quỹ. Phí hủy cho 15 khách còn quyền liên hệ khiến điểm bằng −9.000 đồng.
- `exchange` có 999 tin và một cuộc gọi. Duyệt mọi cặp tin trên cùng 1.000 mã cho điểm 10.075.000 đồng gồm cuộc gọi. Với 99% quỹ, cặp rẻ nhất vượt trần 1.010.000 đồng, còn 5.200.001 điểm. Với 99% lượt kênh, chỉ mất 1 đồng do suất gọi làm tròn xuống 0.
- `open` có 60 mã bị chặn, trong đó 24 từng có lịch. Mười lượt đổi và một lượt hủy chịu phí. Điểm bằng 1.403.554 − 10 × 200 − 600 = 1.400.954. Ở hạn 0 giây, cận 1.401.095 để hở 141 đồng, mã 3. [Hồ sơ bổ sung](../scheduling_cli_review/evidence.json) cùng dấu đề ở hạn mềm 5 giây cho cùng điểm, khép cận và trả mã 0. Mã 3 gốc vẫn giữ nguyên.

**Cách loại ngưỡng độc lập.** Đo giá theo phần triệu đồng. Với một khách, lấy điểm sau phí nhân một triệu rồi trừ tích giá và lượng tài nguyên dùng. Gọi mức lớn nhất của khách đó là M. Cộng các M với giá toàn bộ hạn mức được cận U. Với mỗi lịch, lấy U trừ một triệu lần điểm lịch sẽ được đúng tổng hai số không âm sau.

1. Tổng các chênh lệch giữa M và giá trị đã trừ giá tài nguyên của từng phương án chọn.
2. Giá của lượng tài nguyên chưa dùng.

Bỏ mọi giới hạn có giá bằng 0 chỉ mở rộng tập lịch. Xét ngưỡng T bằng điểm hiện có cộng một. Nếu một lựa chọn làm phần chênh vượt U − 10⁶T, loại ngay. Với các lựa chọn còn lại, cộng trước các khách chỉ còn một cách, rồi duyệt theo độ hiếm của tài nguyên. Ở cùng bước và cùng lượng tài nguyên đã dùng, giữ tổng chênh thấp nhất. Phần không thể dùng hết dù cộng nhu cầu tối đa của từng khách còn lại cũng phải tính vào chênh tối thiểu. Nếu hết trạng thái, ngay cả bài toán nới cũng không thể chạm T, nên lịch khả thi đã có là tối ưu. Nếu còn trạng thái, không được suy ngược rằng đã có lịch tốt hơn.

Hạt 13603 giữ 5 chiều có giá dương, nhiều nhất 46.823 trạng thái trong cách kiểm này. Không thể đạt 1.400.955 đồng. Phép [hậu kiểm gốc](../scheduling_cli_review/audit.py) giữ tài nguyên và xử lý trạng thái khác, cho đỉnh 41.752 và 778.309 lượt xét. Hai bộ đếm thuộc hai thuật toán. Cùng kết luận về điểm, không đổi chứng cứ lúc chạy.

## 4. Phạm vi đối chiếu

[office.py](office.py) lần theo quan hệ nội bộ trong DOCX, PPTX và bốn XLSX nhúng, so công thức vùng dữ liệu, nhãn, số lưu sẵn và ô nguồn. [claims.py](claims.py) đọc 8 bảng Word, 4 bảng PowerPoint, các tuyên bố chính trên 10 trang chiếu và ghi chú. Có thể đổi kiểu chữ, màu, vị trí, xuống dòng hoặc đóng gói lại. Đổi tên hàng, đơn vị, cách ghép bảng hay viết lại kết luận cần rà quy ước kiểm tương ứng.

Đây là kiểm chéo trong nhóm dự án. Các lệnh không mở Office, không đánh giá bố cục, không đo lại thời gian và không xác thực độc lập nguồn dữ liệu bên ngoài. Việc đếm 63 đáp án dựa một phần vào chứng thư và phép kiểm đã lưu. Lượt 5 giây dùng bản tóm tắt đã lưu và chứng minh điểm bằng phép loại ngưỡng khác, không chạy lại cây của lượt đó. Không có dữ liệu liên hệ thật hay xác nhận triển khai.
