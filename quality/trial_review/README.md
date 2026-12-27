# RDL-71 · Đối chiếu P12 và phép thử tuần tự RDL-57

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Kết luận gửi người nghiệm thu.** Lịch tối ưu P12 đã lưu khớp cực đại dự báo trên cả 30 đề phát triển. Bộ kiểm gốc có thể chấp nhận một lịch kém hơn tự nhận `OPTIMAL`. [Bộ kiểm bổ sung](p12.py) bác được hồ sơ đó và trả được một lịch đạt cận khi kiểm lịch chia đều dưới nhãn đúng. Mô phỏng và phép tính xác suất của [RDL-57](../../research/sequential/README.md) khớp phép đối chiếu độc lập. Có một lỗi trình bày độ bất định rất nhỏ ở 27 ô tiền, nêu bên dưới. Không sửa nguồn, bằng chứng hay điểm đã lưu. Đây là biên bản phản biện, chưa thay bộ kiểm trong quy trình chính.

## 1. Lỗi tự khai tối ưu

[Hàm kiểm P12 cũ](../../projects/P12/audit.py) dựng lại giá của từng dòng. Với nhãn `OPTIMAL`, phần kiểm siêu dữ liệu chỉ đòi cận tự khai bằng mục tiêu và khoảng cách bằng 0. [Bộ giải gốc](../../projects/P12/model.py) có thể thực sự đạt tối ưu dù bộ kiểm chưa xác minh được điều này.

Đề 5201 có số hồ sơ (321, 443, 236), lưu lượng (77, 106, 57), công suất (11, 15, 8). Quỹ 950 nghìn đồng. Mỗi nhóm xem đúng một lần trong cả hai lịch dưới đây.

| Lịch | Số cặp | Ngày tuyển | Cam kết, nghìn đồng | Lãi dự báo, nghìn đồng |
|---|---|---|---:|---:|
| Chia đều | 120, 120, 120 | 11, 8, 15 | 932 | 8.363,810998 |
| Đạt cận | 80, 240, 60 | 8, 16, 8 | 932 | 10.798,918680 |

Đổi đúng ba trường của lịch chia đều thành `status="OPTIMAL"`, `bound=objective`, `gap=0`. Bộ kiểm cũ trả `[]`. Bộ bổ sung tìm thấy **3.163** bộ khả thi, tốt nhất hơn **2.435,107682 nghìn đồng** cùng mức cam kết, do đó bác nhãn. Thay cả `expanded` bằng số của lịch đạt cận vẫn bị bác. Với nhãn `FEASIBLE` và cận, khoảng cách cùng để trống, lịch chia đều hợp lệ. Ca kiểm được giữ trong [test_golden_and_forgery](test_trial_review.py).

### Vì sao cận đủ để kiểm?

Ở mỗi nhóm liệt kê hành động bỏ qua và tất cả lựa chọn 1–12 lô, mỗi lô 20 cặp. Nếu có hai lần kiểm thì mỗi đợt dùng số lô nguyên bằng nhau. Với $L$ đợt, $m$ cặp mỗi đợt, công suất $c$, cần $d=\lceil m/c\rceil$ ngày mỗi đợt. Chặn theo $Ld$ và cam kết đủ $L C$ với $C$ là phí của một đợt. Khi không có công suất, chỉ bỏ qua. Tối đa $1+12+6=19$ lựa chọn mỗi nhóm, tối đa $19^3=6.859$ bộ trước khi loại theo quỹ. Không loại theo trội và không nhập quy hoạch động của V1.

Đặt $p$ là xác suất báo thắng một đợt và $q$ là xác suất được đi tiếp. Với $u=-\Phi^{-1}(\alpha/(3L))$ và $\mu=\delta\sqrt{m/2}/\sigma$, có $p=\Phi(\mu-u)$, $q=\mathbf1_{L=2}\{\Phi(u-\mu)-\Phi(-u-\mu)\}$. Dữ liệu đợt hai độc lập với đợt đầu. Vì thế kỳ vọng số cặp là $m(1+q)$ và số người được triển khai sau thử là $A p[(90-d)+q(90-2d)]$ với lưu lượng $A$. Nhân tổng với hiệu ứng kế hoạch $\delta$ rồi trừ $C(1+q)$. Cộng theo nhóm và lấy lớn nhất trong toàn bộ bộ ba hợp lệ. Mọi lịch hợp lệ đều nằm trong danh sách và một lịch cụ thể đạt giá trị lớn nhất. Đây là cận đạt được cho **lãi dự báo V1**, có sai số tính số thực. Cận này không áp dụng cho tiền thực hiện trong một lần rút, hoặc phương án tích lũy mới.

