# RDL-82 · Kiểm tra độc lập bộ lập lịch

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Giữ bộ lập lịch gốc làm phương án đối chiếu.** Trên 30 đề phát triển, v1 nhanh hơn ở 28 đề và có điểm cao hơn ở 6 đề, bằng ở 23, thấp hơn ở 1. Tuy nhiên, một đề dựng riêng khiến v1 mất 4.874.999 đồng dự báo so với tối ưu. Khi bước kiểm phụ chưa chứng minh được tối ưu, nên giải thêm bằng v0 rồi lấy lịch khả thi có điểm cao hơn. Đây là đề xuất thử trong mô phỏng. Nghiên cứu chưa đo tác động khi thực thi.

[Quy ước](../../dispatch/CONTRACT.md) · [Thiết kế đo](../../research/scheduling/PROTOCOL.md) · [Bản gốc](../../research/scheduling/development.json) · [Lần đo độc lập](independent.json) · [Đối chứng nhỏ](small.json)

## Phản ví dụ có thể tính tay

Mọi khách có một lựa chọn gửi tin, không có cuộc gọi, không ai bị chặn hay có lịch cũ. Có 151 lượt kênh và quỹ 101 đồng. Số liệu cố tình đẩy tỷ lệ điểm trên quỹ lên cao để thử thuật toán. Điểm là **đồng dự báo trong 30 ngày**, đã trừ chi phí. Khoản giữ chỗ chỉ dùng để kiểm tra quỹ.

| Mã khách | Khoản giữ chỗ | Điểm |
|---|---:|---:|
| 0 | 52 | 5.200.000 |
| i từ 1 đến 149 | 51 | 5.100.000 − i |
| 150 | 50 | 4.975.000 |

V1 lấy mã 0, còn 49 đồng nên không thêm được lượt nào. Mọi cặp khả thi phải có mã 150 vì hai khoản bất kỳ khác cộng lại từ 102 trở lên. Khi đã chọn mã 150, 51 đồng còn lại đủ cho mã 1. Ba lượt nhỏ nhất cần 152 đồng. So với mọi phương án chỉ chọn một lượt, cặp 1 và 150 tốt hơn, đạt **10.074.999**. V0 tìm đúng cặp này. Kiểm độc lập cũng duyệt từ lịch rỗng tới toàn bộ cặp.

V1 chỉ đạt **5.200.000**. Nhãn `FEASIBLE`, cận chuẩn 10.099.999 và kết luận phụ `open` đều đúng. Cho phép thêm một lượt với quỹ thừa sẽ không sửa được lỗi chọn ban đầu. Trường hợp này cần xét đổi một lượt lấy hai lượt. Kịch bản được dựng sau khi thấy lân cận tìm kiếm của v1, không dùng để ước lượng tần suất lỗi.

Ca hồi quy ban đầu dùng quỹ 3, từ mã 0 đến 149 đều cần 2 và cho 200.000 trừ mã, mã cuối cần 1 cho 99.500. Đã báo nhóm phát triển trước lúc khóa. Lần quét cuối trong bản đã đo nâng điểm từ 200.000 lên 299.500 và phép kiểm phụ chứng minh tối ưu. Ca quỹ 101 nêu trên được phát hiện sau khóa, giữ nguyên mã đo.

## Kiểm tính đúng

[proof.py](proof.py) dùng thư viện chuẩn. Đầu vào là đề đã qua kiểm tra cấu trúc. Bộ kiểm tự kiểm lại đầu ra sáu trường, sổ chi từng kênh, quyền liên hệ, vùng, kỹ năng, số phút, quỹ, nhân viên, một lượt mỗi khách, điểm và ba loại phạt theo thứ tự loại trừ. Mọi phép kiểm cận dùng số nguyên Python với hệ số D = 10⁶, kể cả phép lấy sàn cho giá trị âm. Phần này không nhập mã giải hay mã kiểm của hai bộ lập lịch.

