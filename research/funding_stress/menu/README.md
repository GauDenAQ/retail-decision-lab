# Đối chứng mạnh hơn khi mở cả ba mức thưởng

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Phần này kiểm một nhược điểm của [thí nghiệm chính](../README.md). 20 điểm cơ bản cho hai bên tạo so sánh ngang sức nhưng thu hẹp quyền chọn của đối chứng P03 cũ. [Thiết kế bổ sung](SCOPE.md) được ghi sau khi đã xem kết quả 20 điểm. Mọi con số dưới đây là hậu nghiệm trên cùng 30 danh mục phát triển và cùng 256 đường cơ sở trong mỗi danh mục. Không gộp với thử nghiệm chính.

## Khi cùng được chọn 10, 20 hoặc 30 điểm cơ bản năm

Đơn vị chênh lệch là nghìn đồng trên toàn kỳ. Điểm sau khi mở nhãn dùng cùng lịch nhu cầu từng ngày. Khoảng t mô tả dùng danh mục làm đơn vị.

| Phương án trừ đối chứng | Bình quân | Khoảng t 95% | Thắng / hòa / thua |
|---|---:|---:|---:|
| Theo ngày đủ ba mức − gộp đủ ba mức | +2.719,65 | [1.783,10 đến 3.656,19] | 26 / 0 / 4 |
| Theo ngày đủ ba mức − theo ngày 20 | +3.775,84 | [2.524,78 đến 5.026,90] | 24 / 0 / 6 |
| Gộp đủ ba mức − gộp 20 | +3.472,34 | [1.561,56 đến 5.383,13] | 23 / 0 / 7 |
| Theo ngày 20 − gộp đủ ba mức | −1.056,19 | [−2.643,21 đến 530,82] | 10 / 0 / 20 |

Khi quyền chọn bị thu hẹp ở một bên như hàng cuối, hiệu số gộp cả ảnh hưởng của thời gian và mức thưởng. Bản gộp đủ ba mức chính là mô hình dự báo bền vững của P03 thích nghi. `bucket` và `dated` trong thư mục này chỉ phương án đủ ba mức. `bucket20` và `dated20` chỉ phương án cố định.

Mọi mục tiêu **dự báo** khi mở miền đều cao hơn hoặc bằng nghiệm 20 điểm trên cùng hàm. Cải thiện nhỏ nhất là 1.645,21 ở gộp và 395,95 ở theo ngày. Lúc mở nhãn thì cả hai đều có trường hợp thua chính phiên bản hạn chế của mình. Trong 30 lịch gộp có 227 lựa chọn nhóm ở 10 điểm, 61 ở 20 điểm. Với lịch theo ngày các con số tương ứng là 168 và 78. Không lịch được chọn nào dùng 30 điểm. Điều này không đủ để loại mức 30 khỏi một nghiên cứu khác.

## Xem toàn bộ đánh đổi

| Chỉ số bình quân cơ sở | Gộp đủ ba mức | Theo ngày đủ ba mức |
|---|---:|---:|
| Giá trị ròng, nghìn đồng | 48.448,20 | 51.167,85 |
| Chênh lệch do gộp thời gian trên chính lịch đó, nghìn đồng | 6.493,23 | 3.301,50 |
| Số lượt mời | 1.217,43 | 994,27 |
| Tỷ lệ đường có ngày vượt đệm | 93,61% | 92,99% |
| Đỉnh thiếu sau đệm, triệu đồng | 2.802,16 | 3.025,19 |
| Trung bình đuôi 10% đỉnh thiếu, triệu đồng | 4.723,22 | 5.103,66 |
| Số ngày thiếu sau đệm | 60,09 | 71,04 |

Xác suất có ít nhất một ngày vượt đệm thấp hơn 0,61 điểm phần trăm. Tuy vậy, trung bình đỉnh tăng 223,03 triệu đồng, đuôi tăng 380,43 triệu đồng và số ngày tăng 10,95. 20/30 danh mục có đỉnh cao hơn khi khớp ngày. Đừng thay cả ba đại lượng này bằng một biến nhị phân có thiếu hay không. [Phân tích phụ phí](../bridge/README.md) tính thêm phần còn thiếu trên từng ngày.

Hai phản ví dụ cho thấy hai chiều đánh đổi.

- Hạt 4501 tăng 4.238,16 nghìn đồng nhưng đỉnh thiếu sau đệm tăng từ 2.367,26 lên 3.527,07 triệu đồng.
- Hạt 4508 thua 5.199,96 nghìn đồng, mức thấp nhất trong lưới mở rộng. Đỉnh thiếu lại giảm từ 389,97 xuống 294,36 triệu đồng. Cùng hạt đó, tỷ lệ có ngày vượt đệm giảm từ 57,81% xuống 32,03% trong khi số ngày thiếu bình quân tăng từ 1,78 lên 3,67.

## Chứng cứ cho miền tối đa 10¹² lịch

