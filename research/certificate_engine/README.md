# Hậu kiểm ngoại tuyến cho lịch phân công

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Kết luận vận hành.** Giữ lịch đang dùng làm mặc định. Ở ca 7502 sau biến động, có thể tăng đúng 2 đồng dự báo bằng cách bỏ 3 khách và thêm 3 khách khác. Ở ca 7504 ban đầu, tăng 2 đồng phải động đến 7 khách trong phương án tìm được. Không có căn cứ triển khai thay đổi này ngoài mô phỏng. Trên phản ví dụ có 601 tin nhắn và một cuộc gọi, mức tăng lại là 4.874.999 đồng. Công cụ giúp phân biệt hai tình huống bằng cận trên có thể kiểm lại, đồng thời để người vận hành tự xem từng thay đổi.

[Cách chứng minh](THEORY.md) · [Giao thức đo](PROTOCOL.md) · [Phạm vi kiểm thử](QA.md) · [Bảng đo gốc](results.json) · [Thử thách bổ sung](challenges.json) · [Hậu kiểm khoảng mở](followup/after.json)

**Tùy chọn hậu nghiệm.** [Kiểm giá trước rồi mới tìm khi cần](followup/README.md) đã khép 60/60 chứng thư trên chính 60 lịch này. Lợi ích thời gian tập trung ở bốn lịch rất chậm của hai đề lớn. Giữ riêng kết quả và công cụ của lần đo ban đầu bên dưới.

## Dùng ngay

Chạy từ gốc kho. Đầu vào là một ảnh chụp trước khi tác nghiệp theo [hợp đồng](../../dispatch/CONTRACT.md) và một lịch cùng đề. Có thể nộp trực tiếp danh sách `rows` hoặc đối tượng lịch sáu trường. Đối tượng đủ trường phải qua kiểm cả chứng thư giá. Với danh sách thô, công cụ chuẩn hóa bằng giá 0. Không chuyển nhãn tương lai, chi tiết định danh hoặc kết quả sau lập lịch vào đề.

```powershell
$py = ".venv/Scripts/python.exe"
$d = "research/certificate_engine/example"
& $py -B -m research.certificate_engine prove --problem "$d/problem.json" --schedule "$d/schedule.json" --out "my-certificate.json"
& $py -B -S -m research.certificate_engine verify --problem "$d/problem.json" --schedule "$d/schedule.json" --certificate "my-certificate.json"
```

Lệnh đầu từ chối ghi đè. Có thể thử lệnh kiểm ngay với [chứng thư mẫu](example/certificate.json) bằng cách thay tên tệp sau `--certificate` thành `"$d/certificate.json"`. Chế độ `-S` tắt nạp thư viện cài thêm. Với CLI chính, mã thoát 0 cho biết chứng cứ hợp lệ, kể cả khi còn khoảng mở. Đề, lịch hoặc chứng thư không hợp lệ trả 2. Đọc `certified_best` để biết nghiệm đã khớp cận hay chưa.

[Đề ví dụ](example/problem.json) giữ chỗ tối đa 5.000 đồng, có một suất gọi và một suất tin nhắn. [Lịch nộp](example/schedule.json) đang gọi khách 0 và đạt 4.800. Đề xuất chuyển khách 0 sang tin nhắn, dành cuộc gọi cho khách 1. Giá trị ròng là 3.100 + 5.000 − 200 = 7.900, khoản giữ chỗ 700 + 3.000 = 3.700. Phí đổi đề xuất 200 đã tính đúng một lần. Tăng 3.100 đồng, ảnh hưởng hai khách, cần xóa một dòng và thêm hai dòng. Cận giá công khai vẫn là 9.800. Bộ kiểm riêng khép cận còn 7.900 nên lịch đề xuất tối ưu theo đề, dù nhãn hợp đồng là `FEASIBLE`.

```python
from research.certificate_engine.api import Limits, prove, verify

telemetry = {}
record = prove(problem, schedule, limits=Limits(seconds=10, nodes=31), stats=telemetry)
summary = verify(problem, schedule, record)
print(summary["original_status"], summary["best_score"], summary["upper"])
print(record["actions"])
```

