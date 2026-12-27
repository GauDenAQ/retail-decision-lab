# RDL-23 · Khi nào nên thay mức dự trữ cố định bằng lịch học từ lịch sử?

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Kết quả phát triển.** Với cầu gốc, so với quy tắc cộng hai bó, lịch mới giảm chi phí trung bình 1.133,7 nghìn đồng/kỳ (2,27%) và tăng tỷ lệ đáp ứng từ 92,89% lên 94,10%. Khi cầu bất ngờ giảm còn 60%, lịch mới tốn thêm 954,9 nghìn đồng/kỳ và thua cả 30 cặp. Hiệu chỉnh biến động từng máy chưa thể hiện lợi ích riêng so với dùng chung hệ số. Chưa có đánh giá trên tập xác nhận mới.

Chạy từ gốc kho bằng PowerShell trong môi trường đã có của dự án.

~~~powershell
$env:OPENBLAS_NUM_THREADS = "1"
$env:OMP_NUM_THREADS = "1"
$env:MKL_NUM_THREADS = "1"
$env:NUMEXPR_NUM_THREADS = "1"
.\.venv\Scripts\python.exe -m pytest studies/inventory -q
.\.venv\Scripts\python.exe -c "import lab, json; from studies.inventory.api import run, audit; r = json.loads(json.dumps(run(3501, 'base'), allow_nan=False)); print(r['disclaimer'], r['methods'], audit(r))"
.\.venv\Scripts\python.exe -m studies.inventory.study
~~~

Lệnh cuối tạo thư mục mới có dấu thời gian trong `.cache/inventory/`. Kết quả đã lưu gồm [điểm từng cặp](pairs.json), [bảng tổng hợp](summary.json) và [dấu vân tay mã, số đo tài nguyên](manifest.json). Xem [giao thức](PROTOCOL.md) và [bàn giao](HANDOFF.md). Tất cả chạy cục bộ.

## Kiến thức cần biết

Người lập kế hoạch chốt trước ngày 0 những lần sẽ nâng tồn lên mức nào. Với từng máy, mức ghi trong lịch là **mục tiêu tồn sau khi nạp**, khác với lượng bổ sung. Nếu còn nhiều hơn mục tiêu thì giữ nguyên, chuyến đã đặt vẫn tốn phí. Mỗi máy chỉ có tối đa một chuyến mỗi ngày và có thể bỏ qua cả kỳ. Nhu cầu không đáp ứng bị mất ngay. Một bó là đơn vị hư cấu theo [P13 v1.1.0](../../projects/P13/README.md), quy ước 5.000 nghìn đồng. Giá trị quy đổi của bó không phải phí phạt.

**Ví dụ kiểm tay.** Một máy ban đầu trống, chứa tối đa ba bó, một chuyến, hai ngày, không cần giữ cuối kỳ. Phí chuyến 1, giữ 1, phạt thiếu 4. Hai đường cầu (0, 1) và (0, 3) có xác suất bằng nhau. Bảng liệt kê toàn bộ lịch. Ký hiệu 0 là bỏ qua.

| Lịch (ngày 0, ngày 1) | (0,0) | (1,0) | (2,0) | (3,0) | (0,1) | (0,2) | (0,3) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Chi phí kỳ vọng | 8 | 6 | 5,5 | 5 | 5 | 3,5 | 2 |

Nếu đặt ba bó ngày 1 thì luôn trả phí 1 và trung bình giữ một bó cuối ngày. Dùng dự báo điểm hai bó ngày 1 khiến chi phí kỳ vọng thành $1+(1+4)/2=3{,}5$. Chi phí thiếu cao có thể khiến mức dự trữ có lợi vượt dự báo trung bình.

## Đề bài giao cho kỹ sư

