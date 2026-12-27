# RDL-52 · Bàn giao nghiên cứu quyền chờ

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Phạm vi** · Chỉ `research/menu_option/`. Đọc bộ sinh P02 và [sổ kiểm độc lập](../../quality/menu/oracle.py). Không sửa mã phát hành, không dùng hạt ngoài 4601–4630, không sử dụng dữ liệu hoặc tài khoản thật. Kết quả mới ở mức phát triển. Leader quyết định nghiệm thu riêng.

## Nhật ký ngày 27/12/2026 giờ Hà Nội

- 11:43 lưu [giao thức](PROTOCOL.md) trước lần chấm đầu. SHA-256 của văn bản UTF-8 chuẩn hóa LF là `dab912565bcd3fdc5d6cc0715b8ef03e482729c459454e184399d34a45ce165b`. Mã kiểm dừng khi văn bản khác. Đây là dấu vết nội bộ, không chứng thực thời điểm bên ngoài.
- 11:50 có kết quả đầu tiên. [Tóm tắt](README.md) và [công thức](METHODS.md) phân biệt lợi ích dự báo, điểm chấm và đường thử đơn lẻ. Kết quả chính giữ nguyên sau khi bổ sung kiểm thử.
- Sau khi đã biết kết quả, thêm [phụ lục](APPENDIX.md) để phân tích hạt thua nhất, tỷ trọng tình huống và chỉ báo nhóm. Đối chiếu băm bảng trước khi tính nhóm. Lệnh giải thích một số đếm không đọc nhãn mục tiêu.
- Hoàn thiện kiểm báo cáo tự động. Đối chiếu bảng chính, bảng độ nhạy, khoản hòa vốn, lãi từng hạt và các xác suất nêu trong ví dụ với số liệu nguồn.

## Chỉ mục dữ liệu

| Tệp | Nội dung và cách đối chiếu |
|---|---|
| [summary.json](summary.json) | `split` gồm 12 hạt ngoài tập học chính. `oof` gồm 30 lượt giữ ngoài luân phiên. Xem `scenes.equal.paired.option_minus_immediate`. |
| [scores.csv](scores.csv) | 1.260 dòng theo hạt, tình huống và phương án ở thiết lập mặc định. `score` tích phân theo K. `observed` và `menu` gắn với một lần rút, `path` chấm riêng lần đó. `p` là xác suất dương ẩn chỉ dùng sau khi chốt. |
| [planning.csv](planning.csv) | 168 dòng cho 42 lượt học và 4 cỡ. `selected` đánh dấu cỡ tối ưu dự báo. `hold_break_even` so cỡ cố định với quyết định ngay, để trống khi m bằng 0. |
| [tables.json](tables.json) | 42 bộ bảng trước chấm ở điều kiện gốc. Mỗi đoạn ghi K đầu, K cuối, mã biểu. Hai đầu đều được tính. Mã −1 là bỏ. Băm gồm đầu vào, thứ tự tập học, điều kiện và bảng phản ứng. |
| [sensitivity.csv](sensitivity.csv) | 12 cấu hình × 4 cách tổng hợp. `error` là tỷ lệ sai mô hình dự kiến, `actual_error` là tỷ lệ dùng khi chấm. `swap` đảo quan hệ giữa phép thử và triển khai. `n_0` đếm quyết định ngay. |
| [diagnostics.json](diagnostics.json) | Phân tích bổ sung. Các tỷ lệ trong `percentages` có đơn vị %. Các xác suất trong `tickets` có đơn vị từ 0 đến 1. |
| [sources.csv](sources.csv) | Bốn nguồn công khai, chỉ rõ phần đã đọc và phạm vi sử dụng. |

Các trường `open`, `loss_open`, `loss_net`, `missed` trong CSV là xác suất trên toàn bộ đường tín hiệu, từ 0 đến 1. `loss_open` đo đồng thời có triển khai và biểu lỗ, chưa tính chi phí thử. `loss_net` tính cả lỗ khi hủy. `gap` lấy cận biết trước trừ điểm. Tiền tính theo nghìn đồng cho 1.000 hồ sơ trong 12 tháng. Dữ liệu chính làm tròn tám chữ số thập phân khi ghi. Bảng phụ giữ mười hai chữ số có nghĩa để bảo toàn xác suất nhỏ.

## Tái lập

Đã dùng Python 3.10.7 trong `.venv`, NumPy 2.2.6, SciPy 1.15.3, pytest 8.4.2. Từ thư mục gốc, đặt `OPENBLAS_NUM_THREADS`, `OMP_NUM_THREADS`, `MKL_NUM_THREADS`, `NUMEXPR_NUM_THREADS` bằng 1 và `PYTHONUTF8` bằng 1. Không cài thêm. Xem [lệnh đầy đủ](README.md).


| Lệnh sau `.venv/Scripts/python.exe -B -m` | Mã thoát | Thời gian một lượt | Đã quan sát |
|---|---:|---:|---|
| `pytest -q -p no:cacheprovider research/menu_option --tb=short` | 0 | 1,87 giây | 88 phép thử qua |
| `research.menu_option.experiment --check` | 0 | 6,82 giây | Năm tệp đầu trùng sau tính lại |
| `research.menu_option.explain --check` | 0 | 1,52 giây | Tệp bổ sung trùng |
| `research.menu_option.explain --seed 4625 --count 7` | 0 | 1,09 giây | Biểu 962, lãi dự báo sau phí 5.205,75 |

Lượt trên kết thúc lúc 12:01. Thời gian gồm khởi động Python, chỉ để ước lượng chi phí tái lập cục bộ. Hai lần tạo dữ liệu bằng `experiment --write` và `explain --write` cũng trả mã 0. Kiểm từng byte văn bản đã chuẩn hóa xuống dòng trong môi trường ghi ở trên, không cam kết cùng chuỗi số trên mọi nền tảng BLAS.

[Trình đối soát](audit.py) kiểm 120 bề mặt, 224.640 ô lãi chưa gồm hành động bỏ, xác suất trả phí của biểu thử và 42 phân phối học. Đã so 138 bộ chính sách bằng công thức nhị thức trực tiếp, 174 tổ hợp dữ liệu và điều kiện, 5.220 dòng điểm kể cả độ nhạy. Các điều kiện sai nhãn không báo trước hoặc đảo thị trường dùng lại chính sách đã khóa. Chỉ lưu điểm chi tiết mặc định trong CSV. Phần nhạy cảm được tính lại trọn vẹn khi chạy lệnh kiểm.

[Kiểm thuật toán](test_option.py) có vét cạn ví dụ nhỏ, thay nhãn tương lai, khóa đọc biến ẩn của hạt đang giải thích, thử sửa hành động hiếm, phí thử, cận và dòng nhiễu. [Kiểm báo cáo](test_evidence.py) tính riêng chênh lệch, khoảng mô tả, đối chiếu các bảng đã viết và kiểm liên kết tệp.

## Đề nghị phản biện

Cần kiểm độc lập giả định tín hiệu được lấy đúng tỷ trọng, trạng thái ổn định sau thử và chi phí theo thời gian. Lợi ích trung bình dương phụ thuộc trọng số ba tình huống. Không có ước lượng tần suất từ dữ liệu thật. Cận biết trước chỉ là cận lý thuyết, chưa có bằng chứng khuyến nghị thay phí. Tất cả kết luận giữ nguyên ở phạm vi phát triển.
