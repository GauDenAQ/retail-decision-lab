# RDL-122 · Kiểm tra đóng gói và tái lập

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

[Đọc kết quả bốn phiên bản](README.md) · [Danh mục tệp có băm](inputs.json) · [Mã tổng hợp](report.py) · [Kiểm thử](test_release.py)

## Nền kiểm

Bản kiểm dùng `git archive` của `main` tại `190cc600acacaecf832571100ca00a28854b639e`. Tệp ZIP ghi đúng mã phiên bản này. Sáu thư mục bên dưới chưa nằm trong bản xuất. Đã chép đệ quy đúng sáu thư mục với tổng cộng 89 tệp nguồn, giao thức, số liệu và tài liệu, bỏ bộ nhớ đệm Python. Sau khi kiểm sáu gói đã thêm riêng `quality/scheduling_release/`. Không dùng nhánh làm việc làm đường dẫn nhập mô-đun.

Môi trường đo cục bộ là Windows, CPython 3.10.7. Dùng lại môi trường Python của dự án, kiểm đủ 14 phiên bản trong [requirements.lock](../../requirements.lock), tắt `PYTHONPATH` và gói người dùng, `-B` để tránh tạo bytecode. Bản mã nguồn được xuất sạch. Chưa dựng lại môi trường từ bộ cài mới trên máy khác hay chạy bộ điều phối CI từ xa.

| Thư mục phải có trong bản phân phối | Số tệp tại mốc kiểm | Dùng để làm gì |
|---|---:|---|
| [research/scheduling](../../research/scheduling/) | 14 | v1, bộ kiểm cây, số đo 30 đề |
| [quality/scheduling_review](../scheduling_review/) | 11 | Quy hoạch động độc lập, ca đối nghịch, dữ liệu đo lại |
| [research/portfolio_solver](../../research/portfolio_solver/) | 13 | v2, cô lập dữ liệu vào từng bộ giải, kiểm cả bản trước sửa |
| [quality/portfolio_review](../portfolio_review/) | 11 | Đối chiếu 51 đề, tái dùng `cases.py` và `proof.py` của phản biện v1 |
| [research/portfolio_components](../../research/portfolio_components/) | 12 | v3, các thành phần tài nguyên, số đo 63 đề |
| [quality/components_review](../components_review/) | 28 | 16 tệp cấp đầu và **12 tệp trong [residual](../components_review/residual/)** để hậu kiểm sáu lịch còn mở |

Bỏ thư mục `residual` có thể vẫn cho 237 kiểm thử thành công vì pytest không thu thập sáu bài đã thiếu. Bản đủ sáu gói có 243 kiểm thử. Bảng tích hợp yêu cầu tệp băm và chứng cứ của chính sáu đề đó, nên phát hiện được trường hợp đóng gói thiếu.

### Phụ thuộc ngoài sáu thư mục

- v0 nằm ở `dispatch.optimizer`. Cần `dispatch/{__init__,audit,market,opt_flow,opt_model,optimizer}.py` và [hợp đồng](../../dispatch/CONTRACT.md). `market.eligible` nạp `lab.py` để đăng ký cây `src` rồi gọi `retail_lab.integrated`.
- Cần `src/retail_lab/{__init__,engine,integrated,world}.py`, `configs/profiles.json` và tệp cấu hình chung `configs/evaluation.json` mà `engine` nạp lúc khởi động. Bộ chạy chỉ sử dụng chỉ số phát triển được ghi trong từng giao thức. Không dùng danh sách xác nhận để tạo bảng.
- Luồng sinh đề nhập mã P01, P07 và nạp động mô hình, bộ kiểm P02, P03, P04. Cần cả mô-đun phụ như `P01/market.py`, `P02/market.py` và `P03/funding.py`. Hãy phân phối cây dự án tại mốc phù hợp, tránh chép riêng sáu thư mục vào thư mục trống.
- Các phép chạy số cần NumPy 2.2.6, SciPy 1.15.3, orjson 3.11.5, psutil 7.1.3, threadpoolctl 3.6.0. Kiểm thử dùng pytest 8.4.2 cùng các phụ thuộc trong tệp khóa. Không cần cơ sở dữ liệu, trình duyệt hoặc dịch vụ mạng khi chạy các lệnh kiểm.
- [inputs.json](inputs.json) chốt 117 tệp của sáu gói và phụ thuộc dự án, gồm mã, hồ sơ và một số tệp được các phép kiểm trước tham chiếu. Không đóng gói môi trường ảo, không xác minh mã nhị phân thư viện qua danh mục này. Bộ kiểm nhẹ không cần nạp cấu hình đánh giá hoặc các mô-đun tối ưu để sinh đề. Lệnh khôi phục và các lượt chạy đầy đủ vẫn cần cây gốc ở trên.

