# Bốn lịch làm thay đổi kết luận về tốc độ

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Kết luận kiểm chéo.** Cả 60 chứng nhận gốc đều phù hợp với đề và lịch nộp. Trong đó 56 hồ sơ chứng minh được điểm tốt nhất, 4 hồ sơ vẫn còn khoảng mở. Kiểm thêm trên chính những đề đã biết khép được cả bốn khoảng. Chưa có bằng chứng cho thấy kiểm trước sẽ tăng tốc trên đa số đề lớn mới.

[Bảng kiểm độc lập](review.json) · [Hợp đồng](../../dispatch/CONTRACT.md) · [Thuật toán gốc](../../research/certificate_engine/THEORY.md) · [Số đo gốc](../../research/certificate_engine/results.json) · [Phép thử bổ sung](../../research/certificate_engine/followup/timings.json)

## Cách đọc một chứng nhận

Giữ nguyên lịch nộp. Xác nhận đúng phiên bản đề, danh sách lựa chọn, chỉ số nhân viên, kỹ năng, vùng và ngân sách. Đọc `summary.before`, `after` rồi xem `actions` theo từng khách. Tiền phạt được tính so với lịch cũ của **đề**. Số khách bị tác động được tính so với **lịch nộp**. Những người vừa rút đồng ý không phát sinh phạt hủy.

[Ví dụ hai khách](../../research/certificate_engine/example/problem.json) có một suất gọi và một suất nhắn. Lịch nộp giá trị 4.800 đồng, chọn cuộc gọi cho khách 0. Đổi sang nhắn cho khách 0 và gọi khách 1 đạt 3.100 + 5.000 − 200 = 7.900 đồng. Khoản giữ chỗ 3.700 đồng chỉ dùng để kiểm ngân sách. [Chứng thư](../../research/certificate_engine/example/certificate.json) cho thấy cận theo giá công khai vẫn là 9.800 nhưng cận riêng đã hạ còn 7.900.

- Khi `best_score = upper`, điểm tốt nhất đã được chứng minh cho mô hình dự báo. Có thể tồn tại lịch khác hòa điểm.
- Khi `open_gap > 0`, chỉ báo khoảng từ `best_score` đến `upper`. Lệnh kiểm thoát 0 vẫn có thể gặp trường hợp này.
- Khi có đề xuất, xét riêng mức tăng và số thay đổi. Ở hạt 7504 ban đầu với 10.000 khách, phải sửa 10 dòng liên quan 7 khách trong phương án tìm được để tăng 2 đồng dự báo trong 30 ngày. Số thay đổi này chưa được chứng minh là ít nhất. Không có yêu cầu tự thi hành lịch.

## Phạm vi và kết quả chính

Năm hạt phát triển 7501–7505, ba cỡ 80, 1.000, 10.000 khách, hai trạng thái ban đầu và sau biến động tạo **30 đề ghép cặp**. Không coi đó là 30 hạt độc lập. Hai lịch v0 và v3 dùng chung đề. Khi biến động, cả hai cùng xuất phát từ lịch v0 ban đầu, giữ 80% ngân sách, mất một nhân viên và chặn 6% khách làm tròn xuống.

| Lịch nộp | Gốc tối ưu | Tìm được lịch hơn | Gốc chưa rõ | Chứng minh điểm tốt nhất |
|---|---:|---:|---:|---:|
| v0 | 24 | 4 | 2 | 28/30 |
| v3 | 26 | 2 | 2 | 28/30 |

Hai bên cùng điểm tốt nhất trên 30 đề. Chứng nhận chính gồm 56 cây và 4 bảng quy hoạch động. Kiểm độc lập đã dựng lại 72 nút, 2.368 mức giá cục bộ và 1.078 ràng buộc bổ sung về số cuộc gọi nguyên. Có đề đạt 163 chiều. Bảng nửa lớn nhất trong lần kiểm riêng có 262.305 trạng thái. Các bất đẳng thức theo tên từng cuộc gọi chưa xuất hiện trong mẫu chính, nên chúng được thử riêng trên ví dụ nhỏ.

Ở hai đề đầu kỳ 10.000 khách, mỗi đề có hai lịch chưa chốt được điểm tối ưu trong đợt chính.

| Hạt | Điểm khả thi | Cận trên chính | Cận trên sau kiểm thêm |
|---|---:|---:|---:|
| 7501 | 16.937.309 | 16.937.312 | 16.937.309 |
| 7503 | 16.577.435 | 16.577.437 | 16.577.435 |

Trong [kiểm thêm](../../research/certificate_engine/followup/after.json), vẫn áp đúng ngân sách và hạn ngạch kênh. Với từng hành động, trừ giá phút cho người được gán và cộng lại trần phút nhân giá một lần cho cả đề. Bỏ giới hạn tổng phút từng nhân viên chỉ làm miền rộng hơn. Kiểm độc lập cũng bác bỏ khả năng tăng thêm 1 đồng ngay trong miền rộng hơn ấy. Bằng chứng bổ sung không sửa kết quả 28/30.