Dùng bộ sinh [P13](../../projects/P13/model.py), [thế giới giả lập](../../src/retail_lab/world.py) và [giao diện chung](../CONTRACT.md). Có $n=180$ máy hư cấu, $T=14$ ngày. Đầu vào tại mốc −1 gồm mã máy tổng hợp, 42 ngày cầu trước kỳ (`history`, −1 là chưa quan sát), dự báo P13, tồn ban đầu $s_{i0}$, sức chứa $C_i$, mục tiêu mềm cuối kỳ $R_i$ và các chi phí. Quỹ chung $B=\lfloor0{,}24nT\rfloor=604$. Không có giới hạn riêng từng ngày.

Chọn số nguyên $y_{it}$ từ 0 đến $C_i$. Với $d_{it}$ là cầu khi thực thi và $[x]_+=\max(0,x)$, các đại lượng khả dụng, tồn cuối ngày và thiếu thực tế là

$$
a_{it}=\max(s_{it},y_{it}),\qquad s_{i,t+1}=[a_{it}-d_{it}]_+,\qquad
\ell_{it}=[d_{it}-a_{it}]_+.
$$

Gọi $L$ là tổng số vị trí có $y_{it}>0$. Ràng buộc cứng $L\le B$. Tối đa hóa điểm ngoài mẫu sau đây, đơn vị nghìn đồng trong 14 ngày.

$$
-\left(25L+\sum_{i,t}s_{i,t+1}+12\sum_{i,t}\ell_{it}
       +12\sum_i[R_i-s_{iT}]_+\right).
$$

Nộp lịch trước khi biết cầu tương lai. Tính riêng tỷ lệ số bó thực sự được phục vụ, không tính phần thiếu dự trữ cuối kỳ vào cầu. So với lịch tối ưu theo dự báo cũ và lịch cộng hai bó trên cùng lượt. Kiểm bằng ví dụ nhỏ, thử thay đổi cường độ cầu chỉ ở bộ chấm và viết báo cáo cả trường hợp thua.

## Bài giải tham khảo

### Dữ liệu và đối chứng

Dùng cùng cách sinh dữ liệu, mặt nạ trễ và thiếu, bộ chấm, đơn giá và quỹ chuyến của P13. Cường độ lịch sử có chu kỳ 14 ngày và nhiễu đếm Poisson. Lớp chấm riêng dùng mức cầu toàn kỳ quan sát kết hợp tuần gần nhất, hệ số mùa vụ, cú sốc chung theo ngày và riêng theo máy, rồi mới sinh cầu Poisson. Nguồn ngẫu nhiên thứ tư trong `make_world` chỉ phục vụ lớp chấm. Mỗi phương pháp được chấm từ cùng trạng thái ban đầu của nguồn này. Hệ số 60%, 100% hoặc 160% tác động lên **cường độ** nên số bó thực hiện không nhất thiết biến động đúng tỷ lệ ấy.

| Khóa | Cách tạo lịch |
|---|---|
| `baseline` | `P13.solve` tối ưu tất định với dự báo gốc, kể cả cách phân bổ quỹ. |
| `reference` | Giữ nguyên lịch trên, tăng từng mục tiêu hai bó, chặn tại sức chứa. Kiểm khớp `P13.buffered` trên toàn tập phát triển. |
| `candidate` | Dự báo phân phối, tìm lịch theo đoạn và tính lại tồn thực hiện trên từng đường cầu. |
| `periodic` | Đối chiếu bổ sung bằng `P13.baseline`, chọn tần suất và pha của lịch nạp đầy. |
| `mean_plus2` | Chỉ thay dự báo gốc bằng trung bình mới làm tròn nửa lên, giải lại và cộng hai bó. Giữ $R_i$ gốc. |
| `pooled` | Như `candidate` nhưng dùng chung hệ số phân tán sau chuẩn hóa. Mức cầu và độ lệch theo quy mô vẫn phụ thuộc từng máy. |