### Những điểm dễ làm sai lệch kết quả

1. Nhiều phép kiểm gốc ghi dấu mọi tệp `*.py` trong thư mục được đo. Thêm một tệp kiểm vào chính thư mục đó có thể làm bản đã công bố không tái lập. Để kiểm phát hành trong thư mục riêng.
2. Dấu tệp dùng SHA-256 sau chuẩn hóa CRLF về LF. Thử trên hai bản tối thiểu gồm 117 tệp chốt và 10 tệp chức năng của gói tổng hợp trước khi thêm tài liệu, toàn bộ đổi sang LF hoặc CRLF. Cả hai qua `python -B -S -X utf8 -m quality.scheduling_release --check`. Thử này không thay cho kiểm trên Linux.
3. Mã v3 có giới hạn hợp tác 12 giây **mỗi bước bổ sung** trong [limits.py](../../research/portfolio_components/limits.py). Đồng hồ bắt đầu sau sao chép, không giới hạn cả lần lập lịch hay v2 bên trong. Tái lập v3 dừng khi thấy `clock` hoặc lỗi nội bộ. Tải máy có thể ảnh hưởng. Bản kiểm cây đã lưu cho đề chung tài nguyên và sáu ca còn mở không phải gọi lại LP. Chế độ dựng cây mới dùng giới hạn thời gian riêng.
4. Kết quả có thể phụ thuộc cách phá hòa, làm tròn và lựa chọn nghiệm của HiGHS. Phép chạy lại so cả dấu lịch nên hai nghiệm cùng điểm nhưng khác hàng vẫn có thể bị từ chối. Giữ nguyên mã gốc và lưu bản ghi lỗi nếu khác. Không ghi đè để làm cho phép kiểm qua.
5. Bộ đo phản biện v1 và v2 dùng `peak_wset` trên Windows. Trên hệ khác nếu thiếu thuộc tính, mã dùng RSS tức thời. Không so con số đó như hai số đo đỉnh tương đương. Thời gian gốc của bảng đối chiếu nằm trong tệp đã chốt. Các thời gian kiểm đóng gói dưới đây chỉ dùng để dự trù tài nguyên.

## Cách chạy từ gốc kho mã

```powershell
$py = '.venv/Scripts/python.exe'
$env:PYTHONUTF8='1'
$env:PYTHONNOUSERSITE='1'
$env:PYTHONPATH=$null
$env:OMP_NUM_THREADS=$env:MKL_NUM_THREADS=$env:OPENBLAS_NUM_THREADS='1'
$env:NUMEXPR_NUM_THREADS=$env:VECLIB_MAXIMUM_THREADS=$env:BLIS_NUM_THREADS='1'
& $py -B -S -m quality.scheduling_release --check
& $py -B -m pytest -p no:cacheprovider -q research/scheduling research/portfolio_solver research/portfolio_components quality/scheduling_review quality/portfolio_review quality/components_review quality/scheduling_release
```

Lượt kiểm bằng chứng và tái giải sau đây chạy từng lệnh độc lập, không ghi đè các tệp gốc.

```powershell
& $py -B -m quality.scheduling_release.recover
& $py -B -m research.scheduling.benchmark --replay
& $py -B -m research.portfolio_solver.benchmark --replay
& $py -B -m research.portfolio_components.benchmark --replay
& $py -B -m quality.scheduling_review tiny
& $py -B -m quality.scheduling_review benchmark
& $py -B -m quality.portfolio_review tiny
& $py -B -m quality.portfolio_review benchmark
& $py -B -m quality.components_review.review --check
& $py -B -m quality.components_review.market --check
& $py -B -m quality.components_review.residual --check
```


## Kết luận cho tích hợp liên tục

[Quy trình tại mốc xuất](../../.github/workflows/validation.yml) có hai hệ điều hành và hai nhánh `pytest research`, `pytest quality` với 25 phút mỗi công việc. Công việc `verify` có 20 phút và nhiều nội dung khác. Các lệnh dài `benchmark` và `--replay` của nhóm lập lịch không mặc nhiên chạy chỉ vì pytest đã thu thập được các tệp.

