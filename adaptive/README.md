# So sánh chính sách khi dự báo đổi chiều

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

[Mở bảng tương tác](https://gaudenaq.github.io/retail-decision-lab/adaptive/) · [Kết quả đầy đủ](REPORT.md) · [Giao thức](../pilots/CONTRACT.md) · [Đối soát](../quality/crosscheck/README.md) · [Tệp phát hành](https://github.com/GauDenAQ/retail-decision-lab/releases/tag/v2.1.0)

## Ba cách thử một kết luận

1. [Đổi tiêu chí ở P04](https://gaudenaq.github.io/retail-decision-lab/adaptive/?study=reserves&scenario=shift). Mức dự phòng theo vùng cho điểm trung bình cao hơn 257,35 nghìn đồng mỗi năm so với đệm 5%. Chọn **Hai cực tiểu**. Chênh lệch giảm xuống −376,72 và âm ở cả 100 hạt. Bảng hệ quả cho thấy khi mức sử dụng tăng, vốn tổng bị vượt ở 43 hạt, so với 76 hạt ở mức đệm 5% và 13 hạt ở mức đệm 10%. Hạn mức lúc lập kế hoạch và số vốn sử dụng sau đó là hai phép kiểm khác nhau.
2. [Đổi đối chứng ở P03](https://gaudenaq.github.io/retail-decision-lab/adaptive/?study=deposits&vs=uniform&w=0,0,300&scenario=reversal). Khi giá trị vốn đảo chiều, phương án đề xuất hơn đối chứng chính 15.040,29 nghìn đồng, nhưng kém cách mời đồng loạt kỳ 6 tháng 1.225,08 nghìn đồng. Hai phương pháp dùng cùng tập khách mô phỏng. Giá trị thực tế của một đường cong chưa được xác minh.
3. [Chỉ xem dịch chuyển ở P09](https://gaudenaq.github.io/retail-decision-lab/adaptive/?study=shifts&w=0,300,0&scenario=shift). Thay đổi cơ cấu hồ sơ khiến điểm bình quân thấp hơn 26,07 hồ sơ đúng hạn tương đương mỗi ngày. Đặt lại ba trọng số bằng nhau để xem hiệu chính +27,50. Chỉ số đã quy đổi chi phí, khác số hồ sơ thực sự xong đúng hạn trong [nghiên cứu hàng đợi](../studies/queueing/PROTOCOL.md).

Một **hạt** là mã để tái tạo một thế giới mô phỏng. Mỗi nhóm gồm 100 hạt, mỗi hạt có ba tình huống phụ thuộc nhau. Giữ hạt khi đổi đối chứng. Bộ so sánh cho đổi trọng số để phân tích độ nhạy, không huấn luyện lại và không đặt lại quyết định. Mọi thao tác lọc khác thiết kế gốc chỉ dùng mô tả. Không thay chỉ số chính bằng chỉ số đẹp hơn.

## Đọc lại bằng chứng

Dùng Python 3.10 với [thư viện đã chốt](../requirements.lock) tại gốc kho. Trên Windows thay `python` bằng `.\.venv\Scripts\python.exe` khi chưa kích hoạt môi trường. Các lệnh đầu chỉ cần mã nguồn và các bảng đã lưu.

```sh
python -m workbench.revision verify
python -m quality.adaptive.verify --folder adaptive
python -m tools.pilot_report
```

Lệnh đầu kiểm khóa mã, lịch hạt, thứ tự và bảng điểm. Lệnh thứ hai tính lại 82 phép so từ bảng bằng bộ kiểm thống kê riêng. Lệnh cuối xác minh báo cáo và hai tệp web. Ba lệnh này chưa kiểm từng hành động. Để kiểm hành động, tải [adaptive-1500.zip](https://github.com/GauDenAQ/retail-decision-lab/releases/download/v2.1.0/adaptive-1500.zip) vào thư mục gốc và giữ nguyên tệp nén.

```sh
python -m workbench.revision verify --archive adaptive-1500.zip
python -m quality.crosscheck --source adaptive-1500.zip --plan adaptive/pilot-plan.json --check-latest --archive-sha256 3a3e3d02df59454751101fc9ec3da8632a41f3727314b99e4c5328d85ca0b1c6
python -m workbench.revision verify --archive adaptive-1500.zip --resolve
```

Lệnh đầu đọc từng quyết định và tính lại điểm. Lệnh thứ hai dùng cách kiểm khác, chung bộ sinh dữ liệu, để đối soát 8.700 điểm và các điều kiện bắt buộc. Sai khác tuyệt đối lớn nhất dưới 2,41 × 10⁻¹⁰. Đây là kiểm tra của nhóm dự án. Lệnh cuối còn chạy lại bộ giải và so bản ghi chuẩn hóa. Khi lập gói, cả 1.500 lượt đều khớp trên máy phát triển. Mọi sai khác ở môi trường khác cần được ghi lại.

## Tái lập từ đầu

```sh
python -m workbench.revision confirm all --out runs/fresh
python -m workbench.revision publish --plan adaptive/pilot-plan.json --original runs/fresh --amended runs/fresh --folder runs/replica --archive runs/replica.zip
python -m workbench.revision verify --folder runs/replica --archive runs/replica.zip
```

Dùng đường dẫn mới khi đã có bản tổng hợp hoặc ZIP. Tại đây `publish` chỉ ghi tệp cục bộ. So sánh `runs/replica/observations.csv` với [bảng tham chiếu](observations.csv) theo khóa nghiên cứu, hạt, tình huống và phương pháp. So thêm dấu kiểm từng quyết định. Thời gian chạy và đỉnh bộ nhớ phụ thuộc máy nên dấu kiểm cả ZIP có thể khác. Không thay tệp chuẩn bằng lần chạy lại.

## Vì sao có hai khóa mã?

Bộ kiểm đã chặn P03 ở hạt thứ 63 vì nghiệm tham chiếu mâu thuẫn với cận. [Hồ sơ sự cố](../pilots/round1/README.md) giữ trường hợp bị loại, [bản sửa](../repair/deposits/README.md) giải trên miền hữu hạn và dùng lại bộ kiểm cũ. Tất cả 186 quan sát P03 đã qua trước khi dừng đều bị loại. Bốn nhóm còn lại giữ nguyên 1.200 quan sát. Bộ 100 hạt thay thế cho P03 được chốt trước lần xác nhận mới.

- [Cam kết đầu](../pilots/plan.sha256) và [khóa đầu](../pilots/freeze.json) áp dụng cho P02, P04, P09 và P13.
- [Cam kết thay](../pilots/plan-2.sha256) và [khóa mới](../pilots/revision.json) xác định bộ lịch dùng cho [báo cáo](summary.json) và mã P03.
- Thử lại ca phát hiện lỗi, ngoài mẫu xác nhận, bằng `python -m workbench.revision run deposits --seed 135912259 --scenario base --out runs/diagnose-deposits`.

Kết quả chỉ mô tả bộ sinh và ràng buộc đã nêu trong từng giao thức. Năm hiệu chính đo các đơn vị và kỳ khác nhau. Không cộng thành doanh thu, lợi nhuận hoặc dự báo tác động cho một ngân hàng.

## Hai ngưỡng riêng của P09

Trang 9 của [Word](../reports/adaptive/word/Adaptive_Review.docx) thay tỷ trọng **đảo chiều** và chia đều cho hai tình huống còn lại. Điểm trung bình chuyển từ âm sang dương ở khoảng 10,39%. Trang 13 của [PowerPoint](../reports/adaptive/slides/Adaptive_Brief.pptx) thay tỷ trọng **dịch chuyển**. Điểm chuyển từ dương sang âm ở khoảng 67,56%. Hai phép thử đi theo hai hướng khác nhau. Có thể đặt một thanh ở 0% hoặc 100% và lấy trung bình hai đầu theo tỷ lệ để tự tính điểm hòa.
