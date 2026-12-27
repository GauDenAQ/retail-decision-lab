# P01 · Giá tài nguyên chung và khoảng cách tối ưu có chứng nhận

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Nên giữ lịch P01 hiện có và thử phương án hai lượt trong một nhánh ngoại tuyến.** Trên ba mẫu 10.000 khách, khi chỉ có trần cuối kỳ, chênh lệch được chứng nhận giữa lịch tốt nhất và cận trên còn 117–374 đồng, so với 4.113–20.494 đồng khi dùng lịch và giá khối đầu của v0. Nếu buộc giữ trần tiền tố, con số tương ứng là 197–361 đồng. Chưa thử phương pháp mới trên 10 triệu khách.

**Kết quả quan trọng nhất về phân rã.** Ở 10.000 khách hạt 17, kể cả giải nguyên tối ưu, việc buộc tôn trọng các mốc cấp ngân sách từng khối làm mất từ **2.845 đến 3.580 đồng** so với chỉ kiểm cuối kỳ. Khoảng này tách được một phần thiệt hại do thay tập nghiệm khỏi sai số của bộ giải. Trên 4/9 ca, cận dưới của phần mất này vẫn bằng 0. Không thể kết luận có mất mát nghiêm ngặt ở bốn ca đó.

[Đề gốc](../../projects/P01/README.md) · [Giao thức trước đo](PROTOCOL.md) · [Hợp đồng kiểm chéo](SCHEMA.md) · [Lịch và giá](development.jsonl) · [Thử bỏ từng thành phần sau đo](ablation.json) · [Dấu tệp](SHA256SUMS)

## Đọc đúng đối chứng

[Luồng gốc](../../projects/P01/stream.py) tạo tối đa một bậc giá phù hợp cho mỗi nhóm sản phẩm của khách. Có thể không chọn. Mỗi khách chỉ được nhận tối đa một dòng. Một dòng dùng một suất kênh và chiếm toàn bộ tiền liên hệ cộng ưu đãi. Giá trị v trong bài này luôn là **dự báo ròng ở thời điểm lập lịch**. Chi cam kết chỉ đi vào ràng buộc. Không trừ lần thứ hai và không dùng điểm ẩn.

[Báo cáo quy mô gốc](../../reports/scale/ten-million.json) có 10 triệu khách, khối 10.000, 50 sản phẩm, hạt 42. Báo cáo ghi mục tiêu 17.160.752,395734683 nghìn đồng, cận 17.162.512,472780373 nghìn, độ rộng tương đối khoảng 0,0102564%, trạng thái FEASIBLE. Đã so dấu phiên bản mã P01, không chạy lại. Báo cáo tổng không chứa mọi giá trị hàng nên chưa đủ để suy ngược chứng nhận số nguyên cho lần chạy đó.

V0 dùng đúng `model.solve` với `milp_edges=0`, `seconds=25`, `dual_steps=25`, cấp phần còn lại tới cuối từng khối như chương trình gốc. Không nhầm v0 này với phương án xếp theo tỷ lệ phản hồi mang tên baseline trong báo cáo gốc. Giá lấy từ lần giải khối đầu đã là giá chung của v0. Điểm mới ở đây là học giá từ nhiều khối, chia lại tài nguyên, sửa lựa chọn sát ngưỡng và đối soát hai phía bằng số nguyên. Tệp bằng chứng giữ cả bộ số dấu phẩy động ban đầu trong `v0_float_k` và chứng nhận v0 làm tròn ra ngoài. Trên chín ca, hai cận v0 sau quy cùng đơn vị lệch tối đa dưới 0,87 đồng.

## Hai tập nghiệm

Đặt L(t) = (⌊0,06t⌋, ⌊0,15t⌋, ⌊0,22t⌋, 2500t). Ba thành phần đầu tính theo lượt, cuối theo đồng. Với khối b kết thúc tại tᵦ, đặt dᵦ = L(tᵦ) − L(tᵦ₋₁). Ký hiệu aⱼ là vectơ tài nguyên của dòng j, Aᵦ là tổng dùng của khối.

