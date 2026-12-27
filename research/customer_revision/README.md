# RDL-77 · Sửa cách đếm liên hệ và ghép tiền theo ngày

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Dùng [bộ kiểm tổng tiền RDL-94](rdl94/README.md) cho kết quả P11. [Bốn ca hồi quy](../../quality/customer_revision_review/test_revision_edges.py) minh họa vì sao không thể chỉ dùng dung sai số thực ở một tổng phải bằng số nguyên.

**Hậu kiểm P11.** Khi kiểm hồ sơ hãy dùng `from research.customer_revision.rdl94 import merchant` và gọi `merchant.audit(record)`. [Bản sửa RDL-94](rdl94/README.md) bổ sung đối chiếu chính xác bốn tổng dòng tiền nguyên. Bộ kiểm RDL-77 đã khóa bên dưới đối chiếu chính xác từng ngày nhưng vẫn cho phép sai số ở bốn tổng, như [phản ví dụ RDL-87](../../quality/customer_revision_review/README.md). Các lệnh cũ vẫn dành cho việc tái hiện RDL-77.

**Đo hồi cứu sau khi biết kết quả cũ.** [Giao thức](PROTOCOL.md) chốt cách sửa trước khi đo lại. Mỗi bài dùng riêng [12 hạt phát triển](development.json) và [100 hạt đã xem](reused.json). Không có hạt xác nhận mới. Các con số không dùng để ra quyết định với người thật.

## Bản sửa

- **Journey.** [Mô đun kế thừa](journey.py) giữ nguyên chính sách và điểm ở cả bốn thế giới. Với candidate, số liên hệ mới là số mã có ở phiên hai nhưng chưa đặt trước. Khi danh sách đặt rỗng vẫn phải đếm. Đổi kênh cùng mã không làm tăng chỉ số. Ở hạt phát triển 6101 với 9 hồ sơ và quỹ (0,3), hồ sơ 6 nhận một tin tại bước 0, `reallocated` đã sửa từ 0 thành 1. Khi kiểm, xác nhận hiệu hai tập rồi mới chuyển về quy ước cũ cho bộ kiểm gốc đối soát các trường còn lại.
- **Merchant.** [Lớp lập kế hoạch](merchant.py) giữ nguyên ghi có ngày t. Chỉ khi ngày t−1 không hoạt động thì đặt cả hai ô ghi nợ dùng để ghép về 0. Giữ nguyên cờ có đối soát, mẫu số mùa vụ, ngân sách, phí và lịch sử các kênh khác. Áp dụng cho cả reference, candidate, covered và greedy. Hộ hôm nay không hoạt động vẫn có thể nhận lại khoản từ hôm qua. Cờ hoạt động ở đây đã biết trong lịch sử trước ngày chốt.
- **Kiểm chứng.** [Bộ kiểm](verify.py) dựng độc lập chỉ số ngày có thể ghép, dùng nhánh định giá và tái dựng sổ của [kiểm toán Merchant gốc](../merchant/audit.py). Kiểm riêng lựa chọn tại từng tiền tố, cả cận biết trước. Đếm ngày nguyên và các dòng tiền giả lập nguyên phải khớp chính xác. Dung sai 10⁻⁶ nghìn dành cho số dư, tiền giải phóng và lãi tính bằng số thực. Kiểm quyết định dùng 10⁻⁹ nghìn.

**Vì sao cần hai dung sai?** Với một hộ và quỹ một đơn vị, lợi ích ròng của QR 15 ngày bằng 5 × 10⁻⁷ nghìn, các lựa chọn khác bằng 0. Bỏ qua hộ gần như không làm thay đổi tổng lãi, nhưng trái quy tắc chọn. Bộ kiểm mới bác phương án bỏ qua. Nó cũng bác 0,0000005 ngày bán hàng ở phương án không hỗ trợ.

