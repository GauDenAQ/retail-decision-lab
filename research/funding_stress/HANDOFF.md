# Biên bản kỹ thuật RDL-108

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Ngày 27/12/2026. Đã tự chạy và tái lập trong `research/funding_stress/`. Chờ Leader hoặc người phản biện kiểm độc lập. Giao thức và hai phạm vi bổ sung được ghi trước khi chạy từng phần tương ứng. Mã băm giúp đối chiếu nội dung cục bộ, không chứng minh thời điểm đăng ký công khai.

## Trạng thái

- [Phép chính](PROTOCOL.md) chốt giả thuyết trước khi đo. Mức 20 điểm, hiệu cơ sở +2.416,15 nghìn đồng, thắng / hòa / thua 27 / 1 / 2. Nhu cầu dời ngày 31 cho hiệu −816,36 nghìn, khoảng mô tả chứa 0. Đảo đường biên khiến cả hai kém phương án giữ nguyên.
- [Lưới ba mức](menu/README.md) là phân tích bổ sung. Cả 60 nghiệm qua kiểm cận và phép duyệt ghép hai nửa. Hiệu +2.719,65 nghìn đồng nhưng đỉnh thiếu sau đệm tăng bình quân 223,03 triệu đồng.
- [Phụ phí nguồn bù](bridge/README.md) định giá lại các lịch cũ. Ngưỡng đổi dấu 237,14 điểm năm ở lưới ba mức, chỉ có nghĩa theo giả định tuyến tính và không giới hạn nguồn bù. Không tối ưu lại với phí này.
- Mọi phần dùng chung 30 hạt phát triển 4501–4530. Chỉ tham khảo các thống kê công bố của đợt P03 cũ và [biên bản sự cố](../../pilots/round1/README.md). Không nạp, chọn, đặt hoặc dùng danh sách hạt xác nhận nào. Không thay đổi mã, dữ liệu hay báo cáo cũ. [Nguồn và giới hạn phương pháp](SOURCES.md).

## Bằng chứng chạy

