# Đối soát lịch sau thay đổi nguồn lực

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Phạm vi RDL-68.** [Bộ kiểm](audit.py) áp dụng [hợp đồng điều phối](CONTRACT.md) cho lịch dự kiến trong một kỳ 30 ngày. Các số tiền đều là **đồng**. Hành động chưa được thực hiện. Đây là kiểm tra nội bộ của dự án, chưa kiểm định trên hoạt động thực.

## Giao diện

| Hàm | Điều kiện và kết quả |
|---|---|
| `validate(problem)` | Chấp nhận đúng cấu trúc, dạng số, giới hạn và lịch cũ hợp lệ về định danh. Trả `None` khi đạt. |
| `audit(problem, result)` | Kiểm đầu vào lần nữa, kiểm lịch mới, điểm, giá, cận nguyên, trạng thái và nhãn. Trả `None` khi đạt. |
| `oracle(problem)` | Trả điểm nguyên tối ưu qua duyệt trực tiếp cho **đề rất nhỏ**. Không dùng để quyết định trạng thái thay cho cận. |

Đầu vào sai hoặc sai đối soát phát sinh `ValueError`. Các hàm chỉ đọc đối tượng truyền vào. Bộ kiểm dùng thư viện chuẩn, không nhập bộ giải, bộ sinh thị trường hay mô-đun khác trong gói.

### Vì sao lịch cũ vẫn được phép chứa người đã rút?

Nhân viên vắng giữ mã và còn 0 phút. Lịch cũ phải khớp mã đề xuất, vùng và kỹ năng. Lịch cũ có thể vượt các hạn mức kỳ mới hoặc bao gồm khách vừa rút đồng ý. Lịch mới phải thỏa đầy đủ giới hạn hiện hành. Không gán nhân sự cho kênh tin nhắn hoặc ứng dụng. Rà soát P04 chỉ dùng cuộc gọi.

Với từng khách cũ còn được phép, đối chiếu đúng một sự kiện theo thứ tự bỏ khách, đổi đề xuất, đổi người, giữ nguyên. Đổi đề xuất lẫn người chỉ trả phí đổi đề xuất. Khách bị chặn không bị tính phí bỏ và tuyệt đối không được chọn. Giá trị ròng đã trừ chi phí. Khoản giữ chỗ chỉ dùng để kiểm quỹ và tính cận. Một đề xuất lãi âm vẫn có thể tốt hơn bỏ khách nếu phí hủy đủ lớn.

## Cận theo giá nguyên

Gọi D = 1.000.000 và S₀ là điểm lịch rỗng, bằng âm phí hủy nhân số khách cũ chưa rút đồng ý. Với mỗi cặp đề xuất và nhân viên hợp lệ, lấy điểm đóng góp sau phạt so với giá trị của việc bỏ khách đó. Khách mới có giá trị bỏ bằng không. Nhân phần tăng này với D và trừ chi phí tài nguyên theo giá đã nhân D.

Mỗi lịch hợp lệ chọn tối đa một cặp cho từng khách. Do đó, tổng sau khi trừ chi phí tài nguyên không vượt tổng các số lớn nhất của từng khách, kể cả giá trị 0 nếu không chọn. Mặt khác, với các giá không âm, tổng chi phí tài nguyên không vượt giá nhân tổng hạn mức. Cộng hai bất đẳng thức và cộng D × S₀ cho một cận trên của D lần điểm. Vì điểm nguyên, phép chia lấy sàn vẫn cho cận trên. Tính bằng số nguyên Python, kể cả khi tổng âm hoặc tích vượt 64 bit.

Mỗi vùng và loại sản phẩm chỉ cần ghi nhớ giá phút thấp nhất trong các nhân viên đủ kỹ năng và số phút cho một cuộc gọi. Khi giữ nguyên đề xuất, so thêm giá của người cũ nếu còn đủ phút. Nếu giá thấp nhất đã thuộc người cũ, phương án giữ người không chịu phí chuyển luôn tốt ít nhất bằng phương án trừ phí. Trường hợp không có nhân sự đủ điều kiện thì loại cuộc gọi. Cách này không phải duyệt mọi cặp khách và người trong bản kiểm chính.