| Trường | Diễn giải |
|---|---|
| `original` | Bản sao đúng kiểu dữ liệu của lịch nhận vào, luôn là phương án mặc định |
| `proposal` | Lịch sáu trường khả thi có điểm cao hơn hẳn, hoặc `null` |
| `summary.original_status` | `optimal` khi chứng minh tối ưu cho lịch gốc, `beaten` khi có lịch tốt hơn, `open` nếu còn chưa rõ |
| `summary.best_score` và `upper` | Cận dưới khả thi và cận trên đã chứng minh. Hiệu hai số là `open_gap` |
| `summary.before` và `after` | Điểm trước trừ phạt, tiền phạt, điểm ròng, số khách, khoản giữ chỗ, lượt từng kênh và phút gọi. `events` theo thứ tự hủy, đổi đề xuất, đổi người so với `prior` |
| `actions` | Khách, hành động cũ, hành động đề xuất. Mỗi khách đổi xuất hiện một lần |
| `summary.affected` và `row_edits` | Số khách bị tác động so với **lịch nộp** và số thao tác xóa/thêm dòng. Đổi một dòng được tính là xóa rồi thêm |
| `proof` | Giá và cách kiểm lại bằng số nguyên. Có thể gồm cây chọn hoặc loại một hành động |

Cận riêng không thay nhãn hoặc `ceiling` theo hợp đồng. Sổ phạt so với `prior` của đề giữ nguyên cho cả hai phương án. Nếu nhiều nghiệm hòa điểm thì giữ lịch nộp. Khi đã tăng điểm, công cụ thử khôi phục nhân viên cũ cho các cuộc gọi giữ nguyên nếu đồng thời khả thi và không giảm điểm. Số thay đổi ghi nhận là số của **đề xuất tìm được**, chưa chứng minh là tối thiểu.

## Kết quả theo giao thức định trước

Dựng lại 30 đề phát triển từ các hạt 7501–7505, mỗi hạt có 3 quy mô, 2 pha. Lịch trước biến động của v0 là `prior` chung khi điều chỉnh. Từng đề được kiểm hai lần, đầu vào chỉ có đề và lịch sáu trường của [v0](../../dispatch/ALGORITHM.md) hoặc [v3](../portfolio_components/README.md). Các bộ lập lịch và kiểm chạy tuần tự. Không dùng chứng cứ phụ cũ trong bộ hậu kiểm chính. Dùng thông tin đủ điều kiện của bộ sinh để kiểm lại các dòng sau khi có kết quả.

| Lịch nộp | Lịch gốc tối ưu | Có đề xuất tốt hơn | Gốc chưa rõ | Chứng minh điểm tốt nhất |
|---|---:|---:|---:|---:|
| v0 | 24 | 4 | 2 | 28/30 |
| v3 | 26 | 2 | 2 | 28/30 |

Không lịch nào khớp cận giá gốc. Hai phương pháp cho cùng điểm tốt nhất sau hậu kiểm trên cả 30 đề. Có thể còn khác cách phân công. Mỗi phương pháp dùng quy hoạch động ở hai đề, cây gắn giá ở 28 đề. Ở 80 và 1.000 khách, tất cả các lịch nộp đều tối ưu. Các đề xuất tăng điểm chỉ gặp ở 10.000 khách.

| Hạt và pha | Lịch nộp được cải thiện | Điểm cũ | Điểm tối ưu | Khách bị tác động | Dòng xóa/thêm | Tăng giữ chỗ |
|---|---|---:|---:|---:|---:|---:|
| 7502 ban đầu | v0 | 16.936.948 | 16.936.949 | 9 | 14 | 0 |
| 7502 biến động | v0 và v3 | 14.611.131 | 14.611.133 | 6 | 6 | 0 |
| 7504 ban đầu | v0 và v3 | 16.620.572 | 16.620.574 | 7 | 10 | 2 |
| 7505 ban đầu | v0 | 16.176.755 | 16.176.756 | 10 | 12 | 0 |

