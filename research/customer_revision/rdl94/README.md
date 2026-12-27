# RDL-94 · Hậu kiểm bốn tổng dòng tiền P11

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Cập nhật sau tích hợp** · [Bộ phản biện](../../../quality/customer_revision_review/checks.py) đã chuyển sang nhập RDL-94 và xác nhận cả hai khóa. Ghi chú về việc chưa tích hợp ở dưới phản ánh thời điểm tác giả bàn giao trước vòng kiểm lại.

## Cách dùng

[Bản sửa](merchant.py) nhận nguyên hồ sơ RDL-77. Điểm vào cho người kiểm tra là

```python
from research.customer_revision.rdl94 import merchant

record = merchant.run(5801)
assert merchant.audit(record) == []
record["worlds"]["stable"]["methods"]["none"]["gross"] = 5e-7
assert merchant.audit(record) == ["stable.none.gross"]
```

Đây là phiên bản bộ kiểm riêng. [Khóa RDL-77](../SOURCE_LOCK.json) bao gồm cả mô đun kiểm cũ và mọi tệp Python ở cấp cha. [Khóa RDL-94](SOURCE_LOCK.json) ghim thêm mã mới và hai tệp hồi cứu, đối chiếu SHA-256 sau chuẩn hóa CRLF thành LF. Không thay phiên bản, băm quyết định hay dữ liệu của hồ sơ. Không đổi bất cứ liên kết nhập mô đun nào trong tiến trình của người dùng.

**Giới hạn tích hợp.** Lệnh cũ và [kiểm chéo RDL-87](../../../quality/customer_revision_review/checks.py) vẫn nhập `research.customer_revision.merchant`. Chạy trực tiếp bộ đó vẫn tái hiện lỗi cũ. Để nghiệm thu phiên bản mới, reviewer cần nhắm đến mô đun ở ví dụ trên và đối chiếu cả khóa mới. Không đánh dấu đạt thay cho reviewer.

## Nguyên nhân và cách đối chiếu

Ở hạt 5801, nhánh stable, phương án none, cả bốn tổng bằng 0. [Bộ kiểm cũ](../verify.py) yêu cầu các dòng tiền từng ngày khớp tuyệt đối. Với các tổng được lưu dưới dạng số thực, nó thừa hưởng dung sai tuyệt đối 10⁻⁶ nghìn đồng. Tăng riêng từng tổng lên 5 × 10⁻⁷ nghìn vẫn lọt qua. Bốn ca của [RDL-87](../../../quality/customer_revision_review/test_revision_edges.py) đều tái hiện trên Windows 3.10.7 và 3.13.17, với 7 đạt, 4 trượt, mã thoát 1 ở mỗi lần chạy tệp kiểm biên gốc.

RDL-94 giữ mọi điều kiện của RDL-77. Sau đó, với từng thế giới và cả chín phương án kể cả cận biết trước, bộ kiểm đọc lựa chọn đã kiểm chứng, dựng lại các ngày hộ hoạt động thêm so với phương án không hỗ trợ. Dùng mặt nạ đó để cộng trực tiếp các dòng nguyên của hộ trong [mô hình hậu kiểm](../../merchant/audit.py). Không gọi bộ lập kế hoạch hay bộ chấm sinh hồ sơ khi kiểm.

| Tổng | Dòng ngày phải cộng | Giá trị phải khớp từ các hộ hoạt động thêm |
|---|---|---|
| `sales` | `sales` | Tiền bán hàng |
| `internal` | `internal` | Tiền luân chuyển nội bộ |
| `returned` | `returns` | Tiền rút vòng được hoàn |
| `gross` | `credits` | Tổng ba khoản trên |

Khoản rút ngày t trả về ngày t + 1. Không có rút vòng ở ngày cuối và không có dư vòng từ trước cửa sổ, nên cộng khoản rút cho đúng tổng hoàn. Ngày nhận vẫn do bộ kiểm cũ đối chiếu riêng. Cách tính này dựa vào giả thiết cửa sổ khép kín của P11, cần đổi nếu có khoản treo.

Mỗi tổng và mỗi phần tử ngày phải là số hữu hạn, không âm, bằng bội của 50 nghìn đồng. Loại giá trị logic, chuỗi và phần lẻ trước khi chuyển sang số nguyên. So bằng tuyệt đối với cả tổng sổ ngày và số dựng lại theo hộ. Tổng theo ngày dùng số nguyên Python. Mảng tiền theo hộ của bộ sinh dùng int64. Không làm tròn để cứu hồ sơ sai. Dung sai cho lãi và số dư vẫn là 10⁻⁶ nghìn đồng. Phép kiểm áp dụng trên số đã giải mã JSON, không phân biệt hai chuỗi số đã quy về cùng một số thực trong bộ nhớ.

