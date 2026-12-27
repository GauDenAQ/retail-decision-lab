# RDL-49 · Cùng danh sách, cùng nguồn lực, có ra cùng lịch?

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Kết luận cho người điều hành.** Nếu phải sử dụng lại đúng danh sách đã duyệt, hãy giữ bản quyết định, mã đầu vào và biên bản kiểm tra. Giải lại là một phép thử độc lập. Với ca khó 313893907, cách phân nhánh mới tái tạo đúng cùng lịch qua ba lần, mất trung vị 0,262 giây và đạt tối ưu dự báo được kiểm riêng. Trên dãy phát triển, cả hai cách đều lặp lại đúng lịch của chính mình. Cách mới có thời gian trung vị dài hơn và hụt điểm dự báo trên hai đề. **Chưa đủ lý do thay bộ giải Studio trên toàn bộ đề.**

## Bằng chứng chính

Đọc [giao thức](PROTOCOL.md) và [bảng từng lần](development/pairs.jsonl). So cùng thị trường P01+P07, 1.000 khách giả lập, kịch bản gốc 40 người hoặc thiếu nhân lực còn 4 người. Hạt 3701–3730, hai lượt mỗi đề, đảo thứ tự giải. Thời gian tính riêng từ lúc gọi bộ giải liên thông đến lúc trả lịch và cận, loại khâu tạo đề, lập lịch dự phòng và chấm. Điểm tính theo lượt đầu mỗi đề. Không tăng cỡ mẫu vì chạy lặp.

| Cấu hình | Bộ giải | Lịch trùng giữa hai lần | Trung vị / P95 / cao nhất, giây | Kết thúc đã giải / còn chạm trần ở pha cuối | Vi phạm |
|---|---|---:|---:|---:|---:|
| Gốc | Gốc | 30/30 | 0,272 / 0,935 / 2,308 | 60 / 0 | 0 |
| Gốc | Mới | 30/30 | 0,431 / 0,909 / 0,955 | 40 / 20 | 0 |
| Thiếu người | Gốc | 30/30 | 0,301 / 0,960 / 2,037 | 60 / 0 | 0 |
| Thiếu người | Mới | 30/30 | 0,458 / 0,964 / 1,384 | 54 / 6 | 0 |

**Cách đếm.** Cột trạng thái đếm 60 lượt kết thúc mỗi hàng, gồm hai lần chạy trên mỗi đề. Bộ gốc dùng hạn thời gian. Với bộ mới, chỉ cần một nhánh chưa giải xong do giới hạn nút ở pha cuối thì cả lượt mang trạng thái `node_limit`. Một lần chạm trần ở pha đầu có thể được giải tiếp thành công.

Khi [phát lại từng đề](../../quality/research_review/replay.py) và đếm mỗi đề đúng một lần, ở mức gốc có **26/30** đề chạm trần ít nhất một lần, trong đó **16** đề giải xong ở pha hai, còn **10/30** đề kết thúc ở giới hạn nút. Khi thiếu người, các số tương ứng là **24/30**, **21** và **3/30**. Ví dụ đề 3701 gốc dừng ở 16/16 nút trong pha đầu rồi đạt `optimal` với 70/128 nút ở pha hai. Vì vậy đề này thuộc nhóm đã giải. Các lượt phát lại chỉ dùng để đọc các pha và so mã hồ sơ, không bổ sung mẫu vào bảng thời gian.

Không lượt chính nào chạm đồng hồ an toàn. Trong 60 cặp, bản ghi so sánh đầy đủ của hai lần đều trùng băm sau khi tách thời gian. Trùng giữa hai lần của *một* thuật toán khác với giữa *hai* thuật toán. Trong lượt đầu ở mức gốc, hai cách cùng danh sách đề xuất trên 28/30 đề, cùng cả mã người phục vụ trên 0/30 do cách xếp người khác nhau. Ở mức thiếu người, cả hai chỉ tiêu đều 30/30. Thí nghiệm không tính phí thay người.

