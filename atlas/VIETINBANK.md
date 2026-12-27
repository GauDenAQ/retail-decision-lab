# VietinBank · Từ số công bố đến ba quyết định có thể kiểm chứng

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Ngày rà soát 27/12/2026 • Phạm vi Việt Nam • Tài liệu phục vụ học tập và thiết kế thử nghiệm.** Phần 1 và 2 đọc số liệu công khai của ngân hàng. Phần 3 và 4 là đề xuất của nhóm nghiên cứu độc lập. Không có dữ liệu khách hàng, xác nhận về quy trình nội bộ, hợp đồng hay quan hệ hợp tác. Cả ba thử nghiệm còn ở bước thiết kế.

**Nên kiểm trước khả năng đối soát đơn hàng với thanh toán.** Có thể tự tạo từng đơn, khoản thu và lần hoàn, biết chính xác sự kiện nào thuộc về nhau và đo thiệt hại khi ghép sai. Tiếp theo là đo phần số dư thực sự tăng thêm sau hỗ trợ hộ kinh doanh. Hướng thứ ba là kiểm độ tin cậy của tài liệu do trợ lý AI đề xuất khi nhân viên phải xử lý nhiều yêu cầu. Thứ tự này dựa vào khả năng kiểm chứng trong phòng thí nghiệm. Chưa có căn cứ xếp hạng nhu cầu mua giải pháp của VietinBank.

## 1. Đọc đúng quy mô và mẫu số

Chạy `python -B -I -S -X utf8 atlas/ratios.py` từ thư mục gốc để [kiểm lại 31 mốc số học](ratios.py). Các số gốc chép tay từ báo cáo và được lưu trong mã. Bộ kiểm bắt sai khác số học, không tự xác thực báo cáo mới.