Ba dòng cuối chỉ dùng trong [thực nghiệm phát triển](study.py). Chọn hai đối chứng chính từ [phân tích trước](../../research/p13_followup/README.md). Không thay đổi điểm hoặc lịch đã công bố.

### Học mức cầu và bất định

Trong [forecast.py](forecast.py), đánh số các cột lịch sử từ 0 đến 41. Chỉ lấy giá trị không âm. Tại từng mốc, lấy trung bình trên toàn mạng theo pha ngày modulo 14 và chia cho trung bình của 14 pha để có $g_t$. Pha chưa thấy dùng bình quân toàn bộ quan sát. Nếu không có cầu thì lấy hệ số mùa vụ bằng 1. Tính mức nền từng máy bằng tổng cầu có trọng số chia cho tổng hệ số mùa vụ có cùng trọng số trên các ngày quan sát. Bảy ngày gần nhất của tập huấn luyện có trọng số 2, các ngày khác có trọng số 1. Dự báo $\mu_{it}$ bằng mức nền nhân $g_t$. Máy không có dữ liệu dùng mức chung. Nếu toàn bộ lịch sử trống thông tin thì dự báo bằng 0 và không thể suy ra độ bất định hữu ích.

Ở mỗi gốc $r=21,28,35$, chỉ dùng cột $j<r-3$ để dự báo bảy ngày $r,\ldots,r+6$. Khoảng trống ba ngày ngăn dùng sớm các số liệu có độ trễ của P13. Bỏ qua nhãn chưa thấy. Các cột này dùng hiệu chỉnh phân phối cho kỳ sau, không phải tập kiểm định cuối. Tính sai số $(d-\mu)/\sqrt{\max(1,\mu)}$, chặn trong $[-4,4]$, trừ trung bình toàn mạng để được $z$. Gọi $v$ là trung bình $z^2$ gộp và $m_i$ là số sai số hợp lệ của máy. Hệ số bất định là

$$
\sigma_i=\sqrt{\frac{\sum_j z_{ij}^2+42v}{m_i+42}}.
$$

Trọng số 42 là giả định co về trung bình chung khi có tối đa 21 sai số mỗi máy. Dùng lưới Halton xác định trên 14 chiều, chuyển mỗi cột về các hạng 0–127. Hạng $r$ lấy phân vị thực nghiệm $(r+0{,}5)/128$ của $z/\sqrt v$ bằng chỉ số lấy phần nguyên trên mảng sắp tăng. Mỗi đường cầu được tạo bằng cách làm tròn nửa lên phần không âm của $\mu_{it}+\sqrt{\mu_{it}}\sigma_i q_{st}$. Khi $v=0$ chỉ dùng dự báo điểm. Đây là phép xấp xỉ, phép chặn và làm tròn có thể làm đổi kỳ vọng. Dùng chung lưới giữa các máy vì kỳ vọng tổng chi phí tách được theo máy khi lịch đã cố định. Không dùng lưới này để ước lượng rủi ro đồng thời của mạng.

### Tìm lịch theo chi phí

[policy.py](policy.py) dùng hai cách tính tồn ở hai giai đoạn. Để **sinh lịch**, tạm coi một lần ghé đặt tồn đúng mức $y$ kể cả khi có tồn dư. Với đoạn $[t,u)$, đặt $D_{stj}$ là cầu cộng dồn trên đường $s$ từ $t$ đến hết ngày $j$. Chi phí trên một đường của đoạn bắt đầu bằng chuyến ghé là

$$
25+\sum_{j=t}^{u-1}[y-D_{stj}]_+
 +12[D_{st,u-1}+R_i\mathbf{1}_{u=T}-y]_+.
$$

