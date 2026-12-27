# RDL-134 · P01 hai lượt với chứng thư từng khối

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Kết luận phát triển.** Trên ba mẫu 50.000 khách, lập lịch mất 5,55–6,70 giây và kiểm lại mọi đề xuất mất 2,98–3,96 giây trong tiến trình riêng. Đỉnh bộ nhớ cao nhất là 100,234 MiB. Nếu chỉ áp hạn mức cuối kỳ, độ rộng khoảng tối ưu giảm từ 2.296–30.425 đồng của v0 xuống 368–832 đồng. Cả ba lịch free ở quy mô này đều vượt ít nhất một mốc tiền tố. Không dùng chúng nếu yêu cầu tiền tố bắt buộc.

**Khuyến nghị.** Chỉ nên xem xét đợt 100 nghìn sau khi có kiểm chéo và chốt [giao thức kế tiếp](NEXT.md). Quy mô đã chạy tối đa 50.000 khách mỗi ca, chưa mở hạt mới. Mọi giá trị là dự báo giả lập tại lúc quyết định. Không dùng đáp ứng tương lai hoặc KPI ẩn, không kết luận hiệu quả kinh doanh hay khả năng vận hành thực.

[Giao thức đã chốt](PROTOCOL.md) · [Sáu kế hoạch](plans.json) · [Chứng thư](evidence/) · [Dự toán](projection.json) · [Hậu kiểm trạng thái](runtime_status.json) · [Cơ sở toán và nguồn gốc](../stream_bound/README.md)

## Các số đo gốc

Mỗi ca 50 sản phẩm, khối 10.000, Windows, Python 3.10.7, NumPy 2.2.6, SciPy 1.15.3, một luồng tính toán. Sáu tiến trình lập lịch và sáu tiến trình kiểm chạy lần lượt. Cặp trong cột thời gian, CPU và bộ nhớ lần lượt là lập / kiểm. Giây tính sau khi nhập thư viện. Trường `elapsed_s` trong báo cáo còn tính khởi động tiến trình. MiB là đỉnh bộ nhớ cư trú của tiến trình con. Byte là tổng kích thước tệp nén hoàn tất, chưa gồm phần trống theo cụm đĩa, tệp tạm và báo cáo ngoài chuỗi.

| Hồ sơ | Hạt và báo cáo | Đề xuất | Giây thực | Giây CPU | MiB | Byte |
|---:|---:|---:|---:|---:|---:|---:|
| 20.000 | [17](dev_20000_17.json) | 358.708 | 1,939 / 1,083 | 1,844 / 1,047 | 98,047 / 88,453 | 33.728 |
| 20.000 | [42](dev_20000_42.json) | 356.306 | 1,999 / 1,062 | 1,906 / 1,047 | 97,656 / 87,977 | 33.190 |
| 20.000 | [59](dev_20000_59.json) | 354.346 | 2,078 / 1,098 | 2,047 / 1,047 | 96,719 / 88,125 | 33.271 |
| 50.000 | [17](dev_50000_17.json) | 890.776 | 5,548 / 2,976 | 5,312 / 2,875 | 99,730 / 88,812 | 81.954 |
| 50.000 | [42](dev_50000_42.json) | 891.000 | 6,229 / 3,253 | 5,781 / 3,172 | 100,234 / 88,875 | 80.561 |
| 50.000 | [59](dev_50000_59.json) | 885.724 | 6,702 / 3,959 | 6,219 / 3,641 | 99,742 / 88,289 | 80.757 |

Tổng theo lượt là 21 khối, 3.736.860 đề xuất, 60 tệp hoàn tất, 343.461 byte. Khách cùng hạt ở mẫu nhỏ nằm trong mẫu lớn. Chỉ có ba hạt phát triển đã biết. Không xem các khối hoặc các lượt lồng nhau như quan sát độc lập.

### Giá trị và sai số chứng nhận

