# P01 · Kiểm chéo chứng thư mở rộng, RDL-139

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Chưa đề nghị gỡ chặn 100.000 khách.** Sáu lượt đã lưu đúng về lịch, điểm dự báo, cận và chuỗi dấu. Bản mở rộng chặn đủ lỗi cũ. Tuy nhiên hai phép thử lỗi mới làm đổi kết quả đạt sang trượt theo tiêu chí dự kiến, trong khi bước kiểm cuối vẫn trả thành công. Cần bảo vệ tính trung thực của phép so sánh trước khi mở hạt mới. Không có bằng chứng rằng lỗi tiêm đã xảy ra ở sáu lượt gốc.

[Phạm vi RDL-134](../../research/stream_scale/PROTOCOL.md) · [Đề xuất đợt sau](../../research/stream_scale/NEXT.md) · [RDL-132](../stream_bound_review/README.md) · [Đối chiếu](results.json) · [Phát lại](trace.json) · [Thử lỗi](findings.json)

## Điều có thể làm sai quyết định

Dùng đúng hạt phát triển 17, 1.000 hồ sơ, khối 250. Mỗi ca chỉ thay một phản hồi nội bộ **trước** khi ghi vào một thư mục tạm mới. Mỗi chuỗi được mở lại với chính dấu đầu chuỗi mới nhất đã ghi nhận, kiểm phần đã có rồi kiểm toàn bộ từ đĩa sau khi chạy hết. Không ghi vào nguồn, không đụng chuỗi đã lưu. Các trường hợp này kiểm ranh giới tin cậy giữa các thành phần trong cùng chương trình. Chúng không cho thấy bên ngoài có thể sửa chuỗi gốc mà vẫn giữ dấu tin cậy.

G₀ = U_v0 − L_v0, G₁ = U_nested − L_pooled, ΔL = L_pooled − L_v0, đơn vị đồng. Tính trước dự phòng. Hạt đạt khi G₀ > 0, 5G₁ ≤ 4G₀ và ΔL ≥ 0. Các số ở bảng dưới đều từ [phép thử](probe.py). Cả sáu dòng đều được bộ kiểm của tác giả nhận.

| Phản hồi | G₀ | G₁ | ΔL | Tiêu chí |
|---|---:|---:|---:|---|
| Đối chứng nguyên vẹn | 4.050 | 346 | 3.427 | Đạt |
| Lượt pooled đầu báo rỗng giả | 4.050 | 181.099 | −177.326 | Trượt |
| Khối thứ hai chỉ còn cột rỗng | 4.050 | 179.319 | −127.638 | Trượt |
| Vắng giá của v0 đầu | 1.281.507 | 304 | 3.589 | Đạt |
| Bộ giải báo số biến −1 | 4.050 | 346 | 3.427 | Đạt |
| LP báo thành công cùng mã dừng 1 | 4.050 | 346 | 3.427 | Đạt |

