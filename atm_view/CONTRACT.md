# Giao ước dữ liệu bàn xem P13

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Kết xuất từ gốc kho với `python -B -X utf8 -m atm_view.data --out <thư-mục-mới>`. Tạo đúng 33 tệp UTF-8 gồm `catalog.js` và `p01.js` đến `p32.js`. Không cần máy chủ. Trang đọc catalog trước, gán `window.AtmLoad` rồi nạp từng kỳ bằng thẻ script thông thường, không fetch. Mỗi kỳ dưới 1.000.000 byte. Không dùng trực tiếp URL nhập tự do cho thuộc tính src.

## Catalog

`window.AtmCatalog = <JSON>;` có các trường sau.

- `version` bằng `p13.v1`. `hash` là SHA-256 của JSON giải nén từ nghiên cứu. `notice` là dòng giả lập nguyên văn. `periods=32`, `machines=180`, `days=14`, `epochs=[0,4,7,10,14]`, `visits=604`.
- `scenes=["base","reversal","shift"]` theo thứ tự gốc, 40% rồi 160% từ ngày 7, 40% cả kỳ. `methods` là mảng 23 chuỗi tên chính xác. `primary="p180-w75-c1-s1"` và `comparison="p180-w75-c0-s0"`.
- `pairs` là mảng ba object `{title,primary,comparison}`. Đầu tiên so đủ hai thay đổi với tắt cả hai, tiếp theo so tác động định giá tồn ngày 4 khi cùng xử lý hai hướng, cuối cùng so riêng cách phòng hai hướng khi đã định giá tồn. Cho chọn thêm bất kỳ hai tên khác nhau từ `methods`.
- `summary[scene][method]` là `{attained,fill_rate,operating_k,full_k,below90,empty_trips}`. Số kỳ đạt `attained` và số chuyến trống `empty_trips` là tổng 32 kỳ. Các trường còn lại là trung bình 32 kỳ. Tỷ lệ là số thực 0..1.
- `files` là mảng 32 tên tệp theo thứ tự. Dùng `files[position-1]`. Chỉ chấp nhận kỳ nguyên từ 1 đến 32.

## Kỳ

`window.AtmLoad(<JSON>);` chuyển object gồm `{version,hash,position,initial,capacity,terminal,schedules,scenes}`. Ba mảng tồn đầu, sức chứa và sàn cuối có 180 số nguyên, đơn vị bó. `schedules` là mảng các lịch duy nhất trong kỳ. Mỗi lịch là mảng bộ ba `[id,day,target]`. Mã máy 0–179 và ngày 0–13 đúng dữ liệu gốc.

- `scenes[scene]` có `demand[180][14]` là lượng rút đầy đủ chỉ được biết khi hậu kiểm và `methods[method]` là `{schedule,decision_hash,score,trace,bound}`.
- `schedule` là **chỉ số nguyên từ 0** dùng `period.schedules[card.schedule]`. `decision_hash` là SHA-256 của JSON gọn của chính mảng bộ ba. Không ghép chỉ số lịch từ kỳ khác.
- `score` giữ nguyên các trường số và cờ của nghiên cứu. Tối thiểu có `trips,empty_trips,demand_bundles,served_bundles,shortage_bundles,fill_rate,met,below90,worst_decile,worst_machine,machines_short3,max_machine_lost,transport_k,holding_k,shortage_cost_k,revision_k,terminal_cost_k,direct_k,operating_k,full_k`. Cờ `met` là boolean.
- `trace` gồm bốn object theo thứ tự mốc. Mỗi object `{day,remaining,used,quota,group,signals}`. `remaining` là số chuyến còn trước mốc. `used` là số chốt cho đoạn. `quota` là giới hạn tìm trong đoạn, `group` là chuỗi các hướng dự báo N gốc, Q thấp, H bật tăng. `signals` là mảng hệ số ước lượng từ quan sát khả dụng và đã phục vụ, rỗng ở mốc 0. Mốc 10 ghi hai hệ số của tuần đầu và ngày 7–9. Ba trường `quota,group,signals` bằng null cho đối chứng cũ không dùng mô hình mới.
- `bound` bằng null trừ bốn tổ hợp `p180-w75`. Khi có, đây là object từ diagnostics gồm `required_loss_at_most`, `minimum_lost` (năm số tại mốc 0,4,7,10,14), `least_total_visits` (bốn số hoặc null nếu vô nghiệm dù bỏ trần), `spent`, `physical_lost` (mỗi mảng bốn số) và `first_unrecoverable_at` (mốc đầu không còn cách cứu, null nếu đã đạt). Đây là cận khi biết trước nhu cầu tương lai sau đoạn đã chốt, không phải lịch có thể chọn.


