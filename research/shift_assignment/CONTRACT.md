# P07 · Giao diện ca đang thực hiện

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Từ gốc kho, gọi `from research.shift_assignment.api import run, audit, export_csv`. `run(seed: int, scenario: str = "base", profile: str = "small") -> dict` trả đúng một bản ghi JSON. `audit(record) -> list[str]` trả danh sách lỗi, hợp lệ khi rỗng. `export_csv(record) -> str` trả CSV UTF-8 không BOM, kết thúc dòng LF, gồm tất cả phương pháp. Chỉ dùng hồ sơ tổng hợp. Mọi số tiền trong tệp là **đồng mô phỏng trên ca**, dấu chấm thập phân khi máy đọc. Giao diện có thể chia 1.000 và ghi rõ nghìn đồng. Thời điểm là phút từ đầu ca, số 0 hợp lệ, null là không có. Mã nhân viên và hồ sơ bắt đầu bằng 0.

## Đối tượng trả về

- `schema` bằng `shift-assignment/1`, `notice, seed, scenario, profile, n, unit, input_hash, decisions_hash, problem, decisions, methods, proof, diagnostics`. Mẫu viết tay kiểm riêng có profile `gold`, không phải lượt đánh giá.
- `problem` gồm `cut, horizon, extra, absent, change_fee, queue_fee, late_pct, jobs, staff, prior, locked`. Ca chính 360 phút, chốt ở 125. `extra` là phút trễ hệ thống dự kiến cho từng việc chưa bắt đầu, bằng 0 hoặc 5. `absent` là mảng mã nhân viên không được nhận việc tiếp. `jobs[i]` gồm `id, region, skill, minutes, due, value, previous, switch`. `previous` là người quản lý quan hệ trước khi xếp ca, có thể null. `staff[j]` gồm `region, skills`. `prior[j]` là danh sách mã việc hẹn người j theo thứ tự từ đầu ca. Mã không có lịch nằm trong hàng chờ. `locked` gồm từng `[id,staff,start,end]` đã bắt đầu trước mốc. `end=null` với việc đang làm. Người xin nghỉ vẫn làm nốt việc này.
- `decisions[k]` gồm `routes, queue, nominal, expected, ceiling, gap, status`. `routes[j]` chỉ liệt kê mã việc **chưa bắt đầu** sẽ giao cho j theo thứ tự. `queue` là mã việc chưa xếp khi sửa lịch. `nominal` là điểm phần còn lại nếu bắt đầu đúng kế hoạch và xử lý theo số phút dự kiến. `expected` là kỳ vọng phần còn lại làm tròn tới đồng theo mô hình độc lập. `ceiling` là cận trên **chỉ cho nominal**, `gap=ceiling−nominal`, `status` là BOUND_MET hoặc FEASIBLE, không chứng nhận điểm sau chấm. `proof` chứa giá nguyên cho bộ kiểm cận. `diagnostics` ghi trạng thái tính toán cho người vận hành, tách khỏi quyết định.
- Khóa phương pháp k cố định `baseline` giữ lịch rồi vá, `p07` phân lại bằng P07 gốc, `reference` tối ưu danh nghĩa có hạn và phí, `candidate` tìm kiếm theo phân phối thời lượng.
- `methods[k]` chấm **toàn ca**, gồm `score, gross, late_fee, owner_fee, change_fee, queue_fee, on_time, late, queued, guarded, moves, cancelled, retained, added, switches, wait_p50, wait_p95, peak_load_bp, minutes, overtime, violations, loads, items`. `on_time+late+queued=n`, `late` chỉ tính việc hoàn tất trễ, `guarded` là phần của queued đã được lên lịch nhưng không thể khởi công an toàn. `moves, cancelled, retained` đếm theo lịch hẹn ban đầu so với phục vụ thực. `added` đếm hồ sơ vốn không hẹn, nay được phục vụ. `switches` đếm phục vụ khác chủ quan hệ. `loads[j]` là số phút công thực hiện. `peak_load_bp` là phần vạn của ca gốc 360 phút, 10.000 là 100%. `minutes` là tổng phút công. `overtime` là số phút vượt cuối ca.
- `items` theo đúng mã hồ sơ. CSV có thêm `seed, scenario, profile, method` trước các cột sau.