Tổng số phút không đổi trong các đề xuất trên. Người dùng có thể mở trường `actions` của từng hồ sơ trong [kho nén](certificates.jsonl.gz) để xem chi tiết. Mỗi dòng JSON chứa `problem` và `certificates` theo hai khóa `v0`, `v3`. Lệnh sau xem trực tiếp một trường hợp.

```python
import gzip
import json

with gzip.open("research/certificate_engine/certificates.jsonl.gz", "rt", encoding="utf-8") as stream:
    for line in stream:
        claim = json.loads(line)["certificates"]["v3"]
        if claim["summary"]["original_score"] == 14_611_131:
            print(claim["actions"])
```

### Những cận còn mở và phép kiểm bổ sung

Hai đề ban đầu cỡ 10.000 khách gặp giới hạn 450.000 khóa trên một nửa bảng và 127 nút. Hạt 7501 còn khoảng [16.937.309, 16.937.312], hạt 7503 còn [16.577.435, 16.577.437]. Mã kết thúc thành công của MILP ở cả hai đề không đủ chứng minh tối ưu.

[Phân tích sau khi xem kết quả](followup/after.json) áp dụng [bộ kiểm giá gốc của nghiên cứu lập lịch](../scheduling/certificate.py) cho đủ bốn hồ sơ mở. Thay vì xét từng người như ở bài toán đầy đủ, mỗi cuộc gọi được chọn người có giá hiệu dụng thấp nhất và trả chi phí theo giá phút, kể cả chênh lệch do giữ người cũ. Dùng lại ngân sách và hạn mức kênh chính xác, cộng trần phút nhân giá, rồi bác bỏ mức tăng một đồng bằng liệt kê hai nửa trong miền đã nới. Lựa chọn nhân viên độc lập làm miền rộng hơn, do đó nếu vẫn không đạt mức tăng thì bài toán thật theo đề cũng không đạt. Kiểm nguyên cho cả v0 và v3 khép đúng cận dưới của hai khoảng. Kết quả bổ sung giữ nguyên số 28/30 của giao thức chính. Đây là bằng chứng trên đề đã biết, chưa đánh giá khả năng khép cận của quy trình kết hợp trên đề mới.

Để lấy ý kiến thứ hai trên chứng thư bất kỳ đã có, dùng lệnh

```powershell
& $py -B -S -m research.certificate_engine.followup --problem "$d/problem.json" --schedule "$d/schedule.json" --certificate "$d/certificate.json"
```

Nếu hồ sơ đã khép, trả `already_closed`. Nếu còn mở, cùng một cận giá được thử với tối đa 400 khách còn lựa chọn, 16.384 trạng thái mỗi nửa, 409.600 lượt tra. Khi vẫn còn mở, giữ cận tốt hơn và lịch hiện có. Công cụ này không tự đề xuất lịch.

## Thời gian và tài nguyên

Windows, Python 3.10.7, NumPy 2.2.6, SciPy 1.15.3. Một tiến trình ghim vào một bộ xử lý logic. BLAS và HiGHS đặt một luồng tính. Có lúc hệ điều hành báo từ một đến sáu luồng trong tiến trình, bao gồm luồng phụ. Đỉnh bộ nhớ làm việc đo được 236,9609 MiB trong quá trình lập lịch và tạo bằng chứng, gồm cả thư viện và bước khởi động. Báo cáo chính ghi đỉnh trước lượt kiểm lại toàn kho cuối cùng. Các phép đo phản ánh tải máy khi chạy, không phải cam kết tốc độ.

| Phương pháp | Tạo lịch, tổng giây | Tạo chứng cứ, tổng giây | Kiểm, tổng giây | Tạo chứng cứ, trung vị | Tạo chứng cứ, chậm nhất |
|---|---:|---:|---:|---:|---:|
| v0 | 26,029 | 51,519 | 5,748 | 0,249 | 19,510 |
| v3 | 52,582 | 50,739 | 5,732 | 0,229 | 20,658 |

