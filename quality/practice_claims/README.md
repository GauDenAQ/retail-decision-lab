# Đối chiếu bộ phiếu và bài trình chiếu thực hành

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Chạy tại gốc kho, dùng Python 3.10 trở lên với thư viện chuẩn. Không cần Microsoft Office, Node.js, gói Python bên ngoài hay kết nối mạng. Lệnh đầu đọc tệp hiện có, không dựng lại báo cáo.

```powershell
python -B -S -X utf8 -m quality.practice_claims --check
python -B -S -X utf8 -m unittest discover -s quality/practice_claims -t . -v
```

Mã thoát của lệnh kiểm là 0 khi số liệu và nội dung đã duyệt khớp, 1 khi có sai lệch hoặc không đọc được nguồn, 2 khi dùng sai tham số. Hãy kiểm bản gốc trước khi điền phiếu. Lệnh kiểm không sửa bài người học.

## Phạm vi bằng chứng

[Phiếu Word](../../reports/practice/word/Defense_Workbook.docx) bao quát 12 bài P05–P16. [PowerPoint](../../reports/practice/slides/Defense_Brief.pptx) chỉ trình bày chi tiết bốn bài có phiếu mở. 26 ô của bốn bài này **nằm trong** 62 ô của Word. Một số kết quả được diễn đạt bằng lời, chẳng hạn “chỉ B” và “cả hai” ở P09.

1. [Bộ đọc](core.py) kiểm dấu SHA-256 của [dữ liệu web](../../docs/practice/exercises.js) sau khi chuẩn hóa CRLF về LF. Bộ đọc tách JSON và so với [bản xuất từ nguồn bài tập](../../training/defense/publish.py), không chạy JavaScript.
2. Từ XML Word, đọc lại 15 bảng dữ kiện, ghép bảng sau mở đúng bài và gọi [phép tính gốc](../../training/defense/proofs.py) trên chính các hàng vừa đọc. So từng giá trị chính xác, nhãn, đơn vị, thứ tự và lượt. Kiểm 46 ô chốt, 16 ô sau mở, chỗ trống, đề, bốn phiếu bổ sung, 12 lời giải, mốc trang, liên kết, thang tự đánh giá và nhãn mô phỏng. Phép tính này dùng lại quy tắc của tác giả.
3. [Phần tính riêng](math_check.py) dùng phân số và phép liệt kê nhỏ cho bốn bài trình chiếu. So số, đơn vị và các diễn giải chính với Word và PowerPoint. [Bộ đọc PowerPoint](slides.py) lần theo quan hệ từ thứ tự chiếu tới ghi chú, biểu đồ và tệp Excel nhúng. Kiểm 15 trang chiếu, 8 bảng, 60 ý thuyết trình, nguồn và nhãn mô phỏng. Kiểm tên chuỗi, thứ tự phương án, thang điểm, vùng ô, nhãn số, dữ liệu lưu trong biểu đồ và từng ô tương ứng trong Excel.
4. [Dấu nội dung](pins.py) bổ sung việc kiểm phép tính. Dấu Word bao gồm các đoạn, bảng và đích liên kết. Mỗi trang PowerPoint có dấu riêng cho nội dung trình chiếu và ghi chú. Nhờ đó, việc đổi một phủ định, thêm đáp số vào đề hoặc đổi lời nhận xét ngoài các công thức đã kiểm cũng buộc phải rà lại. Dấu này nhạy với biên tập câu chữ. Khi đổi phiên bản, đối chiếu thay đổi với nguồn và tính lại trước khi cập nhật dấu. Không lấy việc khớp dấu làm chứng cứ rằng phép tính đúng.