- **F, cuối kỳ.** Tổng Aᵦ ≤ L(n). Mọi hàng đã quan sát trước khi chốt quyết định. Một khối có thể dùng nhiều hơn phần lũy kế đến khối đó.
- **P, tiền tố.** Đòi thêm tổng A từ đầu đến b ≤ L(tᵦ) cho *mọi cuối khối*. Mốc này theo thứ tự xử lý hồ sơ, không theo từng khách, ngày gửi hay thời điểm nhận phản hồi. Có thể dành tiền từ trước sang sau. Không được vay từ tương lai.

P là tập con của F. Cả hai dùng chung thông tin quan sát ngoại tuyến. Nếu hồ sơ chỉ đến tuần tự và phải quyết định ngay, cơ chế hai lượt không áp dụng nguyên trạng. Bộ sinh cũ trả cả dữ liệu quan sát và phần ẩn. Mô đun chỉ lấy phần tử 0, không gọi hàm chấm. Bộ kiểm thử dùng vật thế chặn mọi lần lấy phần tử 1 và xác nhận đúng hai lượt đọc khi lập lịch.

## Phép chứng nhận

Một tick bằng một phần triệu đồng, S = 10⁶. Dữ liệu đầu vào là số binary64 Vⱼ tính theo nghìn đồng. Ý nghĩa số học được khóa vào đúng phân số Vⱼ do bộ sinh trả về. Nếu Vⱼ = a/b chính xác, đặt

```text
v⁻ⱼ = floor(a × 1000 × S / b)
v⁺ⱼ = ceil (a × 1000 × S / b)
L = floor(Σ dòng đã chọn v⁻ⱼ / S).
```

Dùng chia nguyên, kể cả với số âm. Tính `ceil(float(0.1) * 10**9)` trực tiếp cho 100.000.000, trong khi trần chính xác trên phân số được lưu là 100.000.001. Chi cam kết được khôi phục về đồng, kiểm chia hết cho 50 và kiểm đổi ngược đúng giá trị nguồn. Không thay đổi mô hình giá trị dự báo thành bài toán làm tròn từng hàng tới một đồng. Sàn từng hàng theo tick và sàn tổng làm mất dưới 1 + n/S đồng so với chính lịch đó.

Cho giá nguyên không âm pᵦ, các giá kênh theo tick trên lượt, giá tiền theo tick trên đồng. Với mỗi khách i của khối b, tính

```text
rᵢ = max(0, max trên mọi dòng j của i (v⁺ⱼ − pᵦ·aⱼ))
U = ceil((Σᵢ rᵢ + Σᵦ pᵦ·dᵦ) / S).
```

Chặn mỗi khách riêng được vì chọn tối đa một dòng và có quyền im lặng. Cộng lại, chỉ còn phải chứng minh tổng pᵦ·Aᵦ không vượt tổng pᵦ·dᵦ. Đặt Rᵦ là tài nguyên dư lũy kế, R₀ = 0. Lấy hiệu hai tổng cho đồng nhất thức

```text
Σᵦ pᵦ·(dᵦ−Aᵦ) = p_B·R_B + Σ từ b=1 đến B−1 (pᵦ−pᵦ₊₁)·Rᵦ.
```

Với F, chỉ biết R_B không âm, nên dùng **cùng giá** ở mọi khối. Với P, mọi Rᵦ đều không âm, nên cho phép giá **không tăng theo khối trên từng thành phần**. Giá tăng có thể làm cận sai ngay cả với P. Ví dụ hai khối cùng cấp một suất, khối đầu trống, khối sau có hai khách mỗi người giá trị 1. Đặt giá lần lượt 0 và 1 cho cận giả 1, trong khi cả hai khách ở khối sau đều được phép nhận và đạt 2.

