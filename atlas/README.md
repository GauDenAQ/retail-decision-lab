# Phòng nghiên cứu nghiệp vụ ngân hàng

**Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận**

**94 câu hỏi có thể kiểm chứng trong 26 nhóm.** Chỉ mục tìm đề tài bao gồm cả những bài đã có mô hình hẹp trong [16 dự án gốc](https://github.com/GauDenAQ/retail-decision-lab/blob/85a9c9fe5805a4273250d902611afc8729b6f970/FINAL.md). Nhiều câu dùng chung dữ liệu hoặc ràng buộc. Không cộng số dòng với 16 để đếm sản phẩm. Đợt này có một phép thử đối soát ở quy mô nhỏ và một thí nghiệm về hóa đơn đã dừng theo điều kiện công bố trước.

| Muốn tìm hiểu | Bắt đầu từ đâu | Có thể tự kiểm ngay |
|---|---|---|
| Một ngân hàng tại Việt Nam | [VietinBank, báo cáo 2025 và chín tháng 2026](VIETINBANK.md) | 31 mốc số học từ số công bố. Vì sao cộng phí bảo lãnh hai lần làm sai phép so dịch vụ? |
| Dịch vụ khách hàng và doanh nghiệp | [C01–C30, 6 nhóm](CUSTOMERS.md) | C17 giải thích khi nào ghép đơn. C24 thử đánh đổi giữa vốn tập trung và chậm trả |
| Vốn và rủi ro tài chính | [B01–B32, 12 nhóm](BALANCE.md) | Từ kiểm tra số dư tại B04 đến kiểm tra ngược và khí hậu. Đối chiếu P03, P04, P08 |
| Vận hành, dữ liệu và AI | [O01–O32, 8 nhóm](OPERATIONS.md) | Đối chiếu O14 với P11 và O17 với P09. O32 có đề cương kiểm độ tin cậy của trợ lý |

## Chọn đề tài gần hoạt động VietinBank

1. **C17 · Kiểm khớp đơn hàng.** [Thử bỏ ngỏ một khoản thu](receipts/README.md). Dùng mã trùng, dữ liệu đến muộn và giao dịch cùng số tiền để bắt lỗi. Đã đối chiếu 59.169 phép tính trên ma trận nhỏ. Chưa thử quy trình theo tuần ở đề cương A.
2. **O14 · Dịch vụ cho hộ kinh doanh.** Dùng [P11](https://github.com/GauDenAQ/retail-decision-lab/blob/85a9c9fe5805a4273250d902611afc8729b6f970/projects/P11/README.md) làm điểm xuất phát. Phân biệt tăng số dư do chuyển giữa tài khoản với tiền tăng từ bên ngoài. Đề cương B cần giữ đối chứng trước khi quy kết tác động.
3. **O32 · Trợ lý nghiệp vụ.** Đề cương C cố ý cài tài liệu hết hiệu lực, câu ngoài quyền và thông tin mâu thuẫn. Đo tuyên bố đúng nguồn cùng thời gian kiểm lại. Chưa có kiểm chứng hệ thống của bất kỳ ngân hàng nào.
4. **C24 · Tài trợ chuỗi cung ứng.** [Mã nguồn và kết quả](invoices/README.md) cho thấy chỉ 30/64 lượt tăng so với tối ưu danh nghĩa, dưới ngưỡng 32. [Phản ví dụ](invoices/AUDIT.md) giải thích tại sao tăng điểm trong kịch bản xấu nhất vẫn có thể mất thêm 602.000 đồng mô phỏng khi cố định bên mua. Quyết định là dừng.

Chi tiết A, B, C nằm ở [mục 4 trong hồ sơ VietinBank](VIETINBANK.md). Thứ tự phục vụ học và kiểm chứng trên dữ liệu tự sinh. Chưa có căn cứ xếp hạng nhu cầu mua giải pháp hay mức độ cấp bách tại ngân hàng.

[Mở hướng dẫn tra cứu ngoại tuyến](../atlas-reader/README.md) · [Đọc phản biện ba đề cương](REVIEW.md)

## Tổ chức một vòng làm việc

Từ gốc kho GitHub, dùng Python 3.10 trở lên với thư viện chuẩn. [Công cụ phân việc](team.py) đọc trực tiếp các bảng, hỗ trợ tìm kiếm tiếng Việt không dấu và xuất phiếu Markdown hoặc JSON. Lệnh chỉ tạo nội dung giao việc cục bộ. Số nhóm là số chuyên đề, không biểu thị số agent chạy cùng lúc.

```sh
python -B -I -S -X utf8 atlas/team.py --find "hoa don"
python -B -I -S -X utf8 atlas/team.py --task C17
python -B -I -S -X utf8 atlas/team.py --task O32
python -B -I -S -X utf8 atlas/team.py --json
```

| Vai trò trong một tổ | Đầu ra khi nhận một phiếu | Lý do trả lại |
|---|---|---|
| Nghiệp vụ và dữ liệu | Đoạn nguồn, mốc và mẫu số. Từ điển trường dữ liệu, thời điểm quan sát, giới hạn quyền dùng | Suy ra thuật toán hoặc nhu cầu mua hàng từ trang sản phẩm |
| Mô hình và tối ưu | Kịch bản sinh dữ liệu, luật đơn giản tốt nhất, ứng viên, giới hạn vận hành, chi phí và sổ quyết định | Dùng nhãn tương lai, bỏ qua phương án không hành động, đổi ngân sách |
| Phản biện độc lập | Tự tính từ sổ quyết định, giữ riêng mẫu đánh giá, thử dữ liệu lỗi và cú sốc theo nhóm | Dùng lại hàm chấm của tác giả làm bằng chứng duy nhất, bỏ qua các lượt thua |
| Leader | Khóa chỉ tiêu trước khi chấm, lưu mã nguồn, lệnh chạy, trạng thái và phạm vi kết luận | Chưa tái lập, thiếu đối chứng, vượt ràng buộc, không ghi rõ quyết định dừng |

**Bài kiểm năng lực.** Giao hai người hoặc hai agent khác nhau giải thích chênh lệch tăng trưởng lãi dịch vụ trong báo cáo. Sau đó yêu cầu một bên đổi điểm phá hòa C17, bên kia chứng minh tập cặp chắc chắn được giữ nguyên. Cuối cùng, che nhãn chính sách C24 và yêu cầu nhóm tự đưa ra quyết định theo giao thức. Chỉ chuyển sang ca mới nếu cả ba câu có thể kiểm lại từ dữ liệu gốc.

## Chạy bộ kiểm

```sh
python -B -I -S -X utf8 atlas/team.py --check
python -B -I -S -X utf8 atlas/ratios.py --check
python -B -I -S -X utf8 atlas/receipts/check.py
python -B -I -S -X utf8 atlas/invoices/study.py --check
python -B -I -S -X utf8 atlas/invoices/check.py
python -B -I -S -X utf8 atlas/invoices/oracle.py --check
```

Kết quả `STOP` ở C24 đúng với giao thức. Thất bại kỹ thuật sẽ trả mã thoát khác 0. [Cách đánh giá của 16 bài gốc](https://github.com/GauDenAQ/retail-decision-lab/blob/85a9c9fe5805a4273250d902611afc8729b6f970/quality/decision_replay/README.md) có phạm vi và tập kiểm riêng. Nhánh nghiên cứu này bổ sung sau mốc v3.0.0, cần dùng mã mới trên GitHub.

**Giới hạn.** Các ví dụ quốc tế minh họa quyết định cần nghiên cứu trong bối cảnh từng nguồn. Chưa thống kê toàn bộ ngân hàng hoặc mọi loại hình sản phẩm trên thế giới. Đối chiếu nguồn ban đầu và văn bản áp dụng trước bất cứ thử nghiệm thực địa nào. Tài liệu liên kết có thể đổi địa chỉ, yêu cầu trình duyệt hoặc bị giới hạn truy cập. Dữ liệu chép tay trong [ratios.py](ratios.py) ghi rõ phạm vi và không tự cập nhật.
