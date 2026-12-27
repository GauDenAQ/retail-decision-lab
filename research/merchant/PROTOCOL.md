# RDL-65 · Phân bổ hỗ trợ thanh toán dưới sai lệch dòng tiền

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Chốt ngày 27/12/2026 trước lần đo đầu. Đây là thí nghiệm mới, không gộp với P11 trong báo cáo trước. Mọi hệ số là giả định D. Không dùng tài khoản thật, nhận định về vi phạm hay phân loại người thật.

## 1. Câu hỏi và cam kết

Khi đối soát chỉ nhìn thấy một phần các khoản tiền quay lại, dùng trọng số nghịch đảo xác suất quan sát có làm tăng lãi ròng so với chỉ loại phần ghép được? Tổng chi và quyền lựa chọn như nhau. So sánh trên hai thế giới dòng tiền ổn định và luân chuyển tăng, cộng thêm phép thử bất lợi cho chính phương án mới là khi luồng từng quay lại chuyển thành doanh thu có thật.

[Danh sách hạt](cohort.json) gồm 12 hạt phát triển 5801–5812 và **100 hạt đánh giá riêng** đã rút không hoàn lại từ khoảng [2³⁹, 2⁴⁰) bằng nguồn ngẫu nhiên hệ điều hành. SHA-256 của văn bản UTF-8 chuẩn hóa LF là `a209c3fd6792c661b4f087f42817cf7f57e1ab1e077e8339f6d30d6a09ba92bd`. Lưu dấu mã sau khi kiểm phát triển và trước lượt đánh giá. Không chọn lại hạt, phương pháp, bộ đối chiếu, phí hoặc trọng số theo kết quả. Nếu phát hiện lỗi ảnh hưởng chấm sau khi mở mẫu, giữ dấu vết, dừng tuyên bố trên mẫu đó và báo Leader để lập phép kiểm mới.

Mỗi hạt có 320 hộ trên 640 hồ sơ chung, một đại diện mã chẵn mỗi hộ. Chỉ xét đại diện có đồng ý và dưới hai liên hệ gần nhất. Chốt một lần trước ngày 1. Chọn không hỗ trợ, QR hoặc QR kèm đối soát, trong 15, 30 hay 45 ngày. Chi phí 15 nghìn đồng mỗi 15 ngày cho QR, gói đối soát gấp đôi. Ngân sách 192 đơn vị tức 2.880 nghìn cho cả danh mục, trả trọn dù không kích hoạt. Không chọn hai lần một hộ.

## 2. Lịch sử, phép đo và các chính sách

Dùng mùa vụ P11 theo vùng, tuần và chu kỳ 30 ngày. Lịch sử 91 ngày từ −90 đến 0. Có cờ hoạt động. Trên các ngày −89 đến 0, thấy tổng tiền nội bộ và tối đa hai khoản ghi có qua bên ngoài. Trên ngày liền trước biết liệu có thể đối soát ghi nợ và nếu có, thấy tối đa hai khoản ghi nợ. Mỗi khoản có số tiền làm tròn theo bội 50 nghìn và mã đối tác giả lập 0–15. Không trả về nhãn giao dịch hay lớp ẩn của hộ. Khoản chuyển vòng ghi nợ hôm trước được trả nguyên số vào hôm sau. Trùng mã và số tiền với giao dịch hợp lệ có thể xảy ra. So đa tập một đối một, tránh loại một khoản nhiều lần. Nếu không có đối soát, không ghi nhận khoản ghép. Xác suất ngày có đối soát là 0,45 + 0,20 × mức quen kênh số và được biết trong mô phỏng.

Hộ có nhiều khoản chuyển vòng chiếm xác suất 0,28 trước sinh dữ liệu. Dòng mua thật thông thường lớn hơn ở hộ còn lại. Ngoài nhiễu ngày, 6% cơ hội cho một khoản chi đối tác trùng đúng dấu vết một khoản mua thật hôm sau. Đối soát thiếu độc lập theo hộ và ngày trong thế giới gốc. Doanh thu mỗi ngày chuẩn hóa theo tổng hệ số mùa vụ của ngày có hoạt động. Ước lượng tiền quay vòng theo ngày xuất phát. Mọi cách lập kế hoạch dùng cùng xác suất kích hoạt, mức duy trì danh nghĩa, chân trời và ngân sách. Không có mô hình học qua các hạt hoặc điều chỉnh theo điểm ngoài mẫu.

| Mã | Quy tắc |
|---|---|
| none | Không cấp, điểm 0 |
| uniform | QR 15 ngày cho hộ đủ điều kiện theo thứ tự mã đến khi hết quỹ |
| gross | Tính cả tiền nội bộ và ghi có quay lại như mua thật |
| bank | Loại nội bộ nhìn thấy, giữ nguyên nguồn ghi có bên ngoài |
| reference | Loại nội bộ và mọi khoản ghép được, tính cả chi phí một ngày tiền vắng mặt |
| covered | Chỉ dùng các ngày có thể ghép, chuẩn hóa theo hoạt động và mùa vụ của các ngày này |
| candidate | Loại nội bộ, dùng giá trị ghép chia xác suất quan sát để ước tính toàn bộ khoản quay lại, chặn ước lượng trong [0, tổng ghi có bên ngoài] |
| greedy | Cùng dự báo mới, chọn tham lam theo lãi trên một đơn vị quỹ |
| perfect | Tối ưu khi biết trước các dòng thật và phản ứng từng ngày, chỉ dùng làm cận |

