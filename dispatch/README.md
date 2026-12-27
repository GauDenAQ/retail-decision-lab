# Điều phối lại một lịch đã dự kiến

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

[Diễn tập trên web](https://gaudenaq.github.io/retail-decision-lab/desk/) · [Word](../reports/dispatch/word/README.md) · [PowerPoint](../reports/dispatch/slides/README.md) · [Tái lập trên Windows 3.10 và 3.13](../quality/dispatch_portability/README.md)

Nếu khách rút đồng ý, nhân viên vắng mặt hoặc quỹ bị cắt **trước khi bắt đầu**, có nên giữ lịch hiện tại hay lập lại từ đầu?

```powershell
python -m dispatch.trial run --seed 3701 --profile small --scenario combined --out runs/first-dispatch
python -m dispatch.publication verify
python -m dispatch.report
```

Chạy từ thư mục gốc sau khi cài [môi trường Python](../README.md). Dùng thư mục đích mới cho lệnh đầu. Mở [kết quả 400 lần thay đổi](evidence/REPORT.md) rồi xem [bảng theo từng lịch](evidence/observations.csv).

## Một quyết định có thể làm đổi kết luận

Trên 100 danh mục, phương án có tính phí đổi lịch tăng trung bình 6.995,57 đồng trên 1.000 khách trong 30 ngày. Trung bình trước phí lại **giảm 3.561,31 đồng**. Nếu mức phí thực thấp hơn giả định, tránh thay đổi chưa chắc có giá trị. Kết luận này giữ nguyên các phương án đã tính. Trước khi thí điểm, cần đo riêng thời gian hủy, thay đề xuất và bàn giao. Cũng phải đánh giá lại khi tính cả chi phí vận hành phần mềm.

Mỗi cặp sau đây đều có cùng danh sách đủ điều kiện và cùng nhãn cuối kỳ. P04 chỉ là việc rà soát. Kết quả không nói lên khả năng cấp tín dụng hay doanh thu thực.

| Quyết định | Thông tin được phép dùng | Kiểm lại ở đâu |
|---|---|---|
| Gộp đề xuất P02, P03, P04 | Điều kiện tại đầu kỳ, dự báo, vùng, quyền liên hệ | [Chuyển đổi và quy đổi ra đồng](market.py) |
| Lập lại sau thay đổi | Lịch cũ, quỹ và nhân sự mới, phí xáo trộn | [Mô hình](CONTRACT.md) và [thuật toán](ALGORITHM.md) |
| So sáu phương án | Chỉ so bằng điểm kế hoạch | [Luật chọn](engine.py) và [bộ kiểm riêng](../quality/replan/README.md) |
| Mở kết quả | Lợi ích gộp và thực chi của cùng thế giới mô phỏng | [Giao thức](PROTOCOL.md) và [thống kê độc lập bằng R](../quality/dispatch_stats/README.md) |

## Thử bằng tay

Giữ quỹ 198, có 510 đề xuất tin nhắn, mỗi người một đề xuất. Điểm và khoản giữ chỗ đều bằng 100, ngoại trừ hai đề xuất thứ 481 và 482 có giá 99. Cả 510 chỗ gửi đều trống. Hãy chứng minh điểm tối ưu và thử bộ giải với ví dụ này.

Trong bản khóa, khi các đề xuất hòa về giá trị sau khi trừ giá tài nguyên, việc chỉ mở 480 khách cho bài toán con có thể bỏ sót cả hai đề xuất 99. Bộ giải trả điểm 100 và cận 198. Lịch gồm hai lượt 99 đạt 198, vừa đủ quỹ. **FEASIBLE** chỉ đảm bảo tính khả thi. Ngay trong 400 tình huống, chỉ 5 lần cận chứng nhận điểm kế hoạch đạt tối ưu. [Kiểm phản ví dụ](test_counterexample.py).

## Tái lập đầy đủ

Đã [công bố cam kết danh sách hạt](https://github.com/GauDenAQ/retail-decision-lab/commit/2c3a02d705a961a23156b7c2be1e91f83d0af7af) và [đóng băng mã](https://github.com/GauDenAQ/retail-decision-lab/commit/aa2304f1c0c88b89e8a72ebf395d6e9bdbd686f7) trước khi mở đợt xác nhận. Mã khóa nằm trong [freeze.json](freeze.json). Kiểm bảng CSV không tự chứng minh nguồn gốc lịch.

Với gói đầy đủ từ bản phát hành, đặt `dispatch-400.zip` trong thư mục gốc. Lệnh đầu kiểm lại sổ, nguồn đầu vào và các phép tính bằng hai bộ kiểm. Lệnh thứ hai chạy thêm bộ giải để so từng quyết định.

```powershell
python -m dispatch.publication verify --archive dispatch-400.zip
python -m dispatch.publication verify --archive dispatch-400.zip --resolve
```

Để sinh tất cả từ hạt, không cần tải gói. Lệnh đầu có thể chạy tiếp khi bị gián đoạn. Mỗi lần xuất cần hai tên đích chưa có, đặt gói bên ngoài thư mục bảng.

```powershell
python -m dispatch.trial confirm --out runs/repeat400
python -m dispatch.publication export --source runs/repeat400 --plan dispatch/evidence/seeds.json --folder runs/evaluation400 --archive runs/repeat400.zip
python -m dispatch.publication verify --folder runs/evaluation400 --archive runs/repeat400.zip
python -c "from dispatch.publication import PUBLIC, normalized; from pathlib import Path; assert normalized(PUBLIC/'observations.csv') == normalized(Path('runs/evaluation400/observations.csv'))"
```

Các gói khác thời gian chạy có dấu khác. So sánh bảng đã bỏ thời gian, sau đó so lịch nếu có chênh lệch. Khác nền tảng, phiên bản thư viện hoặc cách phá hòa có thể làm phép so khớp tuyệt đối thất bại. Giữ lại mọi khác biệt để kiểm tra. Không đổi hạt hoặc chọn lần có điểm cao hơn.