L là cận dưới từ lịch đã kiểm, U là cận trên, G = U − L. G chặn trên mức còn có thể cải thiện, chưa phải sai số thực. P áp trần ở **cuối từng khối**, F chỉ áp trần cuối kỳ. Lịch v0 giải theo phần dư tiền tố của P01. pooled phân bổ lại dưới P, free phân bổ dưới F. Giữ v0 làm phương án dự phòng cả về lịch và giá. Mọi số trong bảng tính bằng đồng trên toàn bộ mẫu.

| Hồ sơ | Hạt | L v0 | G v0 | L pooled − L v0 | L free − L v0 | G P | G F | Free đạt P |
|---:|---:|---:|---:|---:|---:|---:|---:|:---:|
| 20000 | 17 | 34489470 | 5507 | 257 | 2848 | 263 | 789 | Không |
| 20000 | 42 | 34281834 | 980 | 601 | 601 | 280 | 280 | Có |
| 20000 | 59 | 34063224 | 8997 | 4119 | 4119 | 193 | 193 | Có |
| 50000 | 17 | 85521476 | 29482 | 1080 | 7410 | 651 | 368 | Không |
| 50000 | 42 | 85686676 | 2296 | 798 | 832 | 680 | 832 | Không |
| 50000 | 59 | 85318832 | 30425 | 6472 | 6512 | 400 | 378 | Không |

Ở 50.000 hạt 17, cải thiện lịch cuối kỳ 7.410 đồng và giảm cận trên 21.704 đồng. Hai phần cộng lại bằng 29.114 đồng thu hẹp khoảng. Không được tính toàn bộ mức thu hẹp là lãi thêm. Mọi lịch mới cải thiện trong đúng bài của mình ở sáu ca, nhưng [giai đoạn trước](../stream_bound/README.md) có giá mới thua v0 13 đồng. Mẫu hiện tại rất ít sức ép kênh. Với ba ca 50.000, giá kênh mới bằng 0, các ca 20.000 tối đa một tick trên suất. Không suy độ bền khi kênh khan hiếm.

Từ hai khoảng suy ra max(0, L_F − U_P) ≤ OPT_F − OPT_P ≤ U_F − L_P. Ở 50.000 hạt 17, thiệt do bắt buộc trần tiền tố nằm trong [5.679, 6.698] đồng. Ở 20.000 hạt 17 là [2.328, 3.380] đồng. Bốn ca còn lại có cận dưới 0. Đây là tác động của việc thay tập nghiệm, tách biệt với độ chính xác của thuật toán.

## Hai lượt và giới hạn bộ nhớ

1. [Lượt một](pipeline.py) đọc duy nhất phần quan sát của từng khối. Kiểm đồng ý, tần suất, ngày, trạng thái và lịch gốc. Tạo tối đa 42 phương án tóm tắt mỗi khối, mỗi phương án gồm bốn lượng dùng và tổng dự báo. Ghi ngay chỉ số dòng được chọn và dấu toàn bộ dữ liệu đầu vào. Giải hai LP thưa giữa hai lượt từ các cột tóm tắt. Giá LP chỉ là đề xuất.
2. Lượt hai tái sinh và so dấu trước khi dùng. Đọc lịch v0 từ đĩa, phân bổ theo hai bộ mốc, thử sửa theo tiền trên tối đa 32 khách sát ngưỡng. Ghi chỉ số của hai lịch mới và sổ lũy kế. Tính phần dư giá trên **mọi** hàng. Chọn trọn lịch phù hợp sau khi kết thúc. Không giữ các lịch toàn kỳ hay bảng đề xuất khối cũ trong RAM.
3. Một lượt kiểm riêng đọc lại chứng thư với [check.py](check.py), tái sinh từng khối, tính lại cận từng khối, tiền và suất lũy kế, điều kiện của mọi dòng đã chọn, quyết định cuối và điểm. Dùng [bộ kiểm số học vô hướng](../stream_bound/audit.py), không gọi LP, solve, DP hay hàm chấm. Có chung bộ sinh và hàm dấu với khâu lập, nên vẫn cần kiểm chéo bằng nguồn khác. Phép kiểm này xác minh tính khả thi và cận, không chứng minh nguồn gốc tối ưu của cột LP hạn chế hay tính duy nhất của lịch.
4. Bộ nhớ gồm bảng đề xuất một khối, các mảng tạm, DP theo tiền, tối đa 42B cột tóm tắt và O(B) giá, dấu cho B khối. Không có tích số khối nhân số dòng đề xuất trong bộ nhớ. Danh sách cột và LP vẫn tăng theo B. Mỗi tệp giới hạn 2 MiB cả trước và sau giải nén. Không tuyên bố miền chạy hiện tại đủ cho mọi B.

