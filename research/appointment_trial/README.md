# P07 · Kiểm nghiệm giữ hẹn khi có người nghỉ giữa ca

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

[Đăng ký trước](PROTOCOL.md) · [Hợp đồng lịch và sổ từng khách](../shift_assignment/CONTRACT.md). Từ gốc kho dùng `python -B -X utf8 -m research.appointment_trial`. Lưu dấu nguồn C, dấu danh sách H và dấu lô lựa chọn B ở nơi độc lập trước khi chuyển sang bước tiếp theo.

~~~powershell
python -B -X utf8 -m research.appointment_trial fingerprint
python -B -X utf8 -m research.appointment_trial run --plan PLAN.json --sha256 H --code C --out NEW --plan-only
python -B -X utf8 -m research.appointment_trial run --plan PLAN.json --sha256 H --code C --out NEW --resume --seal B
python -B -X utf8 -m research.appointment_trial verify NEW/trial.zip --sha256 H --code C --seal B
~~~

Thay H, C, B bằng 64 chữ số hệ 16 viết thường tương ứng. Lần đầu chốt tất cả lựa chọn, in B, trả **3** và chưa chấm điểm. Sau khi công bố B mới chạy lệnh tiếp theo. Xác nhận lưu tệp đầy đủ và kiểm lại thành công trả **0**. Từ chối hoặc lỗi trả **1**, cú pháp sai trả **2**. Nếu dừng giữa pha, thêm `--resume` để dùng lại đúng thư mục. Thêm `--limit 64` để làm tối đa 64 ca trong pha hiện tại, trả 3 khi còn dang dở. Không ghi đè ZIP đã có.

## Dữ liệu giao nhóm kiểm độc lập

- `trial.zip/plan.json` giữ đúng byte danh sách 1.024 số nguyên. Dấu H bằng SHA-256 của tệp, kể cả xuống dòng nếu có. Chỉ số lô từ 0 đến 1023.
- `manifest.json` có `schema, notice, count, plan_sha256, code_sha256, seal, sources, environment, files`. Khóa `files` ánh xạ tên thành SHA-256 byte từng thành viên khác. `sources` ánh xạ đường dẫn thành SHA-256 với CRLF đổi sang LF. C bằng hash JSON chuẩn của `sources`.
- `records/0000.json` tới `records/1023.json` là các đối tượng có `index, record, choices, visible_sha256, commitment, timing, notice`. `record` là bản ghi nguyên vẹn [shift-assignment/1](../shift_assignment/CONTRACT.md), cỡ small, biến cố absence, seed khớp thứ tự hạt, đủ bốn phương pháp, sổ từng hồ sơ, lựa chọn, cận và nhật ký. `choices` có đúng ba khóa `R30, R0, R60`. Mỗi khóa gồm `selected` tên lịch, `tied` mảng các tên hòa theo thứ tự phá hòa, `law` tên luật xấu nhất ở lịch đã chọn, `gain` chuỗi phân số tối giản của mức cải thiện kỳ vọng thấp nhất. Hòa luật lấy I trước C.

- `observations.csv` UTF-8, LF, một dòng cho mỗi cặp so sánh, thứ tự theo chỉ số lô rồi `R30, candidate, R0, R60`. Mọi dòng so với `reference`. Các cột gồm `index, seed, policy, selected, delay, fee, cohort, score, cancelled, delayed, bad, utility, ref_score, ref_cancelled, ref_delayed, ref_bad, ref_utility, d_score, d_bad, d_utility, timeout, notice`. Dùng số nguyên. `score` là S, `bad` là N, `utility` là S − cN, `d_*` luôn là lịch trong dòng trừ đối chứng. `timeout` bằng 1 khi bộ giải cũ báo TIME_LIMIT_FEASIBLE hoặc LP/MIP danh nghĩa chạm giới hạn, gồm cả trần nút.
- `summary.json` gồm các khóa `schema, notice, count, plan_sha256, code_sha256, seal, primary, policies, resources`. `policies` chứa bốn tên như CSV. `primary` chứa hai cận và điều kiện đồng thời chỉ cho R30. Không coi bốn dòng trong một hạt là bốn quan sát độc lập.

## Dấu lựa chọn trước chấm

Đặt `hash(x) = SHA256(json.dumps(x, sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode("utf-8")).hexdigest()`. Tệp JSON do bộ chạy sinh có thêm một LF cuối tệp. Khi tính hash của đối tượng không thêm LF. Với `w` là một dòng JSON trong thư mục records, cách dựng lại phần cam kết như sau.

~~~python
r = w["record"]
routes = {k: decision["routes"] for k, decision in r["decisions"].items()}
visible = hash(dict(problem=r["problem"], routes=routes))
committed = dict(index=w["index"], seed=r["seed"], input_hash=r["input_hash"],
                 decisions=r["decisions"], proof=r["proof"], diagnostics=r["diagnostics"],
                 choices=w["choices"], visible_sha256=visible)
