# Giao sổ P01 theo mốc

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Dùng sau khi một bản xuất đã được phép giao và đã qua [kiểm độc lập](../scale_trial_review/README.md). Công cụ đóng gói tại máy, xuất một ZIP và một báo cáo JSON bên ngoài ZIP. Không lấy dữ liệu từ dịch vụ nào, không phát hành tự động. Sổ chứa định danh mô phỏng trong bản kế hoạch của mỗi ca, nên chỉ xử lý bản đã được phê duyệt để giao. Không dùng với thư mục chạy, tệp kế hoạch riêng hoặc lệnh đang ghi.

## Kiểm, đóng gói, so lại

Trong môi trường dự án, chạy từ gốc kho. Ví dụ PowerShell dưới đây dùng các biến đã xác định từ biên bản độc lập. `$folder` trỏ đến thư mục chỉ có `registration.json`, các tệp `00000.event` liên tiếp và các thư mục ca của mọi mốc đến mốc cuối. Mỗi thư mục ca chỉ có các cặp `000000.json.gz` và `000000.anchor` liên tiếp. Dừng để làm rõ nếu có tệp chờ, tệp khóa hoặc tệp lạ. Không xóa hay đổi tên chứng cứ để vượt kiểm tra.

- `$registration`, `$head` là SHA-256 của đăng ký và sự kiện CHECKED kết thúc. `$commit` có 40 ký tự hex thường. `$reviews` là chuỗi SHA-256 các biên bản duyệt, theo đúng thứ tự, phân cách bằng dấu phẩy và không có khoảng trắng.
- `$stage` nhận `100k`, `1m` hoặc `10m`. Dùng lần lượt một, hai hoặc ba dấu biên bản.
- `$archive` và `$report` kết thúc bằng `.zip` và `.json`, ở thư mục đã tồn tại bên ngoài `$folder`. Dùng đường dẫn trực tiếp, tránh liên kết, thành phần `..`, thư mục `private` hay hậu tố `.private`, `.cache`. Hệ thống tệp đầu ra cần hỗ trợ liên kết cứng.

```powershell
$proof = @('--registration', $registration, '--head', $head, '--commit', $commit,
           '--reviews', $reviews, '--stage', $stage)
python -B -X utf8 -m quality.scale_trial_review published --export $folder @proof
if ($LASTEXITCODE -ne 0) { throw 'Dừng ở kiểm độc lập.' }
$delivery = @('--folder', $folder, '--zip', $archive, '--report', $report) + $proof
python -B -X utf8 -m quality.scale_delivery @delivery
if ($LASTEXITCODE -ne 0) { throw 'Dừng ở đóng gói.' }
python -B -X utf8 -m quality.scale_delivery @delivery --verify
if ($LASTEXITCODE -ne 0) { throw 'Dừng ở đối chiếu gói.' }
```

Mã thoát 0 cho thao tác thành công, 1 cho lỗi tệp, dấu, số liệu hoặc quyền ghi, 2 cho sai cú pháp. Đầu ra chuẩn khi thành công có `tree_sha256`, `zip.sha256` và `report_sha256`. Lưu cả ba cùng biên bản kiểm độc lập. Không dùng dấu do chính gói tự cung cấp để xác định nguồn gốc.

**Ở máy nhận**, trước hết đối chiếu SHA-256 của ZIP và báo cáo với dấu nhận qua kênh độc lập. Giải nén ZIP đã tin cậy vào thư mục trống. Cập nhật `$folder` trỏ thẳng đến thư mục đó và dựng lại biến `$delivery`. Chạy lệnh `--verify` phía trên, rồi chạy lại `python -B -X utf8 -m quality.scale_trial_review published --export $folder @proof`. Đối chiếu riêng phiên bản mã, người phê duyệt, thời điểm đăng ký và biên bản. Không giải nén tệp lạ chưa rõ nguồn gốc.

## Phạm vi bằng chứng

`quality.scale_delivery` chỉ kiểm cấu trúc cùng số học đã ghi. Nó kiểm kiểu, dấu và chuỗi sự kiện, thứ tự các ca, đăng ký theo mã đã duyệt, dấu kế hoạch, điểm tiếp tục, biên nhận từng bước, hạn mức theo sổ và bộ tệp chính xác.