Mỗi giá của bộ giải được lượng tử hóa lên, nhưng tính hợp lệ đến từ việc **tính lại toàn bộ rᵢ tại chính giá đã lượng tử hóa**. Không cần tin độ chính xác của nhân tử LP hoặc bộ giải cục bộ. Chỉ làm tròn lên tới đồng một lần sau cộng tất cả khối. [integer.py](integer.py) kiểm miền trước khi dùng int64, bao gồm giá trị tối đa 10¹³ tick mỗi hàng, tổng cực đại từng khách không âm không quá 10¹⁷ tick mỗi khối. Tích giá với trần và tổng liên khối dùng số nguyên Python. [audit.py](audit.py) tính độc lập từng dòng bằng số nguyên Python và dựng lại trần, kiểm cả người nhận, đồng ý, tần suất, sản phẩm, ngày, kênh và sổ chi.

## Thuật toán hai lượt

1. **Lượt một, tạo phương án đại diện.** Giải v0 và giữ chỉ số đã chọn. Trong từng khối, đặt thử giá đầu và giá cục bộ, dịch giá tiền trên lưới đã chốt, thêm trường hợp khóa từng kênh. Mỗi khách lấy dòng có phần dư cao nhất nếu dương. Mỗi cột chỉ lưu bốn lượng dùng và tổng dự báo. Có cột rỗng, cột v0 và tối đa 40 cột từ giá. Có thể gộp cột cùng tài nguyên. Không cần lưu tất cả đề xuất.
2. **Giữa hai lượt, điều phối.** [master.py](master.py) tối đa hóa tổng giá trị các cột với trọng số không âm cộng bằng một trong mỗi khối. Với F dùng trần cuối. Với P thêm biến dư không âm và phương trình lượng dùng dự tính + dư sau − dư trước = dᵦ. Dùng HiGHS đơn hình đối ngẫu một luồng. Các trọng số cho mốc cấp lũy kế, cộng phần dư cuối kỳ, làm tròn tới lượt và bội 50 đồng, chặn bởi trần áp dụng. Nhân tử cho giá thử. Chuẩn hóa không âm và lấy cực đại từ phải sang trái với P. LP ít cột có thể bỏ sót phương án tốt và nghiệm trộn có thể không nguyên. Giá trị LP hạn chế tự nó không chứng nhận được tối ưu nguyên.
3. **Lượt hai, sửa và chặn.** Kiểm dấu dữ liệu hai lượt, định giá mọi hàng cho v0, shared và nested. Dưới hai bộ mốc cấp, [packing.py](packing.py) chạy solve cục bộ rồi chọn tới 32 khách theo sai khác với lựa chọn tốt nhất sau trừ giá, tiếp đến chênh lệch giữa hai lựa chọn đầu, có tính cả bỏ. Giữ nguyên phần còn lại. Quy hoạch động nhiều lựa chọn trên tiền còn lại theo bội 50 đồng, mỗi khách chỉ chuyển từ lớp trước. Nếu vượt kênh thì bỏ lần sửa, nếu không tăng tổng tick sàn thì cũng giữ lịch cũ. Bước này không bảo đảm giải tối ưu cả khối.
4. **Chốt cả lịch.** [trial.py](trial.py) giữ lịch v0, pooled theo P, free theo F. Với F chọn lịch có tổng tick sàn cao nhất và cận nhỏ hơn giữa v0, shared. Với P chỉ dùng các lịch vượt qua kiểm mọi tiền tố, kể cả free nếu đủ điều kiện. Có thể thêm cận nested. Không ghép các đoạn tùy ý. Hai phía cùng giữ v0 nên khoảng công bố không rộng hơn v0, còn từng thành phần thô có thể thua.

RAM khi lập lịch phụ thuộc bảng đề xuất của một khối, các cột tóm tắt, trạng thái DP và chỉ số các dòng đã chọn. Bản thử giữ chỉ số ba lịch trong RAM rồi xuất một dòng JSON mỗi ca. Không tuyên bố bộ nhớ hằng số theo số khách. Với B khối, E đề xuất và H ≤ 42 cột mỗi khối, LP có O(BH) biến và số phần tử khác 0 cùng bậc do mô hình dòng dư. Tạo cột tốn các lần duyệt trong bộ nhớ trên từng khối và sắp xếp cục bộ. Không có cam kết thời gian đa thức cho đơn hình dùng ở đây.