assert visible == w["visible_sha256"]
assert hash(committed) == w["commitment"]
~~~

B = `hash(dict(code_sha256=C, plan_sha256=H, commitments=L))`, với L là mảng `commitment` theo thứ tự chỉ số. Không có điểm sau thực hiện hay đồng hồ trong dấu B. Nếu không có dấu B ghi nhận từ trước ở nơi độc lập, việc kiểm khớp tệp chỉ cho thấy chúng nhất quán, không chứng minh thứ tự thời gian.

| Khóa | Cách chọn | h, phút | c, đồng mô phỏng/hẹn | Vai trò |
|---|---|---:|---:|---|
| R30 | Chọn thận trọng R | 30 | 14.000 | Hai điều kiện chính |
| candidate | Giữ lịch ứng viên của P07 | 30 | 14.000 | Mô tả |
| R0 | Chọn thận trọng R với c bằng 0 | 30 | 0 | Mô tả |
| R60 | Chọn thận trọng R | 60 | 14.000 | Mô tả |

## Cách đọc báo cáo

`summary.json` dùng lược đồ `p07-appointments/1`. Đơn vị quan sát là một ca. `score` và `utility` đo bằng đồng mô phỏng. Hủy hẹn và bắt đầu trễ được đếm riêng cho tập hẹn gốc chưa làm tại lúc chốt.

- `primary` có `policy, reference, confidence, df, critical, lower_utility, upper_bad, degenerate_utility, degenerate_bad, utility_ok, bad_ok, promising`. Chỉ cặp R30 với reference có kết luận chính. Cần cận dưới điểm tăng sau quy đổi dương **và** cận trên số hẹn bất lợi tăng không dương. Hai cận t một phía xấp xỉ được báo riêng. Nếu có cờ suy biến, cần đọc giới hạn trong [giao thức](PROTOCOL.md).
- Mỗi phần tử `policies` ghi `n, delay, fee, selected, selected_rate, multiple_best` cùng các nhóm dưới đây. `selected` và `selected_rate` đếm và chia theo cả bốn tên lịch. `multiple_best` là số ca nhiều lịch cùng tốt nhất theo R, để `null` cho lịch candidate cố định.
- `chosen` và `reference` có `totals, means` cho `score, utility, bad, cancelled, delayed`. `cohort` đếm hẹn gốc thuộc phạm vi so. `pooled_bad_rate` là tỷ lệ trên tổng số hẹn, còn `mean_bad_rate` là bình quân tỷ lệ trong `shifts_with_bookings` ca có hẹn. Tỷ lệ để `null` nếu mẫu số bằng 0. Mọi ca vẫn được giữ trong chênh lệch theo ca.
- `d_score, d_bad, d_utility` chứa `sum, mean, sd, min, max, min_seed, max_seed, wins, ties, losses`. Độ lệch chuẩn chia theo n−1 trước khi lấy căn. Nếu nhiều cực trị bằng nhau, lấy hạt đầu tiên theo thứ tự kế hoạch. Với `d_bad`, giảm mới là thắng. Hai trường `gain_but_more_bad` và `score_up_but_more_bad` đếm số ca có nhiều hẹn bất lợi hơn dù tăng lần lượt điểm sau quy đổi và điểm gốc.
- `resources.limits` đếm theo ca cho `p07, lp, mip` và hợp `any`. Các nhóm có thể giao nhau. `timing` trong mỗi bản ghi gồm `prepare_ns, solve_ns, choose_ns, plan_cpu_ns, plan_peak_bytes` khi chốt và `rebuild_ns, score_ns, audit_ns, grade_cpu_ns, grade_peak_bytes` khi chấm. `resources.stages_ns` cộng các trường nano giây. `cpu_ns` cộng hai trường CPU, `elapsed_ns` cộng sáu công đoạn thực hiện, `max_shift_ns` lấy ca có tổng sáu công đoạn lớn nhất. `process_peak_bytes` là đỉnh bộ nhớ tiến trình quan sát ở các mốc đó, có tính thư viện đã nạp. Chỉ số này không gán riêng cho từng thuật toán.
- Để đo cả đọc ghi và đóng gói, lưu dòng JSON cuối mỗi lần gọi CLI với `elapsed_s, cpu_s, peak_bytes`. Đồng hồ bắt đầu sau phân tích tham số. Các chỉ số thời gian và bộ nhớ phụ thuộc máy, không tái tạo được bằng cách chấm lại.

## Chạy nối tiếp và kiểm chứng