Công thức đúng cho đoạn bắt đầu với đúng $y$ vì tổng thiếu bằng phần cầu cộng dồn vượt lượng có sẵn. Nếu cuối kỳ còn dư thì chỉ phần chưa đủ so với $R_i$ bị phạt. Đoạn trước chuyến đầu dùng tồn ban đầu, bỏ phí chuyến. Trên các đường cầu, cộng chi phí rồi lấy mức $y$ tốt nhất trong $1,\dots,C_i$ cho mỗi đoạn, hòa lấy mức nhỏ. Để tính nhanh, với $A(y)=\sum_s[y-D_s]_+$ có $A(0)=0$ và $A(y+1)-A(y)=\#\{s:D_s\le y\}$. Hai lần cộng dồn bảng tần số cho mọi mức cùng lúc. Dùng $[D-y]_+=D-y+[y-D]_+$ cho chi phí thiếu.

Gọi $G(t,u)$ là chi phí đoạn đã cộng trên các đường và chọn mức tốt nhất. Chi phí phần đuôi có đúng $k$ lượt, bắt đầu ghé tại $t$, là

$$
V(t,k)=\min_{u>t}\{G(t,u)+V(u,k-1)\}.
$$

Khởi tạo $V(T,0)=0$, trạng thái không hợp lệ vô cùng. Thử mọi ngày đầu kèm đoạn trước đó và giữ một lịch cho mỗi số lượt. Hòa chọn mốc sớm hơn. Xét thêm lịch không ghé.

Để **chọn lịch cuối**, phát lại từng lịch trên cả 128 đường với $a=\max(s,y)$, tuyệt đối không hạ tồn xuống mục tiêu. Bổ sung hai lịch đối chứng từng máy vào đúng số lượt của chúng. Giữ chi phí nhỏ nhất $A_i(k)$ sau tính lại, hòa giữ lịch sinh trước. Phân bổ quỹ theo

$$
W(i,b)=\min_{0\le k\le \min(b,T)}\{W(i-1,b-k)+A_i(k)\}.
$$

Khởi tạo duy nhất $W(0,0)=0$, chọn nhỏ nhất qua $b\le B$. Hòa ưu tiên ít lượt tổng hơn, rồi cấp ít lượt hơn cho máy đang xét theo thứ tự mã tăng. Vì mỗi cách chia quỹ có thể ghép độc lập các lịch cục bộ, quy hoạch động tìm được nghiệm tốt nhất **trong tập lịch đã giữ**. Hai lịch đối chứng đều khả thi trong tập này nên chi phí dự tính trên 128 đường không cao hơn hai đối chứng. Đặc tính đó không đảm bảo điểm ngoài mẫu hoặc tối ưu trên mọi lịch.

Với $S$ đường, sức chứa lớn nhất $C$, số lượt cục bộ tối đa $K=\min(T,B)$, phần lập lịch tốn $O(nT^2(S+C+K)+nKST+nBK)$ thời gian và $O(n(T^2+TK+TS+KS+B+C)+BK)$ bộ nhớ, ngoài phần học dự báo và giải đối chứng P13. Dùng tổng chi phí nguyên 64 bit, không chia trung bình trước khi chọn. Không có cận tối ưu hay khoảng cách tối ưu cho bài toán ngẫu nhiên đầy đủ.

### Kiểm chứng, phản ví dụ và hợp đồng

**Phản ví dụ cho phép đặt lại tồn.** Máy trống, sức chứa 3, tối đa hai lượt trong ba ngày, dự báo gốc bằng 0, không cần dự trữ cuối kỳ. Hai đường cầu (0,0,0), (2,0,1) đồng xác suất, phí chuyến 1, giữ 1, thiếu 5. Cách sinh lịch chọn (2,1,0) với tổng chi phí giả định 9 trên hai đường. Đường đầu vẫn còn hai bó khi chuyến thứ hai tới nên thực tế tổng là 11. Vét cạn $4^3-3^3=37$ lịch khả thi cho tối ưu (2,0,1) với tổng 10. Cả hai đối chứng không ghé nên không bổ sung được lịch tối ưu. [Kiểm thử vét cạn](test_policy.py) tái hiện chênh lệch, xác minh từng số lượt và cả bước phân bổ khi ghép hai máy.

