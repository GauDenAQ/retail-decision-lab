# Tuần 4 · Bảo vệ một quyết định trước nhóm phản biện

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Bạn có thể bảo vệ một lịch xếp việc trước trưởng ca, giải thích một khoản chi cho người giữ quỹ hoặc thuyết phục nhóm dữ liệu giữ nguyên khóa ghép? Chọn một bài dưới đây. Mỗi bài có đủ số để tính tay. Các ca được thiết kế để lộ sai sót, không dùng để ước lượng mức cải thiện trung bình hay chứng nhận một sản phẩm.

**Dành cho người học.** Chỉ mở [phiếu câu hỏi](questions.md) trước. Mỗi đề liên kết đến quy ước của bài gốc. Viết ra một quyết định, phương án dùng để so, phép tính có đơn vị, dữ liệu đã có khi chốt và một lý do có thể buộc bạn dừng. Nếu có người cùng học, nhờ họ cầm [phiếu mở sau](reveal.md). Tự học thì lưu câu trả lời đầu trước khi xem dữ kiện mới.

**Khi có phiếu mở sau.** Chốt cả quyết định và các ô số của lượt đầu. Riêng P09 chỉ cần chốt quy tắc và cách đếm trước khi đọc nhật ký. Sau đó điền các ô còn lại theo phương án chuẩn nêu ở phiếu mở. Nếu bạn chọn khác, tự tính thêm kết quả của phương án riêng và giải thích chênh lệch. Trang tự học so sánh các ô số với đáp án cố định. Phần nhận xét do bạn tự đánh giá.

| Bài | Khóa trước khi mở | Đối chiếu sau khi mở |
|---|---|---|
| P08 | Quyết định và 4 ô | Đuôi tổn thất và điểm của danh mục chia đôi khi mất khóa ghép |
| P09 | Quy tắc và cách đếm, chưa có ô số | Dựng lại nhật ký theo từng mốc. Phân biệt thời điểm xong giả định với việc được phép bắt đầu |
| P10 | Hai danh sách và 2 ô | Phần Brier vượt dự báo biết xác suất sinh nhãn, lãi hai danh sách chuẩn và hiệu N trừ M |
| P13 | Lịch và 4 ô | Số bó thiếu, số bó hụt dự trữ và chi phí theo lịch chuẩn so với bỏ qua |

**Dành cho người hỏi.** Mỗi lượt gợi ý 10 phút. Hai phút đầu làm rõ thông tin nào được phép biết. Ba phút tiếp theo tính và chốt. Người hỏi đưa biến động rồi dành ba phút để phản biện. Hai phút cuối đối chiếu [đáp án](answers.md) và chấm. Hãy yêu cầu người trình bày bảo vệ cả phương án bị loại. Đây là bài tập đóng vai nội bộ. Không có phỏng vấn khách hàng thật.

