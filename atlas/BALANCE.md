# Quản trị bảng cân đối và rủi ro tài chính

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Bản đồ gồm **32 câu hỏi quyết định** trong 12 nhóm. Đối chiếu với 16 đề tài gốc, có ba mô hình giải trực tiếp một phiên bản hẹp của câu hỏi, còn 29 hướng chưa có lời giải riêng trong P01–P16. Đếm theo **đầu ra phải quyết định**. Ví dụ, P04 dùng xác suất vỡ nợ cho trước để phân bổ hạn mức. Việc xây và kiểm định mô hình dự báo xác suất đó là một bài khác.

- **Đã có** chỉ phiên bản giả lập ở `projects/P03`, `projects/P04` hoặc `projects/P08`. Đọc `README.md`, `model.py` và `audit.py` trong từng thư mục để truy ngược phạm vi. **Chưa có** chỉ khoảng trống của 16 đề gốc, kể cả khi đã có kỹ thuật tương tự.
- **Nguồn quốc tế** xác nhận vấn đề đo lường, quy trình hoặc ví dụ công bố trong đúng thị trường và kỳ báo cáo được dẫn. Các phép tối ưu, đối chứng và điều kiện bác bỏ dưới đây là **thiết kế nghiên cứu của nhóm**. Không suy ra ngân hàng được dẫn đã triển khai chúng, hay các ngưỡng nước ngoài áp dụng tại Việt Nam.
- Đây là tài liệu thiết kế thí nghiệm. Không dùng các dòng dưới để phê duyệt tín dụng, giao dịch, ghi sổ dự phòng hay xác nhận tuân thủ. Dữ liệu nêu trong bảng là trường cần giả lập, chưa phải dữ liệu tổ chức đã thu thập.

## 1. Ngân quỹ và thanh khoản

