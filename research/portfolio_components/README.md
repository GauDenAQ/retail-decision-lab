# RDL-92 · Bổ sung bộ giải theo thành phần cho lịch đã có

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Khuyến nghị phát triển. Giữ v0 làm mặc định.** Phần mở rộng v3 hữu ích khi những nhóm khách cùng cạnh tranh một hạn mức có thể tách khỏi phần còn lại, hoặc khi cần chứng minh chất lượng lịch ngoài cận giá gốc. Trên 30 đề lấy từ bộ sinh liên thông, v3 hòa cả 30 lần với v2, mất 70,40 giây so với 45,57 giây của v2 và 34,14 giây của v0. Chưa có cơ sở đổi mặc định sản phẩm.

## Một cuộc gọi làm mất 4.874.999 đồng dự báo ở v2

Có 601 đề xuất tin nhắn, tổng quỹ 101 triệu đồng. Khoản 52 triệu có điểm 5.200.000, khoản 51 triệu tốt nhất có điểm 5.099.999, khoản 50 triệu có điểm 4.975.000. Cặp 51 và 50 triệu vừa quỹ và cho 10.074.999. Nếu đã lấy 52 triệu, không còn đủ tiền lấy bất kỳ tin nào khác.

Thêm một khách riêng, một nhân viên riêng và một cuộc gọi không giữ chỗ với điểm 1. Cuộc gọi không tranh khách, không tranh quỹ và không tranh hạn mức tin nhắn. V2 có bộ giải chuyên biệt chỉ áp dụng khi không còn cuộc gọi hữu ích. Cuộc gọi vừa thêm làm mất điều kiện này. Bảng dưới dùng hai hàng 31–32 trong [hồ sơ đo](development.json).

| Đề | v0 | v2 | v3 | Mức tối ưu tính tay |
|---|---:|---:|---:|---:|
| 601 tin nhắn | 5.200.000 | 10.074.999 | 10.074.999 | 10.074.999 |
| Thêm cuộc gọi | 5.200.001 | 5.200.001 | 10.075.000 | 10.075.000 |

V3 bỏ tài nguyên đã đủ cho mọi kết hợp, đưa cuộc gọi vào phần cố định, gộp các tin cùng mức giữ chỗ và tìm lại cặp tốt nhất. Kết quả gồm hai tin có chỉ số 1, 600 và cuộc gọi 601 giao nhân viên 0. Bộ kiểm dựng lại từ đề gốc và loại được mức 10.075.001. Trong hợp đồng công khai, `ceiling` vẫn là 10.100.001 và `status` vẫn là `FEASIBLE`. Chứng minh chặt hơn chỉ có ở `evidence["summary"]`.

## Chạy lại

Từ thư mục gốc, dùng môi trường theo [hướng dẫn dự án](../../README.md).

```powershell
.venv/Scripts/python.exe -B -m pytest research/portfolio_components -q -p no:cacheprovider
.venv/Scripts/python.exe -B -m research.portfolio_components.benchmark --replay
```

Lệnh tái lập không ghi đè hồ sơ. Bỏ `--replay` để đo mới và in ra màn hình. Chỉ dùng `--record` khi chưa có `development.json`. Chương trình từ chối ghi đè tệp hiện có.

Đã chạy 37 kiểm thử, ghi đủ 63 đề rồi tái lập đúng 63 hồ sơ, ba lệnh đều trả mã 0. Lượt tái lập so dữ liệu, lịch, cận, bằng chứng, số thao tác và nhãn dừng. Thời gian và bộ nhớ không nằm trong so sánh tất định.

Ví dụ kiểm tra chéo bằng Python, không cần sinh đề thị trường hay đọc nhãn dự báo.

```python
from dispatch import optimizer
from research.portfolio_solver import solver as v2
from research.portfolio_components import cases, review, solver

problem = cases.switch(phone=True)
stats = {}
result, evidence = solver.run(problem, strict=True, stats=stats)
checked = review.verify(
    problem, result, evidence,
    reference=optimizer.solve(problem),
    prior=v2.run(problem, mode="guard", strict=True),
)
print("Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận")
print(result["rows"], result["score"], result["ceiling"], result["status"])
print(checked)
print(stats)
```

