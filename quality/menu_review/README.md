# RDL-115 · Thẩm định độc lập P02 về độ phủ và quyền chờ

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Kết luận.** Tái lập được chỉ tiêu chính của [RDL-109](../../research/menu_stress/README.md), toàn bộ sổ chấm và 24 giá trị tối ưu hậu kiểm trong dung sai. Phát hiện một lỗi kiểm miền ở bộ đối soát gốc. Tệp điểm đã lưu không chứa lỗi đó. Chỉ kết luận về mẫu phát triển và luật sinh giả định. Đơn vị tiền trong biên bản là **nghìn đồng tăng thêm trên toàn bộ 1.000 hồ sơ trong 12 tháng**, lấy kỳ vọng cả trường hợp hủy sau thử.

**Giới hạn nhận diện mạnh hơn.** Biết cả độ phủ và tỷ lệ trả phí trong từng phân khúc vẫn chưa xác định được dấu của lãi. Thậm chí thứ tự lãi của hai chính sách có thể đảo trên cùng tập thống kê quan sát. Đây là phản ví dụ hậu kiểm, không gán xác suất xảy ra hay khuyến nghị triển khai thực tế.

## Cách chạy lại

Từ gốc kho với môi trường đã có. Hai lệnh đầu chỉ đọc. Lệnh cuối chứa một phép thử riêng nhắm vào bộ kiểm gốc, chỉ thay luồng đọc trong bộ nhớ. Không sinh hạt mới.

```powershell
$env:PYTHONUTF8 = $env:PYTHONDONTWRITEBYTECODE = '1'
$env:OPENBLAS_NUM_THREADS = $env:MKL_NUM_THREADS = $env:OMP_NUM_THREADS = '1'
$py = '.venv/Scripts/python.exe'
& $py -B -X utf8 -m quality.menu_review --check
& $py -B -X utf8 -m quality.menu_review --examples
& $py -B -X utf8 -m pytest -p no:cacheprovider -q quality/menu_review
```

- `--check` kiểm dấu nguồn và bằng chứng, dựng lại toàn bộ, tính lại các cận, đối chiếu cả ba phản ví dụ. Mã 0 khi khớp, 1 khi lỗi kiểm. Đối chiếu [evidence.json](evidence.json) theo sai số tuyệt đối, không đòi hai bộ giải trả cùng một điểm tối ưu. SHA-256 chuẩn hóa CRLF thành LF của dữ liệu, giao thức, mã gốc, phụ thuộc và báo cáo nằm trong `sha256_lf`. Hai dấu của tệp bằng chứng riêng được ghi trong [review.py](review.py). Nếu nguồn thay đổi, cần thẩm định lại phiên bản đó. Các dấu chỉ ràng buộc nội dung, không chứng thực thời gian khóa hay tác giả.
- `--examples` đọc ba vectơ đã lưu trong [examples.json](examples.json), tính lại tỷ lệ từng nhóm và lãi trực tiếp. Chế độ này không gọi bộ giải, không kiểm tối ưu và không thay thế bước kiểm toàn bộ nguồn ở trên. `whole` chứa chỉ số bị loại hết, `partial` là các cặp chỉ số và tỷ lệ loại. Với ví dụ `sign`, sau khi giải mã còn nhân đồng đều khối lượng giữ lại để khớp 70%.
- Máy đo Windows, Python 3.10.7, NumPy 2.2.6, SciPy 1.15.3, một luồng. Lần chạy cuối của `--check` dùng 9,805 giây thực, 9,547 giây CPU, đỉnh bộ nhớ tiến trình 82,74 MiB. Đồng hồ bắt đầu sau nhập mô đun. `--examples` dùng 0,055 giây thực. Hai lệnh thoát 0. Pytest đạt 20/20 trong 18,09 giây, mã 0. Chưa kiểm hệ điều hành hay phiên bản khác.

## Điểm cần sửa ở bộ kiểm gốc