1. Duyệt đủ cả hai nhánh nhận và bỏ mỗi đề xuất số. Kiểm giới hạn sâu ba, giới hạn còn lại, khách đã chốt và mã đã bỏ. Mỗi lá được tính lại từ đề gốc, tập đã chốt và tập bị loại. Tính điểm khi chỉ giữ phần đã chốt, kể cả phạt bỏ các khách còn lại. Mỗi lựa chọn tự do được đo so với việc bỏ chính khách đó.
2. Nhân điểm thêm với D rồi trừ giá phút của từng người đủ điều kiện. Lấy giá trị tốt nhất `w`. Với kênh số, không có giá phút. Gọi `p` là bốn giá quỹ và lượt kênh, `a` là tiêu hao của lựa chọn. Với mỗi khách lấy giá trị lớn nhất `m` của `w − p·a` và phương án bỏ có giá trị 0. Tổng `U` gồm điểm nền nhân D, giá trị khả dụng của phút và quỹ cùng lượt kênh còn lại, cộng tổng các `m`. Cận nguyên là `⌊U/D⌋`.
3. Để hơn lịch có điểm S phải đạt ít nhất `T = D(S+1)`. Mỗi lựa chọn làm mất `m − (w − p·a) ≥ 0`. Tài nguyên thừa cũng có giá không âm. Tổng mất mát ở bất kỳ tiền tố nào vượt `U − T` thì loại được tiền tố đó. Các lựa chọn bắt buộc được trừ ngay khỏi hạn mức.
4. Dùng quy hoạch động với khóa là bốn lượng tài nguyên đã dùng. Hai tiền tố có cùng khóa thì giữ tổng `w` lớn hơn, vì phần đuôi được chọn từ cùng tập và tổn thất tích lũy cũng nhỏ hơn. Phút từng người chỉ còn trong giá, nên việc không thể đạt T ngay trong bài nới lỏng đủ bác bỏ lịch tốt hơn. Trường hợp còn đạt T không chứng minh được có lịch khả thi tốt hơn. Bộ kiểm gốc dùng ghép hai nửa, bộ này duyệt từng nhóm khách theo lượt.
5. Khi số trạng thái vượt 80.000 hoặc số chuyển trong một lá vượt 750.000, bộ kiểm riêng dừng và giữ cận giá của lá. Nếu gốc tuyên bố khép lá bằng liệt kê mà bộ riêng không xác minh được, chương trình báo lỗi. Kiểm v0 chỉ cần khả thi và cận chuẩn nên đặt ngưỡng một chuyển. Số trạng thái nội bộ của thuật toán gốc được đối chiếu khi chạy lại, không suy ngược từ quy hoạch động.

**Kết quả.** Cận giá chuẩn của v1 còn lỏng ở cả 30 đề. Bộ phụ gốc xác nhận 24 lịch tối ưu. Bộ độc lập xác minh cả 24 và thêm đề 80 khách, hạt 7103 ban đầu. Tại đó, phép ghép hai nửa chạm giới hạn số trạng thái ở một lá. Quy hoạch động xét 582.601 lượt chuyển ở lá này và khép được cận ở điểm 101.927. Trong 5 đề còn lại, 4 chạm giới hạn kiểm riêng và 1 còn nghiệm tốt hơn trong bài nới lỏng. Trạng thái chuẩn vẫn giữ `FEASIBLE`.

[cases.py](cases.py) sinh độc lập 3.200 đề từ 1 tới 7 khách bằng `Random(2**44 + i)`, i từ 0 tới 3.199. Có điểm ròng âm, hạn mức bằng 0, số rất lớn, lịch cũ thiếu người, bị chặn và phạt đổi lịch. Tích Descartes trên các lựa chọn kể cả bỏ cho 339.633 lịch hợp lệ. V1 đạt tối ưu trên cả 3.200 đề, trong đó 469 tối ưu âm. Có 2.736 đề chạm cận giá, 3.106 được chứng minh khi tính thêm kiểm phụ, 131 có nhánh. Thay lịch đã tìm bằng lịch rỗng làm điểm giảm nghiêm ngặt ở 2.658 đề. Không cận nào hạ dưới tối ưu thật. Bộ đề này tách khỏi các ca nhỏ của tác giả và tách khỏi tập đo thời gian.


## Đo lại thời gian và điểm

[replication.py](replication.py) dùng chung hàm tạo đề `eligible`, không dùng mã điều phối của tác giả. Chỉ làm nóng với 7021, đánh giá trên hạt phát triển 7101–7105. Mỗi hạt sinh ba quy mô, mỗi quy mô có đề đầu và đề sau biến động. Biến động được dựng lại độc lập từ lịch v0 ban đầu với 80% quỹ làm tròn xuống, một nhân viên vắng và số khách bị chặn bằng phần nguyên của 6% tổng số. Hai bộ giải cùng nhận một đề không chứa kết quả tương lai. Đã kiểm dấu đề trước và sau, kiểm lại nguồn đề xuất qua `market.source_check` và kiểm tính lặp lại.

Đo hai lượt đảo thứ tự cho từng cặp, với phương pháp bắt đầu ngược bản gốc. Tính trung bình hai lượt của mỗi bộ giải trên cùng đề, lấy tỷ số v0/v1, sau đó lấy trung vị mười tỷ số trong nhóm. Tỷ số lớn hơn 1 thiên về v1. Thời gian cột “kèm kiểm” cộng kiểm hợp đồng cho v0 và dựng cây cùng `certificate.verify` cho v1, vốn đã bao gồm kiểm hợp đồng. Cột này loại thời gian tạo đề, đối soát nguồn, băm và kiểm độc lập bằng quy hoạch động.

| Khách / nhân viên | Gốc | Đo lại | Đo lại kèm kiểm | V1 chậm hơn, chỉ giải / kèm kiểm | V1 thắng / hòa / thua điểm |
|---|---:|---:|---:|---:|---:|
| 80 / 4 | 4,29× | 3,93× | 3,38× | 2 / 2 | 0 / 10 / 0 |
| 1.000 / 8 | 5,18× | 5,08× | 3,41× | 0 / 1 | 1 / 8 / 1 |
| 10.000 / 80 | 2,85× | 2,94× | 2,27× | 0 / 0 | 5 / 5 / 0 |