| Bài | Lúc chốt / sau mở | Trang chiếu | Kiểm lại từ dữ kiện |
|---|---:|---:|---|
| P08 | 4 / 2 | 4–5 | Ghép theo hàng, tính phí trên phần vốn chuyển và lấy hai lỗ lớn nhất. Giữ X được 2 điểm. Khi chia đôi, lãi vẫn 5 triệu, đuôi từ 4 lên 8 triệu và điểm từ 3 xuống 1 khi ghép sai. |
| P09 | 0 / 5 | 6–7 | A trở lại phút 353, cần 6 phút. Duyệt khoảng trống sau khi nhận B. Phút 361 chỉ là mốc giả định. Một hồ sơ đúng hạn ở ca gốc, hai hồ sơ khi B ngắn hơn một phút. |
| P10 | 2 / 5 | 8–10 | So cả hai ngày và quyền bỏ qua trước khi mở. Lãi dự báo M, N là 2 và 4 nghìn. Sau mở lần lượt −2 và 4 nghìn, hiệu N trừ M bằng 6 nghìn. Tính kỳ vọng theo hai nhãn rồi trừ mức nền 12763/60000 cho phần Brier tăng 1/1875 và 0,01. |
| P13 | 4 / 4 | 11–12 | Xét bỏ qua và 10 cặp ngày, mức tồn, tính cả chuyến không nạp. Phí 7 chọn D1 đến 3 bó, tốn 13 nghìn theo dự báo. Phí 9 hòa ở 15 nghìn nên bỏ chuyến. Mở cầu xong, ở phí 7 lịch chuẩn tốn 27 nghìn, bỏ qua tốn 35 nghìn. |

Trang 14 minh họa 20 + 30 + 10 + 10 + 5 = 75 điểm. Mốc 80/100 do [hướng dẫn](../../training/defense/README.md) đề xuất. Người học tự chấm lập luận. Bộ kiểm chỉ đối chiếu phép cộng và cách ghi ví dụ.

## Lưu ý biên P13 cần chuyển tác giả

Trong ghi chú trang chiếu 11, mức tồn được chọn từ 0 đến 4 bó. Ở ghi chú trang 12 và [lời giải P13](../../training/defense/answers.md#p13) trên trang Word 27, câu so chi phí đi D0 với D1 cần nêu rõ lượng nạp dương. Với cầu dự báo bằng 0, cùng nạp q bó thì D0 tốn thêm **2q nghìn đồng** so với D1. Đặt chuyến nhưng nạp 0 bó, hai ngày đều tốn 7 + 3 × 5 = 22 nghìn đồng. Bỏ chuyến tốn 15 nghìn đồng. Đề nghị viết “Nếu nạp ít nhất một bó, đi D0 tốn thêm một ngày giữ tồn so với đi D1 cùng lượng”. Đây là giới hạn diễn đạt, không làm đổi 8 ô đáp số P13. Bộ kiểm kiểm cả trường hợp 0 và in lưu ý khi thành công.

## Biên bản kiểm

Đã chạy 11 nhóm [kiểm thử](test_claims.py) với Python 3.10.7, kể cả biến thể sai trên bản sao trong bộ nhớ. Có thử điền trước ô Word, đổi đơn vị, sửa dữ kiện và kết quả, sai thời điểm mở, thay dấu lãi, thay số trong ghi chú, đổi đích quan hệ, thay nhãn, vùng công thức, riêng bộ nhớ biểu đồ hoặc riêng Excel. Tệp gốc không bị sửa.

| Nguồn | SHA-256 bản đã đọc |
|---|---|
| JSON trong tệp JS, tính trên cả tệp chuẩn LF | `4f0942a873bec4f37f0e25c11bc37739b49348e809a24b3e021cd5b774ec85c6` |
| Word | `7738305f7cc376697e7f3be3dcb73829bc48b94e05550ae7a39870b0fa3d69a6` |
| PowerPoint | `53155e5d2588c105933c6981a8bf93bc9dd06ad2ee691e431a947f526f1ea1f6` |

Hai dấu tệp Office để đối chiếu phiên bản. Trình kiểm dựa vào nội dung đã đọc, không yêu cầu tệp ZIP giống từng byte. Bố cục, vị trí hình, phần chữ có bị che khi trình chiếu, phân trang thực tế, liên kết trực tuyến và thao tác trên web cần được kiểm riêng. Mã chỉ hỗ trợ cấu trúc Office của bộ bài hiện tại. Các tham số nêu bằng lời được đưa vào phép tính sau khi đọc đề. Không có kiểm chứng ngữ nghĩa tự động toàn bộ văn xuôi hoặc đánh giá hiệu quả trong thực tế.