## Đọc thời gian theo lịch ghép cặp

[Bốn chế độ hậu kiểm](../../research/certificate_engine/followup/PROTOCOL.md) dùng lại 60 lịch. Mỗi chế độ có 60 bản ghi, tổng cộng 240. Toàn bộ hồ sơ đã được kiểm từng đề, lịch, nhánh, khoản phạt, giá và kết quả. Bản `ordinary` lặp lại đúng 60 chứng nhận chính. Bốn chế độ được đo lại trong cùng tiến trình, chạy tuần tự theo thứ tự luân phiên. Chỉ cộng thời gian tạo và kiểm chứng thư, không gồm tạo lịch.

| Chế độ | Khép cận | Tìm lịch hơn | Cùng điểm tốt nhất với chuẩn | Tổng giây |
|---|---:|---:|---:|---:|
| ordinary | 56/60 | 6 | 60 | 115,124 |
| screen0 | 39/60 | 0 | 54 | 15,849 |
| screen1 | 53/60 | 2 | 56 | 30,631 |
| screen30 | 60/60 | 6 | 60 | 40,359 |

Ba chế độ `screen` cùng chứng minh được ngay 39 lịch nhờ bước kiểm trước. Con số cuối tên là thời gian mềm cho phần tìm kiếm tiếp theo khi chưa khép. Việc kiểm bổ sung được chọn sau khi biết đề khó.

| Nhóm lịch | Số lịch | ordinary, giây | screen30, giây | screen30 nhanh hơn |
|---|---:|---:|---:|---:|
| Tất cả | 60 | 115,124 | 40,359 | 32 |
| Bốn lịch còn mở ở chuẩn | 4 | 77,201 | 2,280 | 4 |
| Các lịch còn lại | 56 | 37,924 | 38,079 | 28 |
| Riêng cỡ 10.000 khách | 20 | 107,714 | 33,456 | 8 |

Tổng thời gian giảm 74,766 giây. Riêng bốn lịch mở đã tiết kiệm 74,921 giây. Trên 56 lịch còn lại, tổng tăng 0,155 giây. Ở quy mô lớn, trung vị theo cặp của thời gian chuẩn trừ `screen30` là −0,250 giây. Hàng cuối giao với các hàng trước. [Phân tích độ nhạy](metrics.py) tách theo từng hạt cho thấy tổng thời gian tăng ở 7504 và 7505. Phân nhóm theo kết quả đã biết chỉ giúp giải thích phép đo. Muốn chọn quy trình trước khi có lịch cần chốt tiêu chí và đo trên đề mới.


## Kiểm độc lập thế nào?

1. [Đọc đúng hồ sơ](panel.py). Cố định dấu SHA-256 của ba bảng và hai kho chứng nhận. Đọc từng dòng đã giới hạn kích thước, đối chiếu lịch nộp, phiên bản nguồn, hạt, cỡ, thứ tự và phép thay đổi. [Tái lập nguồn](recreate.py) còn dựng lại dữ liệu đầu kỳ từ `retail_lab.integrated.build` và chạy lại riêng v0, v3. Thử nghiệm này dùng đúng 5 hạt phát triển, không mở dữ liệu đánh giá khác.
2. [Lập sổ](contract.py). Liệt kê từng cặp đề xuất với người đủ điều kiện và lựa chọn bỏ qua. Tính phí theo khách bằng các tập rời nhau. Xét một hành động có điểm sau phạt g và lượng dùng u, giá không âm q, trần H. Lấy phần nguyên dưới của `(q·H + Σᵢ maxₐ(Dgᵢₐ − q·uᵢₐ))/D`. D bằng một triệu cho giá gốc và một tỷ cho giá cục bộ. Mọi phép tính cận dùng số nguyên.
3. [Dựng lại cột và ràng buộc](residual.py). Một lịch muốn đạt L + 1 phải có mức mất khi chọn hành động, cộng lãng phí tài nguyên theo giá, không vượt phần dư của cận so với L + 1. Giữ trường hợp bằng ngưỡng. Theo đúng cách đánh số của chứng thư khi rút gọn và phá hòa. Dùng quy hoạch động theo từng phút để tính lại trần trọng số cuộc gọi. Các hàng theo tên được thử bằng bài toán chọn hoặc bỏ từng cột.
4. [Kiểm nhánh và cận](proof.py). Với mỗi nhánh, bắt buộc xét đủ chọn và bỏ. Chỉ cột của cùng một khách được thay trong phép chia. Ở bước chiếu, so khớp các bộ tọa độ tường minh cùng điểm tốt nhất tương ứng, xét các nhóm còn đủ tài nguyên và tra phần tiền còn lại bằng tìm kiếm nhị phân. Cách kiểm này không nén tọa độ vào một số nguyên và không cần làm tròn theo ước chung. Cận của hai lịch cùng đề cũng phải giao nhau.
5. [Kiểm thử](test_review.py). Duyệt hết phương án của 180 bài tí hon, đối chiếu 250 phép chiếu bằng tích Descartes, thử các trần từ 0 đến 60 phút, số âm, thay đổi người, sửa phí, nhánh thiếu, giá sai chiều, lịch sai chủ, chứng thư giả khép cận và bảng đo sai. Các bài tí hon là ca kiểm kỹ thuật, không cộng vào 30 đề chính.