`solver.solve(problem)` trả đúng sáu trường của [hợp đồng gốc](../../dispatch/CONTRACT.md). `solver.run` trả thêm hồ sơ JSON. Chế độ chặt mặc định yêu cầu chứng nhận tối ưu của v2 hoặc lịch v0 đã kiểm. Nếu v2 không thể đưa ra một trong hai, lời gọi có thể thất bại. Không dùng `strict=False` khi bắt buộc không giảm điểm so với v0. Xác minh tài liệu số bằng `review.verify` không tự gọi lại bộ tối ưu. Ví dụ trên chủ động tính lại hai đối chứng bên ngoài và đưa vào để kiểm cả danh tính hồ sơ.

## Phép đo đã khóa

[Giao thức](PROTOCOL.md) tách các ca đã xem khi thiết kế với những hạt chưa dùng khi chốt mã. Dữ liệu là phát triển. Không dùng hạt xác nhận, dữ liệu thật hay hiệu quả thực thu. Thước đo duy nhất để xếp lịch là điểm dự báo ròng 30 ngày sau phạt thay đổi.

| Nguồn hoặc cấu trúc | Đề | v3 thắng / hòa / thua v2 | Chứng minh v2 → v3 | Giây v0 | Giây v2 | Giây v3 |
|---|---:|---:|---:|---:|---:|---:|
| 80 khách, 4 người | 10 | 0 / 10 / 0 | 10 → 10 | 1,52 | 1,46 | 1,79 |
| 1.000 khách, 8 người | 10 | 0 / 10 / 0 | 7 → 7 | 4,54 | 5,56 | 10,56 |
| 10.000 khách, 80 người | 10 | 0 / 10 / 0 | 7 → 7 | 28,07 | 38,55 | 58,05 |
| Bốn vùng riêng | 5 | 0 / 5 / 0 | 0 → 5 | 0,09 | 1,28 | 2,42 |
| Quỹ, kỹ năng và kênh dùng chung | 5 | 0 / 5 / 0 | 0 → 0 | 0,49 | 2,62 | 7,95 |
| Quỹ lẻ, 16 hoặc 36 khoản | 10 | 10 / 0 / 0 | 0 → 5 | 0,27 | 1,15 | 4,83 |
| Ca hồi quy đã khảo sát | 13 | 11 / 2 / 0 | 1 → 13 | 0,42 | 1,86 | 3,15 |

Các thời gian là **tổng từng dòng**. Mỗi phương pháp chạy riêng trên đề giống nhau, luân phiên thứ tự. Số chứng minh là số lịch có điểm bằng cận mạnh nhất đã được kiểm độc lập. Không suy ra v0 sai khi chưa chứng minh được tối ưu. Không gộp tỷ lệ thắng của các ca cố tình gây khó với dữ liệu từ bộ sinh.