## Kết quả trên hồ sơ phát triển

Chín lượt, 57 khối, 854.716 đề xuất nếu cộng theo lượt. Các mẫu cùng hạt lồng nhau, không coi tổng này là số quan sát độc lập. Độ rộng G = U − L chặn trên phần còn có thể cải thiện của lịch, không phải sai số thật đã biết. ppm là 10⁶ G/L. Cột cuối chặn tổn thất do **riêng việc áp tiền tố**, tính từ

```text
max(0, L_F−U_P) ≤ OPT_F−OPT_P ≤ U_F−L_P.
```

| Khách | Hạt | G v0 (đ) | G P (đ) | G F (đ) | P ppm | F ppm | Mất do tiền tố (đ) |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1000 | 17 | 4050 | 346 | 129 | 203,87 | 75,99 | 16–491 |
| 1000 | 42 | 12634 | 374 | 374 | 212,15 | 212,15 | 0–374 |
| 1000 | 59 | 2534 | 497 | 23 | 297,58 | 13,77 | 128–648 |
| 5000 | 17 | 9937 | 117 | 299 | 13,52 | 34,56 | 379–795 |
| 5000 | 42 | 3262 | 58 | 58 | 6,70 | 6,70 | 0–58 |
| 5000 | 59 | 2444 | 166 | 99 | 20,08 | 11,97 | 985–1250 |
| 10000 | 17 | 20494 | 361 | 374 | 20,89 | 21,63 | 2845–3580 |
| 10000 | 42 | 4113 | 197 | 117 | 11,45 | 6,80 | 0–226 |
| 10000 | 59 | 18854 | 264 | 249 | 15,68 | 14,79 | 0–275 |

Ví dụ 1.000 khách hạt 17, lịch free đạt ít nhất 1.697.500 đồng, vượt cận P 1.697.484 đồng. Mang nhầm cận P sang F sẽ tạo chứng nhận sai. Có **7/9** lịch free không dùng được dưới P. Hai trường hợp dùng được là hạt 42 ở 1.000 và 5.000 khách.

### Tách hiệu quả và phản ví dụ thua

Dưới đây là số đồng **trước khi giữ giá hoặc lịch v0 làm dự phòng**. Hai cột giá lấy U v0 trừ cận mới, cột lịch lấy L mới trừ L v0. Mọi chênh lệch dùng hai đầu đã làm tròn. Dương có lợi cho phương án mới.

| Khách | Hạt | Giá shared | Giá nested | Lịch pooled | Lịch free |
|---:|---:|---:|---:|---:|---:|
| 1000 | 17 | 132 | 277 | 3427 | 3789 |
| 1000 | 42 | 5246 | 5246 | 7014 | 7014 |
| 1000 | 59 | 257 | 408 | 1629 | 2254 |
| 5000 | 17 | 2534 | 3212 | 6608 | 7104 |
| 5000 | 42 | −13 | −13 | 3204 | 3204 |
| 5000 | 59 | 97 | 1181 | 1097 | 2248 |
| 10000 | 17 | 1564 | 4783 | 15350 | 18556 |
| 10000 | 42 | 58 | 87 | 3829 | 3938 |
| 10000 | 59 | 2653 | 2664 | 15926 | 15952 |

Giá shared và nested đều 8 thắng, 0 hòa, 1 thua trước lựa chọn. Hai lịch đều 9 thắng, 0 hòa, 0 thua trong đúng bài tương ứng. Hạt 42 ở 5.000 khách, v0 có U = 8.660.312 đồng, hai giá mới cho 8.660.325 đồng. Việc chọn giá bằng LP hạn chế không bảo đảm giảm cận. Trên cả 57 khối, giá ba kênh của shared và nested đều bằng 0. Thử nghiệm thực chất chủ yếu kiểm sức ép ngân sách. Đã kiểm riêng trường hợp giá kênh dương bằng bài nhân tạo.