1. **Ưu tiên cao, xác minh phản hồi bộ giải.** [guard.py dòng 34–42](../../research/stream_scale/guard.py#L34) so hai trường do chính phản hồi cung cấp. Khối pooled đầu có 2.566 đề xuất dương, đủ tiền và suất khi xét riêng, bộ giải chuẩn chọn 68. Thay phản hồi bằng OPTIMAL/empty, 0 biến, 0 dòng, 0 điểm vẫn qua. Ngược lại FEASIBLE với số biến âm cũng qua. Trước khi ghi cần đếm lại đề xuất khả dụng từ đầu vào và hạn mức còn lại, so đúng kiểu và số lượng `eligible_positive`, `variables` với cấu hình không cắt top-k. Chỉ nhận empty khi đếm được 0. Giữ ca hợp lệ có trần bằng 0. Bắt buộc bốn giá hữu hạn không âm cho dual_repair. Thay giá thiếu bằng 0 vẫn cho một cận hợp lệ nhưng có thể làm G₀ lớn hơn 316 lần.
2. **Ưu tiên cao, kiểm đầu vào LP.** [pipeline.py dòng 30–35](../../research/stream_scale/pipeline.py#L30) ghi và dùng các cột. [check.py dòng 46–50](../../research/stream_scale/check.py#L46) chỉ xét cấu trúc, miền và cột 0. Khi đã có lịch v0 dương mà chỉ còn cột 0, chứng thư cuối vẫn có thể đúng toán học cho một thuật toán khác. Tối thiểu phải có cột mang đúng lượng dùng v0 cục bộ và giá trị không kém v0 theo quy tắc gộp. Để bảo đảm đúng phương pháp đã khóa, tái dựng toàn bộ lưới từ dữ liệu, giá, lịch v0 và so các cột trước LP, kể cả khi tiếp tục. Sau đó phát lại độc lập và so dấu với kết quả đã giữ riêng.
3. **Nhất quán trạng thái.** [master.py dòng 80](../../research/stream_bound/master.py#L80) chặn `success=False`. Phản hồi giả lập có `success=True, status=1` lọt qua. Kiểm thêm mã 0, nghiệm hữu hạn và tính khả thi của LP. Ghi lại trạng thái, số biến và dấu các phản hồi trong lúc chạy. [replay.py](replay.py) đã kiểm nghiệm gốc và đối ngẫu của LP hạn chế trên ma trận thực tế, sai số chẩn đoán tối đa cho phép 10⁻⁶, ngưỡng âm biến 10⁻⁷. Không áp các dung sai này cho điểm, chi, giá nguyên hay cận.
4. **Dừng tìm giá nội bộ có thật khi phát lại.** [P01 model.py dòng 151–154](../../projects/P01/model.py#L151) có thể dùng giá hữu hạn của L-BFGS-B dù chưa hội tụ. Trong 63 lần gọi cục bộ ở sáu lượt mở rộng, 3 lần báo `2: ABNORMAL`, đều ở khối đầu hạt 59. Cỡ 20.000 gặp ở v0 sau 7 vòng và free sau 6 vòng. Cỡ 50.000 gặp ở v0 sau 7 vòng. Cả ba đều có giá hữu hạn. Chín lượt nhỏ có 33/171 lần như vậy. Đây là lần dò lại, không có nhật ký nội bộ tương ứng ở thời điểm chạy gốc. Phân biệt bước tìm giá gần đúng, lịch FEASIBLE và hai LP thành công. Bất kỳ giá hợp lệ nào cũng cho cận sau khi quét đầy đủ. Chốt trước cách dùng kết quả dừng sớm và báo tần suất, không bỏ các hạt này.
5. **Khôi phục.** [CLI dòng 30](../../research/stream_scale/__main__.py#L30) và [journal.py dòng 167](../../research/stream_scale/journal.py#L167) cho phép bỏ `--head`. Thử bỏ bản ghi cuối trong bản tạm, có dấu ngoài thì bị chặn, không có thì được mở lại như tiền tố hợp lệ. Đây là giới hạn đã biết. Bắt buộc dấu ngoài cho đợt xác nhận. Nếu bị ngắt sau khi ghi một hay nhiều bước nhưng chưa xuất dấu cả lệnh, cần sổ tiến độ riêng ghi từng mốc và quy tắc kiểm lại phần đuôi từ mốc cuối tin cậy.

## Kiểm lại các lượt thật của bản phát triển

[records.py](records.py) khóa bản kê SHA-256 của RDL-134 ở `f05944bac78b4fc4c1c88712ecf51c9ea8c3c3920707a8a3c868702cd02c69b6`, kế hoạch ở `82f5d50513a1301e02e3bd447d103037da5e59305e8c3f030bf53dee9b4f3373`. Văn bản chuẩn hóa xuống dòng LF, tệp nén tính theo byte nguyên gốc. Kiểm cả phiên bản RDL-126 và P01 theo [khóa trước](../stream_bound_review/review.py), từng nguồn trong kế hoạch, thứ tự khối, JSON chuẩn, dấu nối, kích thước, dấu cuối và báo cáo. Dấu nhận diện phiên bản không chứng minh thời điểm tạo.

- Sáu lượt 20.000 và 50.000 có 21 khối, 3.736.860 đề xuất, 60 tệp nén tổng 343.461 byte. Toàn bộ hồ sơ ở mẫu nhỏ cùng hạt nằm trong mẫu lớn. Chỉ có ba hạt 17, 42, 59. Không gộp các khối làm mẫu độc lập.
- [offers.py](offers.py) lấy duy nhất phần quan sát của bộ sinh hồ sơ dùng chung `make_world`. Tự tách nhóm 1.000, lập tích điều kiện gia đình sản phẩm × kênh × ngày × hồ sơ, dựng bậc, xác suất tự nhiên, đáp ứng, giá ròng và tiền cam kết. Tính dấu riêng trên cả kiểu, hình dạng và nội dung. Khớp cả 21/21 khối. Không lấy mẫu con, không gọi hàm tạo đề xuất, chấm điểm, bộ giải hay bộ kiểm của tác giả trong phép quét [review.py](review.py).
- Chín lượt nhỏ chạy lại trên nhánh mới khớp từng trường chung của RDL-126, kể cả toàn bộ chỉ số chọn, mục tiêu cấp phát, dư giá và điểm. Nhờ vậy đối chiếu được với phép kiểm độc lập RDL-132 trên 57 khối và 854.716 đề xuất. Kết quả bất lợi vẫn còn ở 5.000 hạt 42, giá mới trước dự phòng cho cận cao hơn v0 13 đồng.
- Riêng [phát lại có giám sát](replay.py) gọi bộ giải trên cả 15 lượt, xác minh thứ tự 156 lần đọc, chỉ cho lấy dữ liệu quan sát, chặn bộ chấm, kiểm số biến và dòng chọn của 234 phản hồi FEASIBLE/dual_repair, 30 LP thành công. Sáu dấu cuối và báo cáo hậu kiểm trạng thái khớp. Độc lập với lượt này, bộ kiểm đọc từ đĩa chạy khi đã chặn giải lại.
- Chặn các lỗi RDL-132 tại đề xuất 786, mã cục bộ 61, gồm đổi đồng ý, tần suất, ngày ở lượt hai. Chặn cả thay giá trị, rủi ro, đủ điều kiện, kích thước và kiểu mảng, trạng thái INFEASIBLE có 68 dòng, sửa 9 × 10⁻⁸ nghìn đồng của mục tiêu phụ, 88 tổ hợp lặp cờ của plan/run/resume/check. Thử thêm 29 ca phá chứng thư rồi tính dấu mới, ngắt và đọc tiếp ở mọi bước. Những phép thử lỗi đều trên bản tạm độc lập.

### Cận và quyết định

Bài P áp trần ở cuối từng khối, F ở cuối kỳ. Khách chỉ được chọn một dòng hoặc bỏ qua. Ba suất kênh lũy kế là phần nguyên của 6%, 15%, 22% trên số khách, tiền là 2.500 đồng mỗi khách. Bộ kiểm cộng chi nguyên đồng, đối chiếu lưới 50 đồng, phát hiện trùng khách, sai mục tiêu cấp, vượt trần và kiểm điểm mọi lịch tại từng mốc.

Dùng lại [số học độc lập của RDL-132](../stream_bound_review/review.py). Giá trị nhị phân được nâng chính xác lên lưới 2⁻¹⁰⁰ đồng, từ chối nếu không biểu diễn được. Mỗi tick bằng 10⁻⁶ đồng. L dùng sàn trên từng dòng. Với giá qᵦ không âm, Rᵦ là trần lũy kế tài nguyên và q tiếp sau khối cuối bằng 0, phần tài nguyên trong cận là Σ(qᵦ−qᵦ₊₁)·Rᵦ. Cộng thêm trên từng khách trần của giá trị tối đa sau trừ giá tài nguyên, kể cả lựa chọn 0. Giá giảm theo từng tọa độ đảm bảo hệ số của các trần tiền tố không âm. F chỉ dùng giá chung, vì chỉ khi đó các hạng giữa biến mất. Đối chiếu cả số tick lũy kế trước khi làm tròn ra đồng. Chỉ các trường phụ về cận v0 dấu phẩy động được so trong 8 ulp theo hợp đồng.

Bảng ghi G₀, G₁ và ΔL như trên, G_F sau dự phòng, G_P* và G_F* sau siết cận độc lập. Đơn vị đồng, trừ hai cột đầu và cột cuối. G₁ bằng khoảng P sau dự phòng trong đúng sáu lượt này.

| Hồ sơ | Hạt | G₀ | G₁ | ΔL | G_F | G_P* | G_F* | Mốc free vượt P |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 20000 | 17 | 5507 | 263 | 257 | 789 | 6 | 44 | 1 |
| 20000 | 42 | 980 | 280 | 601 | 280 | 237 | 237 | 0 |
| 20000 | 59 | 8997 | 193 | 4119 | 193 | 126 | 126 | 0 |
| 50000 | 17 | 29482 | 651 | 1080 | 368 | 98 | 297 | 4 |
| 50000 | 42 | 2296 | 680 | 798 | 832 | 668 | 785 | 1 |
| 50000 | 59 | 30425 | 400 | 6472 | 378 | 387 | 372 | 1 |

Bốn lịch free vượt tiền ở bảy mốc, tối đa 791.500 đồng tại mốc 10.000 của ca 50.000 hạt 17. Không ghi nhận vượt kênh. Cả sáu ca đều đạt phép thử mô tả theo tiêu chí đề xuất. Không dùng chúng để xác nhận vì tiêu chí được đề nghị sau phát triển.

**Kiểm bổ sung sau phát triển.** [Thư giãn phân số](../stream_bound_review/cash.py) dựng bao lõm theo tiền từng khách, sắp các đoạn theo độ dốc, đối chiếu nghiệm và cận bằng phân số chính xác. Cả 12 nghiệm phân số cũng thỏa trần kênh của bài tương ứng và cho cận chặt hơn. Ví dụ ở 50.000 hạt 17, khoảng cho OPT_F − OPT_P từ [5.679, 6.698] thu về [6.232, 6.627] đồng. Đây là chênh lệch tối ưu dự báo do thay trần, chưa phải lãi hay độ chính xác tuyệt đối của lịch nguyên. Không dùng cận bổ sung để thay tiêu chí chính.

[Kiểm nhỏ](test_review_r139.py) đối chiếu nghiệm nguyên chính xác bằng ghép hai nửa với quy hoạch động ở ba mẫu 24 khách. Thêm ví dụ kênh gọi khan hiếm, hai khối có trần gọi lũy kế 1 và 2. Mỗi khối có hai người có đề xuất, một cuộc gọi mỗi người, giá trị lần lượt 1.000 đồng ở khối đầu và 200 đồng ở khối sau. Vét đủ 16 lịch cho P tối ưu 1.200 và F tối ưu 2.000 đồng. LP thực cho giá gọi dương, cận nested chặn được P nhưng thấp hơn F. Không dùng cận này cho F.

## Thẩm định giao thức đề xuất

**Có thể giữ công thức chính.** [Phép tính chính xác](protocol.py) cho xác suất nhị thức một phía từ 20/30 dưới p = 1/2 bằng 26.504.551 / 536.870.912 ≈ 0,04936857335. Từ 19/30 là 0,10024421103. Khi rút đều không hoàn lại, mỗi hạt có kết quả cố định dưới chương trình đã khóa. Với miền đủ điều kiện kích thước N, lấy K = ⌊N/2⌋. Đuôi siêu bội là tổng C(K,j) C(N−K,30−j) / C(N,30) từ j bằng số đạt quan sát tới 30. Đó là trường hợp bất lợi nhất của giả thuyết gốc vì đổi một phần tử trượt thành đạt không thể làm giảm số đạt ở bất kỳ mẫu nào. Kiểm bằng số nguyên, so trực tiếp với 1/20. Thử số học ở N = 2⁶³, 2⁶³−3, 2⁶³−1.000 cho cùng ngưỡng 20. Không có danh sách hạt mới, chưa có N thực, chưa có p-value xác nhận.

**Các điều kiện cần chốt trước khi nhận dữ liệu mới**

1. Tạo phiên bản riêng và kiểm lại năm phản ví dụ mới cùng toàn bộ ca âm cũ. Ghi số biến, trạng thái, giá, chính sách dùng giá khi chưa hội tụ và ràng buộc cột. Phát lại đúng theo phiên bản đã khóa. Mọi lỗi kỹ thuật phải dẫn đến dừng đợt theo quy tắc công bố trước. Tách lỗi kỹ thuật khỏi hạt đạt hay trượt theo điểm. Không cho bỏ hạt hoặc đổi phương pháp sau khi biết kết quả.
2. Khóa miền, các loại trừ và N, thuật toán rút đều, quy tắc trùng, cách lưu và đọc hạt. JSON 63 bit phải dùng bộ đọc số nguyên chính xác, tránh đi qua số dấu phẩy động 53 bit. Khóa danh sách 30 vị trí theo thứ tự rút bằng dấu ngoại vi theo [NEXT.md](../../research/stream_scale/NEXT.md), ràng buộc từng kế hoạch với vị trí và dấu danh sách. Một người giữ danh sách riêng, chỉ mở sau khi xác minh mốc mã và giao thức. Cần có bằng chứng thứ tự thời gian độc lập với bản kê tự lưu.
3. Chốt G₁ từ chính nested và pooled, không dùng lịch hoặc cận sau dự phòng. Chốt ngưỡng, đơn vị, hòa điểm, G₀ = 0, loại trần, thứ tự dòng, khối và giá v0 đầu tiên. Sau đủ 30 ca hợp lệ mới đánh giá, không dừng theo điểm. Bậc 1 triệu và 10 triệu, nếu được duyệt về sau, chỉ mô tả chi phí trên các vị trí đã định, không tăng mẫu. Không suy ra xác suất thành công trên khách thực.
4. Khóa đầy đủ mã chạy và kiểm chéo, môi trường số, bản ghi từng lần tiếp tục, hạn thời gian cộng dồn và giới hạn đĩa có tính tệp chờ. Kiểm ngắt giữa các mốc ghi và xác minh đầu chuỗi ngoài, kể cả tình huống tắt sau ghi nhưng trước khi in kết quả. Tính thời gian cặp v0 và phương án mới trên cùng phạm vi, cộng khởi động, công bố tệp và kiểm. Lưu dấu riêng cho báo cáo tài nguyên, vì dấu nội dung chuỗi không bao gồm các số đo bên ngoài.

**Chưa có căn cứ đo tải lớn.** Đối chiếu đủ các cột [dự toán](../../research/stream_scale/projection.json) từ sáu báo cáo. 18,9641 giây là ngoại suy tuyến tính cho 100.000 từ trung vị tổng ở 50.000, chưa phải thời gian đo. Không có cơ sở từ hai kích thước nhỏ để bảo đảm trần LP hoặc tăng RAM theo đường thẳng. Kiểm riêng sáu chuỗi bằng [review.py](review.py) mất 17,65 giây trong lượt đo sau khi nạp thư viện, tiến trình đạt 158,69 MiB. Bộ kiểm bổ sung giữ bao lõm toàn mẫu và sắp đoạn theo độ dốc, chưa thiết kế cho hàng triệu hồ sơ. Chưa kiểm hệ điều hành khác, giới hạn phần cứng tức thời, mất điện hoặc nhiều người cùng ghi.

## Tái hiện tại gốc dự án

Windows, Python 3.10.7, NumPy 2.2.6, SciPy 1.15.3, một luồng. Chỉ dùng hạt đã công khai, mỗi ca nhiều nhất 50.000 khách. [suite.py](suite.py) hướng thư mục tạm của kiểm thử tác giả vào đây trong thời gian chạy. Mã gốc và bằng chứng không bị chỉnh sửa.

```powershell
$py = '.venv/Scripts/python.exe'
$env:PYTHONPATH = 'src'
$env:OPENBLAS_NUM_THREADS = $env:OMP_NUM_THREADS = $env:MKL_NUM_THREADS = '1'
$env:BLIS_NUM_THREADS = $env:NUMEXPR_NUM_THREADS = '1'
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:TEMP = $env:TMP = (Resolve-Path quality/stream_scale_review).Path
& $py -B -X utf8 -m quality.stream_scale_review.review
& $py -B -X utf8 -m quality.stream_scale_review.replay
& $py -B -X utf8 -m quality.stream_scale_review.protocol
& $py -B -X utf8 -m quality.stream_scale_review.suite
& $py -B -X utf8 -m research.stream_scale.measure --check --plans-sha256 82f5d50513a1301e02e3bd447d103037da5e59305e8c3f030bf53dee9b4f3373
& $py -B -X utf8 -m quality.stream_scale_review.probe --gate
```

Đợt kiểm chung trả mã 0 với 95/95 ca trong 100,04 giây, gồm 26 ca RDL-134, 40 ca đây và 29 ca RDL-132. Lệnh kiểm của tác giả trả mã 0 cho sáu chuỗi. Riêng `probe --gate` trả **mã 1** như [biên bản lỗi](findings.json). Kiểm thử xanh xác nhận đã tái hiện đúng phiên bản, kể cả các lỗi còn mở. Chỉ xét mở rộng sau khi có bản sửa riêng, thẩm định lại với dấu phiên bản mới và điều phối phê duyệt.