Thắng lớn nhất 352 đồng, thua lớn nhất 160 đồng. Cả hai đều ở hạt 7101, 1.000 khách, lần lượt trước và sau biến động. Các đề dùng lại cùng năm hạt nên không xem 30 đề là 30 quan sát độc lập. Dữ liệu đo không dùng để cam kết độ trễ ở máy khác.

Lần lưu số đo mất 102,41 giây cho toàn quy trình sau khi nạp thư viện và đọc dấu mã, 99,88 giây CPU, bộ nhớ tiến trình đỉnh 191,27 MiB trên Windows, Python 3.10.7, NumPy 2.2.6, SciPy 1.15.3. Hai thư viện BLAS ghi nhận một luồng mỗi thư viện. Không giữ riêng một lõi vật lý. Lượt chạy lại sau đó đối chiếu toàn bộ trường quyết định và chứng nhận, mất 104,35 giây, đỉnh 194,01 MiB.

### Nếu không muốn mất điểm so với v0

[fallback.py](fallback.py) thử quy tắc sau trên số đo đã lưu. Nếu kiểm phụ gốc chứng minh tối ưu thì dùng v1. Nếu chưa chứng minh, chạy thêm v0 cùng đề, kiểm lịch rồi giữ lịch điểm cao hơn. Với đầu vào và cách chấm giống nhau, lịch khả thi của v0 không thể vượt tối ưu đã chứng minh. Ở nhánh thứ hai, lấy giá trị lớn hơn bảo toàn điểm v0. Điều này chỉ đúng nếu bộ kiểm đúng, cả hai lịch dùng cùng điều kiện và có thể giải xong trước hạn. Nếu không kiểm được tính khả thi thì dừng để kiểm tra.

Trên 30 đề, cần chạy thêm v0 ở 6 đề. Nếu cộng thời gian từng phương pháp kèm kiểm trên chính đề tương ứng, tỷ số trung vị v0 so với quy tắc này lần lượt là 3,38×, 2,69×, 2,27×. So với v0 có 6 đề hơn điểm, 24 bằng điểm và 8 đề tốn thêm thời gian. Đây là phép tính hậu nghiệm, chưa chạy nguyên quy trình chuyển phương pháp theo thời gian thực. Khi theo dõi nhiều kỳ, mỗi lịch có thể sinh một lịch nền khác nhau. Kết quả này chỉ xét một lần lập lại lịch trên cùng đầu vào.

## Cách kiểm tra

Từ gốc kho mã trong PowerShell, chạy lần lượt các lệnh sau. Mặc định các lệnh chỉ đọc kết quả đã lưu.

```powershell
$env:OPENBLAS_NUM_THREADS='1'
$env:OMP_NUM_THREADS='1'
$env:MKL_NUM_THREADS='1'
$env:NUMEXPR_NUM_THREADS='1'
.venv/Scripts/python.exe -B -m pytest quality/scheduling_review research/scheduling -q -p no:cacheprovider
.venv/Scripts/python.exe -B -m quality.scheduling_review example
.venv/Scripts/python.exe -B -m quality.scheduling_review tiny
.venv/Scripts/python.exe -B -m quality.scheduling_review benchmark
.venv/Scripts/python.exe -B -m quality.scheduling_review.fallback
```

Đã chạy các lệnh, mã thoát 0. Bộ kiểm kết hợp 69 phép thử, gồm 41 của phần phản biện và 28 của tác giả. Kiểm sửa lịch, điểm và nhãn, ép kiểu bool, thiếu nhánh, lặp mã, nới hoặc siết cận, giá âm, vượt độ sâu, chuyển về v0 sau lỗi, giá trị lớn hơn vùng số nguyên 64 bit và phép lấy sàn âm. Cờ `--record` của `tiny` và `benchmark` chỉ tạo tệp nếu thiếu. Các số đo thời gian không được yêu cầu trùng tuyệt đối khi chạy lại.

**Giới hạn truy vết.** Phép chạy lại của tác giả bỏ qua thời gian, hợp lý do biến động tải máy. Thử nhân cả dãy thời gian v1 với 7 rồi tính lại bảng tổng hợp trong bộ nhớ cho thấy các trường đối chiếu phi thời gian vẫn khớp. Điều đó không cho thấy tệp thật từng bị sửa. Bản kiểm này chốt SHA-256 của `development.json` sau chuẩn hóa xuống dòng LF là `1b174e1de0af9343c24542c065961d2f82743ff1b0e6486a98a77086240abb32`, kiểm các tệp Python trong danh mục của tác giả và đối chiếu dữ liệu sinh lại. [test_review.py](test_review.py) lưu thêm dấu hai tệp của nhóm phản biện. Dấu kiểm giúp phát hiện thay đổi so với mốc đã đọc. Nên đối chiếu với bản mã tin cậy khi kiểm tra xuất xứ.

