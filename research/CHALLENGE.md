# Phản biện kỹ thuật trước nghiệm thu P01–P04

**Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận**

Nhóm agent của dự án tự phản biện theo bốn vai trò. Reviewer xây phép thử riêng và tính lại kết quả từ các quyết định đã lưu. Các câu hỏi dưới đây không phải biên bản phỏng vấn nhân viên ngân hàng. Các mã nguồn nghiệp vụ dẫn tới [sổ tài liệu](sources.csv) và [phạm vi xác minh](../RESEARCH.md). Tất cả công thức, ngưỡng và hệ số cụ thể của mô hình là giả định mức D.

## Bốn kết quả được tính lại

Ngày 27/12/2026, nhóm lấy **seed 3127**, phần tử đầu của [danh sách đánh giá đã chốt](../configs/evaluation.json). Mỗi bài dùng 10.000 hồ sơ giả lập. [Mã đối chiếu](../tests/test_counterchecks.py) đọc dữ liệu và từng quyết định, dựng lại các biến ẩn bằng luồng ngẫu nhiên thứ ba, cộng lại dòng tiền rồi đối chiếu với chỉ tiêu đã công bố. Phép tính không gọi bộ giải hoặc hàm chấm của bốn bài. Nó vẫn dùng cùng giả định kinh tế với mô phỏng, nên không đánh giá được giả định có đúng với khách hàng thật hay không.

| Bài và kỳ đo | Đối chứng cơ sở | Phương án đề xuất | Chênh so với cơ sở | So với phương án cạnh tranh |
|---|---:|---:|---:|---|
| P01 · 30 ngày | 9.833,96 | 17.076,18 | +7.242,22 | Cao hơn tham lam theo giá trị 2.502,58 |
| P02 · 12 tháng | −15.209,42 | 262.413,33 | +277.622,74 | Bằng tìm kiếm thay từng bậc |
| P03 · toàn kỳ hạn | 52.752,96 | 98.104,36 | +45.351,39 | Cao hơn xếp theo lợi ích biên 17.847,71 |
| P04 · 12 tháng | 88.489,54 | 119.306,81 | +30.817,27 | Thấp hơn xếp theo lợi ích trên vốn 289,19 |

Đơn vị là nghìn đồng. Chênh lệch được tính trước khi làm tròn. Các dòng khác kỳ đo và có thể tranh cùng khách hàng, nên không cộng thành lợi ích chung. Đây là giá trị kỳ vọng trong kịch bản ẩn. P01 và P04 có nghiệm khả thi. P02 và P03 có chứng nhận tối ưu trên bài dự báo đã mô hình hóa. Chứng nhận đó không bảo đảm đạt kết quả tốt nhất ngoài mẫu. So sánh cả 10 seed bên dưới dùng [bản đánh giá](../reports/evaluation.json).

## P01 · Có nên gọi cho người dễ mua nhất?