| Đề | Câu hỏi để bắt đầu | Có dữ kiện mở sau |
|---|---|---|
| [P05](questions.md#p05) | Khi tới lượt, còn bao nhiêu người cần hỗ trợ? | |
| [P06](questions.md#p06) | Bảng tổng chi có đủ để ký quỹ hoàn tiền? | |
| [P07](questions.md#p07) | Gói thêm phút nào cho lãi cao nhất? | |
| [P08](questions.md#p08) | Cùng phân bố lỗ từng tài sản, tại sao nên đổi danh mục? | Có |
| [P09](questions.md#p09) | Giải phóng nhân viên có đồng nghĩa đã xử lý xong? | Có |
| [P10](questions.md#p10) | Dự báo xác suất tốt hơn có thể chọn sai khách? | Có |
| [P11](questions.md#p11) | Giá phụ của quỹ có đo được lợi ích khi cấp thêm tiền? | |
| [P12](questions.md#p12) | Chi bình quân có đủ để quyết định mở thử? | |
| [P13](questions.md#p13) | Dự báo cầu bằng 0 vẫn cần một chuyến? | Có |
| [P14](questions.md#p14) | Bốn ghế cho bốn người có chắc đủ? | |
| [P15](questions.md#p15) | Sắp riêng từng ngày làm đổi quyết định thế nào? | |
| [P16](questions.md#p16) | Nên dời dự án lãi cao hay thấp? | |

## Chạy tại thư mục gốc

Để chỉ đọc một phiếu, có thể dùng Python 3.10 trở lên. Trên Windows dùng `.\.venv\Scripts\python.exe` thay cho `python` nếu chưa kích hoạt môi trường dự án.

```sh
python -B -m training.defense --case P10 --ask
python -B -m training.defense --case P10 --reveal
python -B -m training.defense --case P10 --answer
```

Thay P10 bằng mã bài mong muốn. Chỉ dùng `--reveal` cho bốn bài có dữ kiện mở sau. Việc tách phiếu nhằm hỗ trợ tự học, không ngăn người có quyền đọc kho mở đáp án.

## Kiểm số trước khi dùng làm tài liệu

**Một lệnh tính lại cả 12 bài** bằng thư viện chuẩn, sau khi người học đã nộp câu trả lời.

```sh
python -B -m training.defense
```

[Trình đọc](manual.py) đọc bảng số nguyên từ đề. [Phép tính](proofs.py) dùng số nguyên, phân số, liệt kê phương án và cộng xác suất từng nhánh. Trình đọc so đúng 62 kết quả đặt tên trong đáp án. Lệnh trả mã 0 khi khớp, 1 khi có lỗi đối chiếu. Có thể giới hạn bằng `--case P14`. Chẳng hạn mã phải bác bỏ nếu đổi 119/7200 thành 1/60 trong kết quả báo thắng sai của P12.

**Kiểm từ bản hiển thị.** Sau khi sửa phiếu, sinh lại dữ liệu trang rồi đối chiếu. Nếu chỉ kiểm bản hiện tại, bỏ lệnh có `--write`. Không sửa tay `docs/practice/exercises.js`.

~~~sh
python -B -S -m training.defense.publish --write
python -B -S -m training.defense.publish
python -B -S -m unittest training.defense.test_readback training.defense.test_publish
~~~

[Kiểm tra từ trang](test_readback.py) đọc trực tiếp các bảng HTML và đáp số trong JavaScript, không gọi trình sinh hay mô-đun tính đáp án. Nó đối chiếu dữ kiện, đơn vị, 62 kết quả bằng phân số, thứ tự khóa và những điều kiện quan trọng khi mở phiếu. Ví dụ, điểm Brier cả mô hình khác với phần vượt so với dự báo biết xác suất sinh nhãn. Một bài làm chọn khác lịch chuẩn được tự đánh giá riêng.

**Kiểm thêm với mã dự án** trong môi trường đã cài [phụ thuộc của kho](../../requirements.lock).

```sh
python -B -m pytest -p no:cacheprovider -q training/defense
```

[Bộ thử](test_defense.py) kiểm cả 12 câu cùng phép tính của từng dự án, đổi một số ô trên bản sao trong bộ nhớ và kiểm đường dẫn. P05 thêm giả định về hồ sơ tự xong. P07 so hai mức mua thêm phút sau khi giải. P08 chỉ gọi hàm tính danh mục. P10 cung cấp xác suất sẵn thay vì huấn luyện. P11 kiểm cận với bảng giá trị dựng riêng. P12 đối chiếu danh sách phương án theo hạn mức. P15 giữ cố định phân vị. Các ca này kiểm một phần chức năng cụ thể của mô hình gốc.

Tách bạch ba loại bằng chứng. Tính tay giải quyết bài nhỏ. Chạy mã dự án đối chiếu khả năng triển khai quy tắc tương ứng. Chỉ dữ liệu thực nghiệm phù hợp mới kiểm được các giả định về hành vi. Bộ kiểm không hiểu toàn bộ văn xuôi. Tham số nêu bằng lời như mức phí, thời hạn và cách ghép lại cột của P08 được mã hóa trong phép tính. P09, P10 và P13 đọc thêm bảng ở phiếu mở sau. Nếu sửa đề, cần rà lại cả đơn vị, giả định bằng lời và kiểm thử cho ca đã đổi.

## Tự chấm từng bài theo thang 100

| Điểm tối đa | Bằng chứng cần đặt trên bàn |
|---:|---|
| 20 | Nêu ai được quyết định, phương án có thể chọn, đối chứng và thời điểm khóa. Mỗi ý 5 điểm. |
| 30 | Dựng công thức đúng, tính đúng kết quả, đưa chứng cứ bác bỏ phương án sai. Mỗi ý 10 điểm. |
| 20 | Chỉ ra trường dữ liệu dễ sai và cách kiểm tra trước khi dùng. Mỗi ý 10 điểm. |
| 15 | Tách đơn vị, khoản đã tính và khoản chưa thể quy thành tiền. Mỗi ý 5 điểm. |
| 15 | Đặt điều kiện dừng quan sát được, chỉ định ai xử lý, đưa phương án an toàn khi dừng. Mỗi ý 5 điểm. |

Mức tự đánh giá đề xuất là 80/100 cho một lượt bảo vệ. Đây là thang riêng, không cộng vào điểm của [lộ trình bốn tuần](../README.md). Dù tổng cao, hãy làm lại nếu nhìn trước dữ kiện, tự bỏ ràng buộc, xóa hồ sơ tồn, trình bày cận trên như lợi ích đã thu, hoặc coi kết quả mô phỏng là bằng chứng cho một đơn vị thật. Khi sửa, giữ cả câu trả lời ban đầu và chỉ ra thông tin nào đã làm thay đổi quyết định.

Để tập trên P01–P04 với các số đã lưu từ lần đánh giá, dùng [bộ phản biện kỹ thuật](../../research/CHALLENGE.md). Mười hai bài ở đây có dữ liệu và mục tiêu riêng, không cộng các giá trị tiền giữa các bài.