Gọi B là quỹ, cᵢ là chi phí đã chọn cho hộ i. Tại tiền tố kết thúc ở i, quỹ cần kiểm là B trừ tổng cⱼ của các hộ j sau i. Mỗi phương án hợp lệ cộng một mức lợi ích vào giá trị tiền tố trước với quỹ đã trừ chi phí. Khởi đầu bằng quyền bỏ, thay lựa chọn theo thứ tự mã chỉ khi tăng hơn dung sai. So trực tiếp mã được chọn ở mức quỹ cần kiểm. Truy ngược từ hộ cuối suy ra toàn bộ chuỗi phải khớp quy tắc của bộ chọn. Bộ kiểm chỉ cần giữ một hàng giá trị và bảng so sánh của hộ hiện tại. Dung sai cục bộ không phải cận sai số toàn cục trên số thực.

## Kết quả

**Journey.** Cả 448 bản ghi chuẩn giữ nguyên mọi quyết định và chỉ tiêu. Hiệu candidate trừ rolling trong base vẫn là −0,0833 lượt ở 12 hạt và +0,09 lượt ở 100 hạt, trên mỗi lô 180 hồ sơ trong 7 ngày. Khoảng t mô tả ở tập sau từ −0,072 tới +0,252. Ca sửa có tác động ở quỹ nhỏ là bài biên riêng.

**Merchant.** Hai phiên bản lập kế hoạch trên cùng lịch sử trước khi mở một bộ dòng tiền tương lai. Mỗi kế hoạch chấm trong ba thế giới. Chỉ perfect có quyền biết trước để tạo cận. Cả hai đều dùng quỹ 2.880 nghìn, 320 hộ và 90 ngày. Lọc bỏ 2.117 ô hộ-ngày ghép sai trong tập phát triển, 18.162 ô trong tập dùng lại. Tổng giá trị loại khỏi số ghép ở tập sau là 40.837.750 nghìn, vẫn giữ nguyên tiền ghi có. Đây là dòng lịch sử, không cộng vào lãi.

Bảng sau tính **lãi candidate trừ lãi reference**, đơn vị nghìn đồng mỗi danh mục. Cột cuối đếm số hạt của hiệu sau sửa. Mỗi hạt ở dòng bình quân có một trọng số bằng nhau cho mỗi thế giới.

| Tập và tình huống | Trước | Sau | Thay đổi hiệu | Thắng / hòa / thua |
|---|---:|---:|---:|---:|
| Phát triển, bình quân | −256,69 | −289,60 | −32,91 | 2 / 0 / 10 |
| Dùng lại, stable | +1.618,46 | +1.598,98 | −19,48 | 100 / 0 / 0 |
| Dùng lại, cycling | +1.323,43 | +1.306,58 | −16,84 | 100 / 0 / 0 |
| Dùng lại, switch | −3.787,44 | −3.774,36 | +13,08 | 0 / 0 / 100 |
| Dùng lại, bình quân | −281,85 | −289,60 | −7,75 | 19 / 0 / 81 |

Hai trung bình sau sửa cùng làm tròn thành −289,60. Giá trị chưa làm tròn ở hai tập là −289,598115 và −289,598174. Khoảng t 95% mô tả hiệu sau sửa trên 100 hạt từ −359,97 đến −219,23. Riêng **thay đổi hiệu** có khoảng từ −27,71 đến +12,22, tăng ở 49 hạt và giảm ở 51 hạt. Chưa thể nói bộ lọc làm thay đổi chắc chắn lợi thế tương đối.

| Cách chọn trên 100 hạt, bình quân ba thế giới | Lãi trước | Lãi sau | Tăng trung bình | Hộ đổi mã gói mỗi hạt | Tăng / hòa / giảm |
|---|---:|---:|---:|---:|---:|
| reference | 7.749,65 | 7.782,98 | +33,33 | 4,58 | 64 / 7 / 29 |
| candidate | 7.467,80 | 7.493,38 | +25,58 | 7,91 | 67 / 0 / 33 |
| covered | 7.328,30 | 7.349,32 | +21,02 | 7,52 | 59 / 0 / 41 |
| greedy | 5.652,98 | 5.651,65 | −1,33 | 5,24 | 49 / 1 / 50 |

Reference cũng hưởng lợi từ lọc ngày. Nếu chỉ sửa candidate sẽ bỏ qua mức tăng của đối chứng. Riêng stable, tỷ lệ cấp nhầm trên số hộ được chọn của candidate từ 4,035% về 3,832%, reference từ 25,893% về 25,335%. Lợi ích không đồng đều. Ví dụ ở hạt 727706586103, lãi bình quân của candidate giảm 167,54 nghìn sau sửa. Trong switch, tiền từng quay lại chuyển thành doanh thu thật. Dự báo từ quá khứ bỏ lỡ cơ hội mới. Bộ lọc cũng không loại được giao dịch vô tình trùng dấu vết vào ngày có hoạt động.