[`check(data, decision, cfg)`](p12.py) cùng dạng trả về danh sách lỗi như bộ gốc. `inspect` trả cận, khoảng hụt, số bộ khả thi và lịch chứng minh khi hồ sơ hợp lệ. Dùng dung sai tuyệt đối $10^{-7}$ nghìn đồng cho mục tiêu và cận, đòi `bound == objective` và `gap == 0` khi nhận nhãn tối ưu. Mọi lịch đạt đỉnh trong dung sai đều có thể có nhãn tối ưu. Nếu có nhiều lịch hòa, lịch chứng minh ưu tiên chi thấp rồi thứ tự bộ ba. Không xác thực lịch sử chạy phần mềm, số bước tìm kiếm hoặc nguồn gốc bảng đếm. `expanded` là chẩn đoán tùy chọn, chỉ kiểm số nguyên không âm. Cấu hình và bảng đếm phải đến từ bên giữ đề. Bộ kiểm không thể phát hiện thay đổi nhất quán của cả đề lẫn bài nộp khi thiếu bản đề tin cậy.

Kết quả trực tiếp trên 30 đề mặc định, gồm cả bốn lịch V1, là 92.334 bộ khả thi cộng dồn, 30/30 lịch `solve` khớp cả giá trị và lựa chọn. Ba lịch đối chứng của mỗi đề đều hụt dự báo. Cả 90 ca nâng nhãn tương ứng bị bác. Bộ thử còn duyệt 4 bảng đếm × 11 cấu hình × 4 bộ chọn, gồm quỹ hoặc ngày bằng 0, không dân số, hiệu ứng âm, cực trị mức lỗi và nhóm lệch mạnh.

## 2. Thiết kế kiểm chéo RDL-57

[Phạm vi](../../research/sequential/PROTOCOL.md) gồm dãy 5201–5230, mỗi lịch 10.000 phép thử chung nhiễu, năm thế giới và chín luật. Các giá, tác động, độ trễ và phân phối đều là giả định D. Không dùng dữ liệu xác nhận. [Mã kiểm bảng](panel.py) chỉ dùng bộ sinh dân số giả lập chung và quy ước luồng nhiễu của đề. Không nhập đặc tả, mô phỏng, bộ kiểm hay kết quả trung gian của RDL-57 làm lời giải. Kết quả lưu được đọc để so sánh. Trong kiểm thử riêng có gọi mã gốc để lấy kết quả cần phản biện và chặn các lời gọi đó trong lúc kiểm độc lập.