**Hậu kiểm đã biết kết quả chính.** [ablation.py](ablation.py) bỏ từng thành phần, giữ nguyên hạt và cách chấm. Khi chỉ sửa DP trên mốc v0, hạt 42 ở 10.000 khách giảm 97 đồng. Khi chỉ chia lại mốc P không sửa DP, hạt 59 ở 5.000 khách giảm 171 đồng. Tại 10.000 khách hạt 42, chỉ chia mốc P tăng 3.861 đồng, thêm DP còn tăng 3.829 đồng. Tối đa hóa cục bộ có thể ảnh hưởng phần còn lại chuyển sang khối sau. Không thêm các phương án hậu kiểm vào kết quả chính. Các trường hợp này ủng hộ giữ đối chứng nguyên lịch và kiểm mức cải thiện ở cấp toàn kỳ.

### Kiểm tối ưu nhỏ

[tiny.py](tiny.py) dùng hai khối 12 khách cùng bộ sinh. Quy tất cả phân số binary64 về một mẫu chung, dùng số nguyên Python. Trạng thái ghi đúng số dùng ba kênh và cam kết, giữ giá trị lớn nhất trên mỗi trạng thái. Duyệt lần lượt từng khách, cho bỏ hoặc lấy đúng một dòng. Hai phần lịch cùng trạng thái có cùng tập nối tiếp, nên giữ lịch tốt hơn không mất nghiệm. Chỉ dùng cho ca nhỏ vì số trạng thái có thể rất lớn.

| Hạt | OPT P (đ, làm tròn hiển thị) | OPT F (đ, làm tròn hiển thị) | U v0 | U shared | U nested |
|---:|---:|---:|---:|---:|---:|
| 17 | 44.681,10 | 44.681,10 | 51.202 | 46.141 | 45.627 |
| 42 | 35.919,74 | 35.919,74 | 38.912 | 36.168 | 36.541 |
| 59 | 32.790,03 | 33.806,32 | 35.320 | 34.657 | 33.754 |

Hạt 59 có U nested nhỏ hơn OPT F. Một kiểm riêng vét cạn 36 cách chọn cho bài bốn khách có nhiều lựa chọn, đối chiếu với DP chính xác và các giá thử. Bài kênh khan hiếm cấp một suất mỗi khối, hai khách khối đầu giá trị 100 mỗi người, hai khách khối sau giá trị 10. Tối ưu P bằng 110, F bằng 200. Kiểm cả cận đạt hai giá trị đó. Các ca khác gồm lỗi làm tròn, đổi giá giữa khối, vi phạm tiền tố, sửa lịch, sai tiền, sai cận, thiếu khối, dữ liệu không hữu hạn và trùng khóa.

## Chạy và phân biệt mức kiểm

Từ gốc bằng môi trường dự án, một luồng. Mã 0 nghĩa là đạt phép kiểm đã chọn.

```powershell
$env:PYTHONPATH = 'src'
$env:OPENBLAS_NUM_THREADS = $env:OMP_NUM_THREADS = $env:MKL_NUM_THREADS = '1'
$py = '.venv/Scripts/python.exe'
& $py -B -X utf8 -m research.stream_bound --check
& $py -B -X utf8 -m research.stream_bound --replay
& $py -B -X utf8 -m research.stream_bound --run 42 1000 250
& $py -B -X utf8 -m research.stream_bound.tiny
& $py -B -X utf8 -m research.stream_bound.ablation
& $py -B -X utf8 -m pytest -q -p no:cacheprovider research/stream_bound
```

