# Kiểm bộ lập lịch từ bản tải về

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

[Bắt đầu với ví dụ hai khách](../../research/scheduling/INDEX.md) · [Bảng điểm](comparison.csv) · [Kết quả gộp](summary.json) · [Hồ sơ kiểm chứng](../certificate_review/review.json)

Tải đủ cây mã nguồn ở cùng phiên bản. Đặt thư mục hiện hành tại nơi có `lab.py` và `requirements.lock`. Mọi phép so dưới đây chỉ dùng hồ sơ mô phỏng của dự án. Nhóm kiểm đã viết phép tính riêng nhưng vẫn cùng dự án với tác giả thuật toán.

## 1. Xem chứng cứ đã lưu

Chỉ cần Python 3.10 với thư viện chuẩn. Có thể thay `python` bằng đường dẫn đến trình thông dịch. Hai lệnh chạy ngoại tuyến và không ghi lại kết quả gốc.

~~~sh
python -B -S -X utf8 -m quality.scheduling_release --check
python -B -S -X utf8 -m quality.certificate_review --check --followup
~~~

- **Kiểm bảng điểm.** Lệnh thứ nhất kiểm [117 tệp đầu vào](inputs.json), ghép lại 63 đề, đối chiếu từng hàng và bảng tổng. Lệnh này dùng lại [lịch sử v1 đã khôi phục](recovered_v1.json). Nó không tìm lại nghiệm.
- **Kiểm lập luận toán.** Lệnh sau đọc [30 đề kèm 60 lịch](../../research/certificate_engine/certificates.jsonl.gz), tính lại điểm, quyền chọn, phí, giá tài nguyên và cận của từng lịch. Đối chiếu [60 chứng thư chính](../../research/certificate_engine/results.json), [bốn khoảng mở được xét thêm](../../research/certificate_engine/followup/after.json) và [240 lần đo](../../research/certificate_engine/followup/timings.json). Mỗi lịch có bốn lần đo, cùng lặp trên 30 đề gốc. Xem [cách đọc báo cáo](../certificate_review/README.md).
- **Kiểm ghép đề với lịch.** [Kiểm thử liên kết](test_bundle.py) đối chiếu dấu đề, dấu lịch, kết quả sau kiểm và bốn chế độ hậu kiểm. Tám phép sửa sai chủ đích bao gồm đổi nhầm lịch, tráo đề, nâng giả mức tối ưu, sửa cận, số người, giai đoạn hoặc điểm và điền 0 vào ô trống về số khách thay đổi. Trong bảng 63 đề, chỉ sáu đề chiến dịch còn mở ở v3 được so với lịch tìm lại. Ô trống nằm ngoài sáu đề đó. Số 0 cho biết đã so và không có khách thay đổi. Chạy cùng mục 2.

Mã thoát 0 xác nhận nội dung được kiểm khớp. Với mỗi lịch, cần đọc riêng `original_score`, `best_score` và `upper`. Trường hợp `original_score < best_score = upper` nghĩa là đã tìm được lịch tốt hơn và chứng minh mức mới tối ưu. Không được gắn kết luận tối ưu cho lịch nộp trong trường hợp này.

## 2. Chạy kiểm thử chín thư mục

Ví dụ tạo môi trường mới trên Windows bằng PowerShell. Bước cài đặt cần nguồn gói phù hợp cho [các phiên bản đã chốt](../../requirements.lock). Trên hệ dùng shell POSIX, tạo môi trường bằng `python3.10 -m venv .venv`, dùng `.venv/bin/python`, đặt các biến số luồng dưới đây bằng `export` rồi chạy cùng tham số Python.

~~~powershell
py -3.10 -m venv .venv
$py = '.venv/Scripts/python.exe'
$env:PYTHONNOUSERSITE = '1'
$env:PYTHONPATH = $null
$env:PYTHONUTF8 = '1'
$env:OMP_NUM_THREADS = $env:MKL_NUM_THREADS = $env:OPENBLAS_NUM_THREADS = '1'
$env:NUMEXPR_NUM_THREADS = $env:VECLIB_MAXIMUM_THREADS = $env:BLIS_NUM_THREADS = '1'
& $py -m pip install -r requirements.lock
& $py -B -m pytest -p no:cacheprovider -q research/scheduling quality/scheduling_review research/portfolio_solver quality/portfolio_review research/portfolio_components quality/components_review quality/scheduling_release research/certificate_engine quality/certificate_review
~~~

## 3. Kiểm lại nguồn gốc khi cần

