# RDL-52 · Giá trị của quyền chờ thêm bằng chứng

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Giao thức chốt ngày 27/12/2026, trước khi chấm chính sách hai giai đoạn. Nghiên cứu khám phá tách biệt với [P02](../../pilots/pricing/PROTOCOL.md). Đã đọc [phản biện quyền hoãn miễn phí](../../quality/menu/README.md) và biết kết quả P02 trên cả 30 hạt phát triển. Chưa kiểm trên hạt mới. Không dùng dữ liệu hoặc tài khoản thật, không thay phí trên bất kỳ hệ thống nào.

## 1. Câu hỏi và thông tin

Liệu trả tiền để chờ một tín hiệu về nhu cầu có đáng hơn quyết định ngay với cùng hiểu biết ban đầu? Đơn vị là nghìn đồng lãi kỳ vọng tăng thêm trong 12 tháng trên thị trường 1.000 hồ sơ giả lập. Cố định ba khả năng `base`, `shift`, `reversal` của P02, trọng số so sánh mỗi khả năng bằng 1/3. Mọi quyết định theo hạt phải giữ chung trước khi biết khả năng nào xảy ra.

- Giai đoạn đầu, biết đặc trưng giả lập của 1.000 hồ sơ nhưng chưa biết các hệ số ẩn. Chọn không mở, mở ngay một trong 1.872 biểu chung P02, hoặc trả phí giữ quyền và mua một phép đo. Chỉ tồn tại một biểu chung, không cá nhân hóa theo thu nhập hoặc đặc điểm nhạy cảm. Lựa chọn không mở có giá trị tăng thêm đúng 0. Ba lựa chọn ngoài của khách trong P02 được giữ nguyên.
- Khi thử, số phản hồi m thuộc {16, 48, 144}. Mỗi phản hồi là một lượt chọn giả lập độc lập có hoàn lại theo cơ cấu thật của thị trường đó, hỏi về biểu cố định hai bậc số 676 của P02. Sự kiện dương là chọn gói mới và phải trả phí sau xét miễn. Không bán thật, không gán doanh thu thử, không lấy mẫu từ các nhãn triển khai. Chỉ báo cho chính sách số dương K của m lượt. Xác suất p phụ thuộc thế giới ẩn, không gửi p thật hay tên tình huống cho chính sách.
- Giai đoạn hai quyết định một lần theo bảng m + 1 hành động chốt trước. Được từ bỏ hoặc mở bất kỳ biểu hợp lệ. Không quan sát thêm, chuyển phí đã trả hay đổi biểu về sau. Thị trường cơ bản của phép đo và triển khai có cùng tham số ẩn, riêng phép thử độ nhạy cho phép đảo sau thử.
- Phí giữ quyền chọn 250, thiết kế phép thử 150, mỗi phản hồi 5. Tổng chi là 400 + 5m, kể cả khi từ bỏ. Mẫu giả lập thu song song, chậm một tháng, giữ 11/12 giá trị mỗi biểu mở theo giả định dòng tiền tỷ lệ, gồm cả chi phí vận hành. Giá trị âm cũng giảm độ lớn khi thời gian ngắn lại. Không mở sau thử vẫn mất toàn bộ phí. Không thử thì không trả phí và không bị trễ. Mọi mức phí và thời gian là giả định D.

## 2. Học chính sách từ dữ liệu cũ

Phân tích chính dùng 4601–4618 để học và 4619–4630 để đánh giá. Cụm là một hạt gồm ba thị trường. Không để các tình huống cùng hạt ở hai phía. Kiểm phụ bằng 5 vòng giữ ngoài các khối liên tiếp 6 hạt, 24 hạt còn lại để học, mọi hạt được chấm một lần. Các vòng chia sẻ dữ liệu huấn luyện nên chỉ báo mô tả.

Từ mỗi hạt lịch sử, lấy từng tình huống giả lập với lãi của cả lưới và xác suất dương của biểu thử. Đây là dữ liệu phản thực đầy đủ của bộ sinh, không thể giả định có trong thực tế. Học phân phối thực nghiệm của phần dư so với dự báo danh nghĩa theo từng biểu. Với xác suất dương dùng chênh logit. Giữ nguyên cả cặp phần dư của từng thị trường, cho trọng số đều. Tại hạt ngoài mẫu, cộng các phần dư này vào dự báo danh nghĩa của hạt hiện tại để dựng các giả thuyết. Trước khi chấm chỉ có thể dùng các giả thuyết và xác suất dự báo của chúng. Không chọn mô hình, trọng số hoặc số mẫu bằng điểm ngoài mẫu.