| Cấu hình | Bộ giải | Dự báo bình quân | Thực hiện bình quân | Khoảng tới cận giá bình quân / lớn nhất |
|---|---|---:|---:|---:|
| Gốc | Gốc | 1 608,619070 | 1 564,117470 | 0,025439 / 0,158737 |
| Gốc | Mới | 1 608,618832 | 1 564,075756 | 0,021047 / 0,060047 |
| Thiếu người | Gốc | 1 597,873772 | 1 548,279308 | 0,047315 / 0,310426 |
| Thiếu người | Mới | 1 597,873772 | 1 548,279308 | 0,039690 / 0,310426 |

Đơn vị là nghìn đồng mỗi kỳ giả lập 30 ngày. Chênh lệch mới trừ gốc ở cấu hình gốc là −0,000238 dự báo (0 thắng, 28 hòa, 2 thua), −0,041714 thực hiện (1 thắng, 28 hòa, 1 thua). Khi thiếu người, cả 30 cặp hòa trên cả hai đại lượng. Dung sai so điểm $10^{-7}$. [Tổng hợp](development/report.json) còn ghi so với lịch dự phòng. Phần cận chỉ nói về dự báo.

**Hai phản ví dụ.** Ở 3706 gốc, dự báo thấp hơn 0,006201, thực hiện cao hơn 1,613325. Ở 3718 gốc, dự báo thấp hơn 0,000935, thực hiện thấp hơn 2,864748. Không được chọn cấu hình bằng cách xem trước điểm chi trả. Ở 3701 gốc, ngay cả khi ứng viên tốt hơn lịch dự phòng 25,435455 về dự báo, thực hiện vẫn giảm 29,018733.

## Ca tái lập tách riêng

Đối chiếu [bản lưu chạm giới hạn](../../quality/reproduction/limit/run_manifest.json), [biên bản đã có](../../quality/reproduction/README.md) và [bản ghi mới](development/exception.json.gz). Cả ba lần chạy mới dùng cùng mã đầu vào với bản lưu, còn phép kiểm chính xác đối chiếu cả nội dung thị trường. Ca này đã được biết trước khi thiết kế, không tính vào dãy 30 hạt.

| Lần đo 313893907 gốc | Dự báo | Thực hiện | Cận giá | Thời gian bộ giải |
|---|---:|---:|---:|---:|
| Bản lưu dừng ở giới hạn | 1 701,059869 | 1 445,110002 | 1 702,525413 | Không tách riêng |
| Giải gốc mới, trung vị ba lần | 1 701,085817 | 1 457,999674 | 1 702,525413 | 3,899 giây |
| Giải mới, trung vị ba lần | 1 701,085817 | 1 457,999674 | 1 701,117319 | 0,262 giây |

Ở ngưỡng gốc 5 giây mỗi lần gọi, ba lần mới của bộ giải cũ đều hoàn tất. Không khẳng định ba lần này tái tạo được lần dừng cũ. So với bản lưu, bỏ 9 đề xuất và thay vào 9 đề xuất, cùng 337 lượt liên hệ, cùng 17 cuộc gọi. Chênh dự báo +0,025948 trong khi thực hiện +12,889672. Giữa hai cách giải hoàn tất, danh sách đề xuất khớp nhưng 13 cuộc gọi được phân cho mã người khác. Bản lưu đo 5,268 giây gồm cả tạo phương án nên không dùng để tính tốc độ tương đối.

### Độ nhạy theo giới hạn

[Thiết kế bổ sung](SENSITIVITY.md) chọn có chủ đích ba trường hợp sau khi đọc kết quả chính. [56 lượt](sensitivity.json) dùng trần số nút theo pha hoặc trần giây từng lời gọi, ghi riêng cả các lần thất bại trong tìm tối ưu. Không có vi phạm. Bảng dưới chỉ gồm ba lần lặp trên ca tái lập cho mỗi hàng.