[Hàm near](../../research/menu_stress/audit.py#L26) được [gọi khi đọc CSV](../../research/menu_stress/audit.py#L295) với dung sai tuyệt đối nhưng thiếu kiểm miền. Dòng đầu ở hạt 4619, base, q = 0,25, none có xác suất mở và phí đều bằng 0. Thay riêng hai ô trong bộ nhớ bằng `opened=-0.0000000005`, `fee=-0.0000005` thì `audit.verify()` vẫn trả `verified=True`. Tái hiện bằng kiểm thử `test_pinned_auditor_tolerance_probe`. Đây là mô tả hành vi của đúng bản được thẩm định. Khi chủ mã sửa lỗi, cần đảo kỳ vọng của ca chẩn đoán đó và thẩm định lại.

Nên kiểm hữu hạn, 0 ≤ q, p, opened, loss ≤ 1, phí và cận không âm trước khi dùng dung sai. Áp dụng cho cả bảng tổng và kiểm riêng giá trị bằng 0 của đối chứng không mở. Với chênh lệch cận do làm tròn, nên quy định cách làm tròn nhất quán ngay khi xuất. [Bộ kiểm mới](replay.py) bác từng trường hợp sai, cả dữ liệu thiếu, trùng, không hữu hạn. Dung sai đối soát xác suất 10⁻¹⁰ và tiền 10⁻⁶. Không sửa tệp tác giả. Chưa thấy sai lệch vật chất trong kết quả đã lưu.

## Thẩm định quyết định và điểm

Giữ [giao thức gốc](../../research/menu_stress/PROTOCOL.md). Học trên 4601–4618, chấm trên 4619–4630. Dữ liệu này từng dùng ở nghiên cứu trước. Đơn vị so sánh là hạt ghép cặp. Không coi ba tình huống cùng hạt, 1.000 hồ sơ hay các ô K, J là các lần thử độc lập.

1. [book.py](book.py) tạo lại biến quan sát và nhiễu bằng các luồng ngẫu nhiên đã định nghĩa. Tính lãi tuyệt đối từ 12 tháng, ba lựa chọn ngoài và từng tập sản phẩm, trừ lãi khi chỉ có dịch vụ cũ. Tính độc lập xác suất trả phí sau miễn của biểu 676, mã hành động 677. Giữ riêng chi vận hành H bằng 10.200 nhân số bậc. Với lãi sau H là G, dòng tiền đồng nhất bằng q(G+H)−H. Trường hợp chi biến đổi dùng qG. Nhân 11/12 nếu chờ rồi trừ trọn 400 + 5 lần số phản hồi, kể cả bỏ sau thử.
2. Từ 54 hàng lịch sử, ghép phần dư và tỷ số odds vào dữ liệu danh nghĩa. Kiểm từng bảng trước khi sinh nhiễu của chính hạt cần chấm. Nhân đa thức Bernoulli để có luật K và J. Dùng trọng số hậu nghiệm theo K cho từng lựa chọn, kể cả ô xác suất cực thấp. [frontier.py](frontier.py) gom hành động có cùng H, duyệt tất cả điểm giao các đường lãi theo q cho từng K và từng cỡ thử. Trên mỗi khoảng mở, lựa chọn cực đại không đổi. Mỗi trọng số giữa hai biên tương ứng một q. Tại điểm hòa, giới hạn hai phía đã cho hai đầu cần thiết của cạnh tối ưu. Do đó mọi cực trị cần thiết của biên dưới đều có trong tập điểm rủi ro hai chiều. Xét từng đỉnh và giao của các đoạn với đường hai rủi ro bằng nhau để tối thiểu hóa giá trị lớn hơn. Không dùng phép chia đôi của tác giả. Kiểm riêng trọng số, cận dưới, hỗn hợp, thành phần thuần và bảng hành động.
3. [replay.py](replay.py) tích phân trên từng ô J, K và từng thành phần kế hoạch. Dương giả thay xác suất J bằng (1+q)/2, vẫn giữ q trong tiền. Chấm 12 hạt × 3 tình huống × 8 trường hợp × 12 phương pháp. So cả 8 trường số mỗi dòng, mọi trường tổng hợp, bảng quyết định và điểm ở q = 1 của bốn đối chứng cũ. Không nhập bộ sinh, chính sách hay bộ chấm tác giả trong lệnh kiểm. Hai bên dùng chung định nghĩa thí nghiệm, NumPy và giả định sinh dữ liệu. Việc tái lập kế hoạch từ đầu vào hợp lệ không chứng minh lịch sử thời điểm từng tệp được ghi.

| Nội dung | Kết quả đối chiếu |
|---|---:|
| Ô hành động đã mở rộng, kể cả các hàng lặp và hai thành phần | 117.660 |
| Sai số cực đại giữa rủi ro kế hoạch hỗn hợp và tối ưu độc lập | 3,15 × 10⁻¹⁰ |
| Dòng điểm đã kiểm | 3.456 |
| Sai số điểm lớn nhất | 8,15 × 10⁻¹⁰ |
| Sai số xác suất lớn nhất | 5,01 × 10⁻¹² trở xuống |
| Sai số tuyệt đối lớn nhất của tổng hợp | 2,12 × 10⁻¹⁰ trở xuống |
| Dòng đối chứng cũ, sai số lớn nhất | 144 dòng, 4,95 × 10⁻⁹ trở xuống |

Có bốn ô sát ngưỡng hòa số học tại các hạt 4620, 4621, 4626 và 4629. Mã chọn khi tự tính lại có thể khác ở ranh 10⁻⁹. Bộ kiểm yêu cầu độ lệch của khoảng cách tới ranh dưới 5 × 10⁻¹⁰ và kiểm lại cả giá trị hỗn hợp. Chưa thể khẳng định khớp từng bit ở mọi máy.

## Độ bền của kết luận chính

Tính mức bỏ lỡ bằng cận biết trước trừ lãi. Lấy trung bình ba tình huống ở cùng q, lấy lớn nhất theo q riêng từng hạt, sau đó lấy trung bình hạt. Mức giảm dương có lợi cho robust. Khoảng t hai phía dùng 11 bậc tự do, chỉ có ý nghĩa mô tả.

| Hiệu ghép cặp | Trung bình | Khoảng t 95% | Thắng / hòa / thua |
|---|---:|---:|---:|
| Bỏ lỡ option trừ robust | +971,49 | [813,71 đến 1.129,27] | 12 / 0 / 0 |
| Bỏ lỡ mid trừ robust | +174,01 | [15,61 đến 332,41] | 10 / 0 / 2 |
| Bỏ lỡ pure trừ robust | +3,45 | [−33,00 đến 39,89] | 6 / 0 / 6 |
| Lãi robust trừ option ở q = 1 | −163,68 | [−382,04 đến 54,68] | 5 / 0 / 7 |

Chỉ tiêu chính được tái lập. Chưa đủ căn cứ nói rút thăm tốt hơn một bảng thuần hay lãi luôn tăng. Hậu kiểm đổi thứ tự lấy cực đại cho thấy mức giảm thành 1.134,59 nếu đối thủ đổi q theo từng tình huống, thành 1.233,44 nếu mỗi phương pháp chỉ chịu một q xấu nhất chung toàn mẫu. Hai bài toán khác quyền quan sát, không dùng thay cho con số chính.

**Sai số lưới của phương pháp có J.** [continuum.py](continuum.py) kiểm thêm toàn đoạn [0,25 đến 1] sau khi biết kết quả. Với J = j, lãi sau khi tích phân K là aⱼ + bⱼq. Nhân với xác suất nhị thức của J cho đa thức Bernstein bậc tối đa 25. Trên từng đoạn, dây cung chặn trên cận biết trước do tính lồi. Trừ các hệ số Bernstein của lãi khỏi hệ số dây cung cùng bậc, lấy hệ số lớn nhất làm cận trên nhờ cơ sở không âm có tổng 1. Chia đôi bằng thuật toán de Casteljau tới khi cận trên không vượt điểm tốt nhất đã thấy quá 10⁻⁶. Đây là cận số học dấu phẩy động, chưa dùng làm tròn hướng ra ngoài.

Trên cả 36 cặp hạt và phương pháp, mức tệ nhất trên năm điểm khớp toàn đoạn trong dung sai. Trung bình lần lượt 7.088,01 cho blind120, 6.240,48 cho plugin và 6.244,59 cho probe. Không có bảo đảm chung cho lưới. Kiểm thử với hàm bỏ lỡ 1−(q−0,4)² bắt được đỉnh mà lưới bỏ sót 0,01.

## 24 bài tuyến tính và 36 bài hậu kiểm mới

[Thiết kế ban đầu](../../research/menu_stress/EXTENSION.md) loại tỷ lệ y của mỗi kiểu hồ sơ. [envelope.py](envelope.py) chuyển sang phần giữ x = 1−y, dựng lại đóng góp v và chi phí C bằng tần suất hành động, kiểm đẳng thức lãi vᵀx−C ở x đồng đều bằng 0,75 đối với cả 12 quy tắc. Các phương pháp dùng J chỉ được tính với phân phối tương ứng độ phủ 75% trong phép kiểm này.

- Hệ Ax = 0 giữ tỷ lệ cân nhắc bằng nhau giữa ba phân khúc và giữ tỷ lệ trả phí toàn thị trường trong từng tình huống. Với ngưỡng hòa vốn, tối đa hóa tổng x dưới vᵀx ≤ C. Lãi toàn mẫu dương, nên nếu bất đẳng thức còn lỏng có thể nội suy x về vectơ toàn 1 để giữ thêm khối lượng. Tại tối ưu phải có dấu bằng. Với độ phủ 75%, tối thiểu hóa vᵀx khi tổng x bằng 750.
- Viết cả hai thành min cᵀx, Dx = e, 0 ≤ x ≤ 1. Giải **đối ngẫu** max eᵀz − tổng t với Dᵀz − t ≤ c, t ≥ 0, z tự do. Dùng HiGHS IPM trên ma trận thưa, tắt tiền xử lý, lấy x từ giá biên. Bản gốc dùng đơn hình đối ngẫu trên bài biến y. Cả hai còn chung thư viện HiGHS. Tự kiểm hộp, cân bằng và cận eᵀz + tổng min(0, cᵢ−(Dᵀz)ᵢ). Kiểm cả điều kiện bù và mọi lãi trên đúng nghiệm do tác giả đưa ra vì nghiệm đồng hạng có thể khác nhau.
- Sai lệch lớn nhất khi tái giải ngưỡng 1,34 × 10⁻¹⁵, lãi bất lợi 2,92 × 10⁻¹¹, lãi các phương pháp trên nghiệm lưu 1,17 × 10⁻¹⁰ trở xuống. Ngưỡng loại đồng đều trung bình 61,81%, loại có chọn lọc 41,82%. Với 25% bị loại, lãi trên đối thủ nhắm vào option lần lượt là 11.626,73 cho option, 12.287,26 cho robust và 12.537,58 cho mid. Ở q = 50%, thu nhỏ từ nghiệm ngưỡng như tác giả khiến lãi option đổi dấu ở 11/12 hạt, bình quân từ +7.220,53 xuống −2.533,99.

**Ràng buộc mạnh hơn.** Thay ba phương trình tỷ lệ trả phí chung bằng chín phương trình cho từng cặp tình huống và phân khúc. Trong mỗi nhóm g có tổng khối lượng dương, yêu cầu tổng bᵢ xᵢ(pᵢ−p̄_g) bằng 0, với b là khối lượng và p̄_g là trung bình có trọng số trước loại. Giữ hai phương trình cơ cấu. Vì thế độ phủ, luật K trong từng nhóm và luật J vẫn giống hệt trường hợp đồng đều cùng q. Cùng x áp dụng cho cả ba tình huống.

- Giải thêm 12 bài ngưỡng. Tỷ lệ loại tối thiểu bình quân tăng từ 41,82% lên **44,21%**. Với 4620, ngưỡng mới là 28,52%. Nhân x tối ưu với 0,70 chia trung bình x vẫn khả thi, bảo toàn mọi phương trình thuần nhất. Lãi option chuyển từ **+4.793,99** đồng đều sang **−322,09**. Bản gốc chỉ giữ tỷ lệ trả phí chung cho −803,46. Phép thu nhỏ tới 50% không áp dụng cho 4625 và 4626 vì ngay tại ngưỡng đã giữ dưới 50%. Tệp bằng chứng để trống hai giá trị đó.
- Giải thêm 24 bài cực tiểu và cực đại của lãi robust trừ option khi q = 75%. Khoảng chênh lệch chứa cả hai dấu tại 4620, 4621, 4622, 4627, 4629 và 4630. Ví dụ 4629 giữ nguyên luật quan sát nhưng chênh lệch có thể từ **−500,40 đến +449,57**. Đây là so lãi tại một q, chưa bác bỏ kết quả giảm mức bỏ lỡ trên miền đồng nhất.
- Các nghiệm là tỷ phần liên tục. Không diễn giải thành tập người rời rạc. Đối thủ hậu kiểm biết cả dòng tiền ẩn, chính sách chỉ biết tín hiệu. Bằng chứng dừng ở việc tồn tại hai thế giới có cùng thống kê quan sát theo giả định lấy mẫu có hoàn lại và chi phí cố định. Quan sát ai đã tham gia ở cấp hồ sơ, mức sử dụng hay biên lãi thực tế có thể tách hai thế giới. Đo thêm số trả phí theo cùng luật vẫn thiếu thông tin về phần giá trị bị loại.

## Kiểm nhỏ độc lập

[test_menu_review.py](test_menu_review.py) duyệt mọi chuỗi Bernoulli dài 5, mọi bảng của ví dụ 2 thế giới và 4 hành động với cỡ thử 0 hoặc 2, tổng 4 + 4³ = 68 bảng. Duyệt từng cặp, giải giao đường chéo, kiểm với cách tìm điểm gãy. Bài tuyến tính nhỏ có hai nhóm hai phần tử và đóng góp (1,4,2,7). Giữ đều từng nhóm ở 50% thì lãi gộp thấp nhất 1 + 2 = 3. Ở 75% phải giữ 1,5 phần mỗi nhóm, cận là 3 + (4 + 7)/2 = 8,5. Vét cạn cả lưới nguyên và nửa nguyên để phát hiện nhầm miền nghiệm. Các ca còn lại kiểm phí khi bỏ, hành động hiếm, thiếu ô, thay nhân tử, lặp chỉ số, sửa thành phần của phản ví dụ và sửa điểm.

**Phạm vi bàn giao.** Chỉ đọc dữ liệu phát triển công khai trong kho và ghi ở thư mục thẩm định này. Không có lượt xác nhận mới. Việc khớp số, khả thi và kiểm đồng hạng trên mô phỏng không xác thực giả định kinh tế hay khả năng chuyển sang dữ liệu khác.