Từ các cột và giá trong sổ, công cụ gọi kiểm LP hạn chế và đích làm tròn của bộ đọc độc lập. Nó đối chiếu chỉ số lựa chọn với biên khối, số liên hệ với biến động tài nguyên, cộng lại các số hạng cận nguyên, tính lại tiền tố, chỉ số DONE và phép thử chính ở CHECKED. Chỉ `published` mới tái sinh các đề xuất để kiểm tiền từng lựa chọn, số hạng cận và dấu dữ liệu. `published_review_run=false` nghĩa là bước đóng gói không tự thực hiện việc này. Giá trị `primary` phản ánh phép tính trên sổ, chưa thay thế quyết định của người duyệt theo [giao thức](../../research/scale_trial/PROTOCOL.md).

- `inventory.groups` phân loại đăng ký, sự kiện, biên nhận và năm loại bản ghi. `record_bytes` liệt kê từng bản ghi theo cặp [gzip, JSON UTF-8 có LF]. `events` đếm theo loại. `tree_sha256` băm mảng sắp theo tên, mỗi phần tử [đường dẫn tương đối dùng /, số byte trên đĩa, SHA-256 tệp nguyên]. Dùng JSON gọn UTF-8, một LF cuối, theo `quality.scale_trial_review.common.encoded`.
- `stages` tổng hợp riêng từng mốc. `cases` ghi chỉ số từ 0, các sự kiện `done_event`, `checked_event`, số khối và `metrics` của DONE. Trong `resources`, `done` chứa các trường DONE còn lại, `checked` lấy từ CHECKED.timing của ca. Thời gian tính vào hạn `charged_s` bằng DONE.elapsed_s cộng `recheck_s`, đúng bằng CHECKED.timing[i].elapsed_s. DONE đã gồm phục hồi, đo riêng v0 và kiểm lần đầu. Replay nằm trong recheck.
- `recorded_cpu_s` và `recorded_lp_s` cộng từng lượt có số đo, `recorded_peak_mib` lấy đỉnh tiến trình lớn nhất. Nếu có mất tiến trình thì `coverage=partial`, không đủ bằng chứng về đỉnh đã mất. `disk_bytes` cộng byte logic sổ ca và v0 tạm. Số vi phạm bằng 0 chỉ xét phần đã đo tại các ranh giới kiểm tra. Không tính thời gian chạy riêng bộ đọc ngoài.
- `min_signed_prefix_margin` là dư nhỏ nhất theo trục kênh 0, 1, 2 và đồng. Số âm chỉ được phép cho free giữa kỳ. `over_prefix_blocks` đếm khối vượt ít nhất một trục. Trong `lp.P` và `lp.F`, lợi ích và chênh đối ngẫu chỉ cho LP hạn chế, đơn vị nghìn đồng, số thực tính lại để mô tả. `gap_saved_vnd_steps` là mức thay đổi của G0−G1 ở mỗi cuối khối, có dấu, tổng đúng bằng mức thu hẹp khoảng cận của cả ca. Lợi ích lịch pooled so v0 nằm trong `gain_pooled_vnd`. Chưa đo tiết kiệm tiền thật hay thời gian vận hành.

ZIP dùng tên tương đối sắp thứ tự, thời gian cố định, giữ nguyên gzip. So lại bằng cách dựng luồng ZIP trong bộ băm và đối chiếu báo cáo từng byte trên cùng môi trường. Hai tệp được tạo độc quyền từng tệp. Nếu máy ngắt giữa hai bước, cần kiểm tra cả cặp trước khi dùng. Chỉ chạy ở thư mục ổn định, không có bên khác sửa đồng thời.

## Tự thử bằng diễn tập

```text
python -B -X utf8 -m pytest -q -p no:cacheprovider quality/scale_delivery
python -B -X utf8 -m quality.scale_delivery.rehearsal --stage 10m
```

Lệnh thứ hai chỉ dùng quy mô diễn tập 1.000, 20.000 và 50.000. Nó kiểm CRC, giải nén ZIP vừa dựng vào thư mục riêng và so lại. Đã thử 9 ca, 29 sự kiện, 93 bản ghi và 216 tệp. CLI có `--dry` chỉ chấp nhận đăng ký diễn tập. Các kiểm tra này chưa chạy trên hồ sơ xác nhận.
