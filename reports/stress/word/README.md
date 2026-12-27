# Khi nào nên đổi quyết định bán lẻ?

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

[Báo cáo Word](Stress_Review.docx) dành cho người học và người phản biện. Trang 1 tóm tắt ba quyết định. Mỗi bài có hai trang phân tích. Trang 8 hướng dẫn tái kiểm. Có thể đọc tệp độc lập, không cần kết nối tới bảng tính ngoài. Các tình huống dùng để học và kiểm tra giả định, không dùng để vận hành tiền thật.

## Ba kết quả cần phân biệt

Tất cả các số tiền dưới đây tính bằng nghìn đồng. So từng cặp trên cùng hạt rồi mới lấy trung bình. Không cộng các dòng.

| Trang | So sánh | Cách kiểm |
|---|---|---|
| 2–3 · P02 | Mức bỏ lỡ lớn nhất giảm 971,49 trên 1.000 hồ sơ trong 12 tháng | Với từng hạt và quy tắc, lấy trung bình ba tình huống ở mỗi tỷ lệ cân nhắc rồi lấy cực đại. Tính hiệu option trừ robust trên 12 hạt. Giảm bỏ lỡ vẫn có thể lỗ. |
| 4–5 · P03 | Lãi theo ngày cao hơn lãi gộp 2.416,15 mỗi danh mục | So cùng mức thưởng 20 điểm cơ bản trong tình huống cơ sở trên 30 hạt. Phép tính lại phí bù vốn ở trang 5 dùng riêng tập cho chọn ba mức thưởng. |
| 6–7 · P13 | Chi phí chính của premium cao hơn simple 1.320,67 cho 180 máy trong 14 ngày khi cầu còn 40% | Đếm kỳ đạt ít nhất 98% lượng cầu. Hai lịch lần lượt đạt 150/150 và 111/150 kỳ. Tại mức xác suất hụt 10%, xác suất nhị thức tích lũy đến 4 kỳ còn dưới 0,05/27, đến 5 kỳ thì vượt. |

P02 và P03 dùng lại dữ liệu phát triển. P13 đánh giá trên 150 kỳ giả lập khác sau khi khóa lựa chọn trên 32 kỳ. Việc dò thêm ngưỡng phục vụ ở trang 8 là hậu kiểm. Xem [bảng tổng hợp và nguồn đầu vào](../../../quality/stress_release/README.md) cùng chú thích ngay dưới bảng và biểu đồ trong báo cáo.

## Hai chỗ cần giữ đúng khi trích dẫn

- Trang 5 dùng [30 danh mục cơ sở cho phép chọn ba mức thưởng](../../../research/funding_stress/bridge/development.json). Nghiệm của hiệu lãi bình quân là 237,144499277… điểm cơ bản năm. Tại 237,14 điểm, hiệu còn +0,051599 nghìn đồng. Tại 237,15 điểm, hiệu là −0,063084 nghìn đồng. Hai đầu của dải phí có khoảng t chứa 0 cũng là số làm tròn, xấp xỉ 157,67–355,01 điểm. Không dùng số hiển thị để quyết định một trường hợp sát biên.
- Trang 1 và 6 dùng chiều **premium trừ simple** để diễn tả chi thêm. Trong [150 kỳ khi cầu còn 40%](../../../research/service_level/evaluation.csv), chênh lệch bình quân trước phạt hụt tồn cuối kỳ là +1.320,67. Phần phạt chênh −149,76, nên nếu cộng phạt thì chi thêm +1.170,91 nghìn đồng. Giữ cả các kỳ hụt phục vụ. Premium có chi phí chính bình quân thấp nhất trên mẫu trong bảy lịch đủ chứng cứ. Simple rẻ hơn nhưng không qua ngưỡng.

## Tái tạo từ thư mục gốc dự án

Dùng môi trường riêng có Python 3.12.16, python-docx 1.2.0, openpyxl 3.1.5 và lxml 6.1.1 như lần kiểm. [Mã tạo báo cáo](build.py) dùng [bố cục Word chung](../../dispatch/word/layout.py). Các lệnh chỉ đọc bằng chứng đã lưu, không chạy lại mô phỏng. Lệnh `build` thay thế bản Word cùng tên. Bỏ qua lệnh này nếu chỉ kiểm bản bàn giao.

```powershell
python -B -X utf8 -m quality.stress_release check
python -B -X utf8 -m reports.stress.word.build
python -B -X utf8 -m reports.stress.word.check
```

Dừng nếu lệnh nào trả mã khác 0. Có thể xem các cặp bằng `python -B -X utf8 -m quality.stress_release chart P03` và thay P03 bằng P02 hoặc P13. Với phụ phí năm b tính theo điểm cơ bản, hiệu lãi mới bằng hiệu lãi cũ trừ b × ΔS / 3.650.000. ΔS là chênh lệch thiếu vốn tích lũy của hai lịch, đơn vị nghìn đồng × ngày. Mẫu số bằng 10.000 × 365.

Để [kiểm chéo cả Word, slide và web](../../../quality/stress_claims/README.md), dùng môi trường dự án với Node.js 20 trở lên và chạy `python -B -X utf8 -m quality.stress_claims --check`. Lệnh trả mã khác 0 nếu bất kỳ đầu ra nào còn sai. Kiểm riêng các ca hồi quy bằng `python -B -X utf8 -m pytest -q -p no:cacheprovider quality/stress_claims`.

## Biên bản kiểm bản bàn giao

- [Bộ kiểm tra](check.py) đối chiếu phần thân, đầu và chân trang với bản tái tạo, kiểm các số chính và ngưỡng nhị thức, so 24 điểm biểu đồ với ba bảng tính nhúng, rà thông tin tác giả và liên kết ngoài. Đã thử sửa, lưu và đọc lại một ô trên bản sao trong bộ nhớ của từng bảng bằng openpyxl. Chưa thử lệnh sửa dữ liệu qua giao diện Excel.
- Microsoft Word 16.0 trên Windows đã mở một bản sao trùng SHA-256, phân trang và xuất PDF. Đã xem lần lượt cả 8 trang ở dạng PNG 96 dpi, gồm 10 bảng và 3 biểu đồ. Kiểm lại ngắt trang, số trang, dấu âm, nhãn dưới một bó và dòng cảnh báo khi đổi phông hoặc môi trường. Số trang lưu trong siêu dữ liệu chỉ là dự kiến.
- SHA-256 bản Word đã xem là `3f12695dca88427705266d8b5e4c9742ee41cb19a7078db4a84b22f33a0a4350`. Khi tái tạo ở môi trường khác, đối chiếu cả nội dung và kết xuất vì siêu dữ liệu của gói có thể khác.