Với n khách, s người và m đề xuất, kiểm toàn bộ có thời gian O(n + s + m), bộ nhớ phụ O(n + s) ngoài dữ liệu vào. Giới hạn ba sản phẩm, ba kênh và bốn vùng là hằng số. Công thức xét thêm từng nhân viên riêng trong [phép thử vét cạn](test_audit_oracle.py) để kiểm lại bước rút gọn này.

**Ví dụ kiểm tay.** Lịch trong hợp đồng chọn tin nhắn cho khách đầu và gọi rà soát khách thứ hai. Điểm là 3.100 + 5.000 − 200 = 7.900 đồng. S₀ = −600. Khi các giá bằng 0, hai phần tăng lớn nhất là 5.400 và 5.000, cho cận 9.800 và trạng thái `FEASIBLE`. Nếu riêng giá cuộc gọi là 1.900 × D, hai phần tăng sau quy về đồng còn 3.500 và 3.100. Cộng −600 và 1.900 cho cận 7.900. Giữ nguyên lịch, lần này được ghi `BOUND_MET`. Nếu dùng sai trạng thái ở một trong hai trường hợp, bộ kiểm từ chối.

## Kiểm nhỏ độc lập và giới hạn

Hàm `oracle` duyệt từng khách với nhánh bỏ và nhánh chọn từng cặp khả thi. Khi thử một cặp, trừ quỹ, một suất kênh và số phút, rồi hoàn lại toàn bộ trước khi thử nhánh khác. Có ba cách rút ngắn.

1. Bỏ phương án không hơn bỏ khách, vì nó chỉ dùng thêm tài nguyên không âm.
2. Dừng nếu tổng điểm đang có cộng tổng lựa chọn riêng tốt nhất của các khách còn lại không thể vượt điểm đã biết.
3. Gộp hai lựa chọn mang cùng điểm, kênh, quỹ, số phút, nhân viên cùng vùng, kỹ năng và phút còn lại, chỉ khi mã của từng nhân viên ấy không còn xuất hiện trong lịch cũ của khách hiện tại hoặc khách xét sau. Khi đó đổi tên hai người không ảnh hưởng phí chuyển tương lai.

Số nhánh xấu nhất tăng theo tích số lựa chọn của từng khách, độ sâu đệ quy bằng số khách còn nhánh có lợi. Chỉ dùng cho đề rất nhỏ. Không gọi `oracle` trên hồ sơ 10.000 khách. [Các ca nhỏ](test_audit_oracle.py) còn đối chiếu bằng tích Descartes không rút gọn, chấm theo hiệu tập hợp, xét từng cặp riêng để tính lại cận.

## Kết quả kiểm tại chỗ

Đã chạy 117 phép thử trong [test_audit.py](test_audit.py) và [test_audit_oracle.py](test_audit_oracle.py), mã thoát 0. Có ca sai kiểu boolean, số thực, trường thừa và thiếu, đề xuất trùng, sai vùng hoặc kỹ năng, rút người, rút quyền, cận âm, giá lớn, sai phí, sai nhãn và chạm đúng hạn mức. Phép đối chiếu trực tiếp bao gồm 200 đề nhỏ với hai cách đặt giá và 20 đề tập trung đổi người.

Chạy riêng [bộ giải](optimizer.py) rồi chuyển kết quả qua `audit` và so `oracle`. Những con số sau là kiểm thử chức năng bằng đề tự tạo, không phải cỡ mẫu độc lập để suy ra tỷ lệ thành công ngoài thực tế.

| Bộ đề | Khớp tối ưu nhỏ | Bằng cận đã nộp | Còn khoảng cách tới cận | Có đổi người trên cùng đề xuất |
|---|---:|---:|---:|---:|
| 2.000 đề, 1–4 khách, gồm 1.000 đề nhân hệ số lớn | 2.000 | 1.898 | 102 | 7 |
| 1.000 đề, 5 khách cũ gọi điện, người đầu rút | 1.000 | 608 | 392 | 355 |

