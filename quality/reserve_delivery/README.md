# P04 · Kiểm và đóng gói một thí nghiệm đã chốt

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Công cụ tạo ZIP cục bộ sau khi lô xác nhận hoàn tất và các khâu thẩm định đã được điều phối chấp nhận. Nó không tải lên dịch vụ, không mở lịch hạt riêng hay tệp khóa, không chạy lại bộ giải. Cấu trúc theo `research/reserve_trial/SCHEMA.md` và `PROTOCOL.md`, phiên bản dữ liệu `RDL106/v1`.

**Phạm vi công bố cần cân nhắc.** Từng bản ghi và dòng CSV chứa hạt theo thiết kế. Người nhận có thể khôi phục dãy hạt từ gói. Chỉ dùng sau khi được phép chia sẻ cả lô thí nghiệm. Tệp kế hoạch gốc, tệp khóa nguồn, nhật ký đo, dấu giữ chỗ, sổ giao ca và công cụ kiểm đều nằm ngoài ZIP.

## Dùng từ gốc kho

Dùng môi trường Python của dự án đã cài phụ thuộc. Người giữ dấu cung cấp bốn chuỗi SHA-256 chữ thường, mỗi chuỗi đủ 64 ký tự. Giữ riêng các mốc trước khi mở ZIP.

| Biến | Nội dung băm |
|---|---|
| `$planHash` | Mảng hạt đúng thứ tự, JSON chuẩn có đúng một LF cuối |
| `$lockHash` | Toàn bộ byte tệp khóa đã giữ, gồm LF |
| `$tailHash` | JSON chuẩn của `body` cuối, **không** có LF |
| `$summaryHash` | Toàn bộ byte `summary.json`, gồm LF |

```powershell
$py = ".venv/Scripts/python.exe"
$proof = @(
    "--plan-sha256", $planHash,
    "--lock-sha256", $lockHash,
    "--tail-sha256", $tailHash,
    "--summary-sha256", $summaryHash
)
& $py -B -X utf8 -m quality.reserve_delivery build --folder $folder --out $zip @proof
if ($LASTEXITCODE -ne 0) { throw "Dừng giao nhận P04" }
& $py -B -X utf8 -m quality.reserve_delivery check --archive $zip @proof
```

`$folder` trỏ vào thư mục riêng chứa `manifest.json`, `records/`, `scores.csv` và `summary.json`. Chỉ dung nạp thêm tệp `.lease` gồm đúng một byte ASCII `1` theo bộ chạy. Không chấp nhận `HALT.json`, tệp tạm, thư mục phụ, nhật ký, khóa hoặc liên kết. Khi có lỗi phải giữ bằng chứng và chuyển điều phối xem xét. Không xóa dấu dừng hay loại một hạt để làm cho bộ kiểm qua.

`$zip` là đường dẫn mới có đuôi `.zip`, ở ngoài thư mục nguồn, thư mục cha đã tồn tại, hệ tệp hỗ trợ liên kết cứng. Dừng ghi bản gốc trước khi đóng gói. Lệnh `build` ghi tạm cùng ổ đích, mở lại và đối chiếu rồi mới tạo liên kết độc quyền ở tên cuối. Không ghi thay tệp cũ. Lệnh `check` chỉ đọc, không bung thành viên ra đĩa. Mã 0 nghĩa là gói khớp bốn dấu và quy ước kiểm. Mã khác 0 phải dừng. Kết quả thống kê có thể trượt một hoặc cả hai cổng mà gói vẫn hợp lệ.

Lưu `archive_sha256` của toàn ZIP và `delivery_sha256` của chỉ mục bên ngoài gói. Người nhận có thể đối chiếu thêm dấu ZIP do bên giao giữ, kể cả trước khi kiểm các thành viên.

```powershell
& $py -B -X utf8 -m quality.reserve_delivery check --archive $zip --archive-sha256 $archiveHash @proof
```

Các biến trên do người giữ bằng chứng gán. Tự lấy dấu kỳ vọng từ chính gói đang kiểm sẽ mất khả năng phát hiện thay thế đồng loạt.

## Nội dung được kiểm