- **Đề nguồn.** So riêng với v0, v3 tăng đúng một đồng ở hai đề 10.000 khách ban đầu, hạt 7502 và 7505. V2 đã có hai cải thiện này. Sáu đề chưa chứng minh có khoảng cách cận từ 5 đến 216 đồng. Ở cỡ 1.000, hạt 7503 có hai lịch, hạt 7505 có lịch đầu. Ở cỡ 10.000, hạt 7502 có lịch sửa, hạt 7504 có hai lịch. Đây là khoảng cách tới cận, chưa biết số điểm thực sự còn có thể tăng.
- **Bốn vùng riêng.** V0 và v2 đã khớp cả năm giá trị tối ưu tính riêng. V3 chỉ bổ sung được chứng minh. Năm đề dùng chung mọi tài nguyên vẫn còn khoảng cách cận 668–3.017 đồng. Đề 7602 hoàn tất phần tìm nhưng bộ kiểm độc lập chạm trần. Kết quả vẫn ghi `open`.
- **Khoản lẻ.** Mức tăng so với v2 là 4.584.167–4.763.442 đồng dự báo. Cả mười lịch đều khớp công thức cho cấu trúc này. Bộ kiểm tổng quát chỉ chứng minh được năm lịch có 16 khoản. Năm lịch có 36 khoản phải rút bớt trạng thái khi ghép hai nửa và kiểm độc lập đều chạm trần. Giữ cận cũ ở năm ca ấy.
- **Ca hồi quy.** Hai lịch `last_48`, `last_64` từ họ đề cũ đã lên lần lượt 163.086.710 và 217.484.078. Khi dùng chung cả quỹ lẻ, hạn ngạch gọi và khách, đồng thời có lịch sử, mức tăng ở hàng 40 chỉ còn 152 đồng. Không ngoại suy mức tăng của phản ví dụ 601 tin sang nhóm khác.

## Chi phí tính và khả năng tái lập

Đo trên Windows, Python 3.10.7, NumPy 2.2.6, SciPy 1.15.3. Tiến trình đặt một luồng cho các thư viện số. Trong thời gian đo còn hai bộ kiểm toàn dự án chạy trên cùng máy. Không ghim lõi riêng. Chỉ có một lần đo trọn bộ, không có khoảng tin cậy về thời gian. Đỉnh bộ nhớ thường trú của **toàn tiến trình** là 184,29 MiB, gồm cả sinh đề, các lời gọi phương pháp và khâu xác minh trong tiến trình. Không đo riêng bộ nhớ của từng phương pháp hay hai bộ kiểm bên ngoài.

| Nhóm | Lượt v2 bên trong | Soát lại v2 | Tìm đầy đủ | Thử lại giới hạn | Kiểm bổ sung | Chi phí khác | Tổng v3 |
|---|---:|---:|---:|---:|---:|---:|---:|
| 30 đề nguồn | 46,624 | 13,526 | 4,931 | 2,018 | 0,000 | 3,305 | 70,404 |
| 5 đề vùng riêng | 1,256 | 1,076 | 0,027 | 0,000 | 0,037 | 0,020 | 2,416 |
| 5 đề dùng chung | 2,666 | 1,568 | 2,837 | 0,261 | 0,583 | 0,033 | 7,948 |
| 10 đề quỹ lẻ | 1,193 | 0,207 | 1,089 | 1,429 | 0,834 | 0,081 | 4,832 |
| 13 đề đã khảo sát | 1,895 | 0,173 | 0,264 | 0,017 | 0,692 | 0,107 | 3,148 |

Đơn vị giây, làm tròn riêng từng ô. Chi phí khác là hiệu giữa tổng và các bước đã bấm giờ, gồm chuẩn bị đề, kiểm khả thi và đóng gói kết quả. Đồng hồ `search_s`, `repair_s`, `check_s` đo trọn bước tương ứng, có sao chép và so dữ liệu trước sau. Lượt v2 bên trong v3 được đo độc lập với lượt v2 riêng trong bảng đầu. Không trừ thời gian của hai lượt tách rời để ước tính chi phí DP.

Trên nhóm nguồn, tổng tìm và thử lại là 6,949 giây. Phần kiểm bổ sung bằng 0 vì 24 lịch đã có chứng cứ từ v2, còn sáu lượt bị chặn ở tìm đầy đủ và không tìm được cải thiện khi thử lại. Các bước kiểm ngoài sau khi lập lịch nằm ở `outside_s` và không tính vào thời gian các phương pháp. Riêng 30 đề nguồn, tổng kiểm ngoài cho v3 là 30,95 giây, gồm đối chiếu hồ sơ với v0 và v2 vừa chạy mới.

