# Bốn tuần tự học từ một quyết định bán lẻ

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Mỗi tuần có một sản phẩm nộp được vào Git. Làm trên nhánh cá nhân, ghi phiên bản Python, lệnh, seed, cấu hình và cách phát hiện một kết luận sai. Chạy các lệnh từ gốc sau [bước cài đặt](../README.md). Chỉ chạy bài nộp của chính mình. Bộ chấm chạy mã trực tiếp trên máy.

**Tự chấm từng kỹ năng.** [Định giá, rủi ro và phân công](labs/README.md) cùng [đánh giá chính sách P10](impact/README.md) yêu cầu ít nhất 80/100 và qua các điều kiện bắt buộc của từng bài. Mốc 75/100 phía dưới dành riêng cho hồ sơ tổng kết bốn tuần.

**Luyện một lượt trong 10 phút.** [Chọn một trong 12 đề](https://gaudenaq.github.io/retail-decision-lab/practice/), thử [bản in](../reports/practice/word/Defense_Workbook.docx) hoặc [bộ trình chiếu](../reports/practice/slides/Defense_Brief.pptx). Dùng [quy tắc mở phiếu và chấm lập luận](defense/README.md) khi đổi vai. Muốn bắt đầu từ sổ thu chi, làm [bài P02](labs/p02/README.md) trước.

## Tuần 1 · Chọn đúng đối chứng

Đọc [đề hai kênh](starter/README.md). Với mỗi khách, ghi giá trị khi gọi, nhắn và không liên hệ. Thử hai chiến lược là gọi người có lợi ích lớn nhất và gọi người mất nhiều nhất nếu phải chuyển sang nhắn. Hãy tìm ví dụ chiến lược thứ hai cũng sai khi thiếu cả hai kênh.

```sh
python lab.py exercise P01 --new
python lab.py run P01 --profile small --seed 42
```

Lệnh đầu in đúng đường dẫn mới và lệnh chấm. Sửa hàm `assign` trong bản sao rồi chạy lệnh chấm. Đối chiếu một quyết định được chọn và một đề nghị bị loại trong `metrics.json` của lệnh thứ hai với dữ liệu đầu vào. Nộp hàm, ví dụ tự dựng và một trang giải thích khác biệt giữa dự báo và kết quả chấm.

## Tuần 2 · Mô hình hóa và kiểm chứng

Vẽ cây lựa chọn cho ba khách. Định nghĩa trạng thái, quy tắc chuyển, điều kiện cuối và số trạng thái tối đa trước khi tối ưu. Chứng minh tính đúng bằng quy nạp ngược. So với vét cạn ở các bộ tự sinh tối đa bảy khách. Thêm một ca công suất bằng 0, một ca lợi ích âm và một ca hòa. Tạo bản sao kết quả dưới thư mục riêng rồi cố tình lặp khách để thấy kiểm định thất bại.

```sh
python -m pytest -q tests/test_training.py tests/independent/test_p01.py
python lab.py verify P03 --profile small
```

Nộp kiểm thử và bản giải thích vì sao chi ưu đãi trên toàn khoản tái tục có thể làm đảo chiều quyết định. Phân biệt điều kiện khả thi với chứng minh tối ưu.

## Tuần 3 · Dữ liệu, tác động và hiệu năng

```sh
python lab.py data --profile small --seed 42
python lab.py learn --profile standard --seed 42
python lab.py run P10 --profile small --seed 42 --set shock=-0.8
python lab.py benchmark P01 --profile standard --seed 42
```

Kiểm khóa ghép và mốc biết thông tin theo [từ điển](../docs/DATA.md). Tự tính Brier trên ba ví dụ, giải thích tại sao giảm Brier chưa đảm bảo hiệu chỉnh từng nhóm tốt hơn. Lập bảng chênh lệch theo cặp, so cả đối chứng tham lam của P01 và ghi trường hợp nhỏ nhất. Vẽ thời gian theo quy mô từ [phép đo](../reports/loads.json), ghi rõ phần khởi động và giới hạn RAM. Không nhân một seed lên quy mô ngân hàng.

## Tuần 4 · Liên thông và bảo vệ

```sh
python lab.py integrated --profile small --seed 42
python lab.py integrated --profile small --seed 43 --set budget_each=0.95
python lab.py integrated --profile small --seed 42 --set staff_pct=0
python -m pytest -q tests/test_integrated_campaign.py
```

Tách tác động ngân sách bằng lần thứ tư với seed 43 và ngân sách mặc định. Theo dõi một khách từ điều kiện hợp lệ đến lịch phục vụ. Giải thích cách xử lý một đề xuất bị từ chối, phí liên hệ và giới hạn số vòng. Bảo vệ trong 10 phút theo [kịch bản](../commercial/DEMO.md) rồi trình bày một trường hợp nên dừng. Nộp bản ghi kiểm thử, sơ đồ dòng dữ liệu, một đề xuất thử nghiệm giới hạn và bảng giá ba kịch bản.

## Chấm trên 100 điểm

| Nội dung | Điểm | Bằng chứng |
|---|---:|---|
| Xác định quyết định và đối chứng | 15 | Đơn vị, kỳ, tùy chọn bỏ qua, ví dụ phản chứng |
| Thuật toán và lập luận | 20 | 30/30 ca chấm, chứng minh và độ phức tạp |
| Kiểm định độc lập | 20 | Vét cạn, thử sửa nghiệm, kiểm biên và hồi quy |
| Thực nghiệm | 20 | Khóa seed, dữ liệu đúng thời điểm, chênh lệch ghép cặp, chi phí tài nguyên |
| Liên thông | 15 | Đếm trùng, tải, chi thực, phương án dự phòng |
| Bảo vệ | 10 | Nêu một kết quả xấu, điều kiện dừng, giới hạn và giá có thể tính lại |

Mức đề xuất để tự đánh giá là 75 điểm. Chưa đạt ở mọi mức điểm nếu dùng nhãn tương lai để ra quyết định, làm rò dữ liệu, bỏ qua từ chối liên hệ, tính hai lần, tự nới giới hạn, sửa bộ chấm để qua, giấu lần thất bại hoặc tuyên bố hiệu quả tại một tổ chức thật.

Sau khi nộp mới mở [gợi ý và lời giải](answers/README.md). [Ghi dự án vào hồ sơ nghề nghiệp](PORTFOLIO.md).
