# RDL-46 · Kiểm tra nhãn phương pháp và trạng thái P04

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

## Tái hiện và kết luận

Dùng hạt phát triển 4201, `base`. Mỗi phép sửa bên dưới bắt đầu từ bản ghi nguyên và tính lại `checksum` sau khi sửa. Trước bản vá, [bộ kiểm](verify.py) chỉ kiểm giới hạn và chỉ tiêu từng danh mục, cho phép bỏ cận theo nhãn hết giờ do bản ghi cung cấp. Hai ca đầu đều trả `[]` trước bản vá.

| Bản ghi sửa | Sau bản vá | Vì sao |
|---|---|---|
| Đổi chỗ `baseline` và `scenario_v2` trong cả `decisions` lẫn `methods` | `baseline fallback floor` | Thu dự báo 35.684,10 thấp hơn 36.696,94 từ quy tắc mật độ. P04 thật trả 36.793,90. |
| Đổi `candidate.status` thành `TIME_LIMIT_FEASIBLE` và đặt cả giá lẫn cận thành null | `candidate status` | Trạng thái hết hạn bị chặn trước khi xét cận. |
| Sao quyết định gốc sang `scenario_v2` và tính lại tất cả chỉ tiêu | `scenario_v2 fallback floor` | Giá trị kịch bản của nghiệm gốc 33.183,36 thấp hơn phương án đệm 5% đạt 35.148,91. |
| Bỏ một lượt rà soát của P04 và tính lại chỉ tiêu | `baseline incomplete pack` | Có thể bổ sung lại một hành động dương độc lập trong mọi giới hạn. |

[Kiểm thử hồi quy](test_reserves.py) có sẵn các ca trên, ca đổi trạng thái của cả năm phương pháp, bỏ riêng từng trường chứng nhận, chặn chấm trước khi đọc biến ẩn và cấm gọi lại các hàm chọn trong kiểm toán. Từ gốc kho có thể chạy riêng bằng `python -m pytest pilots/reserves -q -k rdl46`.

## Điều kiện cần có thể tính trực tiếp

`baseline` là [P04.solve](../../projects/P04/model.py). Trong bài này, `P04.baseline` chỉ là một quy tắc dự phòng theo bậc. Với mỗi tỷ lệ trần vốn 100%, 95% và 90%, bộ kiểm độc lập duyệt hai thứ tự sau trên sổ đề xuất khôi phục từ hạt.

1. Mật độ giảm dần theo thu dự kiến chia max(50, vốn), sau đó tăng dần theo chỉ số.
2. Bậc ưu tiên mức tăng cao khi PD của đề xuất dưới 0,037 hoặc mức tăng thấp khi PD từ 0,037 trở lên. Tiếp theo là PD tăng, thu giảm, chỉ số tăng. Rà soát dùng PD xếp thứ tự bằng 1.

Chỉ nhận hành động có thu dương, không trùng hồ sơ và còn đủ vốn tổng, vùng, EL cùng số lượt rà soát. P04 giữ phương án có thu dự kiến tốt nhất giữa hai cách này và kết quả sửa nghiệm tối ưu hóa. Do đó thu dự kiến phải ít nhất bằng cả hai mốc. Mọi cách của P04 đều duyệt đủ danh sách và chỉ thêm hành động. Tài nguyên tiêu thụ không âm nên hành động ban đầu không còn chỗ sẽ không thể vừa lại khi đã chọn xong. Vì thế nghiệm phải gồm toàn hành động dương và không được bỏ sót hành động dương còn thêm được cho hồ sơ chưa chọn. Dùng dư địa số học 10⁻⁷ khi kết luận có thể thêm. Đã đối chiếu hai quy tắc với bản gốc trên ba mức trần và 30 hạt, khớp 180/180 danh sách.