`benchmark.sources()` ghi dấu 28 tệp gồm mã tại đây, giao thức, các tệp thuật toán liên quan và một phần nguồn sinh đề. Danh sách chưa bao trùm `src/retail_lab/engine.py` và các mô-đun P02–P04 được nạp động. `problem_sha256` kiểm trực tiếp nội dung đề từng lượt. `plan_sha256` và `record_sha256` đối chiếu lịch và bằng chứng khi tái lập. Người kiểm nguồn gốc vẫn cần xác minh môi trường thực thi và mã phụ thuộc.

## Phản ví dụ bổ sung dành cho người học

Cho 26 khách chỉ dùng tin nhắn, mỗi khách có đúng một lựa chọn với giá trị bằng khoản giữ chỗ $2^i$, $i=0,\ldots,25$. Hạn mức $2^{25}+8$. Hãy dự đoán điều gì xảy ra nếu lấy lịch rỗng và giá tài nguyên bằng 0 rồi gọi trực tiếp các bước phụ.

Vì điểm bằng số tiền giữ chỗ, mức tối ưu không thể vượt quỹ. Các khách 3 và 25 đạt đúng quỹ nên đây là mức tối ưu. Khi thử trực tiếp, phép tìm đầy đủ dừng ở 24.000 trạng thái. Phép ghép giảm 4.098 trạng thái, chọn 0, 2, 25 và hụt 3 đồng. Hàm `review.proves` bác bỏ chứng nhận cho lịch đó. Đây là phản ví dụ của bước rút bớt trạng thái sau khi tràn, ngoài bảng 63 đề. Không suy ra hàm `solver.run` với lịch đầu vào thật của v2 cũng thua ở ví dụ này.

```python
from dispatch.opt_model import Campaign, Prices
from research.portfolio_solver.cases import remote
from research.portfolio_components import frontier, review
from research.portfolio_components.limits import Budget, Interrupted

p = remote([(2**i, 2**i) for i in range(26)], 2**25 + 8)
prices = Prices(Campaign(p), [0] * 4)
base = dict(rows=[], score=0, strategy="empty", proof=prices.proof,
            ceiling=prices.ceiling, status="FEASIBLE")
try:
    frontier.improve(p, base, Budget())
except Interrupted as stop:
    assert str(stop) == "states"
else:
    raise AssertionError("Expected a bounded interruption")
meter = Budget()
rows, score = frontier.recover(p, base, meter)
assert meter.stats["thinned"] == 4098
assert score + 3 == p["budget"]
assert not review.proves(p, dict(base, rows=rows, score=score))
```

## Kiểm tra và cách đọc mã

Các kiểm thử trong [test_components.py](test_components.py) dùng 160 đề nhỏ lặp ở bốn chế độ giá, cộng 3.000 đề nhỏ khác với giá hỗn hợp, trong đó có 694 lịch khởi đầu khác rỗng. Có 3.640 lượt đối chiếu giá trị với bộ vét cạn, không phải 3.640 đề phân biệt. Kiểm cả phạt đổi người, đề xuất có lợi ích âm, mức tối đa, dữ liệu sai kiểu, lỗi bên trong, ngưỡng đúng một đồng, sửa bằng chứng và ngắt từng ngân sách tính.

Đối với năm đề dùng chung tài nguyên, nhóm phản biện có [phép dựng chứng cứ riêng](../../quality/components_review/mixed.py) và [bộ kiểm cận số nguyên](../../quality/components_review/certificate.py). Đây là kiểm tra hậu nghiệm, độc lập với mã đã đo. Nhãn `open` của v3 vẫn phản ánh đúng điều thuật toán chứng minh được lúc lập lịch.

Đọc [mô hình và chứng minh](ALGORITHM.md), [quy tắc chọn lịch](solver.py), [lập lịch theo thành phần](frontier.py) rồi [kiểm độc lập](review.py). Khi muốn cải thiện tiếp, nên tập trung vào các đề có nhiều tài nguyên cùng ràng buộc. Tách thành phần đơn thuần không giải được những lịch có nhiều đường phụ thuộc chéo. Nếu thử sàng lọc trước khi bật v3, cần chốt quy tắc rồi đánh giá lại trên hạt mới.