1. Với mỗi thay đổi, giữ các lượt pytest và kiểm nhẹ. Gói mới nằm trong `quality`. `test_release.py` gọi lại lệnh `--check` bằng trình thông dịch tắt site, không phụ thuộc thư viện ngoài. Đơn vị kiểm chính là nội dung và cận. Tránh ấn định tốc độ tối thiểu theo số đo máy này.
2. Khi cần kiểm cả quá trình, tách các lần tái giải v1, v2, v3 và các phép đo phản biện thành công việc riêng có giới hạn thời gian. Tránh nối tất cả vào phần `verify` vốn còn kiểm các sản phẩm khác. Mỗi tiến trình giới hạn một luồng số. Không dùng phép đo đồng thời để xếp hạng tốc độ.
3. Khi lệnh tái lập không khớp, xác định phiên bản Python và HiGHS đi cùng SciPy, mốc nguồn, dòng đề và trạng thái dừng. So dấu đề trước khi so dấu lịch và bản ghi cận. Nếu cùng điểm nhưng khác lịch, đánh dấu chưa tái lập đầy đủ. Khi chỉ chạm giới hạn tìm kiếm, không nâng từ `open` lên tối ưu.
4. Trong kiểm cục bộ không sửa tệp quy trình, không chạy tác vụ đăng tải và không thay đổi bộ xếp lịch mặc định.

### Đối chiếu kết quả giao

- [comparison.csv](comparison.csv) SHA-256 LF `b65f4b108f48d640f0fa20c12ea26cc86bb4dd7a697c0d645eff451bf71e0e94`.
- [summary.json](summary.json) SHA-256 LF `7416a1d7c49edb78e8c78cd05793709e7c0dbe97927bb5352557a0abce73e89a`.
- [recovered_v1.json](recovered_v1.json) SHA-256 LF `7c1dcf8b98fe6f101db02e4f5bcdf1d9b659eccadcae33ae478ab7660cadbd0b`.
- [inputs.json](inputs.json) SHA-256 LF `4f44552ee7f31b8838b43f3b32a52858731787c63e578da69d934c545c6402f9`.

Dấu đối chiếu phát hiện khác biệt so với bản được tin cậy, không chứng minh xuất xứ nếu thay cả mã và mốc so. Bốn bản sao lỗi tách biệt đã thử gồm thiếu toàn bộ `residual`, sửa một điểm v1, sửa một cận v3 và chèn trùng một hàng CSV. Lệnh kiểm từ chối cả bốn, từng mã thoát 1. Hồ sơ gốc được giữ nguyên.

### Số đo thực thi cục bộ

Ngày 27/12/2026. Mỗi thư viện số một luồng. Có tải nền và một số lượt kiểm độc lập chạy đồng thời, không ghim lõi. Các lần đo dài tính từ lúc gọi đến khi tiến trình trả về, gồm cả sinh đề và kiểm ngoài. Số giây pytest lấy từ chính pytest. Không cộng các lượt kiểm con vào lượt đã bao gồm chúng.


| Lượt kiểm | Phạm vi | Giây | Mã thoát |
|---|---|---:|---:|
| Pytest sáu gói trước tích hợp | 243 qua | 14,36 | 0 |
| Pytest cả bảy thư mục sau tích hợp | 264 qua, gồm 21 kiểm thử mới | 23,06 | 0 |
| Thu thập `research quality` trên bản sạch | Nhận diện 1.656 kiểm thử, không chạy toàn bộ | 3,58 | 0 |
| `research.scheduling.benchmark --replay` | 30 đề | 72,810 | 0 |
| `research.portfolio_solver.benchmark --replay` | 51 đề sau sửa | 186,391 | 0 |
| `research.portfolio_components.benchmark --replay` | 63 đề, đỉnh tiến trình 185,582 MiB | 211,591 | 0 |
| `quality.scheduling_release.recover` | Khớp đầy đủ 63 hồ sơ trong lượt đọc lại | 105,64 | 0 |
| `quality.components_review.review --check` | 28 đối chứng, 5 cây và các ca bổ sung | 6,521 | 0 |
| `quality.components_review.market --check` | 30 chiến dịch | 94,235 | 0 |
| `quality.components_review.residual --check` | Kiểm cận 6 lịch còn mở trong 30 chiến dịch | 7,435 | 0 |
| `quality.scheduling_review benchmark` | Đối chiếu 30 đề v1 | 125,320 | 0 |
| `quality.portfolio_review benchmark` | Đối chiếu 51 đề v2 | 232,681 | 0 |
| `quality.portfolio_review tiny` | 720 đề nhỏ của phản biện v2 | 11,785 | 0 |
| `quality.scheduling_review tiny` | 3.200 đề nhỏ của phản biện v1 | 13,065 | 0 |

Các lượt kiểm hoàn tất trong giới hạn đặt cho từng tiến trình. Lượt dài nhất quan sát được là 232,681 giây. Đây là kết quả trên một máy, chưa đủ để bảo đảm giới hạn thời gian trên máy chạy tự động. Tệp [kiểm thử tích hợp](test_release.py) còn được chạy tại thư mục làm việc, 21/21 qua và CLI đọc lại cả hai tệp với mã thoát 0.

