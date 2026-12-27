# Sổ quyết định cục bộ

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

[Sổ SQLite](ledger.py) phục vụ Bàn điều phối một người trên một máy. Phần chạy chỉ dùng thư viện chuẩn Python 3.10 trở lên. Mỗi ca chứa một bản JSON đã lập trước. Sổ không chạy bộ giải hay gửi giao dịch.

## Dùng trong ứng dụng

Mở `Ledger(path)` với đường dẫn tệp riêng trên đĩa cục bộ. Lớp tạo thư mục cha nếu thiếu. Ví dụ này dùng thư mục tạm, tự đóng sau khi kiểm.

```python
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

from desk.ledger import Ledger

with TemporaryDirectory() as folder:
    file = Path(folder) / "desk.sqlite3"
    ledger = Ledger(file)
    initial, submit = uuid4().hex, uuid4().hex
    payload = {"book": {"demo": True}, "record": {"scenario": "synthetic"}}
    case = ledger.create(initial, payload)
    decision = ledger.decide(submit, case["id"], case["version"], "protect")

    reopened = Ledger(file)
    assert reopened.decide(submit, case["id"], 1, "protect") == decision
    assert reopened.create(initial, payload) == decision
    assert reopened.get(case["id"]) == decision
    assert reopened.verify() == 1
    assert "payload" not in reopened.history()[0]
```

Khóa yêu cầu và mã ca gồm đúng 32 ký tự `0–9`, `a–f`. Sinh khóa mới cho từng ý định tạo hoặc chốt. Nếu mất phản hồi, gửi lại chính khóa và tham số cũ, kể cả phiên bản **1** ở lệnh chốt. Lặp một yêu cầu đã thành công trả về trạng thái **hiện tại** của ca. Hai loại thao tác dùng chung không gian khóa. Khóa chưa ghi thành công không bị giữ lại.

| Hàm | Kết quả |
|---|---|
| `create(key, payload)` | Tạo phiên bản 1. `choice` và `decided` đều là `None`. |
| `decide(key, case_id, version, choice)` | Chỉ cho chuyển một lần từ 1 lên 2. Chọn lịch `protect`, `value`, `incremental`, `density`, `rebuild`, `candidate` hoặc ghi nhận tạm dừng bằng `hold_consent`, `hold_load`, `hold_cost`, `hold_model`. |
| `get(case_id)` | Như hai lệnh trên, trả bản tách biệt gồm `id`, `version`, `created`, `decided`, `choice`, `payload`. |
| `history()` | Trả tối đa 30 ca mới tạo gần nhất, mới trước, bỏ `payload`. Chốt một ca cũ không đẩy nó lên đầu. |
| `verify()` | Kiểm toàn bộ và trả số **ca**. Một ca đã chốt đóng góp hai sự kiện. |

Các thời điểm dùng UTC dạng ISO 8601 với sáu chữ số thập phân và hậu tố `+00:00`. Khi đồng hồ bằng nhau, thứ tự giao dịch quyết định thứ tự sự kiện. Nếu đồng hồ chạy lùi, sổ từ chối ghi cho tới khi giờ hợp lệ.

Đầu vào `payload` là một `dict` JSON khép kín, khóa chuỗi, danh sách `list`, số hữu hạn, chuỗi UTF-8, boolean hoặc `None`. Sổ dùng JSON gọn sắp khóa để so lặp. Thứ tự các khóa đối tượng không quan trọng. Đổi thứ tự danh sách, đổi số nguyên 1 thành 1.0 hoặc `True` đều thay đổi yêu cầu. Ứng dụng cần dùng lại cùng bản dữ liệu khi gửi lại.

**Phân quyền xem thuộc lớp ứng dụng.** `get`, `create`, `decide` trả trọn hồ sơ kể cả nhãn ẩn. Trước khi chốt, giao diện chỉ nên nhận các trường đã được phép hiển thị. Tệp SQLite lưu rõ nội dung và không có tài khoản hay phân quyền riêng. Chỉ dùng dữ liệu giả lập.

## Xử lý lỗi và kiểm lại

- `Conflict` khi khóa đã gắn với tham số hoặc thao tác khác, phiên bản số nguyên đã cũ hoặc ca đã chốt. Đọc lại trạng thái, không tự đổi khóa để chốt lần nữa.
- `Missing` khi mã đúng dạng nhưng không có ca. Nếu khóa yêu cầu đã dùng sai mục đích, ưu tiên báo `Conflict`.
- `Integrity` khi phát hiện sổ hỏng, thời điểm lùi hoặc không thể đọc/ghi an toàn. Dừng ghi để kiểm tra đồng hồ, tệp, dung lượng và khả năng truy cập. Giữ bản hiện có để đối soát.
- Cả ba lớp trên kế thừa `ValueError`. Lỗi định dạng đầu vào cũng có thể là `ValueError` thông thường. Bắt các lớp cụ thể trước.