## Gợi ý tính trong trình duyệt

Duyệt lịch theo mã máy để tạo ma trận đích `target[id][day]` khởi đầu bằng 0. Mỗi máy chỉ được ghé tối đa một lần trong ngày. Không được ghép một lịch với cầu hoặc sức chứa của kỳ khác. Trước khi hiển thị, đối chiếu `position` với kỳ đang chọn, `version` và `hash` với catalog. Khi đang tải kỳ mới nên xóa kết quả kỳ cũ, hủy cập nhật từ yêu cầu đã hết hiệu lực. Kiểm chỉ số lịch là số nguyên hợp lệ, không kiểm bằng tính đúng sai vì 0 là lịch đầu.

Đơn vị là bó tiền, mỗi bó tương đương 5 triệu đồng giả định. Tiền luân chuyển qua máy và chi phí vận hành cần tách riêng. Khi khởi đầu một máy, gán `s = initial[id]`. Với mỗi ngày theo thứ tự, gọi `y` là mức đích và `q` là nhu cầu đầy đủ chỉ dùng để hậu kiểm.

```text
available = max(s,y)
loaded    = available - s
served    = min(available,q)
missed    = q - served
s         = available - served
```

- Một lần ghé được tính khi y > 0, kể cả nếu loaded = 0. Ngày hụt là ngày missed > 0. Tồn cuối bằng 0 chưa đủ để gọi là hụt và không cho biết số giờ máy dừng. Dữ liệu theo ngày không có nhãn mất kết nối.
- Một máy có cầu dương dưới 90% nếu 10 × tổng giao < 9 × tổng cầu. Bằng 90% thì không đếm. Nếu không có cầu hiển thị “không có yêu cầu”. Tỷ lệ mạng không phải trung bình tỷ lệ các máy. Cả kỳ đạt 98% khi 50 × tổng giao ≥ 49 × tổng cầu, tính trước khi làm tròn.
- Đơn vị chi phí là nghìn đồng toàn mạng trong kỳ 14 ngày. Cộng 25 mỗi lần ghé, 1 mỗi bó cuối mỗi ngày và 12 mỗi bó hụt. Mỗi lần sửa ngày 4, 7, 10 tốn 100 cho mạng, trừ `reference` tĩnh có phí sửa bằng 0. Không nhân 100 với số máy. `operating_k` đã gồm phí sửa và phạt hụt. `full_k` cộng thêm 12 × max(0, terminal[id] − tồn cuối ngày 13) cho từng máy. Không tính các phụ phí dự báo vào chi phí thực hiện.
- Ở đầu mốc d, biết hồ sơ công khai, hạn mức còn và khả dụng, lượng đã giao của ngày nhỏ hơn d. Khi đã giao hết, lượng rút khách mong muốn chỉ có cận dưới. `demand` chỉ có trong tệp kết quả để người xem tái lập chấm điểm. Thực nghiệm đã khóa lịch trước khi dùng phần cầu của đoạn đó. Cả hai cảnh `shift` và `reversal` ghép cùng lịch tới hết ngày 9. Đến mốc 10 mới có thể phản ứng với khác biệt ngày 7–9.