- `--check` đối chiếu SHA-256 chuẩn hóa LF, lịch, trần, giá và cận bằng một lượt đọc lại từng khối theo đầu vào gốc. Không giải lại LP. Đảm bảo tính nhất quán và khả thi. Một lịch khác hợp lệ với toàn bộ số liệu sửa tương ứng cần dấu tệp đáng tin hoặc tái giải để xác định nguồn gốc.
- `--replay` kiểm như trên rồi dựng lại cả chín bản quyết định và so đúng trường, gồm giá, phân bổ, lịch và số v0 dấu phẩy động. Có thể khác do phiên bản số học hay nghiệm đồng hạng. Kiểm hậu kiểm chi tiết nằm trong pytest. `--run SEED N BLOCK` chỉ nhận chín cấu hình đã chốt. `--build` chỉ dùng khi chưa có development.jsonl trong bản sao nguồn, ghi độc quyền và từ chối ghi đè.
- Đo trên Windows, Python 3.10.7, NumPy 2.2.6, SciPy 1.15.3. Chạy hai lượt riêng cho từng mẫu 10.000 khách lần lượt 0,8111 / 0,8246 / 0,7602 giây theo thứ tự hạt, chưa tính lượt kiểm. Tạo chín bản kèm kiểm mất 6,592 giây, đỉnh 73,96 MiB. `--check` đo 2,610 giây, 68,89 MiB. `--replay` đo 7,027 giây, 74,65 MiB. Giờ trong lệnh tính sau nhập mô đun. Đầu ra 252.133 byte LF. Kiểm thử 28 ca đạt, kể cả ca khan hiếm kênh. Chưa đo máy khác. Không so trực tiếp thời gian này với báo cáo gốc vì khác quy mô và không chạy phần chấm ẩn hay các chính sách phụ.
- Giao thức và định dạng chốt trước khi chạy. Phân tích bỏ thành phần và bài khan hiếm kênh được bổ sung sau đo. Không đổi thuật toán theo kết quả. Dấu tệp phát hiện lệch phiên bản so với bản kê, không chứng thực độc lập thời gian tạo. Chưa có xác nhận mới hay thẩm định bên ngoài.

## Nguồn phương pháp và quyết định cho giai đoạn sau

- Đã đọc phần mô tả phối hợp bằng giá, cột và trọng số ở trang 101–102 trong [Dantzig & Wolfe, 1960, Decomposition Principle for Linear Programs](https://ise.ncsu.edu/wp-content/uploads/sites/9/2020/08/decomposition-opre.8.1.pdf), [DOI](https://doi.org/10.1287/opre.8.1.101). Ở đây chỉ tạo một tập cột hữu hạn trước rồi giải bài phối hợp. Không tuyên bố hội tụ của quy trình sinh cột lặp đầy đủ.
- Đã kiểm phần chứng minh bất đẳng thức đối ngẫu yếu quanh ký hiệu LR và dấu nhân tử trong [Fisher, The Lagrangian Relaxation Method for Solving Integer Programming Problems, bản in lại](https://my.eng.utah.edu/~kalla/phy_des/lagrange-relax-tutorial-fisher.pdf), [bản gốc 1981](https://doi.org/10.1287/mnsc.27.1.1). Đổi chiều cho bài cực đại. Phép cộng dồn theo tiền tố, lượng tử hóa có hướng và bước sửa lịch ở trên được tự lập và kiểm riêng. Hai tài liệu không cung cấp tham số hay kết quả cho P01.
- **Ưu tiên kỹ thuật.** Thử thay phần chia tài nguyên và kiểm cận trước. Khi cần tăng quy mô, cần thử riêng tình huống kênh thật sự ràng buộc, thay đổi thứ tự và kích thước khối, đo thời gian với cùng phạm vi đối chứng. Lưu danh sách đã chọn theo khối ra tệp có dấu và đọc lại sau khi chọn cả lịch để giảm RAM. Vẫn giữ v0 dự phòng. Nếu trần tiền tố là bắt buộc, chỉ dùng lịch đã qua sổ tiền tố. Không hạ yêu cầu bằng cách chuyển sang bài F. Mọi thử tải lớn cần đợt chạy riêng.