### Số học nguyên có hướng

Một tick bằng 10⁻⁶ đồng. Đổi V nghìn đồng từ chính phân số binary64 rồi nhân 10⁹ bằng số nguyên. Dùng sàn trên từng dòng chọn cho L, trần cho U. Chi cam kết khôi phục chính xác theo lưới 50 đồng. Mỗi khách đóng góp phần dư lớn nhất giữa 0 và trần giá trị trừ giá kênh trừ giá tiền nhân chi cam kết. Cộng phần dư và giá nhân mức tài nguyên được cấp thêm qua các khối, chia 10⁶ rồi lấy trần một lần. Không làm tròn nhiều lần theo khối.

Giá chung v0 và shared đều hợp lệ cho F và P. Giá nested phải không tăng theo từng tài nguyên, chỉ dùng cho P. Nếu Rᵦ là dư lũy kế thì tổng chênh lệch giữa tiền tài nguyên đã cấp và đã sử dụng theo giá bằng p_B·R_B + Σ(pᵦ−pᵦ₊₁)·Rᵦ. Các số hạng giữa có thể âm dưới F nên không được dùng giá nested riêng cho F. Mỗi lịch đủ điều kiện cho L. Phép lấy min giữa các cận hợp lệ và max giữa các lịch hợp lệ cùng bài vẫn bao tối ưu.

Trong khối 10.000, trị tuyệt đối giá trị tối đa 10¹³ tick mỗi dòng, giá kênh tối đa 10¹⁵, tích giá tiền và chi phí tối đa 10¹⁶. Tổng phần dư không âm tối đa 10¹⁷ tick, còn trong int64. Các tích trần và tổng liên khối dùng số nguyên Python. Kiểm thử cộng 100 lần một tổng biên vượt int64 bằng số học, không tạo 100 khối khách. Dừng nếu giá, miền chi hay dạng số không hợp lệ.

## Nhật ký, điểm dừng và chống sửa

[Định dạng](journal.py) gồm JSON UTF-8 chuẩn hóa khóa, LF, nén gzip. Trong thư mục ca, thứ tự là 0 kế hoạch, 1 đến B khối lượt đầu, B+1 giá và mốc, B+2 đến 2B+1 khối lượt hai, 2B+2 tổng. Mỗi tệp có seq, stage, plan_sha256, prev, disclaimer, data và sha256 của mọi trường còn lại. Chỉ số đề xuất tính cục bộ từ 0. Khối lượt đầu chứa picks v0, used, raw, objective_k, fingerprint và columns. Khối lượt hai chứa picks pooled/free, terms từng giá, total_ticks, schedules lũy kế cùng old_terms_k. Trường head của báo cáo là dấu bản ghi cuối.

Ghi tệp tạm trong cùng thư mục, flush và fsync, tạo hard link độc quyền tới tên cuối. Không ghi đè chỉ số đã có. Yêu cầu hệ thống tệp hỗ trợ hard link, một người ghi. Khi bị ngắt, tệp tạm chưa công bố được bỏ qua, tệp hoàn tất phải tạo thành một tiền tố liên tục. Không đảm bảo mọi trạng thái mất điện của thiết bị lưu trữ hay tự khôi phục tệp đã hỏng. Nếu chưa có tệp kế hoạch hoàn tất, dùng tên ca mới. Sau khi đã có kế hoạch, resume kiểm lại chuỗi và đối soát các khối trước khi nối tiếp. Dấu head đã giữ riêng giúp nhận ra việc quay lui. Dấu băm tự lưu cùng thư mục không thay thế một mốc tin cậy bên ngoài.