**Ví dụ quyết định.** Ở lượt 3501, máy 0 có tồn đầu 33, sức chứa 36 và mục tiêu cuối 3. Lịch cộng hai bó đặt 7 bó ngày 13. Lịch mới đặt 11 bó ngày 12. Trên 128 đường lập kế hoạch, chi phí trung bình máy này lần lượt là 260,26 và 255,04. Bỏ chuyến của lịch mới đưa chi phí lên 270,90 nếu không dùng lại suất đó. [Kiểm tra riêng](test_api.py) cộng từng dòng để đối chiếu ba con số. Đây là ví dụ hư cấu, ngày tính từ 0.

[api.py](api.py) nhận `run(seed, scenario)`, với `seed` là số nguyên không âm dưới $2^{63}$, `scenario` thuộc `base` hoặc `shift`. Hàm `plan(data)` từ chối trường lạ và nhận riêng dữ liệu quá khứ, dự báo và ràng buộc. API trả JSON với `input_hash` SHA-256 của dữ liệu quyết định theo thứ tự khóa P13, `decisions` là các danh sách `id, day, target` tăng theo ngày rồi mã. `methods` chứa các trường sau.

| Trường | Đơn vị và ý nghĩa |
|---|---|
| `score`, `forecast_score_k` | Nghìn đồng/kỳ, âm tổng chi phí thực hiện và âm chi phí khi phát lại trên cùng dự báo điểm P13. Điểm thứ hai dùng để so lịch trên dự báo gốc, không phải hàm mục tiêu 128 đường. |
| `transport_k`, `holding_k`, `shortage_cost_k`, `terminal_cost_k` | Nghìn đồng/kỳ, bốn khoản chi phí dương hoặc bằng 0. |
| `trips`, `empty_trips` | Lượt đã đặt và lượt không nạp thêm. |
| `demand_bundles`, `delivered_bundles`, `final_bundles` | Bó được yêu cầu, bó đã nạp và bó còn cuối kỳ. |
| `shortage_bundles`, `terminal_shortfall_bundles` | Bó thiếu khi phục vụ và bó hụt so với mục tiêu cuối kỳ. |
| `machine_days_short`, `idle_bundle_days` | Số máy-ngày có thiếu và tổng số bó-ngày tồn cuối ngày. |
| `fill_rate` | Tỷ lệ đáp ứng theo bó từ 0 đến 1, `null` khi hoàn toàn không có cầu. |
| `status`, `violations`, `decision_hash` | Khả thi (`FEASIBLE`), số lỗi cứng, SHA-256 danh sách quyết định theo JSON sắp khóa. |

[audit.py](audit.py) dựng lại đầu vào bằng bộ sinh chung. Hàm `audit(record)` tạo lại cầu từ lịch sử và nguồn ngẫu nhiên riêng theo công thức P13, đọc lịch và tính từng máy từng ngày bằng vòng lặp vô hướng. Tại mọi thời điểm, tồn đầu kỳ cộng tổng đã nạp phải bằng tổng đã phục vụ cộng tồn hiện tại. Kiểm thêm ngày, sức chứa, trùng, quỹ, thứ tự, quy tắc cộng hai bó, điểm dự báo và từng KPI ngoài mẫu. Trả `[]` nếu khớp. Không gọi lại bộ giải hoặc bộ tính điểm P13. Có thử khóa các hàm đó, sửa tệp JSON, thay điểm, xóa trường và đổi lịch kèm tính lại dấu vân tay. Dấu vân tay giúp phát hiện thay đổi, không chứng thực danh tính người lập lịch. Một lịch khả thi khác kèm toàn bộ chỉ tiêu được tính lại nhất quán có thể qua kiểm tra, vì vậy cần đối chiếu thêm tệp đã khóa.