`scenario_v2` phải có giá trị theo hàm mục tiêu kịch bản ít nhất bằng mức tốt nhất của giữ nguyên, quy tắc bậc trần đầy đủ, `baseline` và `reference`. Không đưa `fixed_10` hoặc phương án mới vào mức sàn của thuật toán cũ. Mọi phép so trên dùng dòng tiền dự báo tính lại, không dùng điểm sau biến động để chọn.

Cổng API và `audit` chỉ nhận `FEASIBLE` cho cả năm phương pháp. Nghiệm dự phòng khi hết hạn vẫn tồn tại ở bộ giải nội bộ để chẩn đoán. API ném `TimeoutError` trước chấm, không phát bản ghi dùng cho xác nhận. Không chấp nhận nhãn `OPTIMAL` tự khai. `candidate` luôn phải có 10 giá hữu hạn không âm, cận hữu hạn tính lại khớp từ các giá và không thấp hơn giá trị dự báo của nghiệm. Chứng nhận là cận trên hợp lệ, không chứng minh giá đã tối ưu hay thời gian chạy.

## Trường hợp cần tái giải

Nếu lấy riêng nghiệm mật độ của 4201 làm `baseline`, dựng lại mọi chỉ tiêu của nó và tính lại checksum thì các điều kiện cần trên đều đúng. Trong phép thử này `audit` trả `[]` dù hai tập chỉ số khác nhau ở 10 phần tử của hiệu đối xứng. Nghiệm mật độ là một phương án dự phòng hợp lệ. Chỉ từ tính khả thi, các mức sàn và cận trên, không suy ra nó có được chọn sau khi so với nghiệm sửa từ LP hay không. Ví dụ tái hiện dưới đây chạy ngoài bộ kiểm độc lập.

```python
import lab
from pilots.reserves import api, verify
from pilots.reserves.contract import stamp

r = api.run(4201, "base")
_, rows, stress = verify.ledger(4201, "base")
order = sorted(range(len(rows)), key=lambda j: -rows[j].gain / max(50., rows[j].capital))
picks = verify.pack(rows, order, 1.)
r["decisions"]["baseline"] = picks
r["methods"]["baseline"] = dict(verify.compute("baseline", picks, rows, stress), status="FEASIBLE")
del r["checksum"]
r["checksum"] = stamp(r)
fresh = api.run(4201, "base")
delta = set(fresh["decisions"]["baseline"]) ^ set(picks)
print(r["disclaimer"], api.audit(r), len(delta), fresh["checksum"] == r["checksum"])
```

Khi xác minh nguồn gốc, bộ điều phối cần đối chiếu môi trường, mã nguồn đã khóa và chạy lại riêng từng hạt, tình huống. So trực tiếp quyết định từng phương pháp, trạng thái, chỉ tiêu, chứng nhận, mã đầu vào và checksum với bản tái giải. Quy tắc này cũng áp dụng cho các nghiệm khác cùng giá trị, cận đúng nhưng lỏng hoặc nhãn phương pháp khác nhau cùng có nghiệm hợp lệ. Tái giải xác minh khả năng tái tạo đầu ra theo mã đã khóa. Nhật ký thực thi riêng mới cho biết có sự cố thời gian hay nguồn phát bản ghi nào.


## Bổ sung RDL-46 · Nghiệm mới bị thay bằng danh mục gần rỗng

Lượt kiểm chéo tiếp theo thay `candidate` bằng danh mục rỗng, tính lại đầy đủ các dòng tiền, giữ nguyên cận trên hợp lệ và tính lại checksum. Trước phần bổ sung này, cả nghiệm rỗng lẫn nghiệm chỉ giữ chỉ số 10 đều được chấp nhận ở hạt 4201 trên `base`. Cận trên chỉ hạn chế giá trị lớn nhất nên không phát hiện được nghiệm bị hạ thấp. Bản sửa bổ sung hai điều kiện cần của [bộ chọn](robust.py) mà không đổi chính sách.