Các khoảng dùng trung bình hiệu ghép theo hạt cộng trừ phân vị t 97,5% nhân SD mẫu chia căn số hạt. Khi SD bằng 0 thì để trống. Làm tròn sau khi tính hiệu. Các số đo là mô tả trên mẫu đã xem. Không gán xác suất thị trường cho ba thế giới.

## Tái kiểm

Từ gốc kho, dùng môi trường [đã khóa](../../requirements.lock), mỗi lần một lệnh. Trên Windows dùng PowerShell.

```powershell
$env:OMP_NUM_THREADS = $env:OPENBLAS_NUM_THREADS = $env:MKL_NUM_THREADS = $env:NUMEXPR_NUM_THREADS = "1"
.\.venv\Scripts\python.exe -B -m research.customer_revision example
.\.venv\Scripts\python.exe -B -m pytest research/customer_revision -q -p no:cacheprovider
.\.venv\Scripts\python.exe -B -m research.customer_revision verify development
.\.venv\Scripts\python.exe -B -m research.customer_revision verify reused
```

Trên Linux dùng cùng mô đun.

```sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
.venv/bin/python -B -m research.customer_revision example
.venv/bin/python -B -m pytest research/customer_revision -q -p no:cacheprovider
.venv/bin/python -B -m research.customer_revision verify development
.venv/bin/python -B -m research.customer_revision verify reused
```

Đã chạy trên Windows với Python 3.10.7, một luồng. Bốn lệnh trả mã 0, 13 kiểm thử đạt. Mã hướng tới Python 3.10–3.13 trên hai hệ điều hành, chưa chạy ma trận môi trường khác. Sai khác tính toán số thực giữa môi trường có thể làm lệch kết quả sát ngưỡng chọn gói. Kiểm thất bại trả mã 1, sai cú pháp trả 2.

[CLI](__main__.py) còn có `freeze`, `save development` và `save reused` cho lần tạo đầu trong bản riêng chưa có khóa và kết quả. Các lệnh này dùng chế độ tạo mới và từ chối ghi đè. Đợt này đã chốt [khóa nguồn](SOURCE_LOCK.json) sau khi kiểm các ca biên, trước khi chạy lô phát triển rồi lô hồi cứu. [Trình tính](experiment.py) đọc lại dấu nguồn cha, đối chiếu từng dòng chỉ tiêu gốc rồi tính lại trên cùng dữ liệu. Kiểm `verify` tái chạy cả lô, so với bằng chứng lưu, dung sai tuyệt đối 10⁻⁶ cho kết quả số thực tổng hợp. Mã băm giúp nhận diện thay đổi, không chứng nhận thời điểm độc lập.

- `journey.rows` lưu hạt dạng chuỗi, điểm chung hai bản, số liên hệ ngoài danh sách trước và sau cùng dấu quyết định. Bản ghi đầy đủ có thể lấy bằng `research.customer_revision.journey.run`.
- `merchant.rows` lưu hạt, dấu hành động, số ô và tiền loại khỏi phép ghép. Mỗi trường cặp ghi [trước, sau]. `changed` đếm cả đổi giữa không cấp và cấp. `summary.equal` so trung bình ba thế giới mỗi hạt. `totals` tại mục này cộng ba lượt chấm, không dùng làm cỡ mẫu độc lập. Dùng `research.customer_revision.merchant.compare` để xem cả hai sổ. [Kiểm thử](test_customer_revision.py) bao gồm tráo phương án kèm tính lại dấu, dịch ngày hoàn tiền và thay tương lai.
- Các mô đun kiểm mới kế thừa bộ sinh và một phần mã kiểm cha. Chưa có kiểm chéo độc lập cho bản sửa. Nếu cần tuyên bố ngoài mẫu, Leader cần đăng ký đợt khác và công bố khóa nguồn, giao thức cùng cam kết hạt trước khi mở. Giao diện hiện tại chỉ dùng hai tập của nghiên cứu gốc.

