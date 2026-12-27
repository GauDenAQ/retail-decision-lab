# Khách hàng, mạng lưới và tài trợ doanh nghiệp

**Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận**

Mỗi dòng là một câu hỏi có thể bác bỏ. Cột cuối ghi bài gần nhất trong 16 bài nếu có. Mã P chỉ phần có thể dùng lại. Các biến, mô hình và ngưỡng mới là đề xuất. Riêng C24 có [dữ liệu và kết quả thử](invoices/README.md). Nguồn được tra ngày 27/12/2026. Số liệu khảo sát giữ nguyên phạm vi từng nước, không dùng làm tham số cho khách hàng Việt Nam.

## Khả năng tiếp cận dịch vụ

[Global Findex 2025, thông cáo 16/7/2025, đoạn thanh toán cho người bán](https://www.worldbank.org/en/news/press-release/2025/07/16/mobile-phone-technology-powers-saving-surge-in-developing-economies) ghi nhận 42% người trưởng thành ở các nền kinh tế thu nhập thấp và trung bình thanh toán số cho người bán năm 2024, so với 35% năm 2021. [FDIC 2023, hình ES.15](https://www.fdic.gov/household-survey/2023-fdic-national-survey-unbanked-and-underbanked-households-executive-summary#page=19) cho thấy ở Mỹ, tỷ lệ chọn di động làm phương thức truy cập chính là 54,5% ở nhóm có tài khoản nhưng dùng thêm một số dịch vụ ngoài ngân hàng, so với 47,3% ở nhóm được phục vụ đầy đủ theo định nghĩa của khảo sát. Chỉ đếm lượt đăng nhập có thể bỏ sót nhu cầu hỗ trợ.

| Mã | Quyết định và đầu vào giả lập | Đối chứng → ứng viên | Đo và điều kiện dừng | Gần nhất |
|---|---|---|---|---|
| C01 | Đặt điểm tư vấn lưu động theo nơi ở, thời gian đi lại, ca trống | Nơi đông nhất → phủ tối đa có công suất | Khách được phục vụ. Dừng khi vùng xa giảm độ phủ | P14 |
| C02 | Chọn tác vụ giữ ở quầy dựa trên khả năng tự phục vụ và hàng đợi | Chuyển toàn bộ tác vụ đủ điều kiện → tối ưu hai kênh | Phút chờ phân vị 95. Phải còn đường hoàn tất ngoại tuyến | P09 |
| C03 | Hỗ trợ cài đặt cho cửa hàng có thiết bị, mức dùng, giờ bán khác nhau | Ưu tiên doanh số → phân cụm địa lý và thử nghiệm theo cụm | Cửa hàng còn nhận thanh toán sau 90 ngày. Trừ máy trả lại | P11 |
| C04 | Khôi phục quy trình dang dở từ nhật ký từng bước và chất lượng kết nối | Nhắc đồng loạt → chọn bước cần hỗ trợ | Hoàn tất trong 7 ngày. Cấm bỏ qua bước bắt buộc | P05 |
| C05 | Đặt lịch tiếp tiền theo số dư, mệnh giá, ngày nghỉ, quãng đường | Lịch có đệm → tối ưu tồn kho và tuyến chung | Giờ gián đoạn và chi phí. Dừng nếu giảm chi nhờ để thiếu quỹ | P13 |

## Chất lượng hỗ trợ và khó khăn tài chính

Trong [nghiên cứu của FCA, phần kênh liên lạc, FLS 2024](https://www.fca.org.uk/publications/good-and-poor-practice/delivering-vulnerable-customers), 61% khách hàng trong tình cảnh dễ tổn thương cho biết họ có cách liên hệ phù hợp, so với 72% ở nhóm còn lại. [ASIC 24-104MR, các phát hiện từ rà soát bên cho vay mua nhà tại Úc](https://www.asic.gov.au/about-asic/news-centre/find-a-media-release/2024-releases/24-104mr-asic-report-australians-need-better-hardship-support-from-their-lenders) cho biết 35% khách hàng trong phạm vi đánh giá từng bỏ dở ít nhất một lần. Không suy ra việc bỏ dở luôn do thiết kế quy trình. Chỉ mô phỏng nhu cầu do khách tự khai, không suy đoán sức khỏe hay hoàn cảnh để bán hàng.

| Mã | Quyết định và đầu vào giả lập | Đối chứng → ứng viên | Đo và điều kiện dừng | Gần nhất |
|---|---|---|---|---|
| C06 | Giữ chỗ gọi lại theo khung giờ khách xác nhận và kỹ năng | Ai đến trước phục vụ trước → ghép có hạn giờ | Liên hệ thành công. Không gọi khi khách rút yêu cầu | P07 |
| C07 | Chuyển hồ sơ hỗ trợ trả nợ khó khăn cho tổ chuyên môn từ biểu mẫu | Hàng đợi chung → ưu tiên hạn gần có dự phòng | Ngày tới lần tiếp nhận đầu. Dừng nếu quá hạn tăng ở bất kỳ tuyến nào | P09 |
| C08 | Chọn mẫu giải thích phí với độ dài, ngôn ngữ, bài kiểm tra hiểu | Mẫu chung → thử ngẫu nhiên theo mức dễ đọc | Trả lời đúng tình huống bất lợi. Không đánh đổi độ chính xác lấy lượt bấm | P12 |
| C09 | Gộp khiếu nại lặp theo mã vụ, chủ đề và lịch sử chuyển | Mã trùng tuyệt đối → liên kết văn bản có quyền từ chối | Giảm số lần kể lại. Không tự đóng hoặc gộp nhầm vụ | Mới |
| C10 | Đổi nhân sự khi chuyên viên vắng, có hồ sơ cần liên tục | Chia đều tải → tối ưu có phí đổi người | Số hẹn bất lợi tách khỏi điểm sau phí. Giữ người đủ chuyên môn | P07 |

## Gói phí, giữ chân và tích lũy

[FCA Cash Savings Market Review 2023, tr. 38](https://www.fca.org.uk/publication/multi-firm-reviews/cash-savings-market-review-2023.pdf#page=38) đặt lãi nhận được trong quan hệ với đặc tính dịch vụ. [DBS Annual Report 2025, phần Consumer Banking / Wealth Management](https://www.dbs.com/iwov-resources/images/investors/annual-report/dbs-annual-report-2025.pdf?pid=sg-group-pweb-homepage-hero-annual-report#page=21) mô tả lời nhắc dựa trên AI. Nhóm tương tác với lời nhắc có thể vốn đã chủ động hơn. Muốn tách hiệu ứng cần phân nhóm trước khi gửi và tính cả người không mở.

| Mã | Quyết định và đầu vào giả lập | Đối chứng → ứng viên | Đo và điều kiện dừng | Gần nhất |
|---|---|---|---|---|
| C11 | Đề nghị gói dịch vụ theo số lần dùng và phí thực trả | Gói phổ biến → so chi phí theo hồ sơ và quyền lợi dùng được | Chi phí năm của khách. Loại gói bị trội hoàn toàn | P02 |
| C12 | Chọn nhắc đáo hạn theo kỳ, tiền giữ lại, dòng vốn chuyển nội bộ | Nhắc mặc định → phân bổ ngân sách theo tác động tăng thêm | Vốn ngoài ngân hàng giữ ròng. Không coi tự tái tục là thành tích | P03 |
| C13 | Hạn chế liên hệ chồng chéo từ thẻ, tiền gửi và dịch vụ | Chấm riêng từng kênh → tối ưu chung có lựa chọn không gửi | Lợi ích tăng thêm sau chi phí. Tuân thủ cờ đồng ý và trần liên hệ | P01 |
| C14 | Chọn kịch bản hoàn tiền với hoàn trả và dịch chuyển giao dịch | Tỷ lệ phẳng tốt nhất → mốc và trần tối ưu | Chi tiêu tăng ròng sau hoàn trả. Dừng khi vỡ quỹ cam kết | P06 |
| C15 | Can thiệp khi giảm hoạt động theo chuỗi tần suất và mùa vụ | Rủi ro rời bỏ cao nhất → ước lượng tác động giữ chân | Khách còn hoạt động 90 ngày. Tách nghỉ theo mùa và tác động âm | P10 |

## Quản trị dòng tiền doanh nghiệp

[VietinBank eFAST, phần trợ lý số và báo cáo](https://www.vietinbank.vn/vietinbankefast/index.html) nêu dự báo dòng tiền, báo cáo khoản phải thu, phải chi và kết nối phần mềm kế toán. [U.S. Bank, phần hỏi đáp về quản lý dòng tiền](https://www.usbank.com/business-banking/business-resource-center/business-life-stages/managing-a-business.html) mô tả công cụ xem lịch sử 90 ngày và dự báo số dư tới 90 ngày. Phạm vi tính năng công khai không xác lập thời hạn dự báo của VietinBank hoặc sai số thực tế của bất cứ ngân hàng nào.

| Mã | Quyết định và đầu vào giả lập | Đối chứng → ứng viên | Đo và điều kiện dừng | Gần nhất |
|---|---|---|---|---|
| C16 | Cảnh báo thiếu tiền từ lịch thu chi và số dư đầu ngày | Kế hoạch đã biết → dự báo phân vị cuốn chiếu | Ngày báo trước, bỏ sót và báo giả. Chặn mọi dữ liệu ghi nhận muộn | P15 |
| C17 | Ghép khoản thu với hóa đơn theo ngày, mã, số tiền, thanh toán gộp | Ghép tuyệt đối → luồng chi phí nhỏ có nút chờ duyệt | Tổng tiền ghép đúng. Không ghi nhận hai lần, giữ nguyên số dư | Mới |
| C18 | Phân bổ tiền nhàn rỗi theo kỳ hạn và lịch trả lương | Đệm cố định → tối ưu nhiều kỳ có dự trữ | Tiền khả dụng sau chi phí. Dừng nếu thiếu lương trong kịch bản căng | Mới |
| C19 | Lập lịch xử lý tệp lương lớn theo hạn, kích thước và người duyệt | Xếp giờ đến → ưu tiên độ trễ và máy song song | Số lô đúng hạn. Giữ phân quyền và lô nguyên vẹn | P09 |
| C20 | Ưu tiên khoản phải thu cần xác nhận theo ngày hẹn, độ chắc chắn, số liên hệ | Quá hạn dài nhất → tối ưu giá trị thông tin trên phút | Giảm sai số dự báo sau xác nhận. Tách tác động chọn mẫu | P12 |

## Tài trợ thương mại và chuỗi cung ứng

[ADB ngày 15/1/2026, hai đoạn đầu và mô tả mẫu](https://www.adb.org/news/demand-trade-finance-rise-amid-supply-chain-realignment-adb-report) ước tính phần nhu cầu tài trợ thương mại chưa được đáp ứng trên toàn cầu năm 2025 là 2.500 tỷ USD. Khảo sát lấy thông tin giai đoạn 2023–2025 từ hơn 110 đơn vị cung ứng tài trợ. Khoảng trống đó bao gồm nhiều lý do và không thể quy đổi thành doanh thu khả dụng. [HSBC mô tả nhận tiền sớm](https://www.business.hsbc.com/en-gb/solutions/supply-chain-finance) và [VietinBank liệt kê bảo lãnh, LC, bao thanh toán](https://www.vietinbank.vn/doanh-nghiep/san-pham-dich-vu/giai-phap-chuoi-va-nganh/giai-phap-chuoi-cung-ung-31-html). C24 tách riêng một khâu giả định sau khi hóa đơn đã đủ điều kiện.

| Mã | Quyết định và đầu vào giả lập | Đối chứng → ứng viên | Đo và điều kiện dừng | Gần nhất |
|---|---|---|---|---|
| C21 | Chia hồ sơ thư tín dụng theo hạn xuất trình, múi giờ, ngôn ngữ | Theo giờ nhận → lịch kỹ năng có kiểm soát kép | Hồ sơ đúng hạn. Không bỏ kiểm tra chứng từ | P07 |
| C22 | Phát hiện lệch số lượng hoặc đơn vị trong chứng từ tạo giả | So khớp mẫu → trích xuất có tọa độ và bước đối chiếu | Độ bao phủ lỗi trọng yếu. Mọi mâu thuẫn chuyển người duyệt | Mới |
| C23 | Chọn lớp hỗ trợ nhà cung cấp nhỏ hoàn tất hồ sơ | Mời toàn bộ → thử ngẫu nhiên theo cụm bên mua | Hồ sơ hợp lệ tăng thêm trên giờ chuyên viên. Không hạ chuẩn | P05 |
| C24 | Chọn hóa đơn đủ điều kiện theo hạn, vốn và rủi ro chậm trả | Tham lam và tối ưu danh nghĩa → tối ưu kịch bản bất lợi | [30/64 thắng, dừng theo đăng ký](invoices/README.md) | Thử riêng |
| C25 | Đặt lịch rà soát bảo lãnh sắp hết hiệu lực theo hạn và tải | Lịch tuần → phân bổ theo cửa sổ và thời gian bổ sung | Ngày dự phòng tối thiểu. Không tự gia hạn hay từ chối | P09 |

## Chất lượng tư vấn, tiền mặt và phân bổ đầu tư

[DBS Annual Report 2025, Consumer Banking](https://www.dbs.com/annualreports/2025/consumer-banking-wealth-management.html) mô tả kết hợp công nghệ và đội tư vấn. [Báo cáo 2025 của Ngân hàng Anh về phân phối tiền mặt](https://www.bankofengland.co.uk/banknotes/wholesale-cash-supervision/boe-wholesale-cash-distribution-market-oversight-regime-annual-report-2025) mô tả kho, phân loại, phân phối lại và năng lực hạ tầng. C30 là đề xuất phân bổ nguồn lực nội bộ của nhóm khi nhiều sáng kiến cùng cạnh tranh.

| Mã | Quyết định và đầu vào giả lập | Đối chứng → ứng viên | Đo và điều kiện dừng | Gần nhất |
|---|---|---|---|---|
| C26 | Chọn lịch rà soát mục tiêu tiết kiệm theo ngày khách đăng ký và mức độ phức tạp | Chu kỳ chung → hẹn theo nhu cầu và năng lực | Cuộc hẹn hữu ích đúng hạn. Không tự đề xuất danh mục | P07 |
| C27 | Đánh giá lời nhắc lập quỹ dự phòng dựa trên lịch tự chọn | Không nhắc → thử ngẫu nhiên nhiều tần suất | Tích lũy tăng thêm trừ dịch chuyển. Dừng nếu tăng thiếu tiền thiết yếu | P12 |
| C28 | Đặt tồn kho từng mệnh giá theo cơ cấu rút nộp tại quầy | Tỷ trọng tháng trước → tối ưu theo phân phối yêu cầu | Tỷ lệ đáp ứng đúng mệnh giá. Giới hạn két và chuyến | P13 |
| C29 | Chọn kho dự phòng theo luồng quầy, tải phân loại và thời gian gián đoạn | Kho gần nhất → mạng có kịch bản mất một kho | Thời gian khôi phục. Dừng nếu vượt năng lực đường thay thế | P14 |
| C30 | Chọn dự án cải thiện tiếp cận theo nhóm kỹ năng và phụ thuộc | Hoàn vốn nhanh → tối ưu theo quý và kiểm tra lợi ích trùng | Giá trị sau trì hoãn. Không cấp hai lần cùng nhân sự | P16 |

## Kiểm tra trước khi chọn đề tài

1. Với C16, giữ nguyên ảnh chụp dữ liệu tại thời điểm dự báo. Kiểm tra đơn có ngày đáo hạn quá khứ nhưng chỉ được nhập hôm sau. Chấm cả doanh nghiệp không đủ điều kiện nhận cảnh báo ở mẫu số bỏ sót.
2. Với C17, tạo một khoản trả gộp ba hóa đơn, một hóa đơn thanh toán từng phần và hai khoản trùng số tiền không có mã. Phương án phải biết dừng ở lựa chọn chưa phân bổ. Tổng tiền nhận bằng phần đã ghép cộng phần chưa xác định.
3. Với C24, giữ lại một bên mua lớn rồi gây trễ đồng thời hai bên. Xem số đối tác nhận tiền, điểm đúng hạn và mức thiệt hại từng lượt. Chỉ mở nghiên cứu mới sau khi có giả thuyết nghiệp vụ giải thích việc trễ cùng nhau.