**Mức sàn từ một cách chọn chắc chắn được so sánh.** Cho gⱼ bằng thu dự báo cộng 0,02Kⱼ(1). Gọi bⱼ và hⱼ là vốn của đề xuất tại mức nhân 1,16 và 1,32. Xếp giảm dần gⱼ / max(1, hⱼ, ELⱼ), nếu bằng nhau ưu tiên chỉ số nhỏ. Mẫu số này đúng vì mỗi đề xuất thuộc một vùng, vốn cao nhất trong các dòng tài nguyên bằng hⱼ, còn rà soát tốn một lượt. Bỏ qua hành động có gⱼ ≤ 0 hoặc trùng hồ sơ. Duyệt lần lượt, chỉ thêm khi còn chỗ. Bộ kiểm cộng riêng Bᵣ = Σbⱼ và Hᵣ = Σhⱼ theo vùng, kiểm ΣBᵣ + maxᵣ(Hᵣ−Bᵣ) ≤ C, Hᵣ ≤ R, EL và số lượt rà soát. Phép cộng này không gọi bộ giải hoặc dùng ma trận do bộ giải tạo. Giá trị tối thiểu cần đạt là Σgⱼ − 0,02C của danh mục tham lam, vì bộ chọn luôn lấy phương án tốt nhất trong đó có danh mục này. Đây là giá trị lúc chốt, không so điểm sau biến động. Trên 30 hạt, danh sách tham lam dựng riêng khớp đủ 30 lần với nhánh dự phòng của bộ chọn.

**Không được bỏ sót phần bổ sung khả thi.** Các nhánh tham lam và sửa đều duyệt hết đề xuất. Nhánh lõi cũng được so với chính nó sau bổ sung. Do tài nguyên không âm, nếu còn một hành động dương có thể thêm cho hồ sơ chưa chọn thì danh mục cuối có thể được cải thiện bằng bước bổ sung. Bộ kiểm thử thêm từ chính danh mục đã nộp, từ chối nếu tổng phần tăng lớn hơn dung sai 10⁻⁷. Nếu không có hành động khả thi mang lại giá trị dương thì giữ nguyên tất cả vẫn hợp lệ. [Ca nhỏ](test_reserves.py) kiểm cả trường hợp này, trần tổng tại biên và hồ sơ trùng.

| Hạt 4201 ở gốc | Giá trị kế hoạch | Kết quả |
|---|---:|---|
| Phương án mới ban đầu | 34.700,15 | Đạt |
| Sàn tham lam | 34.637,75 | Cận dưới bắt buộc |
| Rỗng | −3.300,00 | `candidate greedy floor` |
| Chỉ còn đề xuất tăng số 11 | −3.187,31 | `candidate greedy floor` |
| Chỉ còn rà soát số 10 | −3.286,83 | `candidate greedy floor` |
| Bỏ riêng rà soát số 10 | 34.686,99 | `candidate incomplete pack` |

[Kiểm thử hồi quy](test_reserves.py) dựng lại toàn bộ chỉ tiêu và checksum sau thay đổi trên cả ba tình huống. Đã chạy trực tiếp năm biến thể của `test_p04_reject_altered_policy_with_consistent_cash` trong `quality/funding/test_funding.py`, bao gồm `empty`. Tất cả các biến thể bị chặn. Dữ liệu ở đây chỉ dùng hạt phát triển P04.

**Giới hạn.** Nếu thay toàn bộ nghiệm mới bằng chính danh mục tham lam 310 hành động rồi tính lại chỉ tiêu, nó có thể đạt cả mức sàn, điều kiện không còn chỗ và cận trên. Ở 4201, `audit` trả `[]` cho danh mục này trong khi hiệu đối xứng với nghiệm thực có 9 chỉ số và checksum khác. Vì vậy cần tái giải riêng bằng nguồn đã khóa và so trực tiếp danh sách chỉ số khi xác minh đúng phương pháp đã chạy. Không dùng một ngưỡng chênh cận khớp riêng dữ liệu phát triển để loại nghiệm.

