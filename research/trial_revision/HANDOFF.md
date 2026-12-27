# RDL-78 · Bàn giao phản biện

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Phạm vi là bản bổ sung riêng. Các tệp P12, RDL-57 và RDL-71 vẫn giữ nguyên. Không gắn lệnh mới vào bộ chạy chính, không sửa các kết quả cũ. [README](README.md) có lệnh thực hiện, ví dụ và giới hạn. [MATH](MATH.md) giải thích chặn xác suất. [PROTOCOL](PROTOCOL.md) là hậu kiểm của RDL-57, ghi trước khi tính các thế giới độ nhạy mới. SHA-256 LF của giao thức là `ba2006675258ea26a2e753a13b3ea7deeac60a428f93f86349b35de2de828b81`.

## Tái hiện và kiểm lại

| Lệnh hoặc ca thử | Quan sát | Mã thoát |
|---|---|---:|
| `python -m research.trial_revision.demo` | Bộ chạy gốc sinh thư mục small 5201, cả bốn phương pháp khớp, đọc lại tệp sau kiểm | 0 |
| `check --file research/trial_revision/golden.json` | 3.163 bộ khả thi, cận dự báo 10.798,918680 nghìn đồng | 0 |
| `check --file research/trial_revision/forged.json` | Bác lịch chỉ đạt 8.363,810998 tự nhận tối ưu | 1 |
| `check-run` trên bản sao được đổi cả điểm và mã băm trong kiểm thử | Bộ kiểm cũ qua, lệnh bổ sung bác nhãn | 1 |
| `diagnose --file research/sequential/development.json` | Trả 27 vị trí sai SE và khoảng chuẩn | 1 |
| `diagnose --file research/trial_revision/corrected.json` | Không còn khoảng suy biến sai | 0 |
| `report --save` rồi `report --verify` | Đã tạo và dựng lại, khớp cả 1.482 ô tổng hợp | 0 |
| `drift --save` rồi `drift --verify` | Đã tạo và chạy lại cùng đường nhiễu, khớp 30 lịch | 0 |
| `pytest research/trial_revision quality/trial_review research/sequential -q -p no:cacheprovider` | 47 ca mới, 63 ca đối chiếu và 28 ca gốc, tổng 138 đạt | 0 |

Đã kiểm bảng theo số chưa làm tròn, cả 91 giá trị khớp khi làm tròn theo số chữ số hiển thị. Các mã dưới đây là SHA-256 trên tệp đầy đủ sau khi đổi CRLF thành LF, khác mã trên nội dung `payload` trong từng tệp.

| Tệp | SHA-256 LF |
|---|---|
| [corrected.json](corrected.json) | `7b6fe706e1c36a3cb830bd615921b241b58d11c3163e5a7c600ee920b6c30801` |
| [drift.json](drift.json) | `8069a8662f33abd0ad714317c59f016e2a108fb437417556316848c19273b209` |

## Phương án tích hợp cho người phụ trách phát hành