Windows, CPython 3.10.7 trong môi trường dự án, NumPy 2.2.6, SciPy 1.15.3. Xem [các lệnh PowerShell](README.md#chạy-và-kiểm). Mỗi lệnh dưới đây chạy bằng `.venv/Scripts/python.exe -B`. Không cài thêm. Hai thư viện số báo một luồng mỗi thư viện, HiGHS nhận `threads=1`. Thời gian là từng lượt đo cục bộ. Bộ nhớ là đỉnh tập làm việc của tiến trình trên Windows. Dấu trống biểu thị chưa đo riêng.

| Đối số | Mã thoát | Giây thực | Giây CPU | MiB | Kiểm được |
|---|---:|---:|---:|---:|---|
| `-m research.funding_stress.examples` | 0 | | | | Hai phản ví dụ |
| `-m research.funding_stress.study --example 4501` | 0 | 1,965 | | | 1.288.302 lịch hợp lệ, 25 dòng chấm |
| `-m research.funding_stress.study --write` | 0 | 50,335 | 48,938 | 125,54 | Ghi bằng chứng lần đầu |
| `-m research.funding_stress.study --check` | 0 | 58,233 | 55,734 | 125,80 | 30 hạt, 90 cực đại, toàn bộ ba tệp khớp |
| `-m research.funding_stress.menu.batch write` | 0 | 6,297 | 6,016 | 108,98 | Lưới mở rộng và giá hỗ trợ |
| `-m research.funding_stress.menu.batch audit` | 0 | 6,734 | 6,531 | 107,80 | Kiểm lại 60 mục tiêu mà không gọi giải |
| `-m research.funding_stress.menu.batch check` | 0 | 8,552 | 8,172 | 110,96 | Giải lại cả 60, khớp hai tệp |
| `-m research.funding_stress.bridge.cost write` | 0 | 6,656 | 6,547 | 107,78 | Lập sổ gốc sau đệm |
| `-m research.funding_stress.bridge.cost check` | 0 | 6,938 | 6,594 | 107,47 | Dựng lại 4 lịch và mốc giữ nguyên trên 30 hạt |
| `-m pytest -p no:cacheprovider -q research/funding_stress` | 0 | 5,31 | | | 37 kiểm thử, gồm 19 chính, 10 lưới và 8 phụ phí |

`--write` hoặc `write` chỉ để tạo lần đầu ở bản sao thiếu tệp đầu ra. Các lệnh này chủ động từ chối ghi đè. Dùng `check`, `audit` hoặc `--check` với bộ đã bàn giao. Thời gian thay đổi theo tải máy. Các kiểm tra so trên cùng phiên bản nguồn, yêu cầu khớp nội dung sau chuẩn hóa LF. Chưa đánh giá trên hệ điều hành, phiên bản Python hoặc bộ giải khác. Thứ tự chọn giá đối ngẫu có thể thay đổi giữa phiên bản dù nghiệm nguyên có cùng điểm.

## Dấu đối chiếu

| Tệp | SHA-256 sau chuẩn hóa LF |
|---|---|
| `PROTOCOL.md` | `25a660df5e9730bd74e8ac2014cfc9b376441385ea887cf00d3c2dff03fc0bbe` |
| `development.csv` | `e67bb191332f5f4c60b61a084acfc42dd0c11895d2d453951a8e66a61ad2058a` |
| `development.jsonl` | `9de80511203a66959fabb98d1462040dbf26b126d961d7ae505129f3c789fdea` |
| `menu/SCOPE.md` | `8e51ed9c1d2f7e8ebae8c42fd25bc4c72eac42cc05523b40ab13ef11fda525ac` |
| `menu/development.jsonl` | `b827f881321966ad0d88778dd871e56c64aa3377ed059da88b048d54761156a3` |
| `bridge/SCOPE.md` | `3514f91fbe11308f8cb4920c54380ad7b25a60fa491e06d90425d3624a6d388c` |

[Xem tổng hợp chính](summary.json), [toàn lưới](menu/summary.json), [phụ phí](bridge/development.json) để đối chiếu thêm băm mã nguồn của từng phần. Không sửa các tệp `.py` hoặc giao thức trước khi tái lập. Phép kiểm chính băm toàn bộ tệp Python cùng cấp, kể cả tệp kiểm thử, và các phụ thuộc dự án nêu trong [study.py](study.py). Đặt phép kiểm phản biện mới ở thư mục khác.

## Kiểm độc lập cho người học

1. Lấy dòng `seed=4512, scenario=base` của hai lịch bền vững trong CSV, tính lại `gross_k − idle_k − contact_k − bonus_k − internal_cost_k`. Khoản thưởng cho người tự tái tục đã nằm trong `bonus_k`. Gợi ý kết quả chênh −769,99 nghìn đồng.
2. Thử chứng minh vì sao tỷ lệ vượt đệm trong `late` luôn 100% bằng ngày kết thúc của khoản 12 tháng. Đổi giả định cho phép quay vòng thêm một kỳ. Phần nào của chứng minh còn đúng?
3. Đọc [bộ kiểm lưới](menu/review.py), tự cho một bộ giá khác thỏa dấu trên ví dụ bốn nhóm. Đối chiếu số lá cần xét và giá trị tốt nhất. Giá kém làm cận lỏng hơn nhưng không được loại nhầm nghiệm tốt.
4. Dùng S trong [sổ sau đệm](bridge/development.json), tự tính hiệu ở 250 điểm. Giải thích vì sao mức trung bình âm vẫn chưa đủ để kết luận có phương án tốt hơn một cách ổn định.

Không suy diễn sang tình trạng thanh khoản thực tế. Mô hình ghi nhận gốc tăng thêm cuối ngày và không có bảng cân đối đầy đủ, thị trường vốn hoặc giới hạn thanh toán trong ngày.