- Dựng lại số hồ sơ từng nhóm, làm tròn lưu lượng bằng thương và dư, nửa đơn vị ưu tiên số chẵn. Dựng ba đối chứng chia vòng bằng bình phương trọng số hữu tỷ và V1 tối ưu bằng liệt kê. Đối với năm lịch mới, dùng quy hoạch động theo chi nguyên và phân số chính xác. Mỗi mức chi giữ phương sai nhỏ nhất của các nhóm đã xét, khi hòa giữ bộ cỡ mẫu nhỏ hơn theo thứ tự từ điển. Hai tiền tố cùng chi có cùng tập phần nối. Sau nhóm cuối chọn theo phương sai, chi rồi cỡ mẫu. Khớp cả 270 lịch, gồm ngày tuyển, số lần xem, mức cam kết và phương sai khi đủ mẫu.
- [Lịch và sổ độc lập](paths.py) lập ngày vào của từng cặp, tính cả cặp tuyển dư trong ngày hoặc trong lúc đợi. Với V1 chỉ mở đợt mới sau khi đợt trước có nhãn. Sau khi kết thúc mô phỏng, bộ kiểm dựng mọi tổng tiền tố rồi lấy vị trí dừng đầu tiên. Đây là đối chiếu sau sự kiện. Kiểm thay mọi quan sát sau dừng không đổi kết quả. Ở đề 5201 trễ nhãn, lần đầu nhóm 2 của `adjacent` xem 40 cặp tại ngày 12 nhưng đã nhận 96 cặp, phí $96\times3+12\times8=384$ nghìn đồng. Lãi toàn danh mục là −804,4 nghìn đồng.
- Tiền từng lần chấm theo bội 1/20 nghìn, giữ số nguyên đến khi kiểm cân đối. Tổn thất do chờ của nhóm dương là $(dA-n)\delta$, nhóm âm là $-n\delta$, với $d$ ngày đến chốt, $n$ cặp đã tuyển. Tổn thất sau chốt là $(90-d)A|\delta|$ khi quyết định sai. Tổng hai loại cộng chi phí đúng bằng lãi biết trước dấu trừ lãi chính sách. Kiểm bằng đẳng thức số nguyên ở từng lần.
- Kiểm 13,5 triệu lượt chấm phương pháp, thực tế chỉ có **300.000 đường nhiễu chung**. Khớp 23.760 trung bình theo hạt có giá trị, kiểm 1.482 ô thống kê đơn và ghép, gồm cả chênh trễ nhãn. Kiểm riêng từng cờ chọn của `mixed` và `delayed` khớp theo đường. Ép số đo từng lượt lên lưới 1/60 sau khi kiểm sai số, đủ cho cả tiền và tỷ lệ nhóm dương. Dùng tử số phương sai chính xác $R\sum x_i^2-(\sum x_i)^2$ trước khi chia, ghép từng đường trước khi tính bất định.
- Đối chiếu 1.314 kỳ vọng tích phân. Thay phép truyền mật độ Gauss–Legendre bằng tích phân trực tiếp trên hình hộp các mốc còn tiếp tục, dùng nút cos và trọng số suy từ mômen đa thức Chebyshev. Tối đa ba chiều trước mốc cuối, 49 nút mỗi chiều. Tính kỳ vọng ngày chốt cuối bằng tổng xác suất còn ít nhất một nhóm chưa chốt theo ngày. Sai khác lớn nhất so với kết quả lưu là $1,033\times10^{-10}$ hoặc nhỏ hơn ở thang gốc. Ngưỡng so tiền $10^{-8}$, số khác $10^{-10}$ cho thống kê tổng hợp. Đây là đối chiếu tính số trên cùng giả định.

## 3. Phản biện lập luận xác suất

Với $Z_j$ tích lũy ở $k_j$ khối và đường chuẩn hóa $Z_j^0$, dưới tác động không dương, $Z_j=\delta\sqrt{10k_j}/\sigma+sZ_j^0$. Khi $0<s\le1$, vượt một ngưỡng dương kéo theo $Z_j^0$ vượt cùng ngưỡng. Với `guard` và $s\le1,5$, vượt $1,5u_j$ kéo theo $Z_j^0>u_j$. Phải so **hợp** các mốc rồi mới tách theo lần vượt đầu của đường chuẩn. Không được suy ra xác suất từng biến cố hai mốc riêng là đơn điệu theo hiệu ứng.

Bỏ điều kiện dừng dưới chỉ mở rộng biến cố thắng. Lần vượt đầu ở mốc $j>1$ buộc mốc $j-1$ chưa vượt. Bởi vậy tổng xác suất vượt đầu không quá tổng các xác suất ghép hai mốc cộng xác suất vượt mốc đầu. Tương quan liền kề là $\sqrt{k_{j-1}/k_j}$ từ các số hạng chung. Khi điều kiện trên mốc hiện tại $y$, xác suất mốc trước không vượt giảm theo $y$. Tổng trái trên đoạn và cận trái cho đuôi đều là cận trên. [Bộ kiểm](paths.py) tính tổng ấy bằng biến đổi Abel, tìm nghiệm bằng Brent rồi kiểm riêng tích phân thích nghi đến vô cùng. So 42 mốc trên 12 lưới với ngưỡng nguồn, sai khác dưới $10^{-12}$. Với bốn khối, tổng xác suất dùng làm cận là 0,0166287450. Mọi lưới có tổng không quá 1/60. Cộng cho tối đa ba nhóm không dương được 5%. Tích phân xác suất chính xác của danh mục còn dùng giả định độc lập giữa nhóm. Bất đẳng thức hợp không cần giả định đó.