Dùng môi trường khóa của kho trên ổ cục bộ hỗ trợ SQLite và liên kết cứng. Đóng gói dùng liên kết cứng để tránh ghi đè tệp đích đã tồn tại. Đường dẫn NEW phải chưa tồn tại khi bắt đầu. Chỉ CLI nhận danh sách chuẩn 1.024 hạt qua tệp JSON UTF-8 tối đa 65.536 byte. Có thể đối chiếu H trên PowerShell bằng `(Get-FileHash -LiteralPath PLAN.json -Algorithm SHA256).Hash.ToLowerInvariant()`. Dùng đúng dấu đã công bố, kể cả khi dấu tính trên máy hiện tại không khớp và phải dừng điều tra.

| Trạng thái | Mã thoát | Thao tác tiếp |
|---|---:|---|
| planning | 3 | Lặp lệnh lập lịch với `--resume --plan-only` |
| sealed | 3 | Ghi nhận B ở nơi độc lập. Chỉ sau đó mới chấm bằng `--resume --seal B` |
| grading | 3 | Tiếp tục chấm với đúng B, không thay lịch |
| complete | 0 | Lưu dấu tệp và kiểm lại `trial.zip` bằng `verify` |
| verified | 0 | Có thể giao sổ cho bên kiểm chéo |

Tệp nội bộ `journal.sqlite` ghi theo từng giao dịch, chỉ thêm mới. Khóa tiến trình ngăn hai lần gọi cùng ghi. Khi nối, đối chiếu nguồn, môi trường, kế hoạch, các tổng kiểm và tính liên tiếp của tiền tố. Lỗi nghiệp vụ đã ghi khiến lô dừng để điều tra. Mất điện hoặc ngắt giữa chừng có thể cần tính lại đúng ca chưa ghi xong. Không gọi lại bộ giải cho ca đã lưu hoặc khi kiểm ZIP. Không chép sổ SQLite, tệp khóa hay phần dở vào bộ công bố. Khi có ZIP, lệnh duy nhất cần chạy tiếp là `verify`.

Ba dấu C, H, B bắt buộc gắn nguồn, kế hoạch và lựa chọn trước chấm. Các lệnh `run` khi hoàn tất và `verify` còn in `zip_sha256` cho toàn bộ byte tệp sau chấm. Nếu có dấu tệp từ bên công bố, thêm `--zip-sha256 Z` vào lệnh `verify` để đối chiếu cả dữ liệu đo và cấu trúc ZIP. Đây là các dấu kiểm toàn vẹn. Việc công bố đúng lúc và danh tính người công bố cần bằng chứng bên ngoài. Chương trình không kiểm được tính ngẫu nhiên của danh sách hay ngăn chủ máy tự đọc dữ liệu cục bộ. Bộ chạy không tổng hợp hoặc xuất điểm khi chưa ghi đủ lô.

`verify` dựng lại dữ liệu bằng nguồn đã khóa, kiểm từng lịch và từng khoản trong sổ qua `api.audit`, kiểm lựa chọn bằng xác suất của các lịch cố định rồi cộng lại cả CSV lẫn báo cáo. Phụ thuộc vào bộ sinh và mô hình xác suất chung. Bên kiểm chéo có thể viết phép cộng và phép kiểm riêng từ sổ. Không cần đòi bộ giải MIP tạo lại cùng lịch khi đồng hạng hoặc hết thời gian. Nếu máy khác dựng đầu vào lệch, lệnh dừng để điều tra.

## Kiểm thử phát triển

~~~powershell
python -B -X utf8 -m pytest research/appointment_trial -q -p no:cacheprovider
~~~

Đối chiếu 90 lựa chọn của ba quy tắc R trên 30 sổ absence cũ bằng lịch đã lưu, không giải lại. Riêng thử luồng chạy dùng hạt cũ 19701, 19706, 19723 để bao quát ba lựa chọn R30 khác nhau trong sổ phát triển. Bản thử nội bộ mang nhãn `p07-rehearsal/1` và để `primary=null`. Không có chế độ dùng danh sách ngắn ở CLI. Một lượt thử trên Windows với Python 3.10.7 cho ZIP khoảng 83 kB, tổng thời gian từng pha dưới một giây sau khi nạp thư viện. Đây chỉ là cỡ tệp và thời gian của ba ca cũ. Giới hạn xuất bản là **dưới 90.000.000 byte** cho cả ZIP. Chưa có ước lượng xác nhận nào trong tài liệu này.

Các phép thử còn kiểm thời điểm gọi bộ chọn và bộ chấm, thay dấu, đổi dữ liệu rồi băm lại, lỗi giữa lô, ngắt và nối, khóa đồng thời, số âm, đúng ngưỡng trễ, mẫu không phương sai và hai điều kiện sát biên. Tệp đầu vào đối chiếu phát triển gồm [lịch đã lưu](../shift_assignment/development/records.zip) và [bảng lựa chọn cũ](../../quality/appointment_cost/cases.json).