Chạy từng lệnh riêng sau khi cài thư viện. `recover` dựng lại hồ sơ trung gian v2 để lấy v1 cho cả 63 đề. `recreate` sinh lại 15 đề đầu kỳ, kiểm 15 thay đổi và chạy lại v0, v3 để so từng lịch. Hai lệnh này phụ thuộc cách giải và có thể mất vài phút.

~~~powershell
& $py -B -m quality.scheduling_release.recover
& $py -B -m quality.certificate_review.recreate
~~~

Khi phát hiện sai lệch, so lần lượt phiên bản Python và SciPy, dấu đề rồi dấu lịch. HiGHS có thể phá hòa khác trên môi trường khác. Hai lịch đạt cùng điểm vẫn có thể khác khách hoặc người thực hiện. V3 có đồng hồ riêng cho các bước bổ sung. Nếu chạm giới hạn, lưu trạng thái dừng cùng phiên bản và dòng đề. Giữ nguyên hồ sơ gốc để tra cứu.

## 4. Giới hạn của phép kiểm

- Văn bản được chuẩn hóa xuống dòng LF khi đối chiếu. Giữ nguyên byte hai tệp `.jsonl.gz`. Nén lại có thể đổi dấu dù nội dung sau giải nén như nhau. Một số phép kiểm liệt kê toàn bộ `*.py` trong thư mục thuật toán. Hãy để thử nghiệm riêng ngoài thư mục đã khóa.
- Trên bản sao trong bộ nhớ, [thử đổi siêu dữ liệu](../certificate_review/probe.py) cho thấy lệnh của tác giả vẫn chấp nhận số nhân viên 4 sửa thành 99 hoặc danh sách thứ tự đo bị xóa. Số nhân viên và thứ tự trong hồ sơ phát hành đều khớp. Bộ kiểm ở mục 1 còn đối chiếu các trường này và dấu tệp. SHA-256 giúp phát hiện sai khác khi có bản mốc tin cậy. Nó không xác nhận ai đã tạo tệp hay tốc độ thực thi lịch sử.
- Các mã RDL trong tệp cũ là mã công việc. [pre_isolation.json](../../research/portfolio_solver/pre_isolation.json) chứa văn bản mã nguồn cũ để đối chiếu lần sửa cách ly đầu vào. Dùng bản mã hiện hành để chạy.
- [Biên bản đóng gói trước đây](CI.md) đo bảy thư mục ở mốc `190cc600`. Đợt này thêm gói tạo chứng thư và gói kiểm riêng. [Cấu hình kiểm tự động](../../.github/workflows/validation.yml) cho biết các việc được yêu cầu chạy. Kết quả chạy cục bộ dưới đây không xác nhận trạng thái máy chủ.

## 5. Biên bản kiểm bản sao trước phát hành

Ngày 27/12/2026, Windows, CPython 3.10.7. Nhóm kiểm dùng bản sao riêng của mã dự án, giữ nguyên môi trường ảo đã có, đối chiếu đủ 14 phiên bản trong tệp khóa. NumPy 2.2.6, SciPy 1.15.3 và pytest 8.4.2. Mỗi thư viện số dùng một luồng, tiến trình kiểm giới hạn ở một bộ xử lý logic. Không nạp gói người dùng hoặc mã từ `PYTHONPATH`.

| Phép kiểm | Phạm vi kiểm được | Mã thoát |
|---|---|---:|
| Ví dụ hai khách ở trang đầu | 4.800 → 7.900 đồng, khép cận | 0 |
| `quality.scheduling_release --check` | Bảng chung đủ 63 đề, không đổi các nhãn lịch sử | 0 |
| `quality.certificate_review --check --followup` | Khớp cả 60 hồ sơ, 240 phép đo và bốn khoảng kiểm thêm | 0 |
| `quality.scheduling_release.recover` | Khớp 63 hồ sơ v2 và lịch v1 tương ứng | 0 |
| `quality.certificate_review.recreate` | Khớp 15 đề ban đầu, 15 đề sau biến động, 30 lịch v0 và 30 lịch v3 | 0 |
| `pytest` theo mục 2 | 344 bài qua trong 20,54 giây, gồm 13 bài kết nối hai bộ hồ sơ | 0 |

Hai lượt ở mục 3 mất lần lượt 76,05 và 86,61 giây từ khi gọi đến khi tiến trình trả về. Thời gian này gồm sinh lại dữ liệu và so kết quả, không đưa vào bảng tốc độ thuật toán. Chưa kiểm bản cài thư viện mới từ đầu, môi trường hệ điều hành khác hoặc máy chủ tích hợp liên tục trong đợt này.