[Kiểm thử bổ sung](test_rdl94_flows.py) so cùng một bản giả trên cả hai bộ kiểm, thay số dương bằng số thực kế tiếp, sửa đồng thời ngày và tổng thêm một bội tiền, đảo ngày không đổi tổng, xóa trường và thay kiểu. Kiểm riêng hai cách đối chiếu để chắc chắn mỗi cách có thể bác sai lệch. Thử cả hai phía ngưỡng dung sai của lãi.

## Lệnh chạy lại từ thư mục gốc trên Windows

```powershell
$env:OMP_NUM_THREADS = $env:OPENBLAS_NUM_THREADS = $env:MKL_NUM_THREADS = $env:NUMEXPR_NUM_THREADS = "1"
$start = "import sys,runpy; sys.path[:0]=['.','src']; "
foreach ($exe in (".venv/Scripts/python.exe", ".cache/Win Desk 00/.local/win313/python.exe")) {
    & $exe -B -X utf8 -c ($start + "import pytest; sys.exit(pytest.main(['-p','no:cacheprovider','-q','research/customer_revision']))")
    if ($LASTEXITCODE) { throw "pytest" }
    foreach ($phase in ("development","reused")) {
        & $exe -B -X utf8 -c ($start + "runpy.run_module('research.customer_revision.rdl94',run_name='__main__',alter_sys=True)") $phase
        if ($LASTEXITCODE) { throw $phase }
    }
}
```

Với môi trường có sẵn thư mục gốc trong đường dẫn nhập mô đun, có thể chạy trực tiếp `python -B -X utf8 -m research.customer_revision.rdl94 development` rồi thay `development` bằng `reused`. Lệnh chỉ đọc. Đối chiếu khóa trước và sau, kiểm thứ tự hạt, dấu lựa chọn của hai phương án trước và sau sửa ghép ngày, lượng đã lọc, từng trường đã lưu theo hạt, thế giới, phương pháp và thống kê hiệu bình quân. Dung sai tuyệt đối so chỉ tiêu thực với tệp hồi cứu là 10⁻⁷. Bốn tổng chỉ có trong sổ được dựng lại nên kiểm trực tiếp theo bảng trên và tạo dấu riêng cho toàn lô.

## Biên bản hậu kiểm Windows

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Chạy tuần tự một luồng. Thời gian tính theo giây cho pytest và riêng hàm `verify` của mỗi lô. Tất cả lượt dưới đây trả mã 0. Mã kiểm mới chỉ phát lại P11. P05 giữ nguyên.

| Python | Kiểm thử tác giả gồm 13 cũ và 10 mới | Phát triển | Dùng lại |
|---|---:|---:|---:|
| 3.10.7 | 23 đạt trong 15,68 | 9,89 | 84,76 |
| 3.13.17 | 23 đạt trong 14,32 | 10,44 | 85,91 |

| Lô | Hạt | Sổ | Tổng đúng | Hiệu bình quân, nghìn đồng | Thắng / hòa / thua |
|---|---:|---:|---:|---:|---:|
| Phát triển | 12 | 324 | 1.296 | −289,598115 | 2 / 0 / 10 |
| Dùng lại | 100 | 2.700 | 10.800 | −289,598174 | 19 / 0 / 81 |

Mỗi bản Python kiểm đúng 3.024 sổ của phương án sau sửa ghép, tương ứng 12.096 tổng. Không cộng hai lượt chạy thành hai mẫu. Mỗi hiệu là candidate trừ reference, bình quân đều ba thế giới trên cùng hạt. Hiệu vẫn âm ở cả hai lô, trùng kết quả RDL-77. Khoảng mô tả 95% trên lô dùng lại là [−359,97, −219,23] nghìn đồng. Không có mẫu xác nhận mới. Linux và nghiệm thu chéo do nhóm điều phối thực hiện riêng.

Dấu SHA-256 khớp giữa hai bản Python. Dấu tổng lấy theo thứ tự hạt, thế giới và phương pháp, nối các mảng JSON chuẩn của mã hạt, tên thế giới, tên phương pháp và bốn tổng nguyên theo thứ tự gross, sales, internal, returned.

| Đối tượng | SHA-256 |
|---|---|
| Khóa nguồn RDL-94, chuẩn LF | `89588b7532f00923ee071421614cc757788fbf128724de4ebd9b3776f595cbb0` |
| Tổng lô phát triển | `5050da47b8cc32d024fcdafc56abed5353e9f30e07ce9815891af2070fa23fc1` |
| Tổng lô dùng lại | `f6a5c6d50d23c56bb48eea77dafd6440251bffb00d514c50e588225d436b179b` |