1. [archive.py](archive.py) chỉ ghi đúng 1.004 tệp theo thứ tự `manifest.json`, 1.000 tệp `records/0001.json.gz` đến `records/1000.json.gz`, `scores.csv`, `summary.json`, rồi `DELIVERY.json`. Chỉ mục chứa độ dài và SHA-256 của từng tệp phía trước, tính trên byte lưu thực tế. Tại mỗi vị trí có thêm `previous` và `body_sha256`. Sổ phân lô riêng do điều phối giữ có thể so trực tiếp với `entries["records/NNNN.json.gz"]["body_sha256"]` ở từng mốc.
2. [records.py](records.py) kiểm `trial`, 1.000 hạt phân biệt đúng miền, cam kết đúng thứ tự và chuỗi nối từ SHA-256 của JSON chuẩn manifest không LF đến dấu đuôi đã giữ. Từng bản ghi có đúng 43 phương án, 15 giá mỗi phương án, hai dãy hiệu chỉnh ở bốn mức, quy tắc dừng và phá hòa, dấu lựa chọn, 15 bộ kết quả và 6 sổ kinh tế mỗi bộ. Kiểm lại đồng nhất lựa chọn, số hành động, trần danh nghĩa, phí, tổng vốn từ bốn vùng, mức thiếu và điểm. Đơn vị tiền là nghìn đồng cho 12 tháng.
3. [scores.py](scores.py) dựng lại đúng byte của cả 15.000 dòng điểm và tiêu đề. Tính lại các trung bình, chênh ghép cặp, xác suất, cực trị, vị trí bị cắt và hai cổng bằng [hàm toán đã có](../reserve_trial/gates.py). Mỗi danh mục chỉ góp một biến cố chính và một trung bình ba chênh lệch, không dùng số lượt chẩn đoán thay cỡ mẫu. Ngưỡng rủi ro là 38 biến cố cho **mỗi** phương pháp. Chỉ xét kinh tế khi đạt ngưỡng ở cả hai bên. Phương sai bằng 0 không được công nhận ưu thế. Kiểm số thực của thống kê với sai số tuyệt đối 10⁻⁹ hoặc tương đối 10⁻¹³. Dấu toàn tệp vẫn phải trùng từng byte, trạng thái và số đếm kiểm đúng kiểu. Sai số sổ tiền là 10⁻⁷.
4. Chỉ chấp nhận trường đã khai báo và giá trị chuỗi thuộc danh sách cho phép, kể cả môi trường chạy. Không có chỗ cho nhãn máy tùy ý, ghi chú, đường dẫn nguồn, tên tệp trong GZIP hay thành viên ZIP tự đặt. GZIP theo bộ ghi gốc, không metadata tùy chọn, tối đa 1.000.000 byte sau giải nén. ZIP lưu nguyên GZIP và bảng bằng `ZIP_STORED` với thời điểm cố định. Khi kiểm, dựng lại luồng ZIP chuẩn để băm, đối chiếu cả byte đầu, byte cuối, tên, thứ tự và metadata. Không đóng gói lại bằng trình nén khác.

## Thử nghiệm của riêng công cụ

```powershell
& $py -B -X utf8 -m pytest -q -p no:cacheprovider quality/reserve_delivery
```

Windows, CPython 3.10.7, một luồng. Đã kiểm biên dịch bảy tệp Python. **55 kiểm thử đạt** với [dữ liệu tự tạo](_fixture.py) và [các ca sai](test_delivery.py) trong thư mục tạm. Cả `build` lẫn `check` chạy riêng với lô giả đủ 1.000 vị trí đều trả 0 và cùng dấu ZIP. Các ca thu nhỏ chỉ thay kích thước bên trong pytest. CLI luôn yêu cầu đủ lô chuẩn. Đã thử lặp hạt có tính lại chuỗi dấu, tráo dòng, sai bảng tính lại, sai luật dừng, điểm không khớp sổ, dấu ngoài sai, tệp khóa lẫn vào nguồn, thông tin phụ ở header GZIP và byte nằm ngoài cấu trúc ZIP.

Đây là kiểm giao nhận nội bộ, chưa kiểm bất kỳ hạt hay kết quả xác nhận thực tế nào. Không xác thực chữ ký người phát hành, không chứng minh tính độc lập của nguồn sinh hạt, không tái tạo ma trận hay kiểm lại tối ưu từ dữ liệu tài khoản. Vẫn cần biên bản tái giải và thẩm định độc lập. Các giới hạn về chuỗi và tệp nhằm ngăn sao chép nhầm, không bảo đảm phát hiện thông tin cố ý mã hóa vào trường số. Tính tái lập từng byte áp dụng cho cùng đầu vào hoàn chỉnh và cùng quy cách ZIP chuẩn.