Bộ tệp gói sẵn chứa đủ dữ liệu mô phỏng đã chấm. Tệp tĩnh không phải API ra quyết định trực tiếp, kho bí mật hoặc bằng chứng chống sửa có chủ đích. Cần giữ thông báo mô phỏng và phân biệt kết quả diễn tập của 32 kỳ đã dùng để phát triển với kiểm chứng ngoài mẫu.


## Kiểm chứng và mẫu máy 65

Từ gốc kho dùng Python môi trường dự án. Ví dụ PowerShell chọn thư mục xuất mới hoặc rỗng thuộc vùng làm việc. Lệnh xuất từ chối ghi lên bộ tệp có sẵn. Lệnh kiểm từ chối thư mục thiếu hoặc thừa tệp, tên kỳ bị tráo và nội dung sai dù JSON vẫn hợp lệ. Nếu gián đoạn, chọn một thư mục rỗng khác.

```powershell
python -B -X utf8 -m atm_view.data --out .cache/atm-example
python -B -X utf8 -m atm_view.data --check .cache/atm-example
python -B -X utf8 -m pytest -q -p no:cacheprovider atm_view
$env:ATM_VIEW_DIR = ".cache/atm-example"
node --test atm_view/test_data.cjs
```

Nếu không đặt `ATM_VIEW_DIR`, bài thử Node gọi trình xuất Python trong bộ nhớ. Có thể kiểm đồng thời logic tạo tệp và tải tệp ngoại tuyến bằng hai cách. Không nạp tệp của bên thứ ba. Khi xuất, chương trình đối chiếu dấu nguồn nghiên cứu, thứ tự 32 kỳ cũ, đường cầu, từng sổ quyết định, bảng cặp và kết quả [kiểm chéo](../quality/contingent_review/README.md). Không giải lại chính sách ở trình xuất.

[sample.json](sample.json) ghi đầy đủ 14 ngày máy 65, kỳ 1, khi cầu bật tăng, với lịch chính lẫn lịch so sánh. Mỗi hàng trong `days` theo thứ tự trường `day_columns`. Với lịch chính, máy có 28 bó lúc đầu, ghé ngày 9 khi còn 4 bó, đặt mức 33 và chỉ đưa thêm 29. Máy giao 57/77 bó, hụt 13 bó ngày 12 và 7 bó ngày 13. Mạng giao 11.453/11.683 bó và đạt 98%. Ví dụ giúp kiểm cách hiển thị một máy yếu trong kỳ mạng vẫn đạt.

Để bộ giá trị chuẩn nhỏ, tệp mẫu còn chứa hai dấu của mảng số nguyên JSON gọn không có ký tự cuối dòng. Cả hai được tạo riêng từ hồ sơ phát triển gốc và sổ kiểm chéo, không lấy từ kết quả đã xuất.

- `day_ledger_sha256` bao phủ 173.880 ngày-máy của cả 180 máy × 14 ngày × 3 đường cầu × 23 lịch ở kỳ 1. Mảng ngoài xếp từng cặp đường cầu và tên phương pháp theo thứ tự catalog, bên trong là mảng máy, ngày, cột.
- `panel_totals_sha256` bao phủ 2.208 lịch, theo cùng thứ tự cặp. Mỗi cột là tổng 32 kỳ, cột `met` đếm kỳ đạt. Tỷ lệ trung bình trong catalog cũng được kiểm riêng khi phát lại từng máy bằng JavaScript.

Đã kiểm trên Windows với Python 3.10.7, Node 24.11.1. Có 9 kiểm thử Python và 4 kiểm thử Node, đủ cả dữ liệu sinh trong bộ nhớ và bộ đọc qua thư mục có khoảng trắng, chữ Việt. Kết quả xuất gồm 33 tệp, tổng 14.149.028 byte với xuống dòng LF, lớn nhất một kỳ 448.961 byte. Phạm vi kiểm ở đây là dữ liệu cùng phép tính JavaScript, không bao gồm tương tác giao diện.