### Hai giới hạn của lệnh kiểm gốc

[Phép thử trên bản sao trong RAM](probe.py) đổi riêng trường `rows[0].staff` từ 4 thành 99 của bảng chính. Hàm `replay.check` vẫn nhận. Xóa riêng thứ tự `rows[0].order` trong bảng bổ sung cũng được `followup.study.check` nhận. Trong tệp thật, số nhân viên và thứ tự đều đúng. Hai thay đổi này không sửa đề hoặc chứng thư. Lệnh kiểm độc lập khóa dấu của từng bảng và kiểm lại hai trường ngay cả khi bỏ qua dấu. Các phép thử đối chiếu không thay đổi tệp gốc.

Bộ kiểm chỉ áp cho các kiểu chứng thư có trong hai kho đã xác định và ví dụ `forced`. Không kiểm phương pháp `halves` của nhóm thử thách khác. Bộ kiểm vẫn chia sẻ quy ước đánh số cột và tiêu chuẩn so sánh với bộ tạo chứng thư. Dấu tệp hỗ trợ đối chiếu khi người đọc có bản tham chiếu tin cậy. Không xác thực được danh tính người tạo, thời gian lịch sử hoặc chất lượng dự báo từ chứng thư toán học.

## Lệnh tái lập

Từ gốc kho, dùng Python đã cài [phụ thuộc dự án](../../requirements.lock). Hai lệnh đầu chỉ dùng thư viện chuẩn và không ghi tệp.

~~~sh
python -B -S -m quality.certificate_review --check
python -B -S -m quality.certificate_review --check --followup
python -B -m quality.certificate_review --check --followup --measure
python -B -m pytest quality/certificate_review -q -p no:cacheprovider
python -B -m quality.certificate_review.recreate
python -B -S -m quality.certificate_review.probe
~~~

Lệnh `recreate` tạo đầu vào và lịch trong bộ nhớ. Nó phụ thuộc phiên bản thư viện và cách phá hòa. Nếu hai lịch hòa nhưng khác dòng, lệnh báo khác bản lưu. Lệnh `probe` trả nhãn `accepted` khi lệnh gốc chấp nhận một thay đổi metadata đã nêu. Lệnh `--check` dừng nếu chứng cứ không khớp. Các lượt đo dưới đây dùng một bộ xử lý logic.


### Biên bản chạy tại chỗ

Windows, Python 3.10.7. NumPy 2.2.6 và SciPy 1.15.3 chỉ cần cho lượt dựng lại. Số đo trong tiến trình Python, đồng hồ tính từ sau khi nạp các mô-đun đầu vào và ghim tiến trình. Đỉnh bộ nhớ là của toàn tiến trình. Tốc độ phụ thuộc tải máy.

| Lệnh | Kết quả | Thời gian thực | CPU | Đỉnh bộ nhớ |
|---|---|---:|---:|---:|
| `--check`, chỉ thư viện chuẩn | Khớp 60 hồ sơ gốc trên bản sao tối thiểu | 15,41 s | 14,38 s | Không đo |
| `--check --followup`, chỉ thư viện chuẩn | Khớp toàn bộ trên bản sao tối thiểu | 45,49 s | 42,05 s | Không đo |
| `--check --followup --measure` | Khớp 60 hồ sơ gốc, 240 hồ sơ đo thêm, 4 khoảng kiểm bổ sung | 47,45 s | 43,23 s | 188,17 MiB |
| `recreate` | Khớp 15 đề đầu kỳ, 15 biến động và 30 lịch mỗi phương pháp | 93,65 s | 86,42 s | 175,44 MiB |

Kiểm thử đạt 47/47. Bản sao tối thiểu có 93 tệp, chuẩn hóa xuống dòng LF cho văn bản, giữ nguyên byte của hai kho nén. Hạn mức tự vệ của bộ kiểm riêng là 650.000 trạng thái trong một bảng nửa và 12 triệu lần tra ghép mỗi phép chiếu. Nếu vượt mức, phép kiểm dừng thay vì công nhận cận. Chỉ dùng các hồ sơ mô phỏng đã xác định trong [danh mục](panel.py).