Trong 494 trường hợp còn khoảng cách, kiểm nhỏ cho thấy điểm đã tối ưu nhưng không được đổi nhãn `FEASIBLE`. Đã kiểm sáu lịch ban đầu ở hạt 0, 42 và 3701, mỗi hạt hai cỡ 80 và 1.000 khách. Bốn thay đổi trên mỗi lịch là vắng người, khách rút, giảm quỹ và kết hợp. Cả 24 lịch mới hợp lệ, khớp cách tính điểm của lớp thị trường, được [sổ chiến dịch nguồn](market.py) chấp nhận và đều ở trạng thái `FEASIBLE`. Không có khẳng định tối ưu cho nhóm này.

**Quy mô lớn.** Đề `full_size()` có 10.000 khách và 80 nhân viên. Mỗi khách có đủ bảy đề xuất hợp lệ, tổng 70.000 vì P04 chỉ được gọi. Lịch cũ 10.000 lượt, 271 khách rút, lịch mới 9.729 lượt. Đo riêng bảy lần cho mỗi hàm bằng `perf_counter` trên Python 3.10.7. Trung vị kiểm đầu vào 0,124 giây, kiểm toàn bộ 0,156 giây. Đỉnh bộ nhớ thường trú cả tiến trình 59,60 MiB. Số này gồm dữ liệu và trình chạy. Phép đo không bao gồm bộ giải, không phải cam kết hiệu năng thiết bị khác.

Bản thử dùng SHA-256 sau chuẩn hóa xuống dòng LF của `audit.py` là `04cd9f719517b3536d4a86dceb83f22873c9baecc34bdc06b2de75e8667aea3d` và của `optimizer.py` là `a0dea528085c53e23fc2abf1a1f9e003cc004b1561e9bd158c1303d88a401d5c`. Đây là mốc nhận diện để truy lại lần kiểm. Bộ kiểm không chứng thực xuất xứ hồ sơ, tính đúng của dự báo, quyền liên hệ đã lọc ở nguồn, thời gian chạy hay việc thuật toán cụ thể đã sinh ra lịch. Nhãn kỹ thuật chỉ được kiểm cú pháp.

## Tái lập

Ở gốc kho, không bật tùy chọn bỏ `assert`. Các lệnh sau không ghi tệp thí nghiệm. Đoạn lệnh cuối gọi bộ giải ở ngoài mô-đun kiểm.

~~~powershell
$OutputEncoding = [System.Text.UTF8Encoding]::new($false)
$env:PYTHONUTF8 = "1"
$env:OPENBLAS_NUM_THREADS = $env:OMP_NUM_THREADS = $env:MKL_NUM_THREADS = "1"
$py = ".venv/Scripts/python.exe"
& $py -B -m pytest -q -p no:cacheprovider dispatch/test_audit.py dispatch/test_audit_oracle.py
@'
from collections import Counter
from copy import deepcopy
from dispatch.audit import validate, audit, oracle
from dispatch.optimizer import solve
from dispatch.test_audit_oracle import tiny, reassignment

print("Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận")
for generator, count in ((tiny, 2000), (reassignment, 1000)):
    totals = Counter()
    for i in range(count):
        p = generator(i)
        if generator is tiny and i >= 1000:
            p["penalties"] = [x * 15000 for x in p["penalties"]]
            p["budget"] *= 10**8
            for offer in p["offers"]:
                offer["reserve"] *= 10**8
                offer["gain"] *= 10**7
        validate(p)
        snapshot = deepcopy(p)
        result = solve(p)
        assert snapshot == p
        audit(p, result)
        best = oracle(p)
        assert result["score"] <= best <= result["ceiling"]
        totals[result["status"]] += 1
        totals["exact"] += int(result["score"] == best)
        old = dict(p["prior"])
        totals["moved"] += int(any(j in old and old[j] != a for j, a in result["rows"]))
    print(generator.__name__, totals)
'@ | & $py -B -
~~~