1. **Ngay trên bản cũ**, giữ mọi tệp nguồn đã khóa và gọi `python -m research.trial_revision check-run --folder <thư_mục_P12>` từ trình điều phối sau khi P12 kết thúc. Chỉ coi hồ sơ đạt cả hai bước nếu mã thoát đều 0. Dùng `run_folder(Path(...))` trong [records.py](records.py) khi điều phối bằng Python. Không thay nội dung `run_manifest.json` đã ký dấu vân tay. Giữ JSON kết quả kiểm bổ sung bên cạnh biên bản phiên bản.
2. **Khi mở một phiên bản mới**, có thể bổ sung `records.role(data, decision, cfg, name)` trong vòng duyệt từng phương pháp của [engine.audit_files](../../src/retail_lab/engine.py) cho P12. Hàm trả chứng cứ hoặc ném `ValueError` khi không khớp lịch. Phải xử lý cả các ngoại lệ dữ liệu tương tự [CLI](__main__.py). Không gọi `run_folder` từ trong `engine.audit_files` vì nó gọi ngược lại bộ kiểm sẵn có. Nếu chỉ cần hợp đồng danh sách lỗi, dùng `research.trial_revision.check(data, decision, cfg)`. Hàm này kiểm chứng cận và tính khả thi, không gắn vai trò riêng như `role`. Việc thay nguồn tác động đến `engine.code_hash`, và [bản kiểm RDL-71](../../quality/trial_review/panel.py) còn khóa `lab.py`. Giữ môi trường cũ riêng để tái lập các hồ sơ cũ, lập mã phiên bản và chạy lại kiểm cho bản mới. Chưa làm thay đổi này.
3. **Hiển thị báo cáo**, đọc `payload.methods` và `payload.differences` sau khi `report --verify` thành công. Giữ `traces`, thông số và thời gian từ tệp RDL-57 khớp `payload.source_sha256_lf`. Nếu `ci95` là `null`, hiển thị “không lập khoảng chuẩn”. Với các ô đã sửa, SE có điều kiện bằng 0 trong khi độ phân tán giữa lịch có thể dương. Không ghi đè nguồn đã lưu.
4. **Quy tắc thử**, chỉ coi `bands` là nghiên cứu. Trong `edge`, FWER tích phân 4,0390% còn mô phỏng 4,0693%. Công suất khi cả ba nhóm dương thấp hơn `fixed` có cùng miền nhiễu bảo vệ. Khi vượt chặn tương quan, FWER mô phỏng của `bands` lên 15,547%. Không đưa vào quy tắc mặc định từ phép hậu kiểm này.

## Ranh giới

Bản chạy tại chỗ dùng Windows, Python 3.10.7, NumPy 2.2.6, SciPy 1.15.3, một luồng. Dùng thư viện đã có và cú pháp từ Python 3.10, không có mã phụ thuộc shell trong thư viện. Chưa chạy Linux và Python 3.11–3.13. Khi đổi nền tảng cần chạy lại cả ba bộ kiểm và hai lệnh xác minh. Nếu khác phiên bản mã, dấu vân tay dữ liệu hoặc luồng số ngẫu nhiên phải xem xét trước khi diễn giải. Chưa có xác nhận độc lập cho độ nhạy ngoài dãy phát triển.


## RDL-93 · Hậu kiểm sáu lỗi của RDL-86

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Đã tái hiện đủ 6 ca trượt trên Windows Python 3.10.7 trước khi sửa theo [biên bản phản biện](../../quality/trial_revision_review/README.md). Giữ nguyên bộ kiểm của reviewer, không thay dữ liệu phát triển, hồ sơ P12, giao thức, số liệu, ngưỡng phản biện hay nguồn đã khóa.

| Nhóm lỗi | Sửa tại nguồn và kiểm bổ sung |
|---|---|
| Báo đạt với danh sách kiểm rỗng hoặc báo lỗi đồng thời | [records.py](records.py) so cả cấu trúc thành công do engine sinh. Đòi đúng bốn nhãn theo thứ tự, `test_suite` bằng `separate pytest run` và `passed` là giá trị logic đúng. Bác khóa lạ, thiếu, lặp nhãn, đảo nhãn và cả manifest có `error`. Nhãn pytest ghi nhận cần chạy riêng, chưa chứng minh pytest đã chạy. |
| Sửa từ điển bên ngoài làm mất chứng nhận | [limits.py](limits.py) chỉ giữ tuple bất biến trong bộ nhớ đệm và trả từ điển mới mỗi lần. Kiểm đủ min(4, số khối) mốc theo công thức làm tròn lên, ngưỡng hữu hạn dương, mốc cuối, tổng phân bổ bằng 1/60 trong sai số tuyệt đối 10⁻¹⁷ và tổng cận nhỏ hơn 1/60. Thử rút ngắn, thêm mốc, lặp, sai mốc chốt và vô cực. |
| Cỡ 81 bị chia cụt hoặc lịch chỉ có hai nhóm | [drift.py](drift.py) kiểm đúng ba nhóm ở cả hai dãy, lưu lượng nguyên đủ cấp ít nhất một cặp mỗi ngày, cỡ nguyên 20–240 chia hết cho 20 trước khi chia lấy phần nguyên. Vẫn tính phí đúng 22 cặp cho lần xem ở cặp thứ 20 khi mỗi ngày có 11 cặp. |
| Số thực trúng bộ nhớ đệm của số nguyên | [drift.py](drift.py) kiểm đối số trước khi tra bộ nhớ đệm riêng phân biệt kiểu. Thử số thực, logic và số nguyên NumPy sau khi gọi hợp lệ. Khóa cả vùng nhớ của trọng số và nút tích phân để không thể sửa kết quả lần tính sau. |

