# P01 · Kiểm độc lập chứng nhận theo khối

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Kết luận RDL-132.** Các lịch và cận của chín lượt phát triển đạt kiểm toán số học trên bản nguồn đã xem. **Chưa đề nghị chạy ở quy mô lớn hơn hẳn.** Phép thử thay đổi dữ liệu giữa hai lượt đọc đã lọt qua bộ kiểm của tác giả. Cần sửa cách nhận biết thay đổi, kiểm trạng thái bộ giải và chặn lệnh mơ hồ trước khi mở đợt thử tải mới. Không thấy lịch vi phạm trong tập gốc khi áp đúng loại trần. Không có bằng chứng tối ưu nguyên toàn cục, xác nhận mới hay hiệu quả kinh doanh.

[Hợp đồng](../../research/stream_bound/SCHEMA.md) · [Giao thức](../../research/stream_bound/PROTOCOL.md) · [Lịch và giá đã lưu](../../research/stream_bound/development.jsonl) · [Kết quả kiểm](results.json) · [Các lỗi tái hiện](findings.json)

## Phát hiện cần xử lý

Các ca sửa sai chỉ tồn tại trong bộ nhớ hoặc tiến trình thử riêng. Không thay đổi dữ liệu lưu. Dùng [probe.py](probe.py) để tái hiện. Các tình huống ép lỗi nội bộ dưới đây kiểm khả năng phát hiện bất nhất, không chứng minh lỗi đó đã xảy ra trên dữ liệu phát triển.