## Kết quả phát triển

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Dùng trọn dãy 3501–3530. Mỗi hạt giống cho cùng đầu vào và cùng quyết định ở ba mức cầu. Đơn vị quan sát là một mạng trong một kỳ, có 30 cặp mỗi mức. Bảng dưới lấy trung bình từng kỳ, tiền tính bằng nghìn đồng. Ba lịch chính đều dùng 604 chuyến, tương ứng 15.100 nghìn đồng phí chuyến mỗi kỳ. Tổng tính trước khi làm tròn.

| Cầu | Lịch | Phí giữ | Phạt thiếu | Phạt cuối | Tổng chi | Thiếu (bó) | Đáp ứng |
|---|---|---:|---:|---:|---:|---:|---:|
| 100% | Gốc | 19.833,7 | 13.968,8 | 2.711,6 | 51.614,1 | 1.164,1 | 90,28% |
| 100% | Cộng hai | 22.921,3 | 10.244,4 | 1.738,8 | 50.004,5 | 853,7 | 92,89% |
| 100% | Đề xuất | 23.927,6 | 8.507,6 | 1.335,6 | 48.870,8 | 709,0 | 94,10% |
| 60% | Gốc | 29.709,1 | 687,6 | 247,2 | 45.743,9 | 57,3 | 99,21% |
| 60% | Cộng hai | 33.125,1 | 409,6 | 101,2 | 48.735,9 | 34,1 | 99,53% |
| 60% | Đề xuất | 34.233,1 | 300,4 | 57,2 | 49.690,7 | 25,0 | 99,66% |
| 160% | Gốc | 10.922,7 | 75.701,6 | 7.962,8 | 109.687,1 | 6.308,5 | 66,87% |
| 160% | Cộng hai | 13.009,6 | 65.624,4 | 6.912,4 | 100.646,4 | 5.468,7 | 71,31% |
| 160% | Đề xuất | 13.612,2 | 61.035,6 | 6.317,2 | 96.065,0 | 5.086,3 | 73,33% |

Chênh lệch dưới đây bằng **điểm đề xuất trừ điểm cộng hai bó**, dương là giảm chi phí. Khoảng t hai phía 95% lấy trung bình cộng trừ $2{,}04523\,s/\sqrt{30}$, với $s$ là độ lệch chuẩn mẫu. Khoảng chỉ mô tả biến động nếu các cặp theo hạt giống độc lập và trung bình gần chuẩn. Không cộng ba mức cầu thành 90 quan sát độc lập.

| Cầu | Trung bình | Độ lệch chuẩn | Khoảng 95% | Trung vị | Phân vị 10% | Nhỏ nhất / lớn nhất | Thắng / hòa / thua |
|---|---:|---:|---:|---:|---:|---:|---:|
| 100% | +1.133,7 | 637,1 | [895,8 đến 1.371,6] | 1.264 | 326,2 | −219 / 2.316 | 29 / 0 / 1 |
| 60% | −954,9 | 290,6 | [−1.063,4 đến −846,3] | −882 | −1.365 | −1.520 / −426 | 0 / 0 / 30 |
| 160% | +4.581,3 | 723,8 | [4.311,1 đến 4.851,6] | 4.576,5 | 3.819,2 | 3.188 / 5.964 | 30 / 0 / 0 |

**Vì sao thua?** Lượt 3529 ở mức gốc giảm 40 bó thiếu và 14 bó hụt cuối kỳ nhưng tăng phí giữ 867. Lợi ích là $12(40+14)-867=-219$. Khi cầu giảm, phần thiếu tránh được quá ít. Nếu chỉ đổi hệ số phạt lúc chấm và giữ nguyên hai lịch thì mức phạt hòa vốn gộp bằng chi giữ và chuyến tăng thêm chia số bó thiếu và hụt tránh được. Các mức tương ứng ở 100%, 60%, 160% là 5,64, 86,79 và 1,40 nghìn đồng/bó. Đơn giá đã chốt là 12. Nếu lập lại lịch với đơn giá khác, các mốc hòa vốn cũng có thể thay đổi.