| Trường mỗi hồ sơ | Nghĩa |
|---|---|
| id, region, skill, minutes, due, value | Mã, vùng, kỹ năng, phút gốc, hạn hoàn tất, giá trị nếu kịp |
| owner, booked, appointment, appointment_end | Chủ quan hệ, nhân viên đã hẹn, phút bắt đầu và kết thúc hẹn gốc |
| phase | done đã xong lúc chốt, active đang làm hoặc pending chưa bắt đầu |
| scheduled, start_planned, end_planned | Người và giờ dự kiến khi chốt lại. Việc đã khóa giữ giờ bắt đầu thật, việc dở dự kiến xong ở mốc an toàn muộn nhất |
| worker, start, end | Người và giờ thực sau chấm. Cả ba null nếu tồn |
| reason | done, active, kept, new, absence, transfer, no_skill, no_room, deferred hoặc guard |
| outcome, wait | on_time, late hoặc queued. Phút chờ từ đầu ca tới khi bắt đầu, tồn tính tới hết ca |
| gross, late_fee, owner_fee, change_fee, queue_fee, net | Tổng trước khấu trừ, bốn khoản trừ riêng, điểm sau trừ. Tổng net bằng score |

`absence` chỉ đổi sang người khác khi người cũ nghỉ. `transfer` là lựa chọn đổi người của quy tắc. `no_skill` là không còn người cùng vùng đủ kỹ năng được phép nhận. `no_room` là một mình việc này cũng không đủ phút theo điều kiện kế hoạch của bất kỳ người phù hợp nào. `deferred` là quy tắc không xếp trong số chỗ có thể dùng. `guard` là không đủ quỹ thời gian an toàn khi đến lượt. Tránh gán một nguyên nhân kinh doanh hay một giải thích tối ưu không chứng minh được.

## Dấu và lịch sử cải thiện

- `input_hash` của problem và `decisions_hash` của decisions dùng SHA-256 trên JSON UTF-8 chuẩn `market.encode`. Chúng không ký thay cho người chạy. Tên trường `status` trong mỗi quyết định do bộ kiểm cận xác định. `diagnostics.p07` là trạng thái bộ giải P07 theo mục tiêu cũ trên phần dư.
- `diagnostics.nominal` có số biến, số nút báo lại, trạng thái LP/MIP và nguồn phương án từng vùng. `diagnostics.screen` là quyết định ghép vùng theo kỳ vọng ngay trước tìm kiếm. `diagnostics.search.rounds` có các lượt theo vùng. Mỗi lượt lưu số thao tác đã xem và các cặp [người, thứ tự mới] của tối đa hai người thay đổi. Mảng thay đổi rỗng khi chưa tìm thấy bước tăng điểm.
- `proof` có `scale, prices, staff, independent, empty, ceiling`. Mỗi giá ở đơn vị 1/1.000 đồng. Chỉ có `prices` và `staff` đang nhân hệ số. Cận áp cho phần việc còn lại theo thời lượng danh nghĩa, không cộng điểm việc đang làm vào cận.
- `audit` kiểm thị trường, đầu vào, lịch, phí, thời gian, trạng thái cận và từng bước cải thiện. Công thức tính điểm và bộ kiểm cận dùng đường mã riêng. Việc lưu phiên bản, tên bộ giải, số nút và thời gian không chứng minh lịch sử chạy của thư viện. Gói dữ liệu chỉ hỗ trợ dữ liệu giả lập do mô-đun sinh. Không gửi thông tin thật.