Mỗi nhóm có chín cặp kỳ hạn và mức thưởng hoặc bỏ qua. Không duyệt thô một nghìn tỷ tổ hợp. [model.py](model.py) lập hai hàm mục tiêu cùng dạng. Mỗi cột j là một lựa chọn của một nhóm. Biến xⱼ bằng 0 hoặc 1. Đặt H là bốn mức dùng nguồn lực chia cho trần, X là tỷ lệ vốn so với nhu cầu mỗi trạng thái, Wᵣ là giá trị đủ nhu cầu theo đường biên hỗn hợp r. Trạng thái gộp gồm nút chuẩn và kỳ. Trạng thái chi tiết thêm các đoạn ngày có lượng vốn không đổi. Chi phí c gồm cả 25 điểm trên toàn bộ vốn-ngày. W đã cộng bù 25 điểm cho phần khớp.

```text
V(x) = minᵣ { Wᵣ · min(1, Xx) } − c · x
Hx ≤ 1, tổng x của mỗi nhóm ≤ 1.
```

Nới biến nguyên sang liên tục và đưa lượng khớp z ≤ Xx, z ≤ 1 cùng biến thu gộp y ≤ Wᵣ·z cho mọi r. Chương trình tuyến tính cung cấp **giá tham khảo**. Mọi chứng cứ được kiểm lại với lượng dùng nguyên theo 0,01 nghìn đồng.

**Tự dựng cận.** Chọn một phối hợp lồi các đường biên, gọi u là hàng giá bình quân, λ ≥ 0 là giá nguồn lực, 0 ≤ θ ≤ u là phần giá gắn với vốn. Ở mỗi trạng thái, u min(1,a) ≤ θa + (u−θ). Do λ·(1−Hx) ≥ 0 nên

```text
mⱼ = θ · Xⱼ − cⱼ − λ · Hⱼ
p_g = max(0, các mⱼ thuộc nhóm g)
U = Σ λ + Σ (u − θ) + Σ_g p_g.
```

Với lựa chọn j của nhóm g, mất ít nhất p_g − mⱼ so với U. Bỏ qua có m = 0. Vì vậy nếu tổng mức mất của phần đã chọn vượt U trừ giá trị nghiệm khả thi, nhánh không thể cải thiện. Có thể trừ thêm giá của phần nguồn lực chắc chắn còn thừa. Cận này hợp lệ với mọi bộ giá thỏa dấu và giới hạn, kể cả giá không tối ưu. Cận nới lỏng có thể lớn hơn điểm nguyên. Bằng chứng hoàn tất nhờ kiểm các lá còn lại.

- [proof.py](proof.py) tăng dần phạm vi xét quanh cận để tìm nghiệm khả thi tốt. Kiểm lại từ giá trị nộp, dùng dung sai 10⁻⁵ nghìn đồng và trần 60 triệu phép mở rộng. Quá ngân sách kiểm thì dừng.
- [review.py](review.py) tính lại hệ số cho từng cột bằng lịch đặc, cách chuẩn hóa Hermite khác và trần số nguyên dựng từ hồ sơ. Chia nhóm chẵn và lẻ thành hai nửa rồi xét tích Descartes sau khi lọc. Cách này không dùng phép cắt theo nguồn lực chắc chắn thừa. Đã đối chiếu cả 60 nghiệm với 1.092.232 lịch gộp và 40.518 lịch theo ngày cần chấm trực tiếp sau khi áp cận và ràng buộc. Đây là số lá còn lại. Tổng số lịch hợp lệ lớn hơn do các nhánh đã được loại bằng cận.
- [evaluate.py](evaluate.py) chấm cho cả bốn lịch bằng dòng tiền theo sự kiện. Dùng sổ gộp P03 cũ và ma trận người × ngày để trừ chênh lệch do khớp thời gian. Kiểm lại các số đã có của lịch 20 điểm.
- [test_menu.py](test_menu.py) kiểm đủ 10⁴ cách trên ví dụ bốn nhóm trước lọc giới hạn, thử cả giá tham khảo không tối ưu, giả mạo mức dự báo, đảo hệ số, nộp nghiệm trống và dừng khi hết ngân sách kiểm.

## Thực hành

Từ thư mục gốc sau khi đặt môi trường như [hướng dẫn](../README.md), chạy

```powershell
& $py -B -m research.funding_stress.menu.batch audit
& $py -B -m research.funding_stress.menu.batch check
```

`audit` đọc hệ số giá, lịch và mục tiêu từ [development.jsonl](development.jsonl), kiểm 60 mục tiêu rồi chấm lại. Không gọi `linprog` hay `solve`. `check` tự giải lại và so từng tệp. [summary.json](summary.json) lưu thống kê ghép cặp. Các chữ số sau dấu thập phân của chứng cứ giá có thể phụ thuộc phiên bản thư viện. Cận dùng số thực có dung sai. Chưa kiểm bằng số học hữu tỷ chính xác.

