# RDL-39 · Bàn giao thử nghiệm vốn

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

- Mốc đầu. Đã kiểm tra quy ước P04 và RDL-21. [Thiết kế](PROTOCOL.md) được chốt trước khi chạy. Phương pháp mới dùng giới hạn bất định cho vốn theo vùng, giữ nguyên cách tính điểm của RDL-21.

- Mốc API. Seed 4201 đã chạy ba kịch bản, thời gian mỗi lượt khoảng 0,29–0,33 giây. Bản ghi JSON đọc lại qua bộ kiểm riêng. Lượt đầu không vượt vốn ở bất kỳ tình huống nào đối với nghiệm mới. Chưa kết luận từ một danh mục.

- Mốc trước khi chạy toàn bộ dãy. Kiểm thử độc lập ban đầu đạt 10/10. [Quy ước chương trình](../CONTRACT.md) bổ sung thống kê cấp chương trình trên trung bình ba hiệu điểm của từng hạt và chênh hai cực tiểu. Giữ nguyên phép chính cấp bài trên base trong PROTOCOL, báo song song cả hai. Chưa sửa bất kỳ tham số hay phương pháp nào theo điểm.

- Mốc phát triển. Đã chạy 90 bản ghi từ 30 hạt 4201–4230. Chấm lại độc lập đủ 90 bản ghi và 450 quyết định cấp danh mục, không gặp lỗi cứng hay hết giờ. So với đệm 5%, điểm giảm 425,01 nghìn đồng trong base, tăng 1.587,01 khi shift và giảm 372,27 khi reversal. Theo phép trung bình ba tình huống trên từng hạt, chênh lệch là +263,24. Đã lưu [dữ liệu tóm lược, băm và dấu vết](development.json).

- Mốc tái lập trước RDL-46. Chạy `python -m pilots.reserves.experiment --verify` khớp toàn bộ phần ngoài số đo hiệu năng và môi trường. Các bản ghi cùng hạt có đầu vào, quyết định và chứng nhận trùng nhau. API lượt lưu trung bình 299,25 ms, lớn nhất 385,38 ms. Kiểm độc lập trung bình 27,67 ms. Đỉnh bộ nhớ toàn tiến trình 115,31 MiB.
- Mốc kiểm tra trước RDL-46. `python -m pytest pilots/reserves -q` đạt 14/14. Vét cạn 256 tập con tại mỗi cấu hình trong 20 cặp biên và ngân sách, so cả tính khả thi và giá trị. Kiểm khoảng cách bằng hai cách trên 512 vectơ, thêm ví dụ tính tay và kiểm ca cận LP lỏng. Đã thử sửa điểm, quyết định và chứng nhận kể cả sau khi tính lại checksum, so với ba phương án cũ ở hạt 4201, kiểm lại bảng thống kê từ dấu vết và thử lệnh nhập API sau `import lab`. Đã đối chiếu các liên kết tệp trong tài liệu và 15 mã băm nguồn của thực nghiệm.
- [Báo cáo](RESULTS.md) nêu cả ca thua và [bài tự học](EXERCISES.md) có lời giải. Tình huống tăng mạnh còn 14/30 danh mục mới vượt tổng và không có danh mục vượt vùng. Đệm 10% còn 8/30 vượt tổng và điểm trung bình cao hơn phương án mới trong tình huống này. Cận trên chỉ áp dụng cho mục tiêu kế hoạch. Độ lệch lớn nhất tới cận là 0,0297% tính trên trị tuyệt đối của cận. Chưa chứng minh tối ưu nguyên trên danh mục lớn.
- Khóa bản phát triển được cập nhật sau RDL-46 trong [LOCK.sha256](LOCK.sha256). Mỗi dòng ghi SHA-256 của tệp sau thay CRLF bằng LF và tên tương đối trong thư mục này. Không tự băm tệp khóa. Phạm vi gồm toàn bộ mã, giao thức, bằng chứng và tài liệu ở cấp thư mục. [Hướng dẫn](README.md) mô tả phép chạy lại. Chưa có kết quả xác nhận trên hạt mới, chưa nghiệm thu độc lập hoặc công bố.