| Thuật toán và giới hạn | Lịch khác nhau | Hoàn tất / chạm trần | Dự báo | Thực hiện |
|---|---:|---:|---:|---:|
| Gốc 0,25 giây | 1 | 0 / 3 | 1 666,204325 | 1 399,954425 |
| Gốc 1 giây | 1 | 0 / 3 | 1 698,770346 | 1 579,242460 |
| Gốc 4 giây | **2** | 2 / 1 | 1 701,085817 hoặc 1 701,081251 | 1 457,999674 hoặc 1 460,952483 |
| Gốc 5 giây | 1 | 3 / 0 | 1 701,085817 | 1 457,999674 |
| Mới 1 rồi 1 nút | 1 | 0 / 3 | 1 701,085817 | 1 457,999674 |
| Mới 4 rồi 16 nút | 1 | 3 / 0 | 1 701,085817 | 1 457,999674 |
| Mới 16 rồi 128 nút | 1 | 3 / 0 | 1 701,085817 | 1 457,999674 |
| Mới 16 rồi 512 nút | 1 | 3 / 0 | 1 701,085817 | 1 457,999674 |

Ở 4 giây cả tập đề xuất thay đổi, không chỉ người được phân công. Điểm thực hiện cao tại ngưỡng 1 giây không phải căn cứ chọn ngưỡng. Hạn 1 rồi 1 nút vẫn có thể tốn gần một giây trên 3706 do xử lý nút gốc. Tăng pha cuối lên 512 lấy lại điểm dự báo ở 3718 nhưng 3706 vẫn chạm trần và hụt khoảng 0,003307. Không suy ra ngưỡng đủ cho mọi đề.

## Bài toán và cách giải

Giữ nguyên [đầu vào và cách chấm liên thông](../../src/retail_lab/integrated.py) và [mô hình nguyên theo mẫu](../../studies/coordination/README.md). Dữ liệu này là đầu ra đã được phép của các mô hình thượng nguồn. Chỉ tối ưu quyết định chọn kênh và người phụ trách. Một khách tối đa một lần. Giữ quyền liên hệ, tần suất, thời hạn, trần gọi/nhắn/ứng dụng 100/150/170, dự phòng 1 650, người cùng vùng và đúng kỹ năng có 60 phút, mỗi loại gọi cần 12/16/20 phút. Quyết định P04 chỉ là yêu cầu xem xét.

Gọi $g_j$ là lợi ích ròng trước phí liên hệ, $e_j$ là chi phí kỳ vọng trước phí, $f_c$ là phí kênh. Mỗi đề xuất đóng góp $v_j=g_j-f_c$ cho dự báo, chiếm dự phòng $b_j=f_c+e_j/0.6$ với hai sản phẩm đầu, $b_j=f_c+e_j$ với P04. Cùng biến ẩn ở mỗi khách cho cả hai bộ giải. Điểm thực hiện bằng tổng $(g_j+e_j)D_i$ trừ thực chi. P04 chi đủ dự phòng. Hai sản phẩm đầu chi đủ dự phòng nếu $u_i<0.6$, nếu không chỉ chi phí liên hệ. Bộ chọn chỉ nhận dữ liệu được phép, lịch dự phòng và giới hạn tính toán. [API](api.py) chốt cả hai phương án trước khi lấy $D_i,u_i$ để chấm.

**Đối chứng.** `baseline` là lịch loại trùng rồi sửa, `feedback` là lịch phản hồi, `reference` chọn dự báo cao hơn giữa hai lịch. `original` là [bộ giải cũ](../../studies/coordination/solver.py) với thời hạn 5 giây **từng** lần gọi. `candidate` là [bộ giải mới](solver.py). Cả hai giữ lịch dự phòng nếu không tìm được lịch có dự báo ít nhất tương đương.