Hạn đĩa tính tổng byte của tệp hoàn tất. Kiểm đỉnh bộ nhớ và thời gian tại ranh giới thao tác. Một lệnh gọi thư viện kéo dài có thể vượt trước khi bị phát hiện. Bộ đếm thời gian theo từng lệnh, không cộng dồn qua nhiều lần resume. `complete` nghĩa là đủ bản ghi, `checked` phản ánh lệnh kiểm riêng. Chỉ nhận chứng thư sau lần check thành công.

## Phản hồi RDL-132

[Biên bản độc lập](../../quality/stream_bound_review/README.md) về phiên bản trước đã phát hiện các lỗi qua tiêm dữ liệu. Chỉ sửa ở gói này. [guard.py](guard.py) và [kiểm thử](test_scale.py) đã được áp dụng trước khi khóa sáu kế hoạch. Các điểm sau phân biệt bản mới với hành vi cũ.

- Băm tất cả trường quan sát theo khóa, kiểu, kích thước và nội dung. Kiểm cả thay đổi khi giải. Các ca đổi consent, recent, days, value, risk, eligible ở lần đọc thứ hai đều bị chặn. Giữ dấu khối cho lần đối chiếu sau.
- Chỉ nhận FEASIBLE/dual_repair hoặc OPTIMAL/empty tương thích dữ liệu, kiểm dòng trả về và giá trị. Bác INFEASIBLE có kèm dòng. LP yêu cầu thành công. Sau khi có biên bản, [status_review.py](status_review.py) chạy lại cùng kế hoạch với bộ theo dõi riêng. Cả 63 lượt giải cục bộ trả FEASIBLE/dual_repair, 12 LP thành công, sáu dấu cuối khớp từng ca. [Nhật ký](runtime_status.json) là hậu kiểm, không phải trạng thái chép từ chứng thư ban đầu. Lịch toàn kỳ chỉ ghi nhận khả thi.
- Chặn lặp cờ cả cú pháp có dấu bằng lẫn tách rời. Đối chiếu chính xác trường objective của v0 trên môi trường này, kể cả sai lệch 9 × 10⁻⁸ nghìn. Phần dư và cận phụ dấu phẩy động cho phép 8 ulp do thứ tự cộng. Tất cả tick và số tiền chứng nhận phải bằng tuyệt đối.
- Đây là tự kiểm nhánh mở rộng, chưa phải RDL-132 ký duyệt nhánh mới. Không sửa tệp đã khóa của RDL-126.

## Dự toán cho một ca chưa chạy

[estimate.py](estimate.py) chỉ tính toán từ sáu báo cáo. Trung tâm lấy trung vị đơn giá trên ba mẫu 50 nghìn. Dải lấy cực tiểu và cực đại đơn giá **tổng lập và kiểm** trên sáu ca. Dự toán dùng giây trong tiến trình và MiB tệp nén. Không phải khoảng tin cậy hay thời gian cam kết.

| Hồ sơ | Khối | Lập (s) | Kiểm (s) | Tổng (s), dải | CPU tổng (s) | MiB tệp | MiB RAM dự trù |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 100 nghìn | 10 | 12,46 | 6,51 | 18,96 [15,11–21,32] | 17,91 | 0,154 | 101,5 |
| 1 triệu | 100 | 124,58 | 65,06 | 189,64 [151,12–213,22] | 179,06 | 1,540 | 124,0 |
| 10 triệu | 1000 | 1245,81 | 650,60 | 1896,41 [1511,20–2132,17] | 1790,63 | 15,403 | 349,0 |