Kiểm ví dụ hai mốc. Với $a=1/60$, $z=\Phi^{-1}(1-a)$, hai biến cố rời $X>z$ và $0\le X\le z, Y>\sqrt 2z$ đủ để báo nhầm dưới cách lặp ngưỡng. Dừng dưới −1,5 không loại cả hai biến cố này. Ba nhóm độc lập có xác suất ít nhất $1-[1-a-(1/2-a)\Phi(-\sqrt 2 z)]^3>5,1\%$. Ở V1 hai đợt riêng, xác suất một nhóm chỉ là $b+(1-2b)b$ với $b=1/120$. Không quy lỗi xem lặp sai cho V1.

## 4. Kết quả và cách đọc an toàn

Tỷ lệ báo nhầm khi tác động cả ba nhóm bằng 0, theo %. Cột cuối là chênh lợi nhuận quan sát của `adjacent` trừ `fixed` tính bằng nghìn đồng trong 90 ngày.

| Môi trường | fixed | peek | bonf | adjacent | guard | Chênh lãi |
|---|---:|---:|---:|---:|---:|---:|
| Đúng độ lệch chuẩn | 4,9370 | 11,7837 | 3,3717 | 4,7643 | 0,1093 | +61,70 |
| Độ lệch chuẩn gấp 1,5 | 21,6457 | 41,1637 | 23,6863 | 27,0230 | 4,7587 | +160,19 |

Hiệu chính `peek − adjacent` ở môi trường đúng chuẩn là **+7,0193 điểm phần trăm**, khoảng Monte Carlo ghép cặp 95% từ +6,9279 đến +7,1108, tích phân +7,0410. Giới hạn 5% đến từ chứng minh có điều kiện trên lưới đã định, nhiễu chuẩn độc lập giữa khối và tỷ số độ lệch chuẩn cố định trong nhóm có trần. Thử thêm mốc, bỏ nhãn tùy kết quả hoặc dùng độ lệch chuẩn ước lượng cần phân tích khác. `adjacent` có thể xem đến bốn lần. Từ “hai mốc” trong báo cáo nói đến **cặp mốc liền nhau để tính cận**, không quy định chỉ được xem hai lần.

Khi có nhóm dương, `adjacent` thua `fixed` về lãi trên 30/30 lịch ở từng thế giới sau. Cả tích phân lẫn trung bình thực nghiệm từng lịch cho cùng hướng. Cỡ mẫu cố định giảm phương sai dự báo không bảo đảm tăng lãi, công suất hoặc chất lượng ước lượng sau dừng.

| Thế giới | Δ cặp thực nhận | Δ lãi quan sát, nghìn đồng | Δ lãi tích phân, nghìn đồng |
|---|---:|---:|---:|
| Ba nhóm dương | −28,15 | −416,87 | −415,57 |
| Dương, không đổi, âm | −47,00 | −139,18 | −137,01 |
| Như trên, nhãn trễ | −2,43 | −230,60 | −228,69 |

Ở môi trường không có tác động, chọn nhầm không chịu phạt kinh tế sau chốt. Hiệu lãi dương khi lệch chuẩn chỉ phản ánh tiết kiệm chi trong sổ này. Khi ba nhóm thực sự dương, báo nhầm loại I bằng 0 theo định nghĩa dù có thể bỏ sót. Cần báo cả công suất và bỏ sót. `guard` ở thế giới ba nhóm dương đúng chuẩn đạt công suất 5,142% so với 27,927% của `adjacent`. Không dùng một bảng xếp hạng duy nhất cho các mục tiêu khác nhau.

### Hai cảnh báo về bất định

1. **27 ô có khoảng suy biến do số thực.** Tại [`experiment.py`](../../research/sequential/experiment.py), `add` và `compare` lấy phương sai mẫu số thực, `summary` dùng `if se`. Ở các ô `during_k` và `trial_loss_k` nêu trong `roundoff` của bản kiểm, phương sai đúng bằng 0 trong từng lịch nhưng sai số chuẩn lưu dương tối đa $1,125\times10^{-15}$. Hai đầu khoảng đều trùng nhau ở cả 27 ô. Ví dụ `delayed.fixed.trial_loss_k` có trung bình 3.363,22 nghìn, sai số chuẩn đã lưu khoảng $1,1242\times10^{-15}$. Nên coi SE bằng 0, bỏ khoảng chuẩn và vẫn giữ độ phân tán giữa lịch. Có thể kiểm giá trị hằng trong mỗi lịch trước khi tính phương sai, hoặc dùng thang nguyên như bản kiểm. Không ảnh hưởng hiệu chính. Bộ kiểm trả danh sách riêng, không tự sửa dữ liệu đã khóa.
2. **Khoảng từng ô không bao phủ đồng thời.** Trong `volatile`, hiệu `adjacent − bonf` về báo nhầm là 3,3367 điểm phần trăm, khoảng ghép 95% từ 3,2724 đến 3,4009. Tích phân 3,2379 nằm ngoài, lệch khoảng 3,014 sai số chuẩn. `wrong` lặp đúng biến cố này vì mọi hiệu ứng bằng 0. Hai nhãn trong `outside_95` chỉ cùng một chênh lệch. Phép dựng lại khớp cả mẫu và tích phân. Đây không tự chứng minh sai thuật toán. Không sử dụng từng khoảng mô tả làm cam kết đồng thời cho toàn bảng. Cận khi không quan sát biến cố cũng chỉ áp dụng cho từng ô.