**Phân hoạch.** Giải thư giãn tuyến tính. Nếu có lựa chọn phân số với dự phòng ít nhất 40, lấy khách của lựa chọn tốn nhất, phá hòa bằng chỉ số nhỏ. Tạo tập $J$ gồm mọi lựa chọn đủ ngưỡng của riêng khách này. Tách nhánh không dùng $J$ và mỗi nhánh bắt buộc một $j\in J$. Vì mỗi khách chỉ có một hành động, các nhánh rời nhau và phủ hết. Tính lại giá từng nhánh, giải theo cận giảm dần. Nếu không có lựa chọn như vậy thì chỉ có một nhánh. Ở ca khó, thư giãn có thể trộn hai lựa chọn của một khách với dự phòng xấp xỉ 3,85 và 178,01. Phân hoạch loại bỏ lợi thế phân số này.

**Cận kiểm được.** Dùng giá vốn $\lambda$, kênh $\mu_c$ và lượt phục vụ $\eta_{rk}$ không âm. Đặt $w_j=v_j-\lambda b_j-\mu_c-\mathbf 1_{c=0}\eta_{rk}$. Cận từng nhánh là

$$
U=\lambda B+\sum_c\mu_c C_c+\sum_i a_i+
   \sum_s\max_{p\text{ khả thi của }s}\sum_k\eta_{r_s k}p_k .
$$

Với khách tự do, $a_i$ là giá trị lớn nhất giữa 0 và các $w_j$ còn được phép. Với khách bắt buộc, $a_i=w_j$ kể cả khi âm. Mỗi lịch đóng góp phần dư không vượt $\sum a_i$, phần vốn và kênh không vượt giá trị tài nguyên sẵn có, phần lượt gọi không vượt tổng giá mẫu của từng người. Lấy **lớn nhất** của cận các nhánh rồi lấy nhỏ hơn giữa số đó và cận gốc. [Bộ kiểm](audit.py) tính lại từng cận bằng cách tách khách bị bắt buộc và tái dùng quy hoạch động theo phút của [sổ kiểm độc lập](../../studies/coordination/audit.py). Cận vẫn đúng với giá không tối ưu. Cận giá thường cao hơn giá trị tốt nhất dù bộ giải đã hoàn tất.

**Cắt an toàn.** Nếu lịch đạt ít nhất $U-\delta$, tổng tổn thất do lựa chọn và tài nguyên dư không quá $\delta$. Do đó từng lựa chọn phải có $a_i-w_j\le\delta$. Khi bỏ khách cũng mất quá $\delta$ và chỉ còn một lựa chọn, cố định lựa chọn đó. Mỗi tài nguyên có giá $p>0$ chỉ được thừa tối đa $\delta/p$ đơn vị, lấy phần nguyên với kênh. Pha thăm dò dùng $\delta$ nhỏ hơn giữa 0,10 và khoảng tới lịch tốt nhất có cộng đệm số học. Pha này có thể loại cả nghiệm tối ưu. Nếu chưa đủ chứng minh, mở lại toàn bộ phần có thể thắng theo $U-L+10^{-6}$ với $L$ là dự báo tốt nhất đã có. Chỉ công nhận bao phủ khi bài thu hẹp đã kết thúc và phần bị loại không thể cải thiện $L$, hoặc nhánh thua theo cận giá. Giữ trạng thái chưa giải xong khi chạm trần pha cuối.

**Phân người sớm.** Thử xếp cùng lúc *tất cả* cuộc gọi chưa bị loại, kể cả các lựa chọn loại trừ nhau, theo thời lượng giảm dần. Chọn người đủ điều kiện ít kỹ năng hơn trước rồi xét phút dư và mã người. Nếu thành công, mọi tập con thừa hưởng lịch hợp lệ, nên bỏ biến mẫu và ràng buộc nhân lực khỏi lần giải đó. Nếu thất bại, giữ nguyên mô hình theo mẫu. Không kết luận vô nghiệm từ bước tham lam.