1. **Ưu tiên cao, dấu hai lượt chưa đủ.** [trial.py, dòng 18–22 và 103](../../research/stream_bound/trial.py#L18) chỉ băm mã, sản phẩm, kênh, ngày, giá trị và tiền. Hạt 17, 1.000 khách, khối 250, đề xuất 786 của khách cục bộ 61 trong lịch v0 ở khối đầu. Tại lần gọi thứ năm, đổi riêng `consent[61]` thành sai, hoặc `recent[61]` thành 3, hoặc danh sách ngày hợp lệ thành rỗng. Cả ba lần chương trình trả nguyên bản ghi và vẫn chọn dòng này. Kiểm lại từ bộ sinh sạch trả danh sách lỗi trống. Đổi giá trị đề xuất một đơn vị thì chương trình dừng đúng. Nguồn bị tiêm lỗi không nhất quán giữa thuộc tính khách và bảng đề xuất. Đây chính là trường hợp phải dừng. Nên khóa bản chụp theo khối, đưa cả kiểu, kích thước, vị trí, điều kiện đồng ý, lịch sử tiếp cận, bậc sản phẩm, ngày hợp lệ và mọi trường quyết định vào dấu. Kiểm lại điều kiện trên từng dòng được dùng của cả ba lịch tại lượt hai, kể cả v0. Lưu dấu khối trong chứng nhận để kiểm nguồn sau chạy.
2. **Trạng thái bộ giải.** [packing.py, dòng 10–16](../../research/stream_bound/packing.py#L10) nhận dòng và điểm mà không kiểm trạng thái. Giữ nguyên các dòng nhưng ép trạng thái thành `INFEASIBLE` ở khối đầu, hàm vẫn nhận 68 dòng. Nên quy định các trạng thái hợp lệ, kiểm riêng trường hợp rỗng, trạng thái hết giờ và dữ liệu mâu thuẫn. Báo riêng trạng thái từng khối, hai LP và lịch toàn kỳ. LP đã có kiểm `success`. Không chuyển trạng thái tối ưu của LP sang lịch nguyên.
3. **Chọn nhầm cấu hình.** [CLI, dòng 65](../../research/stream_bound/__main__.py#L65) nhận `--run 17 1000 250 --run 59 1000 250`, trả mã 0 và chỉ chạy hạt 59. Chặn mọi cờ chế độ lặp trước khi chạy hay ghi tệp. Kết quả của hạt 59 vẫn hợp lệ, nhưng lệnh mơ hồ có thể làm sai danh sách thử.
4. **Dung sai trường phụ.** [audit.py, dòng 129](../../research/stream_bound/audit.py#L129) cho lệch tuyệt đối 10⁻⁷ nghìn đồng. Cộng 9 × 10⁻⁸ vào `v0_float_k.objective` được hàm kiểm bản ghi chấp nhận. Trường này không quyết định cận nguyên. Dấu tệp chuẩn vẫn chặn sửa trực tiếp, lệnh tái chạy vẫn so toàn bộ trường. Nên ghi dung sai trong hợp đồng, tách kiểm gần đúng khỏi kiểm nguyên văn và không mở dung sai cho tick. Bộ kiểm độc lập so chính xác trường này trên môi trường đã đo.

## Phạm vi đã kiểm

- Khóa SHA-256 sau khi chuẩn hóa CRLF thành LF của [bản kê nguồn](../../research/stream_bound/SHA256SUMS) là `ad3baa87ed2a884cafdcc0e1b10a1ed7002ec3034c1a9378229e0c4bf21353d6`. [review.py](review.py) kiểm từng tệp kê và phiên bản sáu nguồn P01 trước và sau chạy. Các dấu nhận diện phiên bản, không xác minh thời điểm lập hồ sơ. Khi tác giả sửa, cần thẩm định lại trước khi nhận dấu mới.
- Tái sinh từng khối từ phần quan sát của [P01](../../projects/P01/stream.py). Dựng riêng tập khóa khách, sản phẩm, kênh, ngày từ [bộ sinh dân số](../../src/retail_lab/world.py) theo nhóm 1.000. Kiểm đủ từng tổ hợp đủ điều kiện, đồng ý, tần suất, kênh, bậc giá, chi cam kết và giá trị ròng từ dự báo. Đọc 854.716 dòng qua 57 khối của 9 lượt, gồm phần lặp ở các cỡ mẫu chung hạt. Đây không phải 854.716 quan sát độc lập.
- Bộ kiểm chứng nhận không nhập bộ tính cận, LP, DP, lựa chọn hoặc kiểm toán của nghiên cứu. Với `--proof-only`, không gọi cả bộ giải P01. Mặc định chỉ giải lại đối chứng v0 bằng [model.solve](../../projects/P01/model.py), kiểm từng chỉ số, giá khối đầu và trạng thái. Tách phép này khỏi [trace.py](trace.py), nơi chạy lại chính thuật toán của tác giả với vật chặn truy cập phần ẩn và hàm chấm. Hai bên dùng chung P01 và NumPy. Không phát hiện được mọi lỗi cùng nguồn, không kiểm hiệu quả ẩn.
- Trên 114 lượt đọc quan sát, hai bản của từng khối có cùng dấu tính theo toàn bộ trường. Tái tạo đúng chín bản ghi. Cả 171 lượt giải cục bộ đều trả `FEASIBLE` bằng `dual_repair`. Cả 18 LP hạn chế thành công. Trạng thái này không thuộc dữ liệu gốc của từng lịch trong JSONL và được ghi nhận ở lần chạy kiểm. Bộ kiểm gốc `--replay` cũng khớp cả chín lượt.
- Đối chiếu gốc, giá không âm, giá chung không đổi, giá tiền tố không tăng theo từng tài nguyên. Kiểm trần cấp, tiền bội 50 đồng, một dòng tối đa mỗi khách, cấm chi vượt từng mốc nội bộ. Kiểm cả các đoạn đầu với cận tương ứng, số tick, điểm sàn, trần nguyên, điều kiện chọn lịch, thứ tự khi hòa, trạng thái tiền tố, từng khoảng và phép tách phần thiệt do trần. Mọi giá trị tối ưu ở đây tính theo **dự báo ròng**, không trừ tiền cam kết lần thứ hai.

## Lập luận cho hai cận

Đặt P là bài kiểm trần ở cuối từng khối và F là bài chỉ kiểm ở cuối kỳ. Với t khách, trần lũy kế C(t) gồm phần nguyên của 6%, 15%, 22% số khách cho ba kênh và 2.500t đồng. Từng người được bỏ qua hoặc nhận một dòng. Tập P nằm trong F.

Dùng S = 10⁶ tick mỗi đồng. Với giá trị binary64 v tính bằng nghìn đồng, bộ kiểm nhân chính xác với 2¹⁰⁰ bằng dịch số mũ, kiểm kết quả là số nguyên hữu hạn rồi nhân 1.000 trong số nguyên Python. Mọi dòng ở mẫu này biểu diễn được. Nếu dữ liệu khác không khớp lưới này, bộ kiểm dừng. Gọi V là giá trị chính xác tính bằng đồng. Cộng sàn của S·V trên từng dòng đã chọn rồi chia lấy sàn một lần cho S cho cận dưới L. Tổng đó không vượt giá trị thật của lịch.

Với giá pᵦ của khối b và vectơ dùng tài nguyên a, phần dư một khách tính bằng trần của giá trị lớn nhất trong 0 và các số S·V − pᵦ·a. Phép lấy trần giao hoán với cực đại trên tập hữu hạn và trừ một số nguyên. Do đó công thức này đối chiếu được với cách tác giả lấy trần từng dòng trước. Đặt p sau khối cuối bằng 0 và nhân tử λᵦ = pᵦ − pᵦ₊₁. Với P, mọi λ đều không âm. Một dòng ở khối b xuất hiện trong tất cả các trần từ b trở đi, nhận tổng giá bằng pᵦ. Do đó tổng phần dư mọi khách cộng tổng λᵦ·C(tᵦ) chặn trên giá trị lịch tính bằng tick. Với F chỉ được giữ nhân tử ở mốc cuối, tương đương giá chung. Chia cho S và lấy trần **một lần** cho U. Lập luận dùng được cả khi cho phép chia nhỏ một dòng theo tỷ trọng, miễn tổng tỷ trọng mỗi người không quá 1. Giá từ LP hạn chế tự nó không chứng nhận điều gì nếu thiếu bước duyệt toàn bộ đề xuất.

Trừ hai khoảng thu được max(0, L_F − U_P) ≤ OPT_F − OPT_P ≤ U_F − L_P. Khi hạ thấp U_P, cận dưới của thiệt hại có thể tăng. Không dùng U_P làm cận cho F. Ví dụ hai khối mỗi khối cấp thêm 100 đồng, hai người đầu cùng có đề xuất giá trị 130 đồng tốn 100 đồng, khối sau trống. P đạt 130 trong khi F đạt 260. Dùng giá tiền 1,3 rồi 0 cho cận đúng 130 của P nhưng sai cho F. Đảo thứ tự khối và đảo luôn giá thì ngay P cũng đạt 260 trong khi cận giả chỉ là 130.

## Phép đối chiếu bổ sung bằng phân số

[cash.py](cash.py) bỏ ba trần kênh và cho phép trộn các lựa chọn trên từng khách. Đây là phân tích sau khi đã xem các mẫu phát triển. Nó không thay giao thức hay điểm của tác giả.

1. Mỗi khách có điểm gốc (0, 0) cùng các cặp (chi, giá trị). Lấy biên lõm trên theo chi. Bỏ điểm đắt hơn mà lợi ích không tăng. Chuyển từ một đỉnh sang đỉnh kế tiếp tạo một đoạn có độ dốc là giá trị tăng thêm chia chi tăng thêm. Độ dốc giảm nghiêm ngặt theo từng người.
2. Duyệt các đoạn theo độ dốc giảm. Với đoạn thuộc khối b, cấp tối đa bằng chiều rộng và phần dư nhỏ nhất ở mọi mốc từ b trở đi. Với F chỉ cần xét ngân sách cuối. Nếu cấp một phần thì không thể tiếp tục cấp cho khách này do đã chạm một mốc. Luôn nhận được một tổ hợp lồi trên hai đỉnh kề nhau. Cập nhật cả tỷ trọng từng kênh khi đổi đỉnh.
3. Khi một mốc đầy, ghi độ dốc đang cấp. Lấy giá ở b bằng giá lớn nhất của các mốc đã đầy từ b về cuối, mặc định 0. Với F chỉ dùng mốc cuối. Tính trực tiếp đối ngẫu trên **mọi** lựa chọn gốc bằng phân số và đòi bằng đúng tổng phân bổ. Bình đẳng này cùng tính khả thi chứng minh tối ưu của bài nới lỏng mà không cần tin vào thứ tự tham lam. Bộ kiểm đòi mọi chi dương. Đây là tính chất của dữ liệu đã xét.
4. Cả 18 nghiệm phân số trên mẫu chính còn thỏa trần kênh tương ứng, nên cũng đạt tối ưu LP đầy đủ. Không suy ra tối ưu nguyên. Trên mẫu rất nhỏ có nghiệm vượt kênh. Khi đó giá trị LP chỉ theo tiền vẫn là cận trên, không dùng nghiệm phân số ấy làm lịch.

## Kết quả tính lại

G là U − L, đơn vị đồng mỗi danh mục. Hai cột LP dùng cùng L của tác giả và chỉ thay U bằng trần nguyên của giá trị LP phân số. Cột cuối đếm mốc mà lịch free vượt ít nhất một trần tiền tố.

| Khách | Hạt | Đề xuất | G v0 | G P | G P theo LP | G F | G F theo LP | Mốc vượt |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1000 | 17 | 17792 | 4050 | 346 | 340 | 129 | 124 | 2 |
| 1000 | 42 | 17712 | 12634 | 374 | 337 | 374 | 337 | 0 |
| 1000 | 59 | 17376 | 2534 | 497 | 497 | 23 | 22 | 1 |
| 5000 | 17 | 90342 | 9937 | 117 | 79 | 299 | 299 | 1 |
| 5000 | 42 | 89646 | 3262 | 58 | 53 | 58 | 56 | 0 |
| 5000 | 59 | 87168 | 2444 | 166 | 158 | 99 | 94 | 4 |
| 10000 | 17 | 180334 | 20494 | 361 | 195 | 374 | 167 | 6 |
| 10000 | 42 | 178046 | 4113 | 197 | 167 | 117 | 114 | 2 |
| 10000 | 59 | 176300 | 18854 | 264 | 241 | 249 | 242 | 1 |

- Có 7/9 lịch free vượt trần tiền tố, tổng cộng 17 mốc. Hạt 17, 1.000 khách, riêng L_F = 1.697.500 đã vượt U_P = 1.697.484. Không được tráo bài. Hạt 42, 5.000 khách, giá shared và nested cùng nới rộng cận 13 đồng so với v0. Bộ chọn cuối dùng cận v0 đúng. Hai lịch mới đều cải thiện L trên cả chín ca đúng phạm vi tương ứng.
- Đối chiếu LP hạ cận trên nguyên ở 16/18 bài, nhiều nhất 207 đồng. Hạt 17, 10.000 khách, khoảng mất do riêng các trần tiền tố từ 2.845–3.580 đồng thu hẹp thành 3.011–3.373 đồng. Đây là biên cho chênh lệch của hai tối ưu nguyên cùng cơ chế, không phải thu nhập thực tế.
- Cả ba bộ giá đều cho giá kênh bằng 0 ở mọi khối. Bằng chứng mạnh về ràng buộc tiền, yếu về tình huống kênh khan hiếm. Phản ví dụ hai khách ở [kiểm thử](test_review_r132.py) cho thấy khi hai người cùng thích kênh có một suất, DP chỉ tối ưu tiền có thể bị bác rồi trả lịch cũ giá trị 10, dù đổi kênh đạt 17. Nới bỏ kênh đạt 18. Đây là giới hạn cải thiện cục bộ, không vi phạm cận.
- [Oracle](oracle.py) ghép các nửa tập khách độc lập bằng số nguyên chính xác. Cố định ba lượng dùng kênh, bỏ trạng thái có một trạng thái khác không đắt hơn và không kém điểm. Hai trạng thái cùng biên ghép có cùng lựa chọn còn lại nên phép loại an toàn. Khi ghép tiếp khối mới chỉ giữ trạng thái đúng trần tương ứng. Đối chiếu cả hai bài với vét cạn 729 phương án cho mỗi trong 27 bài sáu khách. Với ba ca P01 gồm hai khối 12 khách, giá trị phân số khớp đúng oracle của tác giả. Hạt 59 cho OPT_P ≈ 32.790,03 và OPT_F ≈ 33.806,32 đồng, trong khi U nested chỉ 33.754 đồng.

## Lệnh kiểm lại

Từ gốc dự án với môi trường Python đã cài. Các lệnh chỉ đọc bằng chứng. Lệnh cuối là phép kiểm cho quyết định mở rộng, dự kiến **mã 1** ở bản đã xem. Các kiểm thử tái hiện phát hiện cũ nhằm chống bỏ sót hồi quy. Việc chúng qua không thay thế điều kiện mở rộng.

```powershell
$env:PYTHONPATH = "src"
$env:PYTHONDONTWRITEBYTECODE = $env:PYTHONUTF8 = "1"
$env:OPENBLAS_NUM_THREADS = $env:MKL_NUM_THREADS = $env:OMP_NUM_THREADS = $env:NUMEXPR_NUM_THREADS = $env:BLIS_NUM_THREADS = "1"
$py = ".venv/Scripts/python.exe"
& $py -B -m quality.stream_bound_review.review --check --proof-only
& $py -B -m quality.stream_bound_review.review --check
& $py -B -m quality.stream_bound_review.trace
& $py -B -m research.stream_bound --replay
& $py -B -m pytest -q -p no:cacheprovider research/stream_bound quality/stream_bound_review
& $py -B -m quality.stream_bound_review.probe --gate
```

Windows Python 3.10.7, NumPy 2.2.6, SciPy 1.15.3, một luồng tính số. Lượt kiểm độc lập không giải v0 mất 7,86 giây, đỉnh tiến trình 101,63 MiB. Lượt kèm giải v0 trong lần đo riêng mất 7,59 giây, đỉnh 102,06 MiB. Thời gian tính từ sau nhập mô đun, chịu tải nền, không dùng để so tốc độ. Phát lại mã tác giả mất 6,83 giây, đỉnh 74,08 MiB. Chưa thử hệ điều hành khác. Bộ kiểm LP bổ sung giữ các dòng theo người trong RAM và sắp xếp toàn bộ đoạn, không thiết kế cho tải lớn.

Kết quả kiểm chung đạt 57/57 ca trong 28,70 giây, gồm 28 ca gốc và 29 ca đối chiếu. Các lệnh kiểm chứng nhận và phát lại trả mã 0. Lệnh đánh giá sẵn sàng mở rộng trả mã 1 và kết quả khớp [biên bản lỗi](findings.json).

**Điều kiện trước khi tăng quy mô.** Khắc phục ba lỗi đầu, kiểm lại các ca âm trên nguồn mới và xác minh lại các lịch gốc. Tách phép thử bắt buộc kênh có giá dương, kiểm trạng thái LP khi dừng sớm, đọc lại chứng nhận từ đĩa và đo bộ nhớ theo khối. Khi mở rộng cần khóa cấu hình mới riêng, tránh tăng giới hạn ngầm trên bản phát triển. Lượt lớn nhất ở đây có 10.000 khách. Không dùng lô ẩn, không ước lượng thời gian cho 10 triệu từ các số đo này.