**Đóng góp từng phần.** Ở mức gốc, đề xuất hơn lịch gốc 2.743,2 điểm trung bình, hơn định kỳ 6.780,4 và hơn dự báo mới cộng hai bó 536,4 (thắng 25/30). So với `pooled`, đề xuất thấp hơn 33,7 điểm trung bình, khoảng 95% từ −78,4 đến +11,0 và chỉ thắng 10/30. Chưa có căn cứ để gán lợi ích cho riêng hệ số từng máy. Trên cùng 604 vị trí, trung bình 209,9 vị trí máy-ngày mới so với lịch cộng hai bó. Trong phần trùng, 193,5 mức tăng, 73,8 mức giảm và 126,8 mức giữ nguyên.

**Sai số và độ bao phủ.** Sai số tuyệt đối trung bình cuốn chiếu là 1,75 bó/máy-ngày so với 1,90 của trung bình lịch sử tại cùng mốc. Khi chấm 100%, sai số dự báo mới chưa làm tròn là 1,93. Nếu cùng làm tròn, sai số mới là 1,92 so với 2,00 của P13. Tỷ lệ cầu thực hiện không vượt phân vị 90% dự báo đạt 91,71%, 99,23% và 63,82% ở các mức 100%, 60% và 160%. Đây là độ bao phủ một phía theo máy-ngày, có tính rời rạc và khác tỷ lệ phục vụ. Khi cầu tăng mạnh, dự báo đánh giá thấp phần đuôi và ngay cả lịch có chi phí thấp hơn đối chứng vẫn chỉ phục vụ 73,33% số bó.

**Tài nguyên.** Trên Windows, Python 3.10.7, NumPy 2.2.6, một luồng thư viện số, 60 lần gọi API có trung vị 154,4 ms và lớn nhất 196,0 ms. Trung vị kiểm độc lập 15,6 ms, ghi rồi đọc lại JSON 2,5 ms. Bản ghi lớn nhất 57.815 byte. Toàn bộ phép đo phát triển gồm đối chiếu phụ và 540 lượt kiểm sổ hết 21,94 giây, CPU 21,61 giây, đỉnh bộ nhớ tiến trình 53,98 MiB. Số đo tính sau khi nạp mô-đun, không phải cam kết hiệu năng trên máy khác.

## Bài tập cho kỹ sư và câu hỏi bảo vệ

1. Thay phí phạt thiếu cuối kỳ bằng tham số riêng. Sửa cả công thức theo đoạn, phát lại tồn, kiểm độc lập và kiểm vét cạn. Nộp một ca mà kế hoạch đổi khi chỉ thay tham số đó.
2. Giữ hai lịch tốt nhất cho mỗi số lượt trước khi phát lại tồn. Giải thích điều kiện để chi phí trên các đường lập kế hoạch không tăng, rồi thử lại phản ví dụ 37 lịch. Dùng ca nhỏ tự tạo và lệnh `python -m pytest studies/inventory -q` trên bản thực hành riêng.
3. Chấm 30 điểm mô hình, 30 điểm chứng minh và vét cạn, 20 điểm phát hiện lịch sai, 20 điểm tái lập và phân tích ca thua. Loại nếu xem trước cầu, tăng quỹ hoặc bỏ phí chuyến rỗng.