### Kiểm một ngưỡng an toàn và kiểm đúng phiên bản

[`checks.check_plan`](../../research/sequential/checks.py) kiểm tiêu mức lỗi của `adjacent`. Thay toàn bộ ngưỡng trên của nhóm 0 ở 5201 thành 6 vẫn qua bước đó vì bảo thủ hơn. Điều này không chứng minh đã chạy đúng ngưỡng đăng ký. Bản kiểm riêng so trực tiếp các ngưỡng, dựng lại các quyết định từ giao thức và kiểm mã nguồn. Không thấy thay đổi đó trong số liệu đã lưu.

## 5. Chạy lại từ gốc kho

```powershell
$env:PYTHONUTF8 = $env:PYTHONDONTWRITEBYTECODE = "1"
$env:OPENBLAS_NUM_THREADS = $env:OMP_NUM_THREADS = $env:MKL_NUM_THREADS = $env:NUMEXPR_NUM_THREADS = "1"
.venv/Scripts/python.exe -m research.sequential.experiment --verify
.venv/Scripts/python.exe -m research.sequential.report --verify
.venv/Scripts/python.exe -m quality.trial_review
.venv/Scripts/python.exe -m pytest quality/trial_review research/sequential -q -p no:cacheprovider
```

Đã chạy xác minh gốc, xác minh bảng và bộ kiểm riêng, cùng trả 0. Pytest đạt **91 ca** gồm 63 ca phản biện và 28 ca gốc RDL-57. Lệnh kiểm riêng chỉ đọc và in JSON. Mã 0 nghĩa là dữ liệu khớp trong dung sai đã nêu, gồm các cảnh báo được liệt kê. Mã 1 khi hồ sơ sai hoặc không khớp. Bản kiểm khóa SHA-256 chuẩn hóa CRLF thành LF của [danh sách nguồn](../../research/sequential/SHA256SUMS), đối chiếu từng tệp, các nguồn liên quan trong [JSON](../../research/sequential/development.json) và tệp bổ sung ghi tại `PIN` của [panel.py](panel.py). Băm chỉ có ý nghĩa khi bản kiểm tin cậy. Không xác nhận thời điểm đăng ký hoặc thời gian chạy cũ bằng mã băm.

Kiểm P12 riêng bằng `from quality.trial_review import check, inspect` hoặc chuyển một đối tượng JSON UTF-8 có `data`, `decision` và `cfg` qua đầu vào chuẩn, tối đa 64 KiB, không khóa lặp. Hai lệnh dưới đây minh họa ca vàng và ca giả nhãn dùng chính bộ dữ liệu kiểm thử, đã chạy và trả mã 0 rồi 1. Dữ liệu gửi cho bộ kiểm chỉ là JSON.

```powershell
.venv/Scripts/python.exe -c 'import json; from quality.trial_review.p12 import expected_data; from quality.trial_review.test_trial_review import GOLD; print(json.dumps(dict(data=expected_data([321,443,236]),decision=GOLD,cfg={})))' | .venv/Scripts/python.exe -m quality.trial_review --p12
.venv/Scripts/python.exe -c 'import json; from quality.trial_review.p12 import expected_data; from quality.trial_review.test_trial_review import EQUAL as d; print(json.dumps(dict(data=expected_data([321,443,236]),decision=dict(d,status="OPTIMAL",bound=d["objective"],gap=0.),cfg={})))' | .venv/Scripts/python.exe -m quality.trial_review --p12
```