**Giới hạn.** Dùng 16 rồi 128 nút tối đa cho từng nhánh. Nếu $|J|=m$ thì tối đa $(m+1)(16+128)$ nút được cấp cho hai pha, ngoài các thư giãn và xử lý gốc. Trường hợp xấu của bài nguyên vẫn có độ phức tạp mũ. Xếp trước $q$ cuộc gọi cho $s$ người cần $O(q\log q+qs)$ thời gian. Dùng thêm đồng hồ an toàn 5 giây chung cho bộ giải mới. Mỗi lời gọi nhận thời gian còn lại. Nếu ngắt, loại kết quả dở, trả lịch dự phòng và đánh dấu `safety_stop`. Đây là ngắt có hợp tác, không bảo đảm thời gian thực cứng. Chi phí sinh đề, lịch dự phòng và chấm tách riêng. Ngay cả thời gian gốc 0,25 giây từng lần gọi cũng có thể cho tổng quá 0,5 giây. [SciPy 1.15.3, milp, mục options và kết quả](https://docs.scipy.org/doc/scipy-1.15.3/reference/generated/scipy.optimize.milp.html) mô tả hai loại giới hạn và số nút trả về. Số nút có thể thiếu khi dừng, `nodes_reported` chỉ cộng số được báo.


## Chứng nhận riêng cho 313893907

[oracle.py](oracle.py) không gọi LP, MILP hay bộ lập lịch. Sau khi kiểm lịch và đối chiếu đầu vào với bản lưu, bộ kiểm bỏ toàn bộ giới hạn nhân sự để có bài dễ hơn. Các nhánh dùng đúng giá vốn và kênh, bỏ giá nhân sự. Đổi các hệ số nhị phân của từng lựa chọn về số nguyên có mẫu chung là lũy thừa của 2, dùng mẫu bình phương cho tích. Nới ngân sách thêm $10^{-8}$ như dung sai sổ. So trực tiếp với tổng giá trị dự báo của các quyết định đã được kiểm khả thi.

Với $L$ đã biết, chỉ cần xét phương án có tổng mất mát theo khách không quá $U-L$. Ba nhánh bắt buộc có cận lần lượt 1 694,902855, 1 700,860681 và 1 699,322197, đều dưới $L$. Nhánh còn lại có cận 1 701,117319. Bắt đầu ở lựa chọn tốt nhất từng khách theo giá, kể cả không liên hệ. Sắp các thay đổi theo mức tổn thất tăng dần. Duyệt theo chỉ số tăng, mỗi khách đổi tối đa một lần, dừng ở thay đổi vượt phần tổn thất còn cho phép. Mỗi tổ hợp thay đổi được xét đúng một lần và không thể cắt nhầm phương án tốt hơn vì các tổn thất đều không âm. Độ phức tạp vẫn có thể theo cấp số mũ. Vượt ngưỡng 3 triệu tổ hợp sẽ báo chưa chứng nhận.

[Chứng nhận đã lưu](certificate.json) có 47 thay đổi, 1 460 312 tổ hợp xét, 408 079 thỏa trần kênh và ngân sách. Tối đa trên bài nới lỏng bằng **1 701,0858168479217**, đúng giá trị lịch khả thi. Do đó lịch đạt tối ưu dự báo của bài liên thông trên bảng đề xuất đã cho. Chưa khẳng định tính duy nhất, tối ưu thượng nguồn hay tối ưu thực hiện. Không suy rộng chứng minh này sang mọi hạt.

**Ví dụ kiểm tay về giá âm.** Một khách có lựa chọn dự báo 10, dùng 8 đơn vị vốn, giá vốn 2, ngân sách 9, không có giá khác. Nhánh bắt buộc có phần dư $10-2\times8=-6$. Cận là $18-6=12$. Cho phép bỏ khách ngay trong nhánh bắt buộc sẽ cho 18, làm mất độ chặt. Khi đã có lịch giá trị 13 ở nhánh khác thì cận 12 đủ để bỏ nhánh này.

## Tái lập và kiểm lỗi

Từ gốc kho trên môi trường [đã khóa](../../requirements.lock), dùng một luồng. Hai lệnh tạo thí nghiệm cần tên thư mục hoặc tên tệp chưa tồn tại. Tất cả đường dẫn đầu ra của chúng nằm trong thư mục nghiên cứu này.

```powershell
$env:PYTHONDONTWRITEBYTECODE = "1"
$env:OPENBLAS_NUM_THREADS = $env:OMP_NUM_THREADS = $env:MKL_NUM_THREADS = "1"
.venv/Scripts/python.exe -m pytest research/coordination_limits -q -p no:cacheprovider
.venv/Scripts/python.exe -m research.coordination_limits.verify
.venv/Scripts/python.exe -m research.coordination_limits.oracle
.venv/Scripts/python.exe -m research.coordination_limits.study run --seed 3701 --scenario shift
.venv/Scripts/python.exe -m research.coordination_limits.study compare --folder rerun
.venv/Scripts/python.exe -m research.coordination_limits.cutoffs --name sensitivity_rerun
```

API trả dữ liệu JSON chuẩn. Không ghi tệp khi gọi `run`. Ví dụ dùng đầu vào đã được neo từ lần trước nếu có.

```python
import json
from pathlib import Path
import lab
from research.coordination_limits.api import run, audit

saved = Path("research/coordination_limits/development/pairs.jsonl")
with saved.open(encoding="utf-8") as stream:
    first = json.loads(next(stream))
r = run(3701, "base")
print(r["disclaimer"])
print(r["methods"]["candidate"], r["proofs"]["candidate"]["reason"])
print(audit(r, expected_input=first["input_hash"]))
print(r["decision_hashes"]["candidate"])
```

Ví dụ lấy mã đầu vào từ dòng đầu đã lưu của đề 3701 gốc. `decision_hashes` trong API gắn cả mã đầu vào và tên phương pháp. Bảng gọn dùng băm riêng của danh sách quyết định để so trực tiếp giữa các phương pháp.

- Mã thoát 0 nếu phép kiểm đạt. `node_limit` vẫn là lịch khả thi chưa có chứng minh hoàn tất của bộ giải. Mã 1 khi kiểm sai, không đủ ngân sách chứng nhận riêng, lỗi tệp hoặc đích đã tồn tại. Mã 2 khi phép so chính không lặp đúng lịch, mã lịch dự phòng hoặc trạng thái, hay ứng viên chạm đồng hồ an toàn. Lệnh một đề và phép thử bổ sung trả 2 khi ứng viên chạm đồng hồ. Cú pháp dòng lệnh sai cũng có thể trả 2 theo argparse. Pytest có mã riêng.
- `methods` tách `forecast`, `score`, `spend` thực chi, `reserve` dự phòng, `expected_cost` kỳ vọng, `ceiling` và `absolute_gap` bằng nghìn đồng. `contacts`, `calls` theo lượt. `minutes` và `unfilled_capacity` theo phút, `peak_load` là tỷ lệ. `decisions` gồm cặp chỉ số đề xuất và mã người, để trống người nếu không gọi. `proofs` ghi trạng thái, cận, giá và từng lần cắt. `solved` là kết luận theo dung sai bộ giải, `limit` là giới hạn cũ, `empty` là không có đề xuất phù hợp.
- [Thiết lập](development/setup.json) giữ băm nguồn đã chuẩn hóa LF. [study.py](study.py) ghi 123 phép so sánh có chấm riêng sau đọc lại JSON, 140,44 giây thực, 138,61 giây CPU và đỉnh tiến trình 113,89 MiB trên lần đo chính. Kết quả thời gian phụ thuộc máy. [verify.py](verify.py) đối chiếu lại băm, số lần, nhãn, thống kê, bảng bổ sung và chạy lại chứng nhận ca ngoại lệ. Dãy phát triển chỉ lưu tóm tắt và băm để giảm kích thước. Muốn đọc lại từng quyết định phát triển phải sinh lại bằng API rồi đối chiếu mã. Lần đầu của ca ngoại lệ giữ bản ghi đầy đủ.
- [Kiểm thử](test_limits.py) gồm 28 đề nhỏ so từng tổ hợp liên hệ và gán người trực tiếp, kiểm lịch rỗng, quyền liên hệ, hết giờ, hoán đổi nhãn, rút mất nhánh, thay điểm, cận và lịch, kể cả khi tính lại mã băm. Kiểm cả chiều gọi trước chấm, mã thoát, chạy lặp và chứng nhận độc lập.

### Rà soát RDL-64 sau khi đo

[Bộ kiểm hiện hành](audit.py) so dự báo của một lịch tự nhận đã giải xong với mọi lịch khả thi đã chấm trong cùng hồ sơ. Từng nhánh phải chứa được các lịch thuộc nhánh đó theo cận giá. Lịch rỗng là chứng cứ khả thi ở nhánh tự do. Một đề xuất bắt buộc đứng riêng đủ ngân sách, kênh và nhân sự cũng là chứng cứ. Nếu lịch nằm trong bán kính thu hẹp với đệm số học thì không thể ghi pha đó vô nghiệm. Thay ứng viên bằng lịch dự phòng dự báo 1 666,204325 rồi khai vô nghiệm ở tất cả các nhánh bị bác, vì lịch gốc dự báo 1 701,085817 vẫn khả thi. Đối chiếu theo dự báo, không dùng kết quả thực hiện để suy ra tối ưu.

[Khóa kiểm tra](review_lock.json) lưu SHA-256 sau chuẩn hóa CRLF thành LF cho toàn bộ bảng bổ sung, báo cáo gốc và mã kiểm hiện hành. [Mã kiểm khi đo](measurement_audit.py.txt) vẫn khớp thiết lập gốc. Các nguồn đã ghi khác phải khớp trực tiếp. [Trình kiểm](verify.py) đối chiếu cả thứ tự lưới, phương pháp, giới hạn, kết thúc, cận, mã đầu vào và điểm cùng tập đề xuất. Giá trị thực hiện phải từ −1 650 đến $2(\text{dự báo}+1\,650)$ vì hệ số cầu không quá hai và tổng dự phòng đủ chi. Mã băm bảo vệ trước thay đổi khi có khóa tin cậy. Bảng rút gọn thiếu lịch chi tiết nên không thể tự tính lại mọi dòng chỉ từ bảng, hoặc phát hiện mọi thay đổi khi cả khóa cũng bị thay. Nhãn `stable` chỉ mô tả bảng chính.

## Ranh giới sử dụng

Bộ kiểm dùng lại sổ và bộ đọc thị trường của nghiên cứu gốc. Kiểm quyền, kỹ năng, vùng, thời gian, hạn mức, chi phí, chấm điểm và cận từ giá. Không gọi lại thuật toán chọn hoặc các bộ giải thượng nguồn. Không tự chứng thực xuất xứ bảng đề xuất, thời gian đo, số nút được báo, vô nghiệm LP hay tối ưu từng bài nguyên chỉ từ nhật ký. Dấu vân tay công khai chỉ kiểm tính nhất quán với mẫu đã giữ. Tính ổn định đo trên máy này với phiên bản và thứ tự đầu vào cố định. Phần tạo đề và lịch dự phòng vẫn dùng mã cũ có giới hạn riêng. Bản nghiên cứu chưa vào Studio.

Nếu cần vận hành lặp lại, nên kiểm mã thị trường, phiên bản bộ giải, hạn mức và mã lịch đã duyệt trước khi đọc lại quyết định. Với lần giải mới, tách trường hợp chạm đồng hồ để xem xét. Khi cần chứng minh chất lượng dự báo, báo cả khoảng tới cận và trạng thái. Nếu thay nhân viên cũng phát sinh chi phí, cần thêm chi phí đó vào mô hình trước khi chọn cách gán người mới.

