# Bộ lập lịch v0–v3 · Đối chiếu trên cùng đề

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

[Bảng 63 đề](comparison.csv) · [Tổng hợp](summary.json) · [Phụ thuộc và kiểm CI](CI.md) · [Hợp đồng đầu ra](../../dispatch/CONTRACT.md)

**Giữ v0 làm mặc định của sản phẩm hiện tại.** Trên 30 đề chiến dịch từ bộ sinh, v3 hòa v2 cả 30 lần và mất nhiều thời gian hơn ở từng đề trong lần đo gốc. Khi so với v0, v3 chỉ tăng 1 đồng dự báo ở hai đề, đều đã được v2 cải thiện. Lợi ích của v3 tập trung ở các cấu trúc nhân tạo có thể tách nhóm tài nguyên. Các kiểm tra dưới đây giúp phân biệt chất lượng điểm dự báo, độ chặt của cận và chi phí tìm lịch.

## Cùng dữ liệu, cùng quyền lựa chọn

Dùng nguyên thứ tự của [phép đo v3](../../research/portfolio_components/development.json). Mỗi dòng [comparison.csv](comparison.csv) là một đề, đơn vị điểm **đồng dự báo ròng trong kỳ 30 ngày**. Khoản giữ chỗ được dùng để kiểm giới hạn quỹ. Chi phí đã có trong giá trị ròng nên không trừ lại. Trừ một lần phí hủy, đổi đề xuất hoặc đổi người theo thứ tự ưu tiên của hợp đồng. Khách vừa rút đồng ý không được chọn và không chịu phí hủy.

Khi xem CSV trong bảng tính, chọn mã hóa UTF-8, dấu phẩy ngăn cột và dấu chấm thập phân ở các cột giây. Trường `source_row` đánh từ 1 trong mảng `rows` của tệp v3. Trường `seed` trống ở những ca dựng tay không có hạt. Dùng `problem_sha256` để ghép đề.

Bảng cho biết số lịch **đạt mức tối ưu đã biết sau tất cả phép kiểm**, tách riêng số có chứng minh ngay trong hồ sơ v3. Đây là hai tiêu chí khác nhau.

| Đề | Số đề | v0 đạt | v1 đạt | v2 đạt | v3 đạt | v3 tự chứng minh hoặc kế thừa | Còn mở lúc đo v3 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Chiến dịch từ bộ sinh | 30 | 26 | 28 | 28 | 28 | 24 | 6 |
| Cấu trúc nhân tạo | 33 | 11 | 10 | 12 | 33 | 23 | 10 |

- **Chiến dịch.** Cùng năm hạt phát triển 7501–7505 tại 80, 1.000 và 10.000 khách. Mỗi tổ hợp có đề đầu và đề sau biến động kết hợp. Lịch trước biến động luôn do v0 tạo. Sau biến động, giữ 80% quỹ làm tròn xuống, vắng một người và chặn phần nguyên 6% số khách. Các dòng liên quan qua hạt và lịch cũ. Không suy ra tần suất thực tế từ 30 đề.
- **Nhân tạo.** Có 13 ca hồi quy và liên kết, 5 ca chia vùng, 5 ca dùng chung nguồn lực và 10 ca quỹ lẻ. V3 hơn v2 ở 21 đề, hòa 12. Đây là các ca được dựng để gây khó, tách khỏi phân bố chiến dịch.
- **Thời gian.** Lượt đo gốc trên 30 đề chiến dịch ghi v0 34,136 giây, v2 45,574 giây, v3 70,404 giây. Trên 33 đề nhân tạo, các tổng lần lượt là 1,263, 6,911 và 18,344 giây. Các cột `seconds_v0`, `seconds_v2`, `seconds_v3` là thời gian lập lịch đã đo của từng phương pháp. Không cộng thời gian v2 lần nữa vào v3 vì v3 đã gọi v2 bên trong. Không tính thời gian kiểm ngoài, sinh đề hoặc hậu kiểm. Không có thời gian v1 riêng trên cùng 63 đề.

## Lấy lại v1 mà không trộn hạt

[Đợt v1](../../research/scheduling/README.md) dùng hạt chiến dịch 7101–7105. [Đợt v2 sau sửa cô lập](../../research/portfolio_solver/README.md) dùng 7201–7205. [Đợt v3](../../research/portfolio_components/README.md) dùng 7501–7505 và chỉ ghi trực tiếp ba phương pháp v0, v2 và v3. Không ghép dòng theo thứ tự hạt hoặc kích thước.

Mỗi lời gọi v2 chế độ `guard` có lưu phương án v1 trong `record["solutions"]["v1"]`. Bảng v3 đã lưu dấu SHA-256 của toàn bộ hồ sơ v2, gồm phương án này. [recover.py](recover.py) dựng lại đúng đề, chạy v2 với `strict=True`, đối chiếu cả ba dấu của đề, lịch v2 và hồ sơ v2. Sau khi kiểm hồ sơ, chương trình lấy v1 ra và chấm lại bằng [sổ riêng](../components_review/market.py). Tất cả 63 hồ sơ đều khớp. [Tệp v1 khôi phục](recovered_v1.json) chứa kết quả theo dấu đầu vào. Các cận phụ dùng trong v2 có hạn mức tính khác v1 độc lập nên chỉ ghi cận công khai cho v1.