**Sản phẩm — Quyết định nào thay đổi?** Đối chứng xếp theo xác suất phản hồi chọn 2.320 lượt. Phân bổ theo giá trị tăng thêm chọn 2.899 lượt, chỉ 730 đề xuất trùng hoàn toàn. Khi A có thể nhận tin nhắn còn B cần cuộc gọi, [ca tính tay](../tests/independent/test_p01.py#L46) cho thấy đổi kênh của A nâng tổng từ 150 lên 225. AR25 tr. 90, 109 và AI26 cung cấp bối cảnh gợi ý sản phẩm. Cơ chế phân bổ ở đây do nhóm thiết kế.

**Rủi ro — Cả chiến dịch tốt lên thì mọi người đều hưởng lợi?** Trong seed 3127, mô hình ẩn cho bốn người có xác suất mua thấp hơn sau liên hệ. Cả 10 seed thắng tham lam theo giá trị ở quy mô chuẩn, nhưng [thử riêng 40 quần thể nhỏ](QA.md) có bốn lần thua. Cần nhóm không liên hệ và chỉ tiêu từ chối, khiếu nại nếu cân nhắc thử nghiệm.

**Kỹ thuật — Khi sắp hết thời gian, có thể bỏ bớt đề xuất?** Chỉ có thông tin trước chiến dịch, đồng ý tiếp thị, tần suất, đặc điểm sử dụng và ước lượng hai xác suất. [Ca giới hạn thời gian và cắt một lựa chọn](../tests/independent/test_p01.py#L154) còn khả thi nhưng hụt mức 225. [Chia khối](../tests/independent/test_p01.py#L293) giữ được tổng quỹ nhưng mất cơ hội dành vốn cho khối sau. Phải báo trạng thái và cận phù hợp.

**Tài chính — Đã giữ quỹ thì còn trừ ưu đãi lúc dùng?** [Tính lại từng đề xuất](../tests/test_counterchecks.py#L38) cho mức cam kết 24.999,25 và chi kỳ vọng 6.666,79. Cam kết dùng để kiểm trần. Chi kỳ vọng gồm phí liên hệ cộng ưu đãi nhân xác suất sử dụng. Trừ cả hai sẽ tính trùng. Phần thu chỉ tính trên chênh lệch so với không liên hệ.

## P02 · Gói thứ ba tạo giá trị hay chỉ chuyển người dùng?

**Sản phẩm — Có cần duyệt mọi danh mục khi đã tìm được phương án tốt?** Seed 3127 đổi hai mức phí 25 và 65 thành ba mức 39, 49 và 95 mỗi tháng. Duyệt 1.872 danh mục và tìm theo từng bậc qua 111 lượt xét cho cùng đáp án. Hai phương pháp trùng danh mục cả 10 seed. [Duyệt toàn lưới](../tests/independent/test_p02.py#L71) cung cấp nghiệm chuẩn. Kết quả này chưa chứng minh tìm cục bộ luôn tối ưu. PACK và JOB26 chỉ hỗ trợ bối cảnh gói dịch vụ và miễn giảm phí.

**Rủi ro — Khi nào nên giữ biểu cũ?** Với seed 3127, tổng dự kiến dương nhưng 3.420 hồ sơ có thay đổi đóng góp âm. Khoảng 1.072 lượt khách kỳ vọng chuyển khỏi gói cũ, không thể coi mọi đăng ký là khách mới. Nếu chi phí vượt dự kiến hoặc lợi ích không vượt phương án giữ nguyên, cần dừng mở rộng. [Bài kiểm thay thế gói](../projects/P02/test_p02.py#L143) kiểm tác động lên các lựa chọn còn lại.

**Kỹ thuật — Có biết trước mức dùng quyền lợi?** Chỉ quan sát số dư, thu nhập, chi tiêu, phân khúc và hành vi trước chốt. Độ nhạy và nhu cầu thực trong mô phỏng chỉ mở khi chấm. [Dữ liệu thiếu, mã trùng, sai kiểu](../projects/P02/test_p02.py#L175) bị từ chối. Khi lỗi, không phát hành biểu phí mới.

**Tài chính — Tính phí triển khai ở đâu?** [Sổ 12 tháng](../tests/test_counterchecks.py#L55) dùng một mẫu số xác suất cho cả gói mới, gói cũ, dùng riêng và không hoạt động. Chi phí mở ba bậc là 10.000 × 3 × 12 × 0,85 = 306.000. [Khi gói đã mở](../tests/independent/test_p02.py#L115), lời mời tính phần tăng biên cho một tháng, không trừ lại chi phí mở.


## P03 · Ai thực sự cần ưu đãi để tái tục?

**Sản phẩm — Có nên cộng đều cho các nhóm?** Ở seed 3127, đối chứng cộng 10 điểm cơ bản cho 10 nhóm với kỳ hạn sáu tháng. Phương án tối ưu chọn bảy nhóm. Riêng nhóm 0 đổi thành 12 tháng và 20 điểm cơ bản. Các nhóm còn lại có thể giữ nguyên. [Vét cạn trên danh mục nhỏ](../tests/independent/test_p03.py#L96) cho phép đối chiếu nghiệm. DEP mô tả các cách xử lý đáo hạn, DEP22 cung cấp một tiền lệ ưu đãi lịch sử. Các mức lãi dùng ở đây đều giả lập.

**Rủi ro — Khi nào ưu đãi làm giảm giá trị?** Nếu khách vẫn tự tái tục, trả thêm chỉ làm tăng chi phí. Trong 10 seed, chi cho phần vốn dự kiến tự tái tục chiếm khoảng 75–87% tổng chi ưu đãi kỳ vọng của phương án đề xuất. [Ca không tác động và giá trị vốn đảo chiều](../projects/P03/test_p03.py#L77) kiểm tra khả năng dừng. Cần đo tỷ lệ tự tái tục theo điều kiện hợp đồng trước khi thử.

**Kỹ thuật — Tính được ngày đáo hạn và giữ đủ quỹ khi hết giờ?** Dùng số dư, ngày đáo hạn, quy tắc tự tái tục, kỳ hạn và biên giá trị chốt trước lúc chào. [Ca cuối tháng và năm nhuận](../tests/independent/test_p03.py#L22) xác minh ngày thực. [Giới hạn thời gian bằng 0](../projects/P03/test_p03.py#L95) vẫn trả nghiệm đã kiểm tra được, ghi rõ hết giờ. Không có căn cứ kết luận tối ưu trong trường hợp này.

**Tài chính — Tăng tiền gửi tại sản phẩm có bằng tăng nguồn vốn ngân hàng?** [Tính lại từng sổ](../tests/test_counterchecks.py#L88) cho 10.331.893,32 tăng tại sản phẩm, trừ 2.169.697,60 thay thế nội bộ, còn 8.162.195,72 vốn tăng ròng. Chỉ phần cuối được tính lợi ích vốn. Chi kỳ vọng 75.085,95 đã bao gồm 59.415,36 cho phần tự tái tục. Mức 131.338,42 là quỹ dự phòng nếu mọi người cùng nhận ưu đãi.

## P04 · Có nên tự động tăng hạn mức?

**Sản phẩm — Hệ thống thực sự cho phép làm gì?** Mô hình phân tích chính sách giả lập. Ở seed 3127 có 903 phương án tăng và 200 lượt rà soát hồ sơ. [Đầu nối liên thông](../tests/independent/test_p04.py#L142) chỉ cho phép chuyển lời mời rà soát. Phê duyệt tín dụng nằm ngoài phạm vi. CASH và JOB25 chỉ hỗ trợ bối cảnh tín chấp. Khoản vay từng lần không chứng minh cách quản lý hạn mức quay vòng.

**Rủi ro — Thỏa trần dự báo có bảo đảm đủ vốn?** Không. Trong 6/10 seed, vốn theo kịch bản ẩn cao hơn trần giả lập 550.000, kể cả với hai đối chứng. Chọn sau khi xem kết quả, seed 811 là ca vượt cao nhất của phương án đề xuất. [Tính độc lập](../tests/test_counterchecks.py#L121) cho 570.908,09, vượt 20.908,09. Seed 3127 còn thua xếp theo lợi ích trên vốn 289,19. Cần đánh giá dự phòng, cú sốc và quyền dừng trước bất kỳ thử nghiệm nào.

**Kỹ thuật — Có dùng kết quả trả nợ tương lai?** Mô hình chỉ dùng hồ sơ tại ngày chốt và xác suất vỡ nợ dự kiến. Kịch bản sử dụng hạn mức và rủi ro ẩn chỉ mở sau quyết định. [Thử cú sốc và hết giờ](../projects/P04/test_p04.py#L69) xác minh phương án dự phòng còn thỏa ràng buộc dự báo. Nếu không kiểm tra được hạn mức, cần giữ nguyên. Chưa xác minh hiệu chỉnh xác suất hay sai lệch trên dữ liệu thật.

**Tài chính — Khoản tổn thất nào dễ bị trừ hai lần?** Tính tổn thất kỳ vọng bằng xác suất vỡ nợ nhân dư nợ khi vỡ nợ nhân tỷ lệ mất vốn. Khoản này đã nằm trong giá trị ròng. [Ca cố ý trừ lần hai](../tests/independent/test_p04.py#L96) bị bác. Lượt rà soát chỉ tính giá trị thông tin giả định trừ chi phí, không cộng thêm khoản lợi từ giải ngân.

## Cách tái kiểm

Chạy từ gốc kho trong môi trường đã khóa. Lệnh đầu dùng bộ hồ sơ nhỏ riêng cho bốn bài. Hai lệnh tiếp theo dành cho kiểm tra từ các tệp đánh giá đã có. Nếu thiếu thư mục chi tiết tại `runs/`, cần tạo lại bằng `python tools/evaluate.py`. Lệnh sinh lại sẽ đánh giá đủ 12 bài và cập nhật báo cáo, cần lưu bản đánh giá cũ nếu muốn đối chiếu phiên bản.

```powershell
.\.venv\Scripts\python.exe -m pytest -q tests/test_counterchecks.py
.\.venv\Scripts\python.exe tests/test_counterchecks.py
.\.venv\Scripts\python.exe tests/independent/review.py --check-latest all
```

Bốn phép thử nhỏ đều qua. Đối chiếu 14 quyết định chính sách của bốn bài tại seed 3127 và ba quyết định P04 tại seed 811 trả mã 0. Dấu vết cục bộ ở `runs/reviewer_counterchecks_20261226T190505006223Z/independent.json` và `pytest.txt`. Công cụ kiểm định phiên bản cần biên bản cục bộ do `python tests/independent/review.py all` tạo ra. Xem [hồ sơ kiểm định](QA.md) để tra mã nguồn cụ thể. Các phép đối chiếu này không thay cho phê duyệt nghiệp vụ hay thử nghiệm với dữ liệu thực.