Tổng CPU theo ba bước lần lượt là 24,594 / 48,906 / 5,438 giây cho v0 và 49,766 / 47,688 / 5,547 giây cho v3. Tổng thời gian thực từng bước không bao gồm sinh đề, kiểm nguồn, ghi kho và kiểm lại toàn kho. Riêng nhóm 10.000 khách, trung vị tạo chứng cứ là 1,763 và 1,873 giây, trung vị kiểm 0,479 và 0,452 giây. Mỗi hồ sơ lớn nhất theo JSON chuẩn dài 86.185 byte ở v0 và 85.869 byte ở v3, chưa tính đề.

### Giới hạn

Giới hạn tổ hợp giúp tránh tăng bộ nhớ theo cấp số nhân. Không có cách ly cứng bộ nhớ toàn tiến trình, thời gian hoặc ngoại lệ hệ điều hành. Chỉ dùng tệp JSON tin cậy trong phòng thí nghiệm.

- CLI đọc đề tối đa 32 MiB, lịch 3 MiB, chứng thư 16 MiB. Từ chối khóa JSON lặp, số thực, giá trị không hữu hạn và số quá 32 ký tự.
- Lọc theo từng khách, giữ tối đa 120.000 lựa chọn cộng một nhóm đang xem. Tổng số lượt thăm lựa chọn trong vòng rút gọn tối đa 500.000. Chỉ thêm bất đẳng thức có tên khi còn trên 8 chiều, mỗi người không quá 64 cột, thêm tối đa 768 hàng và 30.000 hệ số.
- DP tối đa 8 chiều, 4.096 trạng thái một bảng, đường đi tối đa 8.192 bit. Ghép chính xác một chiều khi tổng độ dài lựa chọn không quá 52 bit. Mỗi nửa có tối đa 450.000 khóa, khi chuyển phải có bảng cũ và mới. Chiếu tối đa 32 chiều có giá, một triệu ô trước chiếu, mã 256 bit, 8.192 tổ hợp dư ngoài chiều chính.
- 40 triệu lượt chuyển, quét bảng hoặc tra phần bù theo bộ đếm. Đếm này không bao gồm từng phép so sánh khi sắp xếp, phép tính cận hoặc bước bộ giải số. Cây chứng minh có tối đa 127 nút, độ sâu 24 và một triệu lượt thăm tập lựa chọn khách. MIP tìm lịch tối đa 12.000 cột, yêu cầu 4.096 nút, 8 giây. Mô hình LP cục bộ tối đa 40.000 cột, 5 giây mỗi lần. Lịch rất yếu có thể được gợi ý giá từ mô hình luồng ban đầu của dispatch.
- Mốc tìm kiếm mềm 30 giây mỗi lịch. Kiểm tại các điểm ngắt công việc. Không ngắt cưỡng bức thao tác Python, nhập thư viện hoặc lệnh native đang chạy. Thời gian kiểm lại nằm ngoài mốc này. Tham số giới hạn có thể hạ thấp, xem `prove --help`. Mức 0 chỉ tắt phần tương ứng. Khi dừng, bằng chứng chưa hoàn tất bị bỏ và giữ cận an toàn. Trường `search.events` chỉ là nhật ký, có thể có giới hạn ở một kỹ thuật nhưng hồ sơ cuối vẫn khép bằng kỹ thuật khác.

## Phản ví dụ và thử nghiệm giới hạn

Bộ phụ dùng lại [các cấu trúc giả lập đã biết](../portfolio_components/cases.py), tách khỏi bộ 30 đề. Các ca 7401 và ca trộn 7402–7404 đã được xem khi phát triển. Không dùng chúng làm ước lượng hiệu quả trên mẫu mới.

| Ca | Điểm nhận vào | Điểm tốt nhất | Cận trên | Cách kiểm |
|---|---:|---:|---:|---|
| 601 tin nhắn cộng cuộc gọi riêng | 5.200.001 | 10.075.000 | 10.075.000 | DP |
| Liên kết qua khách, kênh, tiền và lịch cũ | 10.111.006 | 10.111.158 | 10.111.158 | Cây giá |
| Thêm 16 chi phí khác nhau | 5.443.094 | 10.210.788 | 10.210.788 | Ghép hai nửa |
| Thêm 36 chi phí khác nhau | 5.712.020 | 10.346.829 | 10.346.829 | Ghép hai nửa |
| Ca trộn 7402 / 7403 / 7404 | 321.804 / 328.980 / 330.959 | Giữ nguyên | Bằng điểm nộp | Cây giá |
| 1.000 khách, 120 người cùng kỹ năng | 120 | 120 | 170 | Còn mở |
| Dừng ngay khi chỉ có danh sách thô | 5.200.001 | 5.200.001 | 3.064.895.301 | Còn mở |