## RDL-46 · Bản cập nhật sau phản biện

- Đã tái hiện cả hai lỗi trên hạt phát triển 4201 ở `base`. [Biên bản và ví dụ](REVIEW46.md) lưu phép tráo `baseline` với `scenario_v2` và phép đổi nhãn hết giờ để bỏ chứng nhận. Bộ kiểm mới từ chối cả hai sau khi tính lại checksum. Năm trạng thái đều phải là `FEASIBLE`. Kiểm mức sàn từ công thức bậc và mật độ của P04 ở ba mức trần, tính đầy đủ, thu dương và mức sàn kịch bản. Bộ kiểm không gọi lại thuật toán chọn. Tái giải riêng vẫn cần thiết để so khớp nguồn gốc, điển hình là nghiệm mật độ hợp lệ khác kết quả P04.
- [Phụ lục giao thức](PROTOCOL.md) nêu rõ **chỉ tiêu chính khi xác nhận là trung bình ba hiệu điểm theo hạt**. Phép riêng `base` của phát triển được giữ. SHA-256 phần giao thức gốc sau chuẩn hóa LF vẫn là `6f88ee304bc9aa3ecfd8a81b641a7dc93df6978b46ae92434e8ef880cd1ed8f8`.
- Kiểm thử đạt 19/19. Kiểm riêng 180 danh sách dự phòng khớp bản gốc. Tính lại đủ 90 bản ghi trên dãy phát triển, so với bản cũ có SHA-256 `393ec2a633d7009fadec6ba93596bc735d31ad96d62d2f6c2b32719e8b0a03b9`. Toàn bộ kết quả khớp tuyệt đối ngoài `runtime` và ba băm của `api.py`, `verify.py`, `PROTOCOL.md`. Không thay quyết định, thước đo, điểm hoặc thuật toán tối ưu. API trung bình 309,04 ms, chấm lại trung bình 40,60 ms. Chạy tiếp `--verify` khớp bản mới ngoài `runtime`. Đã cập nhật [khóa](LOCK.sha256) cho bản phát triển. Chưa kiểm tra trên hạt xác nhận.


### Bổ sung kiểm tra phương án mới bị thay thế

- Đã tái hiện lỗi khi sửa `candidate` thành nghiệm rỗng hoặc chỉ còn một hồ sơ, tính lại dòng tiền và checksum. [Bộ kiểm](verify.py) tự dựng danh mục tham lam, lấy giá trị lúc chốt làm cận dưới và kiểm khả năng bổ sung hành động dương. Không đặt số hồ sơ tối thiểu. [Biên bản](REVIEW46.md) nêu cả trường hợp mất một lượt rà soát và trường hợp phải tái giải khi thay bằng chính danh mục tham lam hợp lệ.
- 24/24 kiểm thử nội bộ đạt. Khớp danh sách tham lam 30/30 hạt. Đã gọi trực tiếp các hàm kiểm P04 của bộ kiểm chéo với hạt 4201 cho ba tình huống, năm biến thể tráo nghiệm và một phép kiểm sai dữ liệu. Không chạy các bài khác.
- Rà lại toàn bộ dãy phát triển. So với bản `development.json` trước bổ sung có SHA-256 `2a42076b42c1d675de83d9a132bde3e9743e42b1cd6c1011ef98414efc102b6b`, chỉ thay băm nguồn `verify.py` và `runtime`. Toàn bộ 90 bản ghi giữ nguyên quyết định, điểm và cận. Chạy lại `--verify` khớp ngoài số đo hiệu năng. API trung bình 270,70 ms, kiểm toán trung bình 42,00 ms. Đã cập nhật [khóa phát triển](LOCK.sha256) cho 15 tệp. Chưa dùng hạt xác nhận.