[Ca bổ sung](test_trial_revision.py) kiểm với thư mục tạm, tính lại cả mã băm sau khi sửa hồ sơ. Tiến trình kiểm đầu vào chuẩn dùng `-m` bình thường và thêm nhánh `runpy` cho Python nhúng ở chế độ cô lập để nạp đúng kho hiện hành. Các dấu dưới đây được tính sau chuẩn hóa CRLF thành LF. Trong 20 mục [danh sách RDL-86](../../quality/trial_revision_review/reviewed.json), chỉ bốn tệp sau đổi.

| Tệp | SHA-256 LF sau sửa |
|---|---|
| drift.py | `0d61f36a9728ece9e4a692b8c3084f1c18d42428a6f6a15435e7615db3083f3c` |
| limits.py | `af1dd2c0b2acfb0f97a8b46e6838c6f2ba24fcafb95fd08fc8700464cb742e60` |
| records.py | `16971dd8d0428112e3e5424226fa288b01aefa75a49bab823833527e3ba8e0e5` |
| test_trial_revision.py | `39502f40dadc3cce8e4c17f7419a7e200d33d1c9cadfbb6561ad863a35d446b7` |

## Lệnh hậu kiểm RDL-93

Từ gốc kho, chạy từng trình thông dịch một. Trỏ `$py` tới `.venv/Scripts/python.exe` hoặc Python 3.13 nhúng đã có thư viện của kho. Nạp thư mục làm việc trước các bản sao khác trong đường dẫn Python.

```powershell
$env:PYTHONUTF8 = $env:PYTHONDONTWRITEBYTECODE = "1"
$env:OPENBLAS_NUM_THREADS = $env:OMP_NUM_THREADS = $env:MKL_NUM_THREADS = $env:NUMEXPR_NUM_THREADS = "1"
$start = "import os,sys,runpy;sys.path[:0]=[os.getcwd(),os.path.abspath('src')];"
& $py -B -X utf8 -c ($start + "runpy.run_module('pytest',run_name='__main__',alter_sys=True)") -q -p no:cacheprovider research/trial_revision quality/trial_revision_review --tb=short
& $py -B -X utf8 -c ($start + "runpy.run_module('quality.trial_revision_review.commands',run_name='__main__',alter_sys=True)")
```

| Windows, một luồng | Bộ kiểm nhánh | Bộ kiểm RDL-86 | Tổng và thời gian pytest |
|---|---:|---:|---:|
| Python 3.10.7 | 58 đạt | 32 đạt | 90 đạt, 57,68 giây |
| Python 3.13.17 | 58 đạt | 32 đạt | 90 đạt, 70,22 giây |


Cả hai môi trường trả mã 0 cho pytest và trình kiểm lệnh RDL-86. Sáu lệnh con đều có mã lần lượt 0, 1, 1, 0, 0, 0. Hai lần trả 1 đúng dự kiến khi bác lịch giả tự nhận tối ưu và phát hiện 27 ô sai ở báo cáo cũ. Bản đính chính còn 0 ô sai. Cả `report --verify` và `drift --verify` đều khớp tệp đã lưu. Không phát sinh thay đổi số liệu ở vòng này.

Linux do người phụ trách tích hợp kiểm riêng. Vẫn giữ đối chiếu byte nhiễu trong `drift.measure` và bộ phản biện RDL-86. Nếu có khác byte theo nền tảng, cần phân biệt với việc tái lập số học như [quy ước tương thích](../../quality/portability/README.md). Chưa kết luận về Linux từ kết quả Windows. Đây là kiểm lại của chủ bài, chưa thay cho nghiệm thu của reviewer và Leader.