Ở ca đầu, 52 triệu đồng mua hành động 5.200.000 nhưng phần còn lại không vừa hành động nhỏ nhất. Chọn 51 triệu và 50 triệu thu 5.099.999 + 4.975.000, giữ nguyên cuộc gọi giá trị 1. Mọi khoản giữ chỗ tin nhắn ít nhất 50 triệu nên không thể mua ba. Trong ca 120 người, mỗi nhân viên có 17 phút, mỗi cuộc gọi cần 12 phút. Suy luận trực tiếp cho tối đa 120 cuộc. Cận giá 170 vẫn lỏng vì LP chia nhỏ cuộc gọi và công cụ dừng khi bảng vượt mức lựa chọn. Không ghi nhãn đã chứng minh cho tình huống này. Cận rất lỏng khi dừng ngay ở lịch thô minh họa vì sao cần giữ lại trường giá của bộ lập lịch.

## Tái lập và giới hạn bằng chứng

Bộ kiểm toán học không xác nhận riêng mọi trường mô tả lần chạy, chẳng hạn số nhân viên chép lại ở bảng đo hoặc thứ tự chạy các chế độ. Xem thêm phép kiểm các trường này trong `quality/certificate_review/`.

```powershell
& $py -B -m pytest research/certificate_engine -q -p no:cacheprovider
& $py -B -S -m research.certificate_engine.replay
& $py -B -S -m research.certificate_engine.followup --panel
& $py -B -m research.certificate_engine.challenges
& $py -B -m research.certificate_engine.benchmark --rebuild
```

- `replay` đọc [kho đề cùng chứng cứ](certificates.jsonl.gz), kiểm mọi lịch và cận không gọi LP, MILP hoặc bộ sinh. Kiểm thứ tự, kích thước, lịch trước biến động, người vắng, khách rút quyền, ngân sách và hai khoảng trên từng đề. Dấu SHA-256 của tệp nén là `73b706371f2b877a642ea32f9b3e9720f499242d4eba9cd636f57d7910093b11`. Dấu giúp phát hiện thay đổi khi có bản tham chiếu tin cậy. Người có thể sửa đồng thời toàn bộ mã và hồ sơ cũng có thể thay các dấu.
- `followup --panel` kiểm lại bảng chính và tính phép bổ sung cho **mọi** khoảng mở. `challenges` dựng lại ca phụ và đối chiếu các quyết định.
- `benchmark --rebuild` kiểm bảng đã lưu, dựng lại đề, v0, v3 và chứng cứ. Dấu mã nguồn chuẩn hóa CRLF thành LF. So dấu đầu vào, lịch và chứng thư tự tính, không khóa đồng hồ, đỉnh bộ nhớ hoặc nhật ký tìm kiếm. Mã băm nguồn liệt kê trong `results.json` bao gồm giao thức, các mô-đun của bộ giải và các tệp Python tạo đề chính. Không bao trùm mọi tệp cài đặt, thư viện và cấu hình. So dấu từng đề riêng để nhận ra sai khác đầu vào khi chạy lại. Nếu thư viện, thời gian giới hạn hoặc cách phá hòa thay đổi, dựng lại có thể ra lịch khác, trong khi chứng thư cũ vẫn được kiểm từ kho đóng gói.
- Lần tạo đầu dùng `benchmark --measure`, `challenges` và `followup --panel --write`. Không có lệnh tự ghi đè hồ sơ cũ. Không tính kiểm tra tính khả thi của lịch thành đánh giá xác suất khách nhận đề nghị hay hiệu quả tài chính.