Mỗi thao tác dùng kết nối riêng và một giao dịch. Thao tác ghi dùng `BEGIN IMMEDIATE`, chờ khóa tối đa 30 giây theo cơ chế chờ của SQLite và dùng `synchronous=FULL`. Kiểm khóa, kiểm phiên bản, thêm tài liệu khi tạo, nối sự kiện và cập nhật dấu cuối nằm trong cùng giao dịch. Kết nối đóng khi rời hàm. Nếu lỗi trước khi cam kết, phần ghi dở được hoàn tác.

Mọi lần truy cập kiểm lược đồ, mã ca, khóa yêu cầu, chuỗi thời gian, quan hệ tài liệu–sự kiện và chuyển trạng thái. Mỗi sự kiện giữ SHA-256 của tài liệu, dấu sự kiện trước và dấu của bản thân. Một dòng riêng lưu số sự kiện và dấu cuối để phát hiện mất đoạn cuối. Các lệnh trả hồ sơ còn đọc và kiểm dấu của chính nội dung đó. `history()` chỉ kiểm siêu dữ liệu. Để kiểm từng nội dung, gọi `verify()`. Hàm chạy thêm `PRAGMA quick_check`, đọc từng hồ sơ, so dấu và kiểm JSON ở dạng chuẩn. Chi phí tăng theo tổng số sự kiện và tổng dung lượng hồ sơ.

**Giới hạn.** Đây là đối soát nội bộ. Người có quyền viết lại toàn bộ tệp có thể tạo lại cả chuỗi và dấu cuối. Sổ không chứng minh danh tính người bấm, không xác thực nguồn thời gian, không tự phát hiện phục hồi nguyên một bản cũ. Nếu tệp không tồn tại hoặc rỗng khi khởi tạo, sổ coi đó là sổ mới. Cần lưu riêng bằng chứng ngoài tệp nếu muốn phát hiện thay toàn bộ sổ. Bộ kiểm nội dung nghiệp vụ ở lớp điều phối vẫn cần chạy độc lập.

## Kiểm thử đã thực hiện

Chạy từ thư mục gốc bằng PowerShell.

```powershell
.venv/Scripts/python.exe -B -m pytest -p no:cacheprovider -q desk/test_ledger.py --durations=5
```

[69 kiểm thử](test_ledger.py) đạt trên Windows với Python 3.10.7 và SQLite 3.37.2. Các ca gồm hai yêu cầu chốt khác nhau, gửi lại sau khi mở lại, sửa đối tượng đã trả, đọc khi giao dịch chưa cam kết, gián đoạn giả lập, chỉnh hồ sơ, xóa sự kiện, đổi thời gian và tạo lại dấu cho một chuyển trạng thái sai. Kiểm tranh chấp từng phát hiện lỗi xử lý đường dẫn Windows khi nhiều luồng mở cùng tệp mới. Sau sửa, chạy riêng 30 lần, mỗi lần tám luồng cùng tạo rồi tám luồng cùng chốt bằng khóa lặp. Cả 30 lần đều còn một ca và hai sự kiện. Chưa thử mất điện thật hoặc nhiều máy cùng ghi.

Đo riêng trung vị năm lượt trên năm tệp tạm mới cho mỗi cỡ. Mỗi tệp có một ca. Số liệu tính bằng mili giây, gồm đọc và dựng lại đối tượng trả về, không gồm giải bài hay hiển thị.

| Dòng giả lập | Byte JSON | Tạo | Chốt | Đọc | Lịch sử | Kiểm toàn sổ |
|---:|---:|---:|---:|---:|---:|---:|
| 15.000 | 990.343 | 45,06 | 12,56 | 11,94 | 0,54 | 28,24 |
| 120.000 | 8.117.843 | 384,54 | 99,52 | 97,43 | 0,62 | 227,38 |

Hồ sơ đo dùng `book.rows` gồm các dòng có mã `i`, giá trị `i/10`, kênh `i%3`, cờ hợp lệ cho mã lẻ và vùng `i%4`. Trường `record.scenario` là `synthetic`. Phép đo tuần tự tại một thời điểm trên một máy, không cam kết tốc độ cho sổ lớn hoặc tải đồng thời.