| Câu hỏi bảo vệ | Căn cứ trả lời |
|---|---|
| Lợi ích có đến từ việc chạy thêm chuyến? | Ba lịch chính dùng cùng 604 lượt. Đối chiếu số vị trí đổi ngày và mức nạp trong `summary.json`. |
| Vì sao không chọn lịch khác ngay khi gọi `shift`? | Đây là cú sốc chỉ bộ chấm biết. Hai bản ghi phải có cùng đầu vào và quyết định. |
| Tại sao chọn điều chỉnh riêng nếu hệ số chung tốt hơn? | Đây là giả thuyết đã khóa để thử. Kết quả phát triển chưa chứng minh lợi ích tăng thêm của phần này. |
| Hệ số phạt 12 có thể dùng cho đơn vị thật không? | Chỉ là giả định của P13. Cần định giá lại phần thiếu và chi phí giữ bằng dữ liệu được phép. |
| Vì sao không ghi tối ưu? | Chỉ giữ một lịch mỗi số lượt từ mô hình đặt lại tồn cùng hai lịch đối chứng. Phản ví dụ chỉ ra lịch bị loại có thể tốt hơn. |

## Giới hạn và nguồn

Chưa xét mệnh giá, công suất ngày, tuyến đường, độ trễ thực thi hay sự cố. Không có địa chỉ, lịch vận hành hoặc thông tin nhạy cảm thật. Cầu lịch sử được giả lập ngay cả khi không đáp ứng. Nếu chỉ quan sát số đã phục vụ, cần xử lý phần cầu bị che khi hết tồn. Lưới phân vị không mô hình hóa đầy đủ cú sốc kéo dài và tương quan chuỗi. Không suy luận hiệu quả bên ngoài hoặc khuyến nghị triển khai. Nếu nghiên cứu tiếp, cần dữ liệu tổng hợp được phép, đo nhu cầu bị từ chối, thông tin đến muộn, thử nhiều chu kỳ và dừng đề xuất khi thiếu dữ liệu hoặc độ bao phủ suy giảm. Giữ quy trình hiện hành cho đến khi có đánh giá riêng và phê duyệt.

Nguồn công khai đọc ngày 27/12/2026. Mức C là căn cứ tham khảo về bài toán và phương pháp. Mức D gồm toàn bộ dữ liệu, quy tắc, lựa chọn số đường cầu, hệ số co, mức giá và kết quả của nghiên cứu này. Không nhập mã hoặc dữ liệu từ các bài báo.

- **C · Bối cảnh.** [Tạp chí Ngân hàng, 03/01/2023, mục I, đoạn mở đầu](https://tapchinganhang.gov.vn/tu-dong-hoa-va-toi-uu-logistics-trong-quy-trinh-tiep-quy-atm-9441.html) nêu mối quan hệ giữa chất lượng phục vụ, chi phí vận chuyển và tồn vốn. Chỉ dùng nhận định chung.
- **C · Dự báo.** [International Journal of Forecasting 26(4), 2010, tr. 764–776, phần Abstract trên RePEc](https://ideas.repec.org/a/eee/intfor/v26yi4p764-776.html) đặt vấn đề dự báo phân phối và khác biệt giữa máy. Chỉ đọc tóm tắt. Không tái tạo mô hình của bài báo.
- **C · Tối ưu.** [European Journal of Operational Research, DOI 10.1016/j.ejor.2007.10.015, Abstract và Introduction](https://www.sciencedirect.com/science/article/abs/pii/S0377221707010120) mô tả mô hình hóa cầu rời rạc và quyết định dưới bất định với phí cố định. Đọc phần xem trước. Quy hoạch theo đoạn và bước tính lại tồn ở đây do nghiên cứu tự thiết kế.
- **C · Kiểm định.** [Forecasting: Principles and Practice, ấn bản 3, mục 5.10](https://otexts.com/fpp3/toolbox.html) giải thích cách dịch mốc dự báo, dùng dữ liệu quá khứ và đo sai số nhiều bước.
- **C · Lưới xác định.** [Tài liệu SciPy 1.15.3, Halton, phần mô tả và Notes](https://docs.scipy.org/doc/scipy-1.15.3/reference/generated/scipy.stats.qmc.Halton.html) giải thích cơ số nguyên tố và hiện tượng tạo sọc ở nhiều chiều. Mã tự tính hạng, không dùng 128 đường như 128 mẫu độc lập để suy luận thống kê.