Mỗi trạng thái lịch sử i có trọng số w, dự báo lãi V và xác suất dương p. Tính xác suất K = k bằng nhị thức. Nhân xác suất với w để lấy trọng số chung, tính tổng lãi có trọng số từng hành động và lấy hành động cho tổng lớn nhất ở mỗi k. Nếu hòa, ưu tiên từ bỏ rồi mã biểu nhỏ hơn. Khi chọn m, ưu tiên quyết định ngay rồi m nhỏ hơn nếu bằng nhau. Chấp nhận sai số số học khi kiểm chứng trong 10⁻⁶ nghìn đồng. Tính tổng giá trị tối ưu theo k trước trừ chi phí và tổn thất trễ, sau đó chọn m hoặc quyết định ngay cho giá trị ròng dự báo cao nhất.

## 3. Đối chứng và thước đo

- `none` không triển khai. `nominal` mở ngay biểu P02 tốt nhất theo dự báo danh nghĩa. `immediate` chọn hành động ngay theo phân phối học, kể cả từ bỏ. Đây là đối chứng chính.
- `option` chọn giữa hành động ngay và ba cỡ thử theo tối ưu hai giai đoạn. `trial16`, `trial48`, `trial144` buộc thử trước rồi được đổi biểu hoặc bỏ. `screen48` chỉ được giữ hoặc từ bỏ biểu chọn ngay. `blind48` trả cùng chi phí, chịu cùng độ trễ nhưng bỏ qua K. `perfect` biết trước mọi hệ số, tối ưu trên 1.872 biểu và quyền không mở ngay tại mốc đầu. Đây là cận đánh giá, không được dùng làm chính sách.
- Phép so chính là `option − immediate` trên trung bình ba tình huống của từng hạt ngoài mẫu ở phép chia 18/12. Báo từng tình huống, trung bình, độ lệch chuẩn, số thắng/hòa/thua theo 10⁻⁸, khoảng t 95% mô tả khi đủ phương sai, mức xấu nhất và trung vị. Hạn chế suy luận do ít hạt, số liệu cũ đã biết và phụ thuộc mô hình. Không dùng kiểm định chính thức. Chỉ nêu tín hiệu có lợi nếu trung bình và cận dưới mô tả cùng dương.
- Tích phân chính xác theo mọi k. Báo thêm một đường thử ngẫu nhiên kiểm tra với dòng thứ năm từ SeedSequence(seed).spawn(5), các cỡ dùng chung đoạn đầu. Báo giá trị thông tin mẫu trước phí (EVSI), giá trị thông tin hoàn hảo (EVPI) trên mô hình kế hoạch, lãi sau trễ và phí, mức phí giữ quyền hòa vốn, xác suất mở, mở biểu lỗ trước phí, mất tiền sau phí, bỏ khi thật sự có biểu dương và mức cách cận. Không gọi lợi ích chấm trên thị trường lệch mô hình là EVSI lý thuyết.
- Tách ràng buộc cứng về hạt, mã hành động, giới hạn mẫu, độ trễ, xác suất, chi phí và bảng theo tín hiệu khỏi các thất bại sau quyết định. Không dùng khả năng miễn chi phí hoặc thông tin hoàn hảo trong kết luận triển khai.

## 4. Độ nhạy và kiểm chứng

Mỗi thay đổi dùng lại dữ liệu và giữ các tham số khác ở mức gốc. Thử miễn toàn bộ chi phí và độ trễ, chỉ bỏ phí giữ quyền, tăng phí giữ quyền lên 1.000, chỉ bỏ trễ, trễ 2 tháng, phí biến đổi 15. Thử xác suất lật nhãn độc lập 15% và 50%, lần lượt cho chính sách biết đúng hoặc không biết. Thử cú đảo bất ngờ, K lấy theo `shift` khi thị trường sau thử là `reversal` và ngược lại, giữ `base`. Khi thông tin bị lệch mà chính sách không biết, giữ nguyên quyết định dự kiến và chỉ đổi phép chấm.

Kiểm công thức bằng một thị trường nhỏ có thể liệt kê toàn bộ quy tắc theo K, đối chiếu bảng nhị thức bằng tính trực tiếp, kiểm EVSI không âm, không vượt EVPI và không giảm khi tăng mẫu ở cùng giả định. Đổi các biến ẩn của hạt bị giữ ngoài phải không làm đổi bảng hành động. Đối chiếu lãi và xác suất chọn trả phí với sổ kiểm P02 độc lập. Bất kỳ lỗi số học, dữ liệu hoặc tái lập nào đều phải được điều tra, không thay hạt để né lỗi. Mọi phân tích bổ sung sau khi có kết quả phải được ghi riêng.