Các phương pháp dựa trên giá trị dùng cùng quy hoạch động chính xác trừ greedy. Mỗi hộ là một nhóm lựa chọn có quyền bỏ. Hòa số học ưu tiên bỏ, sau đó mã gói nhỏ hơn theo thứ tự QR 15, 30, 45 rồi đối soát 15, 30, 45. Dùng dung sai 10⁻⁹ nghìn trong so kế hoạch, kiểm tiền với sai số 10⁻⁶ nghìn. Phương pháp đối chứng chính mạnh hơn việc chỉ cộng doanh thu vì cũng trừ tiền nội bộ, loại khoản vòng đã ghép và duyệt toàn bộ phương án theo ngân sách.


## 3. Hai sổ và ba phép chấm

Giữ chung hồ sơ, lịch sử và quyết định giữa ba phép chấm. Trên mỗi đường, mọi gói và quyền bỏ dùng cùng một số đều mỗi hộ-ngày, tiềm năng tiền và nhiễu. Dùng xác suất hoạt động tự nhiên, hệ số tăng và dư âm sau ưu đãi của P11. Đối chứng không hỗ trợ có thể hoạt động sẵn. Chỉ phần chênh hành vi giữa có và không hỗ trợ tạo giá trị. Giữ phần tăng trong thời gian hỗ trợ. Sau đó giảm mũ về sàn phụ thuộc gói và phân khúc.

- `stable` giữ cấu trúc cũ, chịu nhu cầu và độ nhạy ẩn từ bộ sinh. Phần dư âm có hằng số thời gian 18 ngày.
- `cycling` tăng 70% quy mô tiền quay vòng, nguồn mua thật chỉ còn 80%. Sàn duy trì giảm một nửa và thời gian suy giảm còn 9 ngày.
- `switch` chuyển khoản vốn sẽ quay lại thành dòng mua hàng mới từ ngoài, không có rút rồi trả. Tiền trước đây có vẻ kém giá trị dự báo được cơ hội mới. Giữ dư âm như stable. Đây là phép thử sai mô hình có chủ đích, không giả định khả năng xảy ra.

Tiền chuyển giữa hai tài khoản cùng tổ chức tạo một ghi có đối ứng đúng một ghi nợ, không tăng tổng số dư. Khoản rút quay lại sau một ngày làm giảm vốn đúng trong một ngày. Có quỹ lưu động sẵn đủ cho dòng này, tiền cũ về trước khi rút tiếp, không mở vòng mới ngày 90. Tiền thật từ ngoài bổ sung vào nguồn vốn, phần được giữ sang hôm sau bằng 0,66 + 0,05 × phân khúc. Số dư ngân hàng tăng thêm bằng phần mua thật còn giữ trừ khoản đang tạm ra ngoài. Doanh thu giả định chỉ tính trên thanh toán bán hàng tăng thực từ ngoài, không được tính trên khoản quay về.

Lãi ròng 90 ngày tính theo nghìn đồng trên **cả 320 hộ**. Lấy 15 điểm cơ bản nhân tổng mua tăng thực, cộng 4%/365 lần tổng số dư ròng cuối ngày, trừ quỹ đã cam kết. Không ghi nhận giá trị sau ngày 90. Số dư bình quân chia 90. Không hiểu dòng 90 ngày như mức tiền tồn tại một thời điểm.

## 4. Nghiệm thu đã định

Chỉ tiêu chính của một hạt là trung bình ba chênh lệch điểm `candidate − reference`. Ba trọng số bằng nhau để so sức chịu đựng, không gán xác suất thị trường. Báo đủ 100 hiệu, trung bình, SD mẫu, khoảng t hai phía 95%, trung vị, phân vị 10%, min, max, thắng/hòa/thua với dung sai 10⁻⁸ và p hai phía. Chỉ gọi lợi thế trong phép mô phỏng này nếu cận dưới của khoảng chính dương. Phân tích từng tình huống, đối chứng phụ và mức nhận nhầm chỉ để mô tả. Không dùng ba tình huống hoặc 320 hộ như các quan sát độc lập.

Đếm nhận nhầm khi hộ được hỗ trợ có tiền ghi có tăng dương và ít nhất 80% khoản tăng do luân chuyển trong cùng tổ chức hoặc rút rồi trả. Tách hộ không có giao dịch tăng. Hộ hoạt động tăng thực có ít nhất ba ngày mua tăng từ ngoài sau khi so với không hỗ trợ. Hộ duy trì có ít nhất ba ngày như vậy trong ngày 61–90, khi mọi ưu đãi đã hết. Chi trên hộ hoạt động bằng tổng chi chia số hộ hoạt động tăng thực. Báo riêng hoạt động quan sát trước khi trừ tự nhiên. Tổng hợp tỷ lệ và chi phí từ tổng tử chia tổng mẫu, mẫu 0 để trống. Báo tổng dòng tiền và số dư theo ngày, phần lãi phát sinh sau ưu đãi và số dư cuối. Tỷ lệ nhận nhầm chỉ là chỉ báo khi biết toàn bộ nguồn tiền giả lập.

Phải đối chiếu sổ từng ngày theo đường độc lập, kiểm gói, chi, quyền tiếp cận, phép nối một đối một, cận biết trước, nghịch đảo trọng số, ví dụ nhỏ liệt kê mọi phương án, thử sửa bản ghi và chặn truy cập nhãn khi lập kế hoạch. Lưu mã chạy lại từng hạt, kết quả theo hạt, bảng ngày, dấu quyết định và đo tài nguyên một luồng. Tách ràng buộc cứng khỏi trường hợp dự báo sai hay có lãi âm sau khi chấm.