Một ví dụ cho thấy chỉ đếm số lịch đạt tối ưu có thể che mất khác biệt. Ở đề 10.000 khách đầu kỳ, hạt 7504, v1 đạt 16.620.571, thấp hơn v0 đúng 1 đồng. V2 và v3 giữ được 16.620.572. Kiểm sau tìm mức 16.620.574. Số lần đạt tối ưu của ba phiên bản sau cùng bằng nhau ở nhóm chiến dịch nhưng điểm từng lịch không hoàn toàn trùng nhau.

## Cận trên, tối ưu và khoảng còn mở

- `ceiling_v*` là cận giá theo hợp đồng. `status_v*` chỉ nhận `BOUND_MET` khi điểm bằng cận công khai hoặc `FEASIBLE` khi còn khoảng cách. Tất cả các lịch trong bảng đều mang nhãn `FEASIBLE`.
- `upper_v2`, `upper_v3` là cận tốt nhất trong hồ sơ tương ứng lúc lập lịch. `proof_v3` ghi `portfolio` khi dùng được cận của v2, `separation` khi bước bổ sung bác được khả năng tăng thêm 1 đồng và `open` khi vẫn có khoảng cách. `upper_gap_v3 = upper_v3 − score_v3` là giới hạn trên của cải thiện còn có thể đạt.
- `exact_score` là mức tối ưu đã xác định sau kiểm. `loss_v3 = exact_score − score_v3` là số điểm lịch v3 thực sự còn thiếu. Luôn kiểm `score_v3 ≤ exact_score ≤ upper_v3 ≤ ceiling_v3`. Cột `changed_clients` chỉ có số cho sáu đề đã tìm lại lịch. Ô trống nghĩa là không có phép so số khách thay đổi.
- `exact_source` chỉ nguồn của kết luận. `v3_bound` dùng cận phụ của các chiến dịch đã khép. `residual` dùng [chứng cứ sáu ca còn mở](../components_review/residual/README.md). `control` dùng bộ giải riêng của [28 ca có mốc đối chiếu](../components_review/controls.py). `mixed_tree` dùng [cây lập lại cho 5 ca chung nguồn lực](../components_review/evidence.json). Đối chiếu mức tối ưu không yêu cầu lịch trùng hệt khi có nhiều cách đạt cùng điểm.

**Hạch toán tiến độ.** Trong 63 đề, 0 chạm cận chuẩn, 47 được chứng minh bằng cận phụ trong hồ sơ v3, gồm 25 kế thừa và 22 do kiểm bổ sung. Còn 16 mở ở mốc ấy. Kiểm sau cho thấy 14 lịch đã tối ưu, 2 lịch có thể cải thiện. Phân hoạch là 0 + 47 + 14 + 2 = 63. Mức tối ưu hiện đã biết cho 63 đề, còn số lịch v3 đạt mức đó là 61. Không sửa ngược 16 nhãn `open` gốc.

Ví dụ ở 10.000 khách sau thay đổi, hạt 7502, điểm 14.611.131 và cận 14.611.137 cách nhau 6 đồng. Mức tối ưu đạt được là 14.611.133, chỉ cao hơn 2 đồng. Phải đổi 6 khách trong lịch minh chứng. Hạt 7504 đầu kỳ cũng tăng đúng 2 đồng nhưng đổi 7 khách. Chưa chứng minh số khách đổi là ít nhất. Với ca nhân tạo `phone`, v3 đạt 10.075.000, dưới cận công khai 10.100.001 nhưng bằng cận phụ. Trạng thái công khai vẫn đúng.

## Quy mô qua ba đợt

[Đối chiếu dấu đầu vào](sources.py) cho 30 + 51 + 63 = 144 dòng báo cáo tác giả. Hai ca nhân tạo `last_48` và `last_64` xuất hiện trong cả v2 và v3. Loại trùng theo dấu của **toàn đề** còn 142 đề khác nhau, gồm 90 đề chiến dịch và 52 đề nhân tạo. Bản v2 trước sửa, số đo của người kiểm, các thuật toán trên cùng đề, sáu lịch kiểm sau và 63 dòng khôi phục v1 đều không làm tăng số đề phân biệt. Bảng đối chiếu chung vẫn chỉ có 63 đề. Không tính lại các ca kiểm nhỏ vào quy mô này.

## Chạy lại

Từ gốc kho mã với Python 3.10, phép kiểm nhẹ chỉ dùng thư viện chuẩn và các mô-đun đọc báo cáo. Không cần trình giải.

```powershell
$py = '.venv/Scripts/python.exe'
$env:PYTHONUTF8 = '1'
& $py -B -S -m quality.scheduling_release --check
```

Lệnh này so [dấu tệp nguồn](inputs.json), hồ sơ v1 đã tái tạo, điểm, nhãn, cận, phạm vi và hai tệp kết quả sau chuẩn hóa xuống dòng LF. Đây là kiểm tính nhất quán tại mốc đã ghi. Không tái giải trong lệnh nhẹ. Để chạy lại công đoạn khôi phục và các phép kiểm riêng, dùng môi trường có thư viện theo tệp khóa.

```powershell
& $py -B -m quality.scheduling_release.recover
& $py -B -m pytest -q -p no:cacheprovider quality/scheduling_release
```

`--record` chỉ dùng trong bản sao chưa có đầu ra, từ chối ghi đè. Kiểm tra số và cây chứng nhận từ gốc theo [quy trình đầy đủ](CI.md). Không suy từ kết quả phát triển sang doanh thu, tỷ lệ liên hệ thực tế hay cam kết thời gian đáp ứng.