Khi tra cứu, [danh mục tài chính hợp nhất của VietinBank](https://investor.vietinbank.vn/vi/download.aspx) xếp quý III/2026 đầu danh sách, tiếp theo là bán niên đã soát xét. [Danh mục báo cáo thường niên](https://investor.vietinbank.vn/vi/annualreports.aspx) bắt đầu ở năm 2025. Bản [cập nhật nhà đầu tư ngày 17/11/2026](https://investor.vietinbank.vn/vi/w/cap-nhat-ket-qua-kinh-doanh-quy-iii-va-9-thang-dau-nam-2026) giải thích cơ cấu chỉ tiêu. Số liệu tài chính dưới đây dừng tại **30/09/2026**. Bài viết tháng 12 chỉ bổ sung thông tin về sản phẩm và một số chỉ tiêu vận hành. Không ngoại suy kết quả cả năm 2026.

Các dẫn chiếu dùng số trang của **tệp PDF**, tính bìa là trang 1, và chỉ rõ trang in nếu cần. BCTC là báo cáo tài chính. IR là tài liệu quan hệ nhà đầu tư. Các bảng hợp nhất bao gồm ngân hàng và công ty con. Chỉ tiêu theo kênh hoặc khối kinh doanh giữ nguyên phạm vi nguồn mô tả.

### Vốn, tín dụng và thu nhập

**Dữ kiện công bố.** Các giá trị trong bảng tính bằng **triệu đồng** theo BCTC hợp nhất. Số dư là ảnh chụp cuối ngày, thu nhập và chi phí là tổng trong kỳ.

| Chỉ tiêu | Mốc so sánh | Mốc quan sát | Cách kiểm trực tiếp |
|---|---:|---:|---|
| Tổng tài sản | 2.767.699.300 cuối 2025 | 2.951.844.765 cuối tháng 9/2026 | [BCTC kiểm toán 2025, PDF 8](https://investor.vietinbank.vn/documents/20126/667477/BCTC%20hop%20nhat%20kiem%20toan%20nam%202025_VN.pdf.pdf/4c8eda02-b420-612d-24ac-c12f2bbd3451#page=8) và [BCTC quý III, PDF 3, dòng cuối](https://investor.vietinbank.vn/documents/20126/0/BCTC%2Bhop%2Bnhat%2BQuy%2B3.2026.pdf/705b46cf-4b1f-7981-7487-131330123101?t=1793359141414#page=3) |
| Cho vay khách hàng trước dự phòng | 1.992.272.868 cuối 2025 | 2.141.457.799 cuối tháng 9/2026 | [BCTC quý III, PDF 3, VI.1](https://investor.vietinbank.vn/documents/20126/0/BCTC%2Bhop%2Bnhat%2BQuy%2B3.2026.pdf/705b46cf-4b1f-7981-7487-131330123101?t=1793359141414#page=3) |
| Cho vay khách hàng sau dự phòng | 1.957.462.503 cuối 2025 | 2.100.105.234 cuối tháng 9/2026 | [BCTC quý III, PDF 3, VI và VI.2](https://investor.vietinbank.vn/documents/20126/0/BCTC%2Bhop%2Bnhat%2BQuy%2B3.2026.pdf/705b46cf-4b1f-7981-7487-131330123101?t=1793359141414#page=3) |
| Tiền gửi khách hàng | 1.793.732.057 cuối 2025 | 1.944.301.019 cuối tháng 9/2026 | [BCTC kiểm toán 2025, PDF 9](https://investor.vietinbank.vn/documents/20126/667477/BCTC%20hop%20nhat%20kiem%20toan%20nam%202025_VN.pdf.pdf/4c8eda02-b420-612d-24ac-c12f2bbd3451#page=9) và [BCTC quý III, PDF 4, III](https://investor.vietinbank.vn/documents/20126/0/BCTC%2Bhop%2Bnhat%2BQuy%2B3.2026.pdf/705b46cf-4b1f-7981-7487-131330123101?t=1793359141414#page=4) |
| Chi phí hoạt động, ghi theo độ lớn | 17.388.328 trong 9 tháng 2025 | 19.802.300 trong 9 tháng 2026 | [BCTC quý III, PDF 6, VIII, hai cột lũy kế](https://investor.vietinbank.vn/documents/20126/0/BCTC%2Bhop%2Bnhat%2BQuy%2B3.2026.pdf/705b46cf-4b1f-7981-7487-131330123101?t=1793359141414#page=6) |
| Lợi nhuận trước thuế | 29.534.740 trong 9 tháng 2025 | 39.556.633 trong 9 tháng 2026 | [BCTC quý III, PDF 6, XI](https://investor.vietinbank.vn/documents/20126/0/BCTC%2Bhop%2Bnhat%2BQuy%2B3.2026.pdf/705b46cf-4b1f-7981-7487-131330123101?t=1793359141414#page=6) |
| Lợi nhuận trước thuế của riêng quý III | 10.614.390 năm 2025 | 13.688.528 năm 2026 | [Cùng bảng, dòng XI, hai cột quý](https://investor.vietinbank.vn/documents/20126/0/BCTC%2Bhop%2Bnhat%2BQuy%2B3.2026.pdf/705b46cf-4b1f-7981-7487-131330123101?t=1793359141414#page=6) |

**Phép kiểm của người đọc.** Dùng mốc 31/12/2025 cho ba số dư đầu kỳ và cùng kỳ năm trước cho lợi nhuận. Tăng tổng tài sản là 6,65%, cho vay trước dự phòng 7,49%, tiền gửi 8,39%, lợi nhuận trước thuế lũy kế 33,93%. [Điểm tin ngày 30/10, PDF 2](https://investor.vietinbank.vn/documents/20126/0/Diem%2Btin%2BBCTC%2B3Q2026.pdf/9f814750-b93d-08aa-9d88-6a2031688108?t=1793353491871#page=2) làm tròn lần lượt thành 6,7%, 7,5%, 8,4% và 33,9%. Lợi nhuận trước thuế cả năm 2025 là 43.443.809 triệu đồng, một kỳ dài hơn nên không dùng để tính mức tăng 33,93%. [BCTC kiểm toán 2025, PDF 11, XI](https://investor.vietinbank.vn/documents/20126/667477/BCTC%20hop%20nhat%20kiem%20toan%20nam%202025_VN.pdf.pdf/4c8eda02-b420-612d-24ac-c12f2bbd3451#page=11)

Hai phép kiểm nữa cho thấy tại sao phải lưu tên dòng, phạm vi và kỳ gốc.

- Cột cuối [phụ lục IR, PDF 34, trang in 27](https://investor.vietinbank.vn/documents/20126/0/CTG%2B-%2BCap%2Bnhat%2BKQKD%2B3Q2026%2B%283%29.pdf/60b7dcb5-ce53-5605-ab03-a57ecd2454a0?t=1794910695644#page=34) so với quý II. Ở cột so với năm 2025, dòng tổng tài sản hiện 6,7%, dòng tổng nợ phải trả và nguồn vốn ở cuối hiện 23,7% dù hai cặp số tuyệt đối bằng nhau. Dùng số gốc của [BCTC, PDF 3](https://investor.vietinbank.vn/documents/20126/0/BCTC%2Bhop%2Bnhat%2BQuy%2B3.2026.pdf/705b46cf-4b1f-7981-7487-131330123101?t=1793359141414#page=3) và [PDF 4](https://investor.vietinbank.vn/documents/20126/0/BCTC%2Bhop%2Bnhat%2BQuy%2B3.2026.pdf/705b46cf-4b1f-7981-7487-131330123101?t=1793359141414#page=4) cho cả hai phía cho ra 6,65%. Cần xác minh ô tỷ lệ trước khi nhập tự động vào bảng điều hành.
- Chia cho vay khách hàng trước dự phòng cho tiền gửi khách hàng được 110,14%. [IR, PDF 16, mục tỷ lệ LDR](https://investor.vietinbank.vn/documents/20126/0/CTG%2B-%2BCap%2Bnhat%2BKQKD%2B3Q2026%2B%283%29.pdf/60b7dcb5-ce53-5605-ab03-a57ecd2454a0?t=1794910695644#page=16) nêu 82,9% tại mốc quý III/2026. Chưa có đủ bảng chuyển đổi từ hai dòng trên sang phạm vi tính LDR của nguồn. Không gắn nhãn LDR cho thương số 110,14% hoặc dùng nó để kết luận về tuân thủ.

### Vì sao số dư tiền gửi tăng mà tỷ trọng CASA giảm?

**Dữ kiện công bố.** [Thuyết minh 9, BCTC quý III, PDF 42, trang in 40](https://investor.vietinbank.vn/documents/20126/0/BCTC%2Bhop%2Bnhat%2BQuy%2B3.2026.pdf/705b46cf-4b1f-7981-7487-131330123101?t=1793359141414#page=42) tách riêng bốn dòng tiền gửi. Đơn vị vẫn là triệu đồng.

| Khoản | 31/12/2025 | 30/09/2026 |
|---|---:|---:|
| Không kỳ hạn | 445.508.702 | 440.840.324 |
| Có kỳ hạn | 1.335.632.038 | 1.489.746.730 |
| Vốn chuyên dùng | 5.787.395 | 5.248.573 |
| Ký quỹ | 6.803.922 | 8.465.392 |
| Tổng | 1.793.732.057 | 1.944.301.019 |

**Tái lập để kiểm phạm vi.** Riêng dòng không kỳ hạn chia tổng tiền gửi ở mốc tháng 9 cho 22,67%. Thử lấy tổng trừ dòng có kỳ hạn. Phần còn lại bằng 458.100.019 rồi 454.554.289, tương ứng 25,539% rồi 23,379%. Sau làm tròn, hai cặp này khớp 458 và 455 nghìn tỷ đồng cùng tỷ lệ 25,5% và 23,4% trong [biểu đồ CASA, IR, PDF 10, trang in 06](https://investor.vietinbank.vn/documents/20126/0/CTG%2B-%2BCap%2Bnhat%2BKQKD%2B3Q2026%2B%283%29.pdf/60b7dcb5-ce53-5605-ab03-a57ecd2454a0?t=1794910695644#page=10). Mức giảm tính từ hai tỷ lệ chưa làm tròn là khoảng **2,16 điểm phần trăm**, giải thích vì sao [điểm tin, PDF 2, đoạn tiền gửi](https://investor.vietinbank.vn/documents/20126/0/Diem%2Btin%2BBCTC%2B3Q2026.pdf/9f814750-b93d-08aa-9d88-6a2031688108?t=1793353491871#page=2) ghi 2,2 điểm trong khi trừ hai nhãn in ra chỉ được 2,1.

Trong 150.568.962 triệu đồng tiền gửi tăng thêm, dòng có kỳ hạn tăng 154.114.692, ba dòng còn lại cộng lại giảm 3.545.730. Đây là một cách đối chiếu đúng ở hai mốc. Chưa xác định được công thức phân loại nội bộ hay mức độ có thể sử dụng của tiền ký quỹ. Không có căn cứ cho rằng cùng một nhóm khách đã chuyển đúng số tiền trên từ loại tài khoản này sang loại khác.

**Phân khúc cần phân biệt.** Trên đồ thị, tiền gửi bán lẻ cuối 2025 và cuối quý III/2026 lần lượt là 863 và 938 nghìn tỷ đồng, còn CASA bán lẻ là 178,1 và 160,5 nghìn tỷ đồng. Cùng thời gian, CASA doanh nghiệp vừa và nhỏ tăng từ 124,1 lên 130,5 nghìn tỷ. [IR, PDF 9, cơ cấu tiền gửi](https://investor.vietinbank.vn/documents/20126/0/CTG%2B-%2BCap%2Bnhat%2BKQKD%2B3Q2026%2B%283%29.pdf/60b7dcb5-ce53-5605-ab03-a57ecd2454a0?t=1794910695644#page=9) và [PDF 10, cơ cấu CASA](https://investor.vietinbank.vn/documents/20126/0/CTG%2B-%2BCap%2Bnhat%2BKQKD%2B3Q2026%2B%283%29.pdf/60b7dcb5-ce53-5605-ab03-a57ecd2454a0?t=1794910695644#page=10). Không tự đồng nhất hộ kinh doanh với phân khúc doanh nghiệp vừa và nhỏ. Để phân biệt mùa vụ, thay đổi cơ cấu khách và tác động của một gói dịch vụ cần theo dõi từng nhóm từ trước can thiệp.

### Một khoản phí có thể đổi nhóm nhưng không làm tăng tổng

**Đối chiếu hai cách trình bày.** Trong 9 tháng 2026, [BCTC quý III, PDF 6, I và II](https://investor.vietinbank.vn/documents/20126/0/BCTC%2Bhop%2Bnhat%2BQuy%2B3.2026.pdf/705b46cf-4b1f-7981-7487-131330123101?t=1793359141414#page=6) ghi lãi thuần 61.931.423 và dịch vụ thuần 6.602.168 triệu đồng. [Thuyết minh 14, PDF 45, trang in 43](https://investor.vietinbank.vn/documents/20126/0/BCTC%2Bhop%2Bnhat%2BQuy%2B3.2026.pdf/705b46cf-4b1f-7981-7487-131330123101?t=1793359141414#page=45) xếp 1.826.040 triệu đồng phí bảo lãnh trong nhóm thu nhập lãi và tương tự. [IR, PDF 7](https://investor.vietinbank.vn/documents/20126/0/CTG%2B-%2BCap%2Bnhat%2BKQKD%2B3Q2026%2B%283%29.pdf/60b7dcb5-ce53-5605-ab03-a57ecd2454a0?t=1794910695644#page=7) tách phí này khỏi lãi và gộp vào dịch vụ.

| Cách trình bày 9 tháng 2026 | Lãi thuần | Dịch vụ thuần | Tổng hai nhóm, triệu đồng |
|---|---:|---:|---:|
| BCTC | 61.931.423 | 6.602.168 | 68.533.591 |
| Sau chuyển phí bảo lãnh một lần | 60.105.383 | 8.428.208 | 68.533.591 |

Cùng phép chuyển cho 9 tháng 2025, lấy 4.632.009 cộng 1.380.857 triệu đồng. Dịch vụ thuần tăng 40,17% theo cách gộp và 42,53% theo dòng BCTC. Đối chiếu [IR, PDF 17, trang in 13](https://investor.vietinbank.vn/documents/20126/0/CTG%2B-%2BCap%2Bnhat%2BKQKD%2B3Q2026%2B%283%29.pdf/60b7dcb5-ce53-5605-ab03-a57ecd2454a0?t=1794910695644#page=17) với [phụ lục kết quả, PDF 35, trang in 28](https://investor.vietinbank.vn/documents/20126/0/CTG%2B-%2BCap%2Bnhat%2BKQKD%2B3Q2026%2B%283%29.pdf/60b7dcb5-ce53-5605-ab03-a57ecd2454a0?t=1794910695644#page=35). Khi lập một đề án dịch vụ, tuyệt đối tránh cộng phần bảo lãnh hai lần.

**Thử kiểm tỷ lệ chi phí trên thu nhập (CIR).** Cộng các dòng I–VII ở cột lũy kế của [BCTC, PDF 6](https://investor.vietinbank.vn/documents/20126/0/BCTC%2Bhop%2Bnhat%2BQuy%2B3.2026.pdf/705b46cf-4b1f-7981-7487-131330123101?t=1793359141414#page=6) được 80.140.267 triệu đồng. Lấy 19.802.300 chia tổng này được 24,71%, khớp định nghĩa trong [IR, PDF 36](https://investor.vietinbank.vn/documents/20126/0/CTG%2B-%2BCap%2Bnhat%2BKQKD%2B3Q2026%2B%283%29.pdf/60b7dcb5-ce53-5605-ab03-a57ecd2454a0?t=1794910695644#page=36) và mức 24,7% ở [điểm tin, PDF 3](https://investor.vietinbank.vn/documents/20126/0/Diem%2Btin%2BBCTC%2B3Q2026.pdf/9f814750-b93d-08aa-9d88-6a2031688108?t=1793353491871#page=3). CIR toàn ngân hàng không cho biết chi phí tăng thêm của một lượt hỗ trợ khách.


## 2. Những năng lực ngân hàng đã mô tả công khai

**Định hướng.** Trong năm trọng tâm năm 2026, ngân hàng đề cập đến nguồn vốn, CASA và phí dịch vụ, năng suất của kênh vật lý, vai trò của kênh số, quản trị rủi ro và hiệu quả tại trụ sở chính. [IR, PDF 30, trang in 24](https://investor.vietinbank.vn/documents/20126/0/CTG%2B-%2BCap%2Bnhat%2BKQKD%2B3Q2026%2B%283%29.pdf/60b7dcb5-ce53-5605-ab03-a57ecd2454a0?t=1794910695644#page=30). Đây là định hướng do ngân hàng nêu. Các câu hỏi ở cột phải dưới đây do nhóm nghiên cứu đặt ra.

| Mảng | Dữ kiện và căn cứ | Điều chưa biết cần kiểm |
|---|---|---|
| Bán lẻ số | Báo cáo năm 2025 nêu **8,8 triệu** khách giao dịch thường xuyên trên iPay. [Báo cáo thường niên, PDF 46, trang in 89](https://investor.vietinbank.vn/documents/20126/a90d3d14-49e7-6f23-0e6c-7625baf56018#page=46) | Cửa sổ thời gian và điều kiện nào dùng để tính “thường xuyên”? |
| Người dùng iPay | Biểu đồ sử dụng iPay ghi 10,2 triệu ở mốc 2025 và 11,4 triệu tại mốc 3Q2026. [IR, PDF 20, trang in 16](https://investor.vietinbank.vn/documents/20126/0/CTG%2B-%2BCap%2Bnhat%2BKQKD%2B3Q2026%2B%283%29.pdf/60b7dcb5-ce53-5605-ab03-a57ecd2454a0?t=1794910695644#page=20) | Không lấy hiệu 10,2 và 8,8 triệu làm số khách ngủ đông khi chưa biết định nghĩa và tập giao nhau. |
| Giao dịch iPay | Tỷ trọng iPay trong giao dịch bán lẻ là 95,8% tại mốc 3Q2026. Mốc 2025 là 93,3% sau điều chỉnh theo chú thích ngay dưới biểu đồ. [IR, PDF 20](https://investor.vietinbank.vn/documents/20126/0/CTG%2B-%2BCap%2Bnhat%2BKQKD%2B3Q2026%2B%283%29.pdf/60b7dcb5-ce53-5605-ab03-a57ecd2454a0?t=1794910695644#page=20) | Phải lưu phiên bản định nghĩa chỉ tiêu. Tỷ trọng giao dịch khác tỷ lệ người dùng. |
| Khách tổ chức | Mốc 3Q2026, eFAST ghi 383 nghìn khách tổ chức sử dụng. Biểu đồ bên cạnh ghi 88% cho tỷ lệ giao dịch qua kênh số của **khách tổ chức**. [IR, PDF 21, trang in 17](https://investor.vietinbank.vn/documents/20126/0/CTG%2B-%2BCap%2Bnhat%2BKQKD%2B3Q2026%2B%283%29.pdf/60b7dcb5-ce53-5605-ab03-a57ecd2454a0?t=1794910695644#page=21) | Không kết luận 88% tổ chức dùng eFAST. Đơn vị đếm và phạm vi kênh khác nhau. |
| Nghiệp vụ doanh nghiệp | Trong 10 tháng 2026, tỷ lệ giao dịch số được nêu riêng cho chuyển tiền 98%, thanh toán hóa đơn 97%, giải ngân 91% và chi lương 83%. [Bài ngày 22/12/2026, phần trải nghiệm, đoạn KHDN](https://www.vietinbank.vn/tin-tuc/tin-tuc-va-su-kien/vietinbank-dan-dat-dong-von-kien-tao-dong-luc-phat-trien-ben-vung-20261222065553-00-html) | Cần số lượt gốc để tính tỷ trọng chung. Không lấy trung bình cộng bốn tỷ lệ hay so trực tiếp với 88% của kỳ khác. |
| Hộ kinh doanh | iShop Pro trên iPay Mobile có quản lý đơn hàng, doanh thu, thu chi và phân quyền cho nhân viên. [Giới thiệu ngày 27/07/2026, mục quản lý bán hàng](https://www.vietinbank.vn/ca-nhan/tin-tuc-khcn/vietinbank-ra-mat-khong-gian-so-danh-rieng-cho-ho-kinh-doanh-tren-vietinbank-ipay-mobile-20260727023117-00-html). Bài [ngày 22/12, đoạn về hộ kinh doanh](https://www.vietinbank.vn/tin-tuc/tin-tuc-va-su-kien/vietinbank-dan-dat-dong-von-kien-tao-dong-luc-phat-trien-ben-vung-20261222065553-00-html) tiếp tục nêu Merchant Hub và iShop Pro. | Chưa biết trường nào liên kết được đơn hàng với giao dịch, chất lượng mã tham chiếu hay quyền truy cập. |
| Thanh toán QR | VietinBank mô tả khả năng dùng ứng dụng từ nước xuất phát để thanh toán tại điểm chấp nhận ở Việt Nam qua VietQRGlobal. [Tin ngày 09/12/2026, phần kết nối hệ sinh thái](https://www.vietinbank.vn/vietinbank-cung-cac-doi-tac-mo-rong-ket-noi-thanh-toan-qr-quoc-te-thuc-day-du-lich-va-thuong-mai-tai-viet-nam-20261209030347-00-html) | Đây là lý do để thử nhiều kênh phát sinh sự kiện. Không có kết luận về tỷ lệ lỗi đối soát hoặc thời gian quyết toán thực. |
| Kết nối | Báo cáo năm 2025 ghi 889 đối tác kết nối nền tảng API và hơn 4.000 khách kết nối qua VietinBank ERP. [Báo cáo thường niên, PDF 51, trang in 99](https://investor.vietinbank.vn/documents/20126/a90d3d14-49e7-6f23-0e6c-7625baf56018#page=51) | Không cộng hai số thành quy mô khách duy nhất. Cần biết một đối tác phục vụ bao nhiêu đơn vị và hợp đồng dữ liệu từng kênh. |
| Dịch vụ khách hàng | Năm 2025, trung tâm dịch vụ nêu tỷ lệ giải quyết ngay lần liên hệ đầu 82,1%, tỷ lệ rớt cuộc gọi 0,97%. Cùng trang mô tả hỗ trợ hành trình số bị gián đoạn. [Báo cáo thường niên, PDF 127, trang in 250](https://investor.vietinbank.vn/documents/20126/a90d3d14-49e7-6f23-0e6c-7625baf56018#page=127) | Tách thời gian chờ, kết quả xử lý ngay và việc liên hệ lại. Thiếu mẫu số và cách lấy mẫu để dùng hai tỷ lệ làm chuẩn cho phòng thí nghiệm. |
| Kênh vật lý | Báo cáo năm 2025 ghi chấm dứt hoạt động của 108 phòng giao dịch. [Báo cáo thường niên, PDF 126, trang in 248](https://investor.vietinbank.vn/documents/20126/a90d3d14-49e7-6f23-0e6c-7625baf56018#page=126) | Cần dữ liệu địa lý, công suất thay thế và hành vi đổi điểm để biết tác động tiếp cận dịch vụ. Không suy ra mức phủ ATM. |
| Phân tích và quản trị dữ liệu | Ngân hàng cho biết thành lập Khối Dữ liệu và Trí tuệ nhân tạo vào tháng 3/2025. Báo cáo cùng năm nêu hơn 50 sáng kiến phân tích và AI, xây mới 20 quy tắc chất lượng dữ liệu, cập nhật 17 quy tắc. [Báo cáo thường niên, PDF 52, trang in 101](https://investor.vietinbank.vn/documents/20126/a90d3d14-49e7-6f23-0e6c-7625baf56018#page=52) | Số lượng sáng kiến và quy tắc chưa cho biết tỷ lệ quyết định đúng hoặc lợi ích tăng thêm. |
| Công cụ cho nhân viên | Bài viết [ngày 18/08/2026, phần từ thử nghiệm đến làm chủ chuyển đổi số](https://www.vietinbank.vn/vietinbank-du-lieu-lam-nen-tang-ai-lam-dong-luc-chuyen-doi-so-20260818082602-00-html) nêu hơn 1.100 tác nhân AI trên MyGenie được đưa vào vận hành trong 5 tháng, với nhu cầu từ cá nhân đến nghiệp vụ. | Không đồng nhất số tác nhân với số mô hình riêng, số người dùng hay hệ thống trực tiếp ra quyết định. |
| Lựa chọn sản phẩm | Báo cáo năm 2025 mô tả việc dùng phân tích và học máy để nhận diện khách tiềm năng và gợi ý sản phẩm. [Báo cáo thường niên, PDF 47, trang in 90](https://investor.vietinbank.vn/documents/20126/a90d3d14-49e7-6f23-0e6c-7625baf56018#page=47) | Điểm dự báo mua cao có thể chỉ ra người vốn sẽ mua. Cần đối chứng không tiếp cận để đo tác động. |

**Một ví dụ về mẫu số có thể kiểm tay.** Trong 9 tháng đầu 2026, bảng thanh toán trong nước báo cáo **3.983,80 triệu giao dịch** với **64.107,72 nghìn tỷ đồng** doanh số, tăng lần lượt 24,78% và 17,51% so với cùng kỳ. Nguồn là [bảng ở PDF 44, trang in 35, mục b(i)](https://investor.vietinbank.vn/documents/20126/0/20261125%2B-%2BCTG%2B-%2BChao%2Bban%2BTP%2BRCC%2BDot%2B2.pdf/30080d0f-f02e-ccde-0ab7-6d53a6090b94?t=1795605550364#page=44) thuộc [tài liệu công bố ngày 25/11/2026](https://investor.vietinbank.vn/documents/20126/0/20261125%2B-%2BCTG%2B-%2BChao%2Bban%2BTP%2BRCC%2BDot%2B2.pdf/30080d0f-f02e-ccde-0ab7-6d53a6090b94?t=1795605550364#page=1). Ở đây chỉ dùng thống kê vận hành.

- Quy đổi ra triệu đồng mỗi giao dịch, thương số là `64.107,72 / 3.983,80 ≈ 16,09`. Mức bình quân giảm xấp xỉ `1 − 1,1751 / 1,2478 = 5,83%` so với cùng kỳ. Đây là trung bình trên giao dịch, không mô tả một khách hàng điển hình.
- Cùng bảng cho sáu tháng đầu năm 2.559,99 triệu giao dịch và 43.584,17 nghìn tỷ đồng. Trừ hai kỳ lũy kế cho riêng quý III được 1.423,81 triệu giao dịch và 20.523,55 nghìn tỷ đồng. Không cộng số sáu tháng vào số chín tháng.
- Chưa biết phần giao nhau với giao dịch iPay, eFAST hay QR. Không nhân tổng này với phí giả định hoặc tỷ lệ sai sót đặt trong thử nghiệm để công bố thị trường hay doanh thu. Một số đo tải cần phân bố theo phút và ngày cao điểm.

## 3. Liên hệ với 16 bài đã có

Mã `Pxx` chỉ thư mục `projects/Pxx/` của Retail Decision Lab. Bảng dưới là cách chọn thành phần để tái sử dụng. Mỗi hàng nêu rõ phần còn phải xây, tránh gán tính năng mới cho bản đang có.

| Câu hỏi điều hành | Thành phần có thể tham khảo | Cần bổ sung hoặc kiểm chứng |
|---|---|---|
| Khoản thu vào cửa hàng thuộc đơn nào, việc nào cần người xem? | P11 gói thanh toán, P05 hồ sơ dở dang, P07 phân công theo kỹ năng, P09 hàng đợi | Ghép sự kiện nhiều nguồn, cho phép bỏ ngỏ, theo dõi hoàn trả và lý do chọn. Thử nghiệm A. |
| Hỗ trợ hộ nào tạo thêm giá trị lâu dài với ngân sách cố định? | P01 phân bổ tiếp cận, P02 gói phí, P06 ngân sách thưởng, P10 giữ chân, P11 hộ kinh doanh, P12 thử nghiệm | Tách giao dịch nội bộ khỏi bên ngoài, tính thêm chi phí cơ hội và thời gian sau ưu đãi. Thử nghiệm B. |
| Nên hiện tài liệu nào cho chuyên viên, khi nào cần chuyển người kiểm? | P05 ưu tiên yêu cầu, P07 phân công, P09 bố trí ca, P16 lịch đầu tư | Tra cứu theo quyền và phiên bản có hiệu lực, kiểm khả năng từ chối, đo cả chi phí rà lại. Thử nghiệm C. |
| Tái tục thay đổi nguồn vốn thực có theo từng ngày ra sao? | P03 tiền gửi, P08 rủi ro đuôi, P15 cảnh báo số dư | Dựng sổ kỳ hạn, phân biệt đáo hạn, tái tục, rút ra khỏi hệ thống và chuyển tài khoản. Chỉ đánh giá kịch bản giả lập. |
| Hạn mức mô phỏng phản ứng thế nào khi các ngành cùng chịu cú sốc? | P04 chính sách hạn mức, P08 phân bổ vốn | Kiểm phân phối tổn thất chung và giới hạn sau thực thi. Không định hạn mức cho cá nhân. |
| Nếu dòng khách đổi điểm, địa bàn nào có thể mất tiếp cận? | P13 lịch tiếp quỹ, P14 điểm phục vụ | Tách nhu cầu rút tiền khỏi nhu cầu quầy. Đo riêng năng lực dự phòng, khoảng cách vùng xa và nhu cầu bị che khi máy hết tiền. |

**Lý do chọn ba đề cương dưới đây.** Bằng chứng công khai cho thấy đã có công cụ bán hàng, kết nối, phân tích và trợ lý. Giá trị một nhóm kỹ thuật có thể tự chứng minh nằm ở việc đo sai số, xác định khi nào phải chuyển người, và so với một cách làm đơn giản đủ mạnh. Việc tái tạo một giao diện gợi ý sẽ không tự trả lời được các câu hỏi này.


## 4. Ba đề cương thử nghiệm có thể bác bỏ

**Toàn bộ kích thước mẫu, giá quy đổi, thời hạn và mức chấp nhận trong phần này là lựa chọn thiết kế giả lập. Chưa chạy ba thử nghiệm.** Chúng không mô tả chi phí, quy trình, hạn mức hay cam kết dịch vụ của VietinBank. Mọi mã hộ, mã người, cửa hàng, hồ sơ và tài liệu đều phải tự sinh. Không dùng dữ liệu thật để huấn luyện, kiểm thử hoặc minh họa.

Trước khi sinh mẫu xác nhận, khóa bộ sinh, lịch quan sát, hàm điểm, quy tắc phá hòa, phiên bản phần mềm và cách xử lý khi hết thời gian. Tách hạt phát triển khỏi hạt xác nhận. Không dùng kết quả xác nhận để chọn lại ngưỡng. Mỗi chính sách nhận cùng dữ kiện quan sát được, cùng tài nguyên và cùng nguồn nhiễu ẩn trong một kỳ. Mỗi lần chạy cần để lại tệp đầu vào, quyết định kèm thời điểm, kết quả sau chấm và danh sách vi phạm để một bộ kiểm khác tính lại.

### A. Đơn hàng và thanh toán — khi nào nên để trống một cặp?

**Quyết định và giả thuyết.** Một nhân viên đối soát có 180 phút kiểm tra mỗi ngày giả lập. Mỗi 15 phút, phần mềm gợi ý khoản thu nào khớp đơn nào, khoản nào nên chờ thêm dữ kiện và khoản nào cần người xem trước. Giả thuyết là xét đồng thời những cặp cạnh tranh nhau giảm số phút xử lý trên 1.000 đơn mà không tăng số tuần có ghép sai nghiêm trọng. Bối cảnh đến từ tính năng quản lý đơn và thu chi trong [mô tả iShop Pro](https://www.vietinbank.vn/ca-nhan/tin-tuc-khcn/vietinbank-ra-mat-khong-gian-so-danh-rieng-cho-ho-kinh-doanh-tren-vietinbank-ipay-mobile-20260727023117-00-html) và nhiều kênh nhận thanh toán trong [mô tả QR ngày 09/12/2026](https://www.vietinbank.vn/vietinbank-cung-cac-doi-tac-mo-rong-ket-noi-thanh-toan-qr-quoc-te-thuc-day-du-lich-va-thuong-mai-tai-viet-nam-20261209030347-00-html). Không có bằng chứng về lỗi đối soát tại ngân hàng.

**Phạm vi C17.** C17 có [bộ thử toán học nhỏ](receipts/README.md) để đối chiếu riêng phép ghép một–một. Bộ thử này độc lập với đề cương A. Kết quả ở bài ghép nhỏ không xác nhận hiệu quả đối soát, thời gian chờ hay an toàn vận hành của đề cương đầy đủ chưa chạy.

**Dữ liệu.** Sinh 120 tuần phát triển. Mỗi tuần độc lập gồm 20 cửa hàng giả, mỗi cửa hàng trung bình 10 đơn/ngày trong 7 ngày, cộng 14 ngày quan sát trả lại hoặc hủy. Đơn được tạo trong 8 giờ làm việc, phân bố tập trung vào hai khung cao điểm. Giá lấy từ giỏ 20 mức nguyên, có nhiều đơn trùng số tiền.

| Luồng | Được biết khi ra quyết định | Chỉ bộ chấm được xem |
|---|---|---|
| Đơn | Mã cửa hàng, mã đơn giả, số tiền đồng, giờ lập, giờ bản ghi đến, trạng thái tại thời điểm chốt | Nhóm các khoản thu thật sự thuộc đơn |
| Khoản thu, hoàn | Mã sự kiện, mã kênh, tham chiếu nếu có, số tiền có dấu, đồng tiền, giờ phát sinh và giờ nhận | Mã giao dịch gốc sau khi khử trùng, liên hệ hoàn trả sẽ xuất hiện sau |
| Hàng chờ | Cờ mơ hồ, số phút còn lại, thời điểm bắt đầu xem | Thời gian xác minh thực tế, kết quả đã đối chiếu |

Thử riêng ba chế độ. Bình thường thiếu tham chiếu ở 5% khoản thu. Khi đông khách, dồn 50% số đơn vào một giờ và tăng thiếu tham chiếu lên 25%. Khi kênh chậm, giữ lại 20% bản ghi thêm 45 phút và gửi lặp 5% sự kiện. Trong cả ba chế độ, 5% đơn trả làm hai lần và 3% đơn có sự kiện hoàn. Tỷ lệ này là tham số kiểm độ bền. Khớp theo thông tin có `giờ nhận ≤ giờ quyết định`. Không sửa lịch sử gợi ý sau khi nhận bản ghi muộn.

**Cách giải và đối chứng.** Khóa cặp không cùng cửa hàng hoặc đồng tiền. Khử bản ghi lặp cùng mã một lần. Khoản trả tách, hoàn chưa rõ gốc và tham chiếu mâu thuẫn luôn chuyển kiểm tra. Với phần một đơn – một khoản, so với hai quy tắc công khai cùng quyền bỏ ngỏ.

1. Ghép khi chỉ có một tham chiếu khớp và đúng số tiền. Các trường hợp còn lại xếp theo thời gian đến.
2. Thêm luật gần nhất theo giờ cho cùng số tiền trong 15 phút. Chỉ chọn khi cặp gần nhất là duy nhất ở cả hai phía.

Ứng viên lập đồ thị hai phía, mỗi đỉnh dùng tối đa một lần. Đặt biến nhị phân `xᵢⱼ` cho từng cặp và biến bỏ ngỏ cho mỗi đơn. Ước lượng xác suất sai từ chênh thời gian, độ hiếm của số tiền và độ đầy đủ của tham chiếu trên tập phát triển. Cực tiểu hóa tổng phút rà lại dự kiến cộng chi phí sai quy đổi và chi phí chờ. Dùng ghép cặp chi phí nhỏ nhất có nút bỏ ngỏ. Nếu bỏ cạnh đang chọn mà nghiệm thay thế gần tương đương, chuyển người thay vì phá hòa tùy ý. Chốt ngưỡng bằng tập phát triển. Giả định rà gợi ý mất 0,25 phút, kiểm thủ công 2 phút và sửa một cặp sai mất thêm 20 phút. Thử lại ở mức 5 và 60 phút cho khâu sửa. Người kiểm nhận việc theo hạn gần nhất, giữ nguyên việc đã bắt đầu. Không tự ghi có, trả tiền hay hoàn tiền.

**Chấm và điều kiện dừng.** Chốt một đối chứng chính từ hai luật theo kết quả phát triển và vẫn công bố cả hai. Tính tổng phút nhân viên thực sự dùng, kể cả kiểm gợi ý và xử lý lại sai sót, chia **mọi đơn** rồi nhân 1.000. Ghi riêng số phút tồn và tỷ lệ chưa xong sau 24 giờ. Tiếp tục chấm đến khi xử lý hết sau kỳ để tránh lợi thế giả từ việc bỏ việc sang tuần sau. Mỗi tuần là một quan sát. Lấy 600 tuần mới mỗi chế độ, dùng cùng sự kiện cho các phương án. Xem xét đi tiếp nếu ở cả ba chế độ cận dưới của phần giảm phút vượt 5%, tỷ lệ quá 24 giờ không tăng quá 0,5 điểm phần trăm và không có tuần ghép nhầm nghiêm trọng. Quy ước nghiêm trọng khi gợi ý được đánh dấu đủ tin cậy nhưng sai đơn. Khác cửa hàng, ghi hai lần một khoản, dùng sự kiện tương lai hay vượt 180 phút/ngày đều làm hỏng lượt kiểm ngay.

**Ca bác bỏ.** Cùng cửa hàng có hai đơn 80.000 đồng liên tiếp, sau đó một khoản thu 80.000 đồng thiếu mã. Nếu hai giả thuyết có cùng bằng chứng, thuật toán phải báo mơ hồ. Hoán đổi sự thật ẩn không được làm thay đổi lựa chọn ban đầu. Với tối đa 6 đơn và 6 khoản thu, duyệt hết ghép cặp từng phần để đối chiếu mục tiêu. So lại từng mã, số tiền và đồng hồ từ nhật ký, không gọi lại thuật toán ghép. Đề xuất ghép hết để giảm phút mà sai nhiều hơn phải bị loại.

### B. Hỗ trợ hộ kinh doanh — số dư nào thực sự tăng thêm?

**Quyết định và giả thuyết.** Một nhóm sản phẩm giả lập cần chọn giữa không làm gì, cung cấp hướng dẫn số và thêm một buổi hỗ trợ. Câu hỏi là học tác động tăng thêm có tốt hơn chọn theo doanh số hoặc khả năng tiếp tục hoạt động không. [Các mốc CASA theo phân khúc](https://investor.vietinbank.vn/documents/20126/0/CTG%2B-%2BCap%2Bnhat%2BKQKD%2B3Q2026%2B%283%29.pdf/60b7dcb5-ce53-5605-ab03-a57ecd2454a0?t=1794910695644#page=10) gợi ý cần đo riêng số dư và giao dịch. Chúng không cho biết hiệu quả một chiến dịch.

**Đơn vị và dữ liệu.** Gom mọi tài khoản tổng hợp cùng chủ vào một hộ. Một thị trường giả có 250 hộ, theo dõi 28 ngày trước can thiệp và 90 ngày sau đó. Sinh đơn bán hàng theo ngày trong tuần, mùa vụ, nhà cung cấp, chu kỳ nhập hàng, thu chi bên ngoài, chuyển giữa tài khoản cùng chủ và hoàn trả. Mỗi bút toán có thời điểm ghi nhận và thời điểm sẵn sàng cho mô hình. Chỉ dùng lịch sử đến cuối ngày 0, không dùng số dư sau hỗ trợ hoặc nhãn hoạt động tương lai.

- Sinh 160 thị trường phát triển. Xáo ngẫu nhiên 250 vị trí mỗi thị trường rồi chia 155, 75 và 20 vị trí cho ba nhánh theo thứ tự trên. Hộ đủ điều kiện có xác suất tương ứng 62%, 30% và 8%. Nếu hộ không đủ điều kiện được xếp vào nhánh có hỗ trợ, trả về nhánh không hỗ trợ và bỏ trống suất. Như vậy tối đa dùng 20 buổi và 1.750.000 đồng trong mỗi thị trường phát triển. Chỉ lộ kết quả nhánh đã phân. Tách mẫu theo thị trường để cùng chủ không lọt sang hai tập.
- Tác động có thể dương, bằng 0 hoặc âm. Ưu đãi kết thúc ngày 30. Ghi riêng ngày 31–90 để phát hiện sự suy giảm. Tạo thêm tình huống doanh số tăng do chuyển nội bộ và tình huống người dùng vốn đã duy trì hoạt động bị làm phiền.
- Lưu các kết quả tiềm năng cho cả ba hành động trong bộ chấm khóa kín. Tái sử dụng cùng cú sốc bán hàng và chi tiêu cho ba hành động của một hộ. Đây là đặc quyền khi mô phỏng. Một hồ sơ quan sát thực tế không cho thấy đồng thời ba kết quả ấy.

**Cách định giá giả lập.** Bᵢₜ là tổng số dư cuối ngày của toàn bộ tài khoản cùng chủ trong phạm vi mô phỏng, gồm cả có kỳ hạn để thấy chuyển dịch nội bộ. So với không hỗ trợ, đo

`ΔVᵢ(a) = (r/365) × tổng từ ngày 1 đến 90 của ΔBᵢₜ(a) + ΔMᵢ(a) − ΔCᵢ(a)`.

M là phần thu thanh toán còn lại sau chi phí biến đổi và hoàn trả. C gồm chi phí hỗ trợ, khuyến khích và lao động, mỗi khoản chỉ tính một lần. Đơn vị đồng/hộ/90 ngày. Hệ số quy đổi r = 0,02/năm là giả định về giá trị một đồng số dư tăng thêm, đặt giống nhau giữa tài khoản để không được lợi vì đổi nhãn. Chạy lại ở r = 0 và 0,01. Ghi riêng biến động tiền không kỳ hạn. Không gọi ΔV là lợi nhuận kế toán.

**Kiểm tay.** Chuyển 20 triệu đồng giữa hai tài khoản cùng chủ không đổi tổng B. Nếu ΔM bằng 0, chi phí là 50.000 đồng và số dư tăng đều trong 90 ngày, mức tăng bình quân cần để bù chi phí tại r = 0,02 là `50.000 × 365 / (0,02 × 90) ≈ 10.138.889` đồng. Doanh số vào tài khoản 20 triệu một lần không đủ chứng minh duy trì mức này.

**Học và phân bổ.** Chỉ học tác động trên hộ đủ điều kiện. Với mỗi hộ, mô hình dự báo được huấn luyện trên các thị trường khác. Dùng phần dư chia cho xác suất phân nhánh đã biết để hiệu chỉnh dự báo. Cụ thể, nếu `mₐ(X)` dự báo giá trị tuyệt đối Y theo nhánh a, dùng `mₐ(X) + 1{A=a} × (Y − mₐ(X))/pₐ` rồi lấy hiệu với nhánh 0. Cách hiệu chỉnh dựa trên [Dudík, Langford và Li, ICML 2011, mục 2.2, công thức 1](https://icml.cc/2011/papers/554_icmlpaper.pdf). Việc ấn định số suất theo thị trường và so hai nhánh với nhóm 0 là lựa chọn của đề cương này. Giả định một hộ nhận hỗ trợ không trực tiếp làm thay đổi kết quả tiềm năng của hộ khác. Nếu có lan truyền, phải đổi sang thiết kế theo cụm. Học quy tắc từ các hiệu trên tập phát triển. So với không hỗ trợ, xếp theo doanh số bên ngoài, xếp theo xác suất duy trì và quy tắc P11 trên cùng tập hành động. Mọi chiến lược dùng cùng thông tin, chi phí trần 10.000 đồng cho hướng dẫn hoặc 50.000 đồng cho hỗ trợ có người, quỹ 2 triệu đồng/thị trường và tối đa 20 buổi có người. Mỗi hộ chọn tối đa một nhánh, có thể không dùng hết quỹ. Dùng quy hoạch động theo tiền và số buổi. Kiểm bằng duyệt đủ 729 tổ hợp của 6 hộ.

**Phép bác bỏ.** Khóa đối chứng chính tốt nhất trên tập phát triển. Mỗi chế độ có 300 thị trường mới. Chế độ gốc có hiệu ứng kéo dài, chế độ hai hết tác động từ ngày 31, chế độ ba đảo dấu tác động và tăng gấp đôi số lần chuyển nội bộ. Điểm chính là hiệu giá trị bình quân trên **tất cả 250 hộ**, ghép cặp theo thị trường. Muốn đi tiếp, cận dưới phải dương so với cả không hỗ trợ và đối chứng chính ở chế độ gốc. Trong mỗi chế độ bất lợi, nếu kém không hỗ trợ hoặc tỷ lệ hộ bị giảm số dư sau ngày 30 tăng quá 2 điểm phần trăm thì không mở rộng. Báo riêng nhóm ít giao dịch và nhóm số dư thấp, không dùng nhãn giám sát để định giá. Khi ép hiệu ứng mọi nhánh về 0 và giữ nguyên chi phí, không phương án hỗ trợ nào được có lợi ích dương. Nếu có, dừng để tìm lỗi sổ hoặc rò nhãn.


### C. Trợ lý tra cứu — khi nào chuyên viên nên ngừng tin kết quả đầu tiên?

**Quyết định và giả thuyết.** Với một yêu cầu đến trong ca, hệ thống có ba lựa chọn. Hiện một đoạn tài liệu và căn cứ, xin thêm thông tin, hoặc xếp vào hàng người kiểm. Giả thuyết là lọc phiên bản theo thời gian và quyền xem, sau đó cho phép từ chối khi bằng chứng yếu, sẽ giảm công tra cứu mà vẫn giữ chất lượng khi thay tài liệu giữa ca. Báo cáo [dịch vụ khách hàng năm 2025, trang in 250](https://investor.vietinbank.vn/documents/20126/a90d3d14-49e7-6f23-0e6c-7625baf56018#page=127) và [bài ngày 18/08/2026, phần ứng dụng AI](https://www.vietinbank.vn/vietinbank-du-lieu-lam-nen-tang-ai-lam-dong-luc-chuyen-doi-so-20260818082602-00-html) cho thấy đây là miền ứng dụng có liên quan. Đề cương kiểm một nguyên mẫu riêng, không đánh giá sản phẩm AI của ngân hàng.

**Tạo dữ liệu có đáp án kiểm được.** Tự viết các quy tắc vô hại về trạng thái đơn mô phỏng, giờ hỗ trợ, lịch bảo trì và cách yêu cầu bản sao biên nhận giả. Không chép quy định thật vào bộ sinh. Mỗi thế giới có 50 chủ đề, mỗi chủ đề 2–4 phiên bản, 120 yêu cầu trong ca 360 phút, 6 chuyên viên chia theo kỹ năng và một người kiểm. Mỗi tài liệu có mã, nhóm được xem, kênh áp dụng, thời điểm công bố, khoảng hiệu lực `[bắt đầu, kết thúc)` và mã phiên bản bị thay. Tách nội dung chuẩn đáp án khỏi chỉ mục tìm kiếm.

Tạo câu hỏi gần nghĩa, viết tắt, thiếu kênh hoặc thiếu ngày áp dụng. Một số câu hợp lệ phải trả về “chưa đủ căn cứ”. Ghi rõ thời điểm sự kiện cần tra t và thời điểm trả lời s. Văn bản phải công bố không muộn hơn s, có hiệu lực tại t và đúng quyền tại s. Không dùng ngày mới nhất thay thế hai biến này. Khóa theo họ tài liệu và mốc thay phiên bản, giữ toàn bộ biến thể câu hỏi của cùng tình huống ở một tập duy nhất.

**Đối chứng và ứng viên.** Đầu tiên dùng xếp hạng từ khóa BM25 sau lọc cứng, lấy một kết quả đứng đầu nếu có khớp từ. Đối chứng thứ hai cho người kiểm giả lập xem tối đa ba kết quả đầu đã lọc và tự chọn. Chốt đối chứng an toàn tốn ít phút nhất trên phần phát triển trước khi mở mẫu xác nhận. Ứng viên xếp hạng lại theo khớp chủ đề, phiên bản và điều kiện áp dụng, chỉ hiển thị một đoạn khi đủ căn cứ. Dùng ngưỡng độ tin cậy hiệu chỉnh trên tập phát triển. Nếu có hai tài liệu mâu thuẫn cùng hiệu lực, không dùng điểm tương đồng để quyết định. Việc cần người được xếp theo hạn rồi kỹ năng. Cho mọi phương án cùng quyền truy cập, số người, thời gian nghỉ và giới hạn ca. Thử thêm phiên bản bỏ bước xếp hạng để tách đóng góp của việc lọc khỏi việc học máy. Bản thử chỉ trích đoạn có mã nguồn, không tạo hướng dẫn tự do, gửi trả lời hoặc thao tác tài khoản.

**Đồng hồ và phép đo.** Sinh 120 ca phát triển. Khóa 600 ca mới mỗi chế độ gồm thông thường, thay 20% tài liệu ở phút 180 và một đợt dồn 40% câu hỏi vào 30 phút kèm tăng câu thiếu thông tin. Thời lượng tra cứu, kiểm thủ công và làm lại do bộ sinh cấp theo độ khó. Chọn thời gian cơ sở lần lượt là 1, 4 và 8 phút, nhân đôi ở câu phức tạp. Đếm một gợi ý sai là một việc cần làm lại. Dùng chung các giá trị tiềm năng cho cùng câu hỏi, giấu chúng khỏi bộ phân công. Thử độ nhạy khi thời gian kiểm lại gấp đôi. Dừng nhận việc mới cuối ca, giữ lại số tồn và tính cả phút cần làm nốt vào ca kế. Chấm trên **toàn bộ yêu cầu đến**.

| Chỉ tiêu | Phép tính và điều kiện |
|---|---|
| Công xử lý | Tổng phút của chuyên viên và người kiểm, gồm tra cứu lại và xử lý tiếp, chia cho 120. Cận dưới phần tiết kiệm so với đối chứng chính phải trên 5%. |
| Chứng cứ đúng | So mã và đoạn trích với tập đáp án chấp nhận được theo quyền, thời điểm và kênh. Kiểm cả câu lẽ ra phải hỏi lại. Một lần lộ tài liệu sai quyền, trích tài liệu chưa công bố hay hết hiệu lực cũng chặn thử nghiệm. |
| Mức tự trả lời có căn cứ | Tỷ lệ yêu cầu được gợi ý đúng ngay trên tổng yêu cầu có thể trả lời. Báo song song số bị chuyển người và số chọn sai trên tổng số đã gợi ý. Không có gợi ý thì tỷ lệ chính xác có điều kiện là chưa xác định. |
| Chờ và công bằng | So thời gian đến kết quả hợp lệ ở phân vị 95, gồm cả tồn sang ca tiếp. Không chấp nhận tăng trên 5 phút ở bất kỳ nhóm câu hỏi viết tắt, thiếu dữ kiện, hoặc đủ dữ kiện. |

**Phản ví dụ.** Văn bản cũ có hiệu lực đến trước phút 180. Bản mới hiệu lực từ phút 180 nhưng đến phút 190 mới công bố. Hỏi về sự kiện phút 185 ở thời điểm 186 thì đáp án phải là chưa có nguồn hợp lệ. Câu hỏi ấy tại phút 191 mới được dùng bản mới nếu đúng quyền. Đổi nội dung bản chưa công bố không được làm thay đổi kết quả ở phút 186. Dùng bộ kiểm riêng quét mọi văn bản để tính tập hợp lệ, không dùng lại bộ xếp hạng. Một hệ thống từ chối tất cả cũng phải thua nếu không tiết kiệm công xử lý. Phút giảm trong mô phỏng phụ thuộc giả định về thời gian đọc, chưa phải mức tiết kiệm lao động quan sát được.

### Cách đọc quyết định sau thử nghiệm

1. **Chốt trước khi đo.** Ghi rõ từng nhánh, tham số, hạt, ngưỡng và điều kiện dừng. Công bố cả phương án thua và mọi lần hết thời gian. Chọn đối chứng chính trên phần phát triển bằng quy tắc đã định. Không chọn lại sau khi biết kết quả xác nhận.
2. **Đơn vị độc lập.** So theo cặp trên cùng tuần ở A, cùng thị trường ở B, cùng ca và bộ tài liệu ở C. Với A và C, phần giảm phút bằng `1 − tổng phút ứng viên / tổng phút đối chứng` trên cùng tập dữ liệu. Nếu mẫu số bằng 0, dừng kết luận theo tỷ lệ. Với B, lấy trung bình các hiệu đồng/hộ. Không xem hàng nghìn giao dịch chung một cú sốc là hàng nghìn phép lặp độc lập.
3. **Bất định.** Mỗi đề cương xét riêng. Dùng 20.000 lần lấy mẫu lại theo cặp trên đơn vị độc lập, khôi phục đủ các dòng của một cụm và tính lại chỉ tiêu, kể cả phân vị chờ. Lấy phân vị 0,5% cho cận dưới một phía hoặc 99,5% cho cận trên. Đây là khoảng xấp xỉ trong thế giới giả lập. A và C mỗi bài có ba so sánh chính về phút, B có hai so sánh chính về giá trị. Mức 0,5% mỗi kiểm định dành dư địa cho ba kiểm tra biến cố nghiêm trọng của A hoặc C. Các ngưỡng phụ về độ trễ, bất lợi và nhóm nhỏ là chốt an toàn theo số quan sát, không phải kết luận có ý nghĩa thống kê.
4. **Sai sót hiếm.** Với A và C, một đơn vị được đánh dấu nếu có ít nhất một sự cố nghiêm trọng. Khi quan sát 0 trên 600 đơn vị độc lập cùng phân phối trong **một** chế độ, cận trên một phía 99,5% là `1 − 0,005^(1/600) ≈ 0,879%` vì xác suất thấy 0 sự cố bằng `(1 − p)^600`. Đây là xác suất một tuần hoặc ca có sự cố, không phải tỷ lệ sai trên từng giao dịch. Nếu dùng lại một cụm tài liệu hoặc cùng cú sốc giữa các ca, phải gom cụm và tính lại, không giữ mẫu số 600.
5. **Không đánh tráo kết luận.** Nếu cận lợi ích chưa vượt ngưỡng thì chưa đủ bằng chứng đi tiếp. Nếu phá ràng buộc, làm sai sổ hoặc dùng dữ liệu tương lai, phải dừng và giữ nguyên ca phản ví dụ. Vượt tất cả điều kiện cũng chỉ cho phép đề xuất một vòng kiểm độc lập tiếp theo trên dữ liệu giả.

## 5. Điều kiện để chuyển từ bài học sang hồ sơ đánh giá kỹ thuật

Ba sản phẩm có thể bàn giao lần lượt là bảng gợi ý đối soát kèm lý do bỏ ngỏ, sổ tính tác động và chi phí theo nhóm hộ, và phiếu truy vết phiên bản tài liệu kèm hàng đợi người kiểm. Mỗi sản phẩm phải trả lời được bốn câu hỏi. Phần mềm đã biết gì tại thời điểm quyết định? Lựa chọn nào bị loại vì ràng buộc? Nếu giữ nguyên cách cũ thì kết quả ra sao? Thay giả định nào khiến khuyến nghị đảo chiều?

Khi chưa có một bên sử dụng xác nhận, các thông tin còn thiếu gồm định nghĩa sự kiện, thời gian xử lý, chi phí sai theo mức độ, quyền dùng dữ liệu, khả năng tích hợp và quyền quyết định cuối cùng. Không đưa vào hồ sơ năng lực số tiền tiết kiệm, tỷ lệ chuyển đổi hay quy mô người dùng của ngân hàng như kết quả của nhóm.

**Phạm vi đã kiểm nguồn.** Đã mở bản gốc và xem các trang dẫn ở trên của báo cáo thường niên 2025, báo cáo hợp nhất kiểm toán năm 2025, báo cáo hợp nhất quý III/2026, điểm tin, tài liệu IR và bảng thống kê trong hồ sơ công bố tháng 11. Đã đọc các đoạn công bố sản phẩm trên trang VietinBank. Không kiểm toán lại báo cáo, không thẩm định hồ sơ chào bán, không suy ra điều kiện pháp lý và không xác minh độc lập các tuyên bố vận hành của ngân hàng. Đối chiếu giữa hai tài liệu cùng ngân hàng chỉ kiểm sự nhất quán cách trình bày.
