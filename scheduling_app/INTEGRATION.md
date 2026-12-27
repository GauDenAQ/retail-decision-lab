# Dữ liệu cho ứng dụng

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Phiên bản giao diện `dispatch-case-1`. Chỉ nhận công thức dựng đề giả lập từ [danh sách thông số](README.md). Có thể nhúng ba mẫu [combined](examples/combined/summary.json), [exchange](examples/exchange/summary.json) và [open](examples/open/summary.json) vào giao diện tĩnh. Mỗi mẫu đã có báo cáo và hồ sơ số nguyên đi kèm trong cùng thư mục.

## Python

```python
from scheduling_app import run, verify, markdown

record = run(seed=13601, profile="smoke", scenario="combined",
             budget_pct=None, capacity_pct=100, seconds=5)
summary = verify(record)
report = markdown(summary)
print(summary["decision"])
```

- `run(...)` trả một đối tượng Python tuần tự hóa được thành JSON, không ghi tệp. Chỉ định một công việc tại một thời điểm trong mỗi tiến trình. Trình chạy cấu hình các thư viện tính toán một luồng. CLI cũng ghim tiến trình sinh đề vào một CPU logic nếu hệ điều hành hỗ trợ.
- `verify(record, rebuild=False)` trả bản tóm tắt sau khi kiểm. Chế độ mặc định không cần thư viện số. Đặt `rebuild=True` để đối chiếu nguồn đã sinh, các lịch v0 và v3, kể cả hồ sơ của v3, với lần tạo lại. Không dùng thời gian chạy hoặc nhãn của bộ giải để suy ra tối ưu và không yêu cầu tìm dự phòng có giới hạn thời gian cho cùng lịch một lần nữa.
- `markdown(summary)` nhận đúng phản hồi của `verify`. Không chuyển JSON chưa kiểm trực tiếp vào hàm định dạng.
- Ngoại lệ `BadConfig` báo sai thông số, `InvalidReport` báo không thể xác minh và `Unavailable` báo không tạo được đề hoặc lịch bắt buộc. Với kết quả hợp lệ, vẫn đọc `exit_code` để hiện cảnh báo 3 hoặc 7. Không suy đoán trạng thái từ việc có tệp.

## Luồng gợi ý cho website

Chạy ứng dụng phía máy chủ trong tiến trình riêng, chỉ cho phép các thông số đã nêu và một thư mục đích mới do máy chủ quản lý. Chạy `verify --bundle` trước khi lấy `summary.json` cho giao diện. Có thể dùng riêng các mẫu tĩnh đã kiểm nếu không có máy chủ. Không cần gửi `result.json` cho trình duyệt.

Giữ hiển thị `disclaimer` và `unit`. Nội dung chính là `decision.score`, `decision.upper`, `decision.gap` và `decision.method`. Với khoảng cách dương ghi rõ chưa khép cận. Hiện cảnh báo riêng khi còn bước bị ngắt, kể cả nếu một bộ khác đã khép được cận. Dùng `methods` làm bảng so sánh. Khi thay bất kỳ thông số nào, lấy một kết quả mới rồi thay đồng thời toàn bộ bảng. Không cộng điểm giữa các cấu hình.

| Khóa trong `summary.json` | Kiểu và ý nghĩa |
|---|---|
| `version`, `disclaimer`, `unit` | Chuỗi định danh, cảnh báo và đơn vị |
| `recipe` | `seed`, `profile`, `scenario`, `budget_pct` thực dùng, `capacity_pct`, `seconds` |
| `context` | `n`, `offers`, `staff`, danh sách `absent`, số khách `blocked`, `base_budget`, `budget`, `base_capacity`, `capacity`, `prior_contacts`, `prior_score`. Điểm lịch cũ là null nếu không có lịch trước |
| `methods` | Ba khóa `v0`, `v3`, `screen`. Mỗi khóa là một sổ theo mô tả bên dưới |
| `decision` | `method`, `tied`, `score`, `upper`, `gap`, `bound_sources`, `improvement`, `affected` và `edits` |
| `signals` | `v3` có thể là `complete`, `timeout`, `degraded`. `screen` có thể là `screened`, `searched`, `disabled`, `timeout`. Đây là nhật ký thực thi |
| `degraded`, `exit_code` | Có sự cố ở bước phụ v3 hay không và số trạng thái đầu ra |
| `problem_sha256` | Dấu nhận diện đề sau biến động. Giữ dạng chuỗi |

Trong sổ của từng cách, `score = gross − penalty`. `price_upper` là cận giá theo hợp đồng, `upper` là cận riêng đã kiểm, `gap = upper − score`. `gap_to_shared_upper` so với cận chung. `reserve` đo khoản giữ chỗ, `contacts` là số khách, `usage` là ba lượt kênh theo thứ tự gọi, tin nhắn, ứng dụng. `minutes` là tổng phút gọi và `worker_minutes` theo chỉ số nhân viên. Các số trong bản tóm tắt là số nguyên nhỏ, có thể dùng trực tiếp với JavaScript.

`context.blocked` đếm mã bị chặn trên toàn bộ dân số, không cần có trong lịch cũ. `withdrawn` chỉ đếm phần giao với lịch cũ. Không suy ra lịch sử đồng ý liên hệ từ hai số này.

`changes` đối chiếu lịch cũ của đề với lịch vừa lập, gồm `kept`, `added`, `dropped`, `changed`, `moved` và `withdrawn`. `delta_vs_v0`, `changed_vs_v0` và `decision.edits` đối chiếu v0 ở **cùng đề hiện tại**. Một phần tử thay đổi có `client`, `before` và `after`. Mỗi hành động chứa `offer`, `product`, `channel` và `worker`. Hành động null là không liên hệ, người null là kênh số. Chỉ số bắt đầu từ 0. Phần thay đổi của lịch ưu tiên không phải số lần chỉnh ít nhất có thể có.

## Hồ sơ đầy đủ

`result.json` chứa `payload`, dấu SHA-256 của payload JSON chuẩn hóa, `summary`, `version` và `disclaimer`. Đề trước thay đổi nằm ở `payload.source`, lịch trước thay đổi ở `initial`, lịch mới tại `v0` và `v3` cùng chứng cứ `v3_evidence` và `screen_evidence`. Với cách thứ ba, dùng `screen_evidence.proposal` nếu khác null, còn lại dùng v0. Không chuyển qua lại hồ sơ này bằng bộ đọc số thực vì số nguyên trong chứng thư có thể lớn hơn ngưỡng an toàn của JavaScript.

Các dấu chỉ là kiểm tra nhất quán. Một người có thể sửa đồng bộ cả đề và dấu. `verify` kiểm bài toán trong hồ sơ và các phép toán trên đó. `--rebuild` mới đối chiếu bộ sinh gốc, không chứng thực lịch sử đồng hồ. Tín hiệu thời gian do lần chạy tự khai báo. Nếu tệp thiếu, bị sửa hoặc không rõ nguồn, không thay bằng dữ liệu được tạo tự động. Đầu vào CLI là tệp JSON UTF-8 tối đa 16 MiB, không có khóa trùng, số thực, NaN hoặc Infinity.