Hai LP tốn 0,0054–0,0166 giây trên 2–5 khối. Nếu riêng LP tăng theo bình phương số khối từ trung vị 5 khối, dự toán tổng 10 triệu tăng từ 31,61 lên 39,70 phút. Cả hai mô hình đều có thể sai do số lần lặp, bộ nhớ thư viện, đĩa, chống virus và thay đổi phân bố. Cột RAM lấy đỉnh lập lịch đã đo cộng **giả định dự phòng** 0,25 MiB cho mỗi khối vượt 5 để chứa tóm tắt, ma trận và vùng làm việc. Không đo được tốc độ tăng RAM của LP lớn từ hai cỡ này. Đối với 10 triệu, dải dung lượng tệp nén 15,37–16,08 MiB chưa bao gồm 2.003 mục tệp, nên hạn mức phát triển 16 MiB không phù hợp. Không ngoại suy số đồng cải thiện. Chi phí tính toán có thể tăng trong khi chênh lệch điểm dự báo đã nhỏ.

## Kiểm lại tại gốc kho

Dấu kế hoạch trước đo là `82f5d50513a1301e02e3bd447d103037da5e59305e8c3f030bf53dee9b4f3373`. [measure.py](measure.py) kiểm nguồn, chạy riêng từng tiến trình và so head với bản đã lưu. Lệnh `--check` của trình đo in lại báo cáo thời gian gốc sau khi kiểm. Lệnh check từng ca in thời gian hiện tại.

```powershell
$py = '.venv/Scripts/python.exe'
$env:PYTHONPATH = 'src'
$env:OPENBLAS_NUM_THREADS = $env:OMP_NUM_THREADS = $env:MKL_NUM_THREADS = '1'
$pin = '82f5d50513a1301e02e3bd447d103037da5e59305e8c3f030bf53dee9b4f3373'
& $py -B -X utf8 -m research.stream_scale.measure --check --plans-sha256 $pin
& $py -B -X utf8 -m research.stream_scale.estimate
& $py -B -X utf8 -m research.stream_scale.status_review
& $py -B -X utf8 -m pytest -q -p no:cacheprovider research/stream_scale
```

Đã kiểm lại cả sáu chuỗi, mã 0. Kiểm thử đạt 26 ca, gồm dừng tại mọi mốc của ví dụ nhỏ, ngắt trước công bố, lỗi giá, sai nguồn, tràn, tệp khuyết, dữ liệu sửa và tính lại cả chuỗi dấu. Chế độ freeze và measure ban đầu chỉ dùng khi chưa có tệp trong bản sao nguồn.

Ví dụ diễn tập riêng dưới một tên mới trong evidence. Chỉ chạy khi cần vì đoạn dưới **tạo dữ liệu mới của hạt phát triển**. Chế độ plan và run nhận đúng sáu cấu hình tải cùng chín cấu hình nhỏ đã công khai, không nhận hạt tùy ý hoặc n lớn hơn 50.000.

```powershell
$cfg = @('--n','1000','--block','250','--seed','17','--seconds','180','--memory-mib','512','--disk-mib','16')
$p = & $py -B -X utf8 -m research.stream_scale plan @cfg | ConvertFrom-Json
$case = @('--name','exercise_17','--plan-sha256',$p.plan_sha256)
$a = & $py -B -X utf8 -m research.stream_scale run @cfg @case --max-new 3 | ConvertFrom-Json
$b = & $py -B -X utf8 -m research.stream_scale resume @case --head $a.head | ConvertFrom-Json
& $py -B -X utf8 -m research.stream_scale check @case --head $b.head
```

Nếu lệnh trả lỗi, giữ tệp, kiểm lý do trước khi tiếp tục. Không đổi dấu để vượt kiểm. [NEXT.md](NEXT.md) tách riêng đề xuất cho đợt mới. Cần duyệt trước khi cấp dữ liệu hoặc thay giới hạn.