Ba đồng hồ dẫn tới ba quyết định riêng. Ủy ban Basel (BCBS) nêu yêu cầu theo dõi nghĩa vụ [trong ngày, tháng 4/2013](https://www.bis.org/publications/201304-standards-monitoring-tools-intraday-liquidity-management), bộ đệm cho [30 ngày căng thẳng, tháng 1/2013](https://www.bis.org/publications/201301-standards-basel-iii-liquidity-coverage-ratio-and-liquidity-risk-monitoring-tools) và cơ cấu [nguồn vốn ổn định, tháng 10/2014](https://www.bis.org/publications/201410-standards-basel-iii-net-stable-funding-ratio). Xem phần tóm tắt mỗi chuẩn và ví dụ về quản lý bộ đệm ở [ING, Pillar III 2024, mục Funding and liquidity risk](https://ing.com/binaries/content/assets/documents/annual-reports/2024-ing-groep-nv-additional-pillar-iii-report.pdf#page=86).

| Mã và phạm vi | Câu hỏi | Dữ liệu tại lúc chốt | Phương pháp và đối chứng | Thước đo và điểm dừng |
|---|---|---|---|---|
| B01 · Chưa có | Chi lệnh nào trước để giảm đỉnh vay trong ngày? | Giờ nhận, giờ phải trả, số tiền, đồng tiền, số dư đầu ngày, hạn mức từng hệ thống | Tối ưu lịch cuốn chiếu so với đến trước trả trước, cùng quy tắc ưu tiên bắt buộc | Đỉnh thấu chi theo đồng tiền và phút trễ. Loại lịch trễ lệnh bắt buộc hoặc dùng tiền vào chưa quan sát. |
| B02 · Chưa có | Giữ những tài sản thanh khoản chất lượng cao nào cho tỷ lệ bao phủ thanh khoản (LCR)? | Tài sản còn tự do, mức khấu trừ, giới hạn từng loại, dòng ra ròng 30 ngày, chi phí giữ | Tối thiểu hóa chi phí cơ hội bằng quy hoạch tuyến tính so với giữ tỷ trọng cố định | Chi phí mỗi năm và LCR thấp nhất theo kịch bản. Loại tài sản đang cầm cố, báo thiếu nguồn khi không đạt sàn thiết kế. |
| B03 · Chưa có | Huy động theo kỳ hạn nào để duy trì tỷ lệ nguồn vốn ổn định ròng (NSFR)? | Lịch đáo hạn, giá từng nguồn, hệ số vốn ổn định sẵn có và cần có, khả năng phát hành | Lập kế hoạch huy động nhiều kỳ so với tái tục cùng kỳ hạn cũ | Chi phí vốn và NSFR tại từng mốc trong kế hoạch một năm. Chặn đáo hạn dồn cục và nguồn vượt sức huy động. |

## 2. Quản trị tài sản và nguồn vốn (ALM)

[BCBS, SRP31, bản công bố 16/07/2024](https://www.bis.org/committees/bcbs/basel-framework/standard/srp/31/inforce/2026-01-01/published/2024-07-16) bàn về hành vi tiền gửi và quyền trả sớm trong sổ ngân hàng. [ING, bảng EU IRRBBA 2024](https://ing.com/binaries/content/assets/documents/annual-reports/2024-ing-groep-nv-additional-pillar-iii-report.pdf#page=85) mô tả mô hình hành vi tiết kiệm, khoản vay mua nhà và hai góc nhìn thu nhập, giá trị. Nguồn này chỉ đặt bối cảnh cho bài giá tái tục riêng của kho.

| Mã và phạm vi | Câu hỏi | Dữ liệu tại lúc chốt | Phương pháp và đối chứng | Thước đo và điểm dừng |
|---|---|---|---|---|
| B04 · Đã có P03 | Nhóm sổ sắp đáo hạn nào nhận thêm lãi, với kỳ hạn nào? | Gốc, ngày đến hạn trong 30 ngày tới, xác suất tái tục có và không ưu đãi, tiền chuyển nội bộ, biên giá vốn, quỹ và nhu cầu từng kỳ hạn | Chọn tối đa một gói mỗi nhóm bằng tối ưu nguyên so với ưu đãi đều và xếp giá trị biên trên quỹ | Giá trị tăng thêm toàn kỳ hạn, nghìn đồng sau chi phí. Kiểm quỹ và trần nhận gốc từng kỳ hạn, kể cả khi khách nhận hết ưu đãi. |
| B05 · Chưa có | Bao nhiêu số dư không kỳ hạn sẽ còn lại và lãi trả khách điều chỉnh nhanh đến đâu? | Lịch sử số dư theo nhóm mở tài khoản, lãi áp dụng và lãi thị trường theo ngày | Ước lượng riêng đường duy trì số dư và phản ứng lãi suất có độ trễ so với hai hệ số cố định | Sai số tiền còn lại ở tháng 1, 3, 12 và chi phí lãi. Kiểm riêng kỳ tăng và giảm lãi, tách tiền mới khỏi số dư gốc. |
| B06 · Chưa có | Cần thay đổi độ nhạy theo kỳ hạn nào để giảm rủi ro lãi suất sổ ngân hàng? | Dòng tiền theo ngày định giá lại, đường cong từng tiền tệ, hành vi B05, chi phí phòng ngừa | Tối thiểu hóa mức giảm giá trị kinh tế vốn chủ sở hữu dưới nhiều cú sốc so với khớp một độ nhạy chung | Ghi riêng thay đổi giá trị hiện tại và thu nhập lãi thuần 12 tháng. Bác phương án vượt giới hạn thu nhập hoặc chỉ đạt khi đường cong dịch chuyển song song. |

## 3. Chất lượng tín dụng và hạn mức

[BCBS, nguyên tắc quản lý rủi ro tín dụng, tháng 4/2025](https://www.bis.org/publications/202504-guidelines-principles-management-credit-risk) tách cấp, đo lường và kiểm soát tín dụng. [Fed, phương pháp kiểm tra sức chịu đựng tháng 6/2025, mục Retail Credit Cards, bảng 8](https://www.federalreserve.gov/publications/files/2025-june-supervisory-stress-test-methodology.pdf#page=48) là ví dụ mô hình giám sát tại Mỹ. [ING, Pillar III 2024, phần mô hình tín dụng](https://ing.com/binaries/content/assets/documents/annual-reports/2024-ing-groep-nv-additional-pillar-iii-report.pdf#page=28) trình bày riêng xác suất vỡ nợ (PD), dư nợ khi vỡ nợ (EAD) và tỷ lệ tổn thất khi vỡ nợ (LGD).

| Mã và phạm vi | Câu hỏi | Dữ liệu tại lúc chốt | Phương pháp và đối chứng | Thước đo và điểm dừng |
|---|---|---|---|---|
| B07 · Chưa có | PD 12 tháng của các khoản đang hoạt động có được hiệu chỉnh tốt? | Lịch trả nợ, sử dụng hạn mức, thông tin tài chính đã công bố, nhãn vỡ nợ đủ 12 tháng từ lứa cũ | Cây tăng cường có ràng buộc đơn điệu và hiệu chỉnh xác suất so với hồi quy logistic | Sai số bình phương xác suất trung bình và tỷ lệ thực tế trên dự báo từng lứa. Không gán nhãn trả nợ tốt cho hồ sơ bị từ chối. |
| B08 · Đã có P04 | Giữ nguyên, tăng theo một trong hai bậc hay chuyển người xem xét? | PD, sử dụng dự kiến, EAD tăng thêm, LGD, vốn quy ước, địa bàn giả lập, suất xem xét | Tối ưu nhị phân hoặc làm tròn nghiệm thư giãn rồi so với xếp bậc PD và lợi ích trên vốn | Thu ròng tăng thêm trong 12 tháng. Kiểm trần vốn, lỗ kỳ vọng, vùng và số lượt. Báo riêng vượt trần sau biến động dù lịch ban đầu hợp lệ. |
| B09 · Chưa có | Bao nhiêu hạn mức chưa dùng có thể bị rút thêm trước vỡ nợ? | Hạn mức, dư nợ tại mốc, lịch đổi hạn mức, lần rút và ngày vỡ nợ của lứa lịch sử | Mô hình hai phần cho xác suất rút và phần rút có điều kiện so với hệ số chuyển đổi cố định | Sai lệch tổng EAD trên các khoản vỡ nợ và sai số theo mức sử dụng. Xử lý riêng tài khoản đã dùng hết hạn mức để tránh chia cho 0. |

## 4. Thu hồi và tổn thất tín dụng dự kiến

[IFRS Foundation, tóm tắt IFRS 9 tháng 7/2014, tr. 16–19](https://www.ifrs.org/content/dam/ifrs/project/fi-impairment/ifrs-standard/published-documents/project-summary-july-2014.pdf#page=16) giải thích mô hình suy giảm giá trị chung. Kỳ 12 tháng giới hạn **thời điểm có thể xảy ra vỡ nợ**. Thiếu hụt dòng tiền từ biến cố ấy có thể kéo dài hơn. [BCBS, hướng dẫn tháng 12/2015, phần phạm vi](https://www.bis.org/publications/201512-guidelines-guidance-credit-risk-and-accounting-expected-credit-losses) liên hệ quản trị rủi ro và kế toán. Các bài bên dưới chỉ thử phương pháp đo.

| Mã và phạm vi | Câu hỏi | Dữ liệu tại lúc chốt | Phương pháp và đối chứng | Thước đo và điểm dừng |
|---|---|---|---|---|
| B10 · Chưa có | Một hồ sơ đã vỡ nợ còn có thể thu về bao nhiêu, khi nào? | EAD, lịch thu và chi thu hồi, tình trạng tài sản bảo đảm, ngày kết thúc quan sát | Mô hình thời gian tới thu hồi và số tiền theo đợt so với LGD bình quân phân khúc | Sai số tiền thu ròng đã chiết khấu. Giữ thông tin hồ sơ còn mở, không mặc định chúng đã mất sạch hoặc bỏ khỏi mẫu. |
| B11 · Chưa có | Hồ sơ nào cần rà soát vì rủi ro tín dụng có thể đã tăng đáng kể từ ngày ghi nhận ban đầu? | Mức rủi ro gốc và hiện tại trên kỳ hạn so sánh được, cảnh báo, lịch cơ cấu nợ | Xếp hàng rà soát theo biến động rủi ro suốt đời và tín hiệu định tính so với chỉ dùng số ngày quá hạn | Tỷ lệ phát hiện theo kết luận rà soát độc lập, thời gian cảnh báo sớm ở cùng công suất. Không tự chuyển nhóm kế toán bằng thứ hạng. |
| B12 · Chưa có | Bao nhiêu tổn thất tín dụng dự kiến thay đổi khi thêm kịch bản bất lợi? | Dòng tiền hợp đồng và dự kiến thu, lãi chiết khấu, xác suất từng kịch bản, thời hạn đo | Tính thiếu hụt dòng tiền chiết khấu có trọng số so với chỉ một kịch bản trung tâm | Độ lệch theo lứa đã đủ thời gian theo dõi. Trọng số cộng bằng một, không cộng dồn PD tích lũy qua các năm hay tính hai lần khoản thu bảo đảm. |

## 5. Vay mua nhà và tài sản thế chấp

[IMF, đánh giá Canada số 25/244, tháng 7/2025, đoạn 26–31](https://www.imf.org/-/media/files/publications/cr/2025/english/1canea2025008-source-pdf.pdf) nghiên cứu mức dễ tổn thương của người vay mua nhà. [EBA, hướng dẫn 2020/06, đoạn 210 và mục 7.4](https://www.eba.europa.eu/sites/default/files/document_library/Publications/Guidelines/2020/Guidelines%20on%20loan%20origination%20and%20monitoring/884283/EBA%20GL%202020%2006%20Final%20Report%20on%20GL%20on%20loan%20origination%20and%20monitoring.pdf#page=53) nêu điều kiện sử dụng định giá thống kê và vai trò thẩm định viên. [ING, EU IRRBBA 2024](https://ing.com/binaries/content/assets/documents/annual-reports/2024-ing-groep-nv-additional-pillar-iii-report.pdf#page=85) phân biệt hành vi trả trước nhạy và ít nhạy với lãi suất.

| Mã và phạm vi | Câu hỏi | Dữ liệu tại lúc chốt | Phương pháp và đối chứng | Thước đo và điểm dừng |
|---|---|---|---|---|
| B13 · Chưa có | Hộ nào có nguy cơ thiếu dòng tiền khi khoản vay định lại lãi? | Dư nợ, kỳ còn lại, lịch định lại lãi, thu nhập khả dụng, chi thiết yếu, các nghĩa vụ khác | Mô phỏng lịch trả nợ dưới cú sốc lãi suất và thu nhập đồng thời so với chỉ tăng lãi | Tỷ lệ hộ âm tiền sau trả nợ và số tháng dự trữ đủ bù. Tách xác suất thiếu tiền khỏi xác suất vỡ nợ. |
| B14 · Chưa có | Tài sản nào cần thẩm định lại trực tiếp vì sai số đủ lớn để đổi kết luận về mức bảo đảm? | Đặc điểm, địa bàn, giao dịch so sánh đã hoàn tất, thời điểm thẩm định, dư nợ | Hồi quy phân vị giá tài sản và xếp ưu tiên theo độ bất định của tỷ số dư nợ trên giá trị so với cập nhật chỉ số giá vùng | Tỷ lệ bao phủ khoảng giá và tỷ lệ bỏ sót tài sản bị định giá cao. Chuyển chuyên viên khi thiếu tài sản tương đồng, tách giá chào khỏi giá giao dịch. |
| B15 · Chưa có | Tháng nào khoản vay cố định có thể được tất toán trước? | Lịch trả gốc, lãi hợp đồng và lãi tái vay, phí tất toán, tuổi khoản vay, lịch sử vỡ nợ | Mô hình thời gian đến trả sớm có biến cố cạnh tranh là vỡ nợ so với tốc độ trả sớm cố định | Sai số gốc về từng tháng và kỳ hạn bình quân. Kiểm bảo toàn gốc, không cho một khoản vừa tất toán toàn bộ vừa vỡ nợ. |

## 6. Danh mục và tập trung tín dụng

[BCBS, khung kiểm soát khoản cấp tín dụng lớn tháng 4/2014, phần phạm vi](https://www.bis.org/publications/201404-standards-supervisory-framework-measuring-and-controlling-large-exposures) xét cả đối tác riêng và nhóm liên quan. [Deutsche Bank, Form 20-F năm 2024, mục Industry risk management](https://investor-relations.db.com/files/documents/sec-filings-for-financial-results/2024/Form-20-F-2024.pdf#page=190) công bố cách quản lý tổng mức rủi ro theo ngành. P08 dùng các ô sản phẩm, kỳ hạn và vùng giả lập. Hai cách nhóm này trả lời những câu hỏi tập trung khác nhau.

| Mã và phạm vi | Câu hỏi | Dữ liệu tại lúc chốt | Phương pháp và đối chứng | Thước đo và điểm dừng |
|---|---|---|---|---|
| B16 · Đã có P08 | Chuyển bao nhiêu vốn giữa 24 ô khi lỗ lớn có thể xảy ra đồng thời? | Tỷ trọng cũ, biên trước lỗ, phí chuyển và ma trận lỗ theo kịch bản trên 3 sản phẩm × 2 kỳ hạn × 4 vùng | Quy hoạch tuyến tính có phạt CVaR, tức lỗ trung bình ở phần đuôi xấu, so với chia đều khả thi và tối đa hóa riêng lợi nhuận | Báo lợi nhuận sau phí, CVaR và điểm sau phạt riêng trên kịch bản mới. Tỷ trọng cộng bằng một, giữ trần ô, vùng, sản phẩm và lỗ từng kịch bản thiết kế. |
| B17 · Chưa có | Những pháp nhân nào phải được rà soát chung trước khi cộng dư nợ để kiểm tập trung? | Mã thực thể, quyền kiểm soát có ngày hiệu lực, luồng doanh thu phụ thuộc, bảo lãnh, cam kết chưa rút | Dựng đồ thị quan hệ và chuyển cặp nghi vấn cho người kiểm soát so với gom đúng mã pháp nhân | Số nhóm bị tách nhầm và giá trị rủi ro bị bỏ sót. Không gộp tự động toàn bộ chuỗi chỉ vì có giao dịch chung, không đếm khoản vay hai lần. |

## 7. Rủi ro thị trường và đối soát lãi lỗ

Các tài liệu BCBS dùng làm mốc khái niệm gồm [chuẩn tháng 1/2019, phần mô hình nội bộ](https://www.bis.org/publications/201901-standards-minimum-capital-requirements-market-risk), [MAR10, thuật ngữ độ nhạy, bản tháng 3/2020](https://www.bis.org/committees/bcbs/basel-framework/standard/mar/10/inforce/2023-01-01/published/2020-03-27) và [MAR32, kiểm định ngược và quy kết lãi lỗ, bản tháng 12/2019](https://www.bis.org/committees/bcbs/basel-framework/standard/mar/32/inforce/2022-01-01/published/2019-12-15). [HSBC, Risk review 2024, mục Market risk](https://www.hsbc.com/-/files/hsbc/investors/hsbc-results/2024/annual/pdfs/hsbc-holdings-plc/25027-risk-review-2024.pdf#page=75) nêu cách dùng độ nhạy, giá trị chịu rủi ro và phép thử căng thẳng. Bài thử ở đây không tái tạo phép tính vốn thị trường theo quy định.

| Mã và phạm vi | Câu hỏi | Dữ liệu tại lúc chốt | Phương pháp và đối chứng | Thước đo và điểm dừng |
|---|---|---|---|---|
| B18 · Chưa có | Mô hình có bỏ sót lỗ cực đoan khi độ biến động tăng nhanh? | Vị thế cuối ngày, chuỗi giá và biến động, lãi lỗ ngày sau trên vị thế giữ nguyên để chấm | Mô phỏng lịch sử điều chỉnh biến động so với cửa sổ lịch sử cố định, cùng mức tin cậy và kỳ đo | Kiểm tần suất và sự dồn cụm của lỗ vượt phân vị VaR. Chấm chung VaR và lỗ kỳ vọng ở đuôi ES, không xác nhận ES chỉ từ số lần vượt VaR. |
| B19 · Chưa có | Rổ phòng ngừa nào giảm lỗ của sổ quyền chọn dưới cú sốc giá và biến động? | Vị thế, kỳ hạn, bề mặt biến động, chênh lệch giá mua bán, quy mô lô | Tối ưu theo độ nhạy với giá, biến động và độ cong so với chỉ trung hòa biến động giá bậc nhất | Định giá lại đầy đủ trên lưới cú sốc ngoài mẫu. Đo lỗ xấu nhất sau phí, kiểm lô nguyên, thanh khoản và hạn mức. |
| B20 · Chưa có | Ngày nào mô hình rủi ro bỏ sót yếu tố định giá quan trọng? | Vị thế hôm trước, hai bộ giá cùng mốc, lãi lỗ giả định và lãi lỗ do mô hình rủi ro giải thích | Tái định giá lần lượt từng nhóm yếu tố để tìm nguồn chênh lệch so với cờ sai lệch tuyệt đối cố định | Phần dư chưa giải thích, số cảnh báo đúng trong số ca kiểm. Tách giao dịch mới và phí khỏi phép so trên sổ cố định. |

## 8. Đối tác phái sinh, ký quỹ và tài sản bảo đảm

[BCBS, hướng dẫn tháng 12/2024, phần đo và giảm thiểu rủi ro đối tác](https://www.bis.org/publications/202412-guidelines-final-guidelines-counterparty-credit-risk-management) và [mục CRI40 về tài sản đủ điều kiện và khấu trừ](https://www.bis.org/committees/bcbs/basel-consolidated-guidelines/module/cri/40) đặt nền cho hai bài. [BCBS, CPMI và IOSCO, 29/09/2022, kết quả phân tích tháng 3/2020](https://www.bis.org/media-releases/20220929-bcbs-cpmi-iosco-finalise-analysis-margining-practices-during-march-2020-market-turmoil) ghi nhận sức ép từ lệnh gọi ký quỹ trong một đợt biến động cụ thể.

| Mã và phạm vi | Câu hỏi | Dữ liệu tại lúc chốt | Phương pháp và đối chứng | Thước đo và điểm dừng |
|---|---|---|---|---|
| B21 · Chưa có | Khi đối tác yếu đi, giá trị họ phải trả cho ngân hàng có tăng cùng lúc? | Hợp đồng, tập giao dịch được phép bù trừ, lịch ký quỹ, giá thị trường và chỉ báo tín dụng đối tác | Mô phỏng phụ thuộc bất lợi giữa giá trị phải thu và chất lượng đối tác so với mô phỏng độc lập có cùng phân bố biên | Phần tăng rủi ro khi đối tác vỡ nợ và phân vị phơi nhiễm tương lai. Không bù trừ chéo hai tập không có căn cứ hợp đồng. |
| B22 · Chưa có | Chuyển lô tài sản nào cho từng yêu cầu ký quỹ trước hạn? | Tiền mặt và chứng khoán tự do, giá sau khấu trừ, đồng tiền, giờ nhận, quy tắc tiếp nhận, phí chuyển | Quy hoạch nguyên tối thiểu chi phí huy động theo hạn giờ so với dùng tiền trước rồi chọn tài sản dễ chuyển nhất | Chi phí, giá trị còn thiếu và số lệnh trễ. Một lô chỉ được sử dụng trong phạm vi khả dụng, lượng đã khóa phải trừ khỏi B02. |

## 9. Ngoại hối và thanh toán hai đồng tiền

[BIS Quarterly Review, tháng 9/2023, phần kết quả chính từ dữ liệu CLS](https://www.bis.org/publications/qr-202309/bank-positions-fx-swaps-insights-cls) phân tích vị thế hoán đổi ngoại hối. [BCBS, tháng 2/2013, khuyến nghị về rủi ro tiền gốc](https://www.bis.org/publications/201302-guidelines-supervisory-guidance-managing-risks-associated-settlement-foreign-exchange-transactions) giải thích thanh toán đồng thời hai chiều (PvP). [HSBC, Risk review 2024, mục Structural foreign exchange risk in 2024](https://www.hsbc.com/-/files/hsbc/investors/hsbc-results/2024/annual/pdfs/hsbc-holdings-plc/25027-risk-review-2024.pdf#page=86) nêu rủi ro chuyển đổi gắn với đầu tư vào đơn vị ở nước ngoài.

| Mã và phạm vi | Câu hỏi | Dữ liệu tại lúc chốt | Phương pháp và đối chứng | Thước đo và điểm dừng |
|---|---|---|---|---|
| B23 · Chưa có | Phân bổ nhu cầu đảo hạn hoán đổi ngoại hối theo ngày và kỳ hạn nào? | Dòng tiền hai chân theo ngày giá trị, điểm kỳ hạn, hạn mức đối tác, lịch nghỉ từng đồng tiền | Tối ưu kỳ hạn trước kịch bản tăng chi phí và mất một phần khả năng đảo hạn so với luôn chọn kỳ hạn ngắn nhất | Chi phí quy về cùng đồng tiền và thiếu hụt lớn nhất từng ngày. Không dùng bù số dư khác đồng tiền khi chưa có giao dịch chuyển đổi khả thi. |
| B24 · Chưa có | Lệnh nào có thể vào PvP, lệnh còn lại có bao nhiêu tiền gốc đang chịu rủi ro? | Cặp tiền, khả năng tham gia, hạn gửi, giờ không thể hủy lệnh chi và giờ xác nhận tiền về cuối cùng | Tối ưu phân tuyến theo tiền gốc nhân thời gian phơi nhiễm so với tuyến hiện hành trên cùng danh sách đủ điều kiện | Giá trị đỉnh và tiền gốc × giờ theo đối tác. Duy trì ngưỡng rủi ro, vẫn theo dõi thanh khoản và chi phí thay thế khi có PvP. |
| B25 · Chưa có | Độ nhạy tỷ lệ vốn hợp nhất với tỷ giá thay đổi ra sao khi điều chỉnh mức phòng ngừa cơ cấu? | Đầu tư ròng, vốn cổ phần phổ thông cấp 1 (CET1), tài sản có trọng số rủi ro (RWA) theo tiền tệ, chi phí | Tối ưu mức giảm lớn nhất của tỷ lệ CET1 trên RWA dưới cú sốc tỷ giá so với chỉ khớp giá trị tài sản ròng ngoại tệ | Chi phí và mức giảm tỷ lệ tính bằng điểm cơ bản. Phải quy đổi cả tử và mẫu, kiểm tổng hợp nhất sau loại giao dịch nội bộ. |

## 10. Kiểm tra sức chịu đựng và lan truyền cú sốc

[BCBS, nguyên tắc kiểm tra sức chịu đựng tháng 10/2018, phần tổng quan](https://www.bis.org/publications/201810-guidelines-stress-testing-principles) đặt ra yêu cầu về mục tiêu, quản trị, dữ liệu và phương pháp. [IMF, đánh giá khu vực đồng euro số 25/210, tháng 7/2025, đoạn 108–109 và hình 30](https://www.imf.org/-/media/files/publications/cr/2025/english/1eurea2025007.pdf#page=68) minh họa quan hệ hai chiều giữa vốn và thanh khoản. Mô phỏng này cần được hiệu chỉnh riêng nếu thay thị trường hoặc cấu trúc ngân hàng.

| Mã và phạm vi | Câu hỏi | Dữ liệu tại lúc chốt | Phương pháp và đối chứng | Thước đo và điểm dừng |
|---|---|---|---|---|
| B26 · Chưa có | Quý nào vốn chịu sức ép lớn nhất khi tăng trưởng, lãi suất và thất nghiệp cùng đổi? | Bảng cân đối gốc, lịch trả nợ, thu nhập, chi phí, chuyển hạng tín dụng, đường đi kinh tế chung | Dự phóng nhiều quý với quy tắc thay đổi quy mô đã chốt so với giữ quy mô và cơ cấu cố định dưới cùng cú sốc | Đáy tỷ lệ CET1, quý chạm đáy và đóng góp từng khoản. Dừng nếu tài sản khác nợ phải trả cộng vốn chủ sở hữu hoặc lỗ tín dụng bị trừ hai lần. |
| B27 · Chưa có | Cú rút tiền ban đầu khuếch đại thế nào nếu phải bán tài sản, ghi lỗ và chịu thêm áp lực rút? | Tài sản có thể bán, giá theo khối lượng, kỳ hạn về tiền, quy tắc rút và chi phí vốn khi tín nhiệm giảm | Mô phỏng lặp có phản hồi so với một lượt tính riêng thanh khoản và vốn | Ngày hết tiền và lỗ tăng thêm do phản hồi. Báo khi mô hình không hội tụ, không bán lại lượng tài sản đã dùng. |

## 11. Kế hoạch vốn và kiểm tra ngược

[Hướng dẫn ICAAP của ECB, tháng 11/2018, nguyên tắc 3 và đoạn 97 thuộc nguyên tắc 7](https://www.bankingsupervision.europa.eu/ecb/pub/pdf/ssm.icaap_guide_201811.en.pdf#page=38) phân biệt góc nhìn kinh tế và góc nhìn quy định trong tự đánh giá mức đủ vốn, đồng thời đề cập kiểm tra ngược. [BCBS, các thành phần của lập kế hoạch vốn, tháng 1/2014](https://www.bis.org/publications/201401-practices-sound-capital-planning-process-fundamental-elements) là tài liệu về thực hành. Vốn quy ước của P04 và quỹ phân bổ của P08 chưa đại diện cho bảng vốn hợp nhất.

| Mã và phạm vi | Câu hỏi | Dữ liệu tại lúc chốt | Phương pháp và đối chứng | Thước đo và điểm dừng |
|---|---|---|---|---|
| B28 · Chưa có | Tổ hợp cú sốc nhỏ đến đâu thì một ngưỡng mất khả năng duy trì hoạt động bị xuyên thủng? | Hàm phản ứng bảng cân đối, điều kiện thất bại, miền cú sốc khả dĩ và thước đo độ lớn đã chuẩn hóa | Tối thiểu hóa độ lớn cú sốc có ràng buộc thất bại so với quét từng yếu tố riêng lẻ | Kiểm lại điểm xuyên ngưỡng trên mô hình đầy đủ và báo cận nếu có. Nghiệm tìm thấy chưa chắc nhỏ nhất, khoảng cách không cho biết xác suất xảy ra. |
| B29 · Chưa có | Lộ trình vốn nào còn khả thi qua nhiều năm khi hành động cần thời gian phê duyệt? | CET1, RWA theo danh mục, lợi nhuận giữ lại, thời gian và khả năng huy động vốn, sàn nội bộ | Tối ưu hành động theo cây kịch bản so với kế hoạch cố định cùng nguồn lực | Chi phí và dư địa vốn nhỏ nhất từng kỳ. Hai nhánh có cùng lịch sử phải cùng quyết định, không ghi vốn trước ngày có hiệu lực. |

## 12. Rủi ro khí hậu vật lý, chuyển đổi và chất lượng dữ liệu

[Bank of England, kết quả CBES 2021 công bố năm 2022, hộp B và phần tổn thất ngân hàng](https://www.bankofengland.co.uk/stress-testing/2022/results-of-the-2021-climate-biennial-exploratory-scenario) trình bày rủi ro vật lý và chuyển đổi. [ECB, kết quả 08/07/2022, phần dữ liệu phát thải và biến đại diện](https://www.bankingsupervision.europa.eu/press/pr/date/2022/html/ssm.pr220708~565c38d18a.en.html) nêu hạn chế dữ liệu. [HSBC, Risk review 2024, phần rủi ro lũ lụt đối với thế chấp tại Anh](https://www.hsbc.com/-/files/hsbc/investors/hsbc-results/2024/annual/pdfs/hsbc-holdings-plc/25027-risk-review-2024.pdf#page=101) là ví dụ có phạm vi địa lý cụ thể. Các đường khí hậu dưới đây là giả định có điều kiện.

| Mã và phạm vi | Câu hỏi | Dữ liệu tại lúc chốt | Phương pháp và đối chứng | Thước đo và điểm dừng |
|---|---|---|---|---|
| B30 · Chưa có | Danh mục thế chấp nào chịu lỗ nhiều nhất khi ngập lụt và bảo hiểm thay đổi? | Vị trí tài sản giả lập, độ sâu ngập, loại công trình, dư nợ, hạn bảo hiểm và mức miễn thường | Ghép bản đồ nguy cơ với hàm thiệt hại từng tài sản so với dùng rủi ro bình quân địa bàn | Lỗ tín dụng tăng thêm sau bồi thường và tỷ trọng dư nợ không định vị được. Không đồng nhất thiệt hại công trình với tổn thất khoản vay. |
| B31 · Chưa có | Doanh nghiệp nào khó trả nợ khi chi phí carbon tăng và khả năng chuyển giá bị hạn chế? | Sản lượng, phát thải theo phạm vi, đầu vào năng lượng, hợp đồng giá bán, lịch trả nợ, kế hoạch chuyển đổi | Dự phóng dòng tiền theo doanh nghiệp với nhiều mức chuyển chi phí sang khách so với cú sốc đều theo ngành | Tỷ trọng dư nợ có dòng tiền không đủ trả nợ và độ nhạy với giá carbon. Loại giả định cộng chi phí phát thải đã nằm trong giá năng lượng. |
| B32 · Chưa có | Trong hạn mức giờ phân tích, hồ sơ nào đáng lấy thêm số liệu phát thải trước? | Năm và phạm vi công bố, cờ dữ liệu ước tính, độ bất định của biến đại diện, dư nợ, chi phí xác minh | Xếp theo mức kỳ vọng giảm sai số tổn thất trên mỗi giờ so với ưu tiên dư nợ lớn. Thử bằng che dữ liệu đã biết | Sai số tổn thất giảm trên mỗi giờ và tỷ trọng dữ liệu trực tiếp. Kiểm cả trường hợp thiếu có hệ thống, không thay phát thải chưa biết bằng 0. |

## Ba phép kiểm nhỏ trước khi mở rộng

1. **Tách hạn mức và dư nợ ở B09.** Hạn mức 100, dư nợ 40, giả định rút thêm 50% phần chưa sử dụng thì EAD bằng 40 + 0,5 × (100 − 40) = 70. Với PD 2% và LGD 45%, lỗ kỳ vọng một kỳ là 0,63 cùng đơn vị tiền. Phép kiểm đơn kỳ này chưa đủ để lập dự phòng B12.
2. **Khóa tài sản sau phân bổ ở B02 và B22.** Một lô trị giá 100 được chấp nhận ký quỹ sau khấu trừ 10% có thể đáp ứng 90. Nếu đã chuyển cả lô thì lượng tự do còn lại bằng 0. Phần khấu trừ 10 không trở thành tài sản tự do.
3. **Đổi đồng thời tử và mẫu ở B25.** Nếu CET1 và RWA của toàn bộ ví dụ cùng nhân 1,1 do quy đổi thì tỷ lệ 12/100 vẫn bằng 13,2/110, tức 12%. Tỷ lệ nhảy lên 13,2% chỉ vì quên quy đổi mẫu là dấu hiệu sai sổ.

Khi chuyển một câu hỏi thành thí nghiệm, ghi trước ngày chốt, phiên bản dữ liệu, điều kiện thất bại, đối chứng khả thi và chỉ tiêu chính. Ghép cặp hai chính sách trên cùng đầu vào và cùng đường biến động ẩn. Dùng lứa đủ thời gian theo dõi để kiểm dự báo. Với kịch bản chưa từng quan sát, báo độ nhạy theo giả định thay vì gán tần suất lịch sử. Giữ các ca không tìm được lịch, hết thời gian, vượt giới hạn hay thua đối chứng trong mẫu báo cáo.
