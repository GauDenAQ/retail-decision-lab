# RDL197 · Nhật ký bàn giao

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

- Đã đối chiếu với P07 và P09 gốc, nghiên cứu đổi ca P09 và bộ điều phối lại chiến dịch. Mốc quyết định là khi ca đã chạy một phần, tách khỏi thay đổi lịch trước khi hành động hoặc đổi giờ vào ca.
- Giao diện tại [CONTRACT.md](CONTRACT.md), phương pháp đo tại [PROTOCOL.md](PROTOCOL.md). Có ba tình huống tính tay và 11 mẫu JSON/CSV chuyển riêng cho nhóm giao diện. Hạt 19701 đã được xem trước trong khi phát triển.
- Trước khi đo đủ, `python -B -m pytest research/shift_assignment -q -p no:cacheprovider` báo 16 kiểm thử qua. Bao gồm vét cạn 731 lịch hợp lệ trên 33 đề, 33 giá trị tham chiếu khớp cực đại, trong đó cận tự chạm nghiệm ở 25 đề. Các lỗi phản biện phát triển về nhật ký thay đổi, thứ tự phá hòa và thời lượng ngoài miền đã có kiểm hồi quy.
- Trước lượt phát triển, SHA-256 trên `market.encode(trial._sources())` của 21 tệp là `48d495aa241d444f22ff39930e4ac19bf4e4571b9f5f081e6fa8bdd1d21cd208`. Chuẩn hóa LF. Gồm 15 tệp Python của mô-đun, hợp đồng, giao thức và 4 đầu vào mã của kho. Đây là mốc đo phát triển. Leader quản lý mọi quyết định về mẫu tiếp theo.

## Sổ chính đã lưu

- [Bản nghiên cứu](README.md), [mô hình](METHODS.md), [sổ nguồn](sources.csv), [bài thực hành](EXERCISE.md) và [lời giải](ANSWERS.md) dùng cùng quy ước hẹn, hạn, phí, giờ chờ và cận.
- [Bộ phát triển](development/manifest.json) gồm 120 lượt của 30 hạt và 8 lượt đo tải riêng. Mỗi ca chậm theo vùng chỉ dùng lại lịch chậm độc lập cùng hạt. Tất cả 600 dòng điểm chính được dựng lại từ lịch, gồm cả bước ghép vùng. SHA-256 của [ZIP](development/records.zip) là `c6b91485c13aba355c5e8dff35b609038a5c62cbdaf6dcda49a6c54424c83b0b`. [Tổng hợp](development/summary.json) chuẩn hóa LF có dấu `95c20b8309a57c9878ca476af944e5a7c0df2d3fb818750367cc2fad9d4899da`.
- Trên 30 ca có người nghỉ, ứng viên hơn lịch danh nghĩa bình quân 19.881,47 đồng mô phỏng mỗi ca. Thắng 14, hòa 8, thua 8. Tổng chỉ tăng thêm 1 hồ sơ đúng hạn. Khoảng t mô tả còn chứa 0. Giữ đối chứng danh nghĩa khi thử tiếp. Kết quả phát triển chưa xác nhận hiệu quả ở mẫu mới.
- [Phân tích sau đo](posthoc/README.md) dùng cùng các lịch. Số hẹn hủy hoặc trễ trên 30 phút tăng từ 775 lên 821 trong 1.959 hẹn chưa bắt đầu. Khi thay nhiễu độc lập bằng nhiễu cùng vùng, có ba hạt đổi dấu kỳ vọng.
- [Kiểm lặp](reliability/README.md) trên hai ca chạm giới hạn lưu thêm mười lần giải. Ở standard 19701, lần 4 ghi nhận hai hồ sơ chuyển giữa người 3 và 11, bằng điểm danh nghĩa nhưng khác hiệu điểm thực hiện 119.723 đồng khi chậm độc lập. Không cập nhật lại sổ gốc.
- Nhóm kiểm độc lập RDL201 thông báo đã đối chiếu cả 128 lượt đo, 600 dòng, 120 nhóm hẹn và 30 phân phối theo cặp. Nhóm kiểm thêm mười lần giải trên hai luật nhiễu của phụ lục lặp.
- [Hợp đồng tích hợp](CONTRACT.md) trả dữ liệu chi tiết cho từng hồ sơ. `api.run` mặc định kịch bản `base`, còn dòng lệnh `run` và `stored` mặc định `absence`. Nên truyền tường minh cả cỡ, hạt và tên kịch bản. Giao diện cần dùng chung lịch cho hai kịch bản có cùng thông tin và mở sổ đã lưu nếu cần tái hiện chính xác.

## Các lệnh đã chạy

Từ thư mục gốc, Windows, Python 3.10.7, NumPy 2.2.6, SciPy 1.15.3, một luồng. Tất cả lệnh dưới đây trả mã 0. Các lệnh tạo sổ chỉ dùng một lần, không ghi đè khi thư mục hay tệp đích đã tồn tại.

| Lệnh | Bằng chứng |
|---|---|
| `python -B -m research.shift_assignment panel --out research/shift_assignment/development` | Sinh và chấm bộ phát triển |
| `python -B -m research.shift_assignment check` | Đối chiếu lại 128 bản ghi, bảng quan sát và tổng hợp |
| `python -B -m research.shift_assignment.posthoc.derive --write` | Sinh và kiểm bảng hẹn, độ nhạy tương quan |
| `python -B -m research.shift_assignment.posthoc.derive` | Dựng lại từ sổ chính, so khớp không ghi |
| `python -B -m research.shift_assignment.reliability.study --out research/shift_assignment/reliability/evidence.json` | Lưu và kiểm mười lần giải mới, chấm hai cơ chế nhiễu mỗi lần |
| `python -B -m research.shift_assignment.reliability.study` | Kiểm lại mười lịch trong phụ lục |
| `python -B -m pytest research/shift_assignment -q -p no:cacheprovider` | 20 kiểm thử qua sau khi thêm hai phụ lục |

Đã chạy `example` cho cả ba ca viết tay, `stored` rồi `verify` cho 19727 có người nghỉ. Đối chiếu CSV xuất lại của ba ca viết tay, tám mẫu mô phỏng giao diện và ca 19727. Chưa kiểm phiên bản Python hoặc hệ điều hành khác trong phạm vi gói này. Dấu tệp giúp kiểm tính toàn vẹn so với bản lưu đáng tin, không xác thực thời gian thực hay danh tính người chạy.
