# Đọc lại các con số trong bốn bộ báo cáo

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Một câu hỏi để tự kiểm.** Nếu bỏ phí đổi lịch, phương án điều phối còn có lợi thế không? Khi giữ nguyên lịch và đối chứng, chênh lệch trung bình từ **+6.995,57** thành **−3.561,31 đồng** cho cả danh mục 1.000 khách trong 30 ngày. Mức tiết kiệm phí chi phối kết luận. Một phép tính độ nhạy như vậy chưa cho biết nên xếp lịch thế nào ở mức phí mới.

## Kiểm tại máy từ thư mục gốc

```sh
python -m publication.claims --check
python -m publication.claims --check --details
python -m unittest publication.claims.test_claims
```

Ba lệnh chỉ cần Python 3.10 trở lên và tệp sẵn trong kho. Bộ kiểm chỉ đọc, không tải thêm dữ liệu. Mã thoát 0 báo các mục đã chọn khớp. Đọc [số đã đối chiếu và dấu đầu vào](results.json) nếu muốn tra từng trường. Sau khi cài [phụ thuộc của dự án](../../requirements.lock), có thể chạy thêm bốn phép thử.

```sh
python -m publication.claims --check --replay-examples
```

Lệnh mở rộng kiểm lại danh sách đồng ý của ca 3701, chấm hai danh mục P03 theo cùng mục tiêu, tái tạo biên P05 và ba lô P09. Lệnh ngắn ghi `examples=SKIPPED`. Mọi lệnh ở đây ghi `decisions_archives=NOT READ` vì không mở các ZIP quyết định.

## Mỗi dòng đếm một thứ khác nhau

| Bộ | Nguồn để kiểm | Đơn vị và giới hạn | Báo cáo |
|---|---|---|---|
| 1.1 · tải P01 | [Sổ 1.000 khối](../../reports/scale/ten-million/P01/blocks.jsonl) · [tổng](../../reports/scale/ten-million.json) | 10 triệu hồ sơ giả lập trong một lần đo. Một triệu hồ sơ ở lần nhỏ là đúng 100 khối đầu của lần lớn. Không cộng hai mẫu. | [Word](../../reports/Retail_Decision_Lab.docx) · [Slide 12](../../reports/Retail_Decision_Lab.pptx) |
| 2.0 · Studio | [Điểm](../../evidence/paired.csv) · [kế hoạch](../../evidence/confirmation-plan.json) | 6 bài × 100 hạt × 2 tình huống = 1.200 lượt. CSV có 3.600 điểm của ba phương pháp. [Biên bản đọc ZIP](../../quality/decisions/README.md) kiểm 5.200 điểm khi tính cả cách phụ. | [Word](../../reports/studio/Decision_Studio.docx) · [Slide 3–5, 8](../../reports/studio/Decision_Studio.pptx) |
| 2.1 · Adaptive | [Điểm](../../adaptive/observations.csv) · [kế hoạch](../../adaptive/pilot-plan.json) | 5 bài × 100 hạt × 3 tình huống = 1.500 lượt. Có [8.700 điểm](../../quality/crosscheck/README.md) do mỗi bài có số đối chứng riêng. | [Word](../../reports/adaptive/word/Adaptive_Review.docx) · [Slide 2, 3, 6, 14](../../reports/adaptive/slides/Adaptive_Brief.pptx) |
| 2.2 · điều phối | [Điểm](../../dispatch/evidence/observations.csv) · [kế hoạch](../../dispatch/evidence/seeds.json) | 100 danh mục × 4 tình huống × 6 lịch = 2.400 dòng. Có 400 tình huống ghép cặp và 100 đơn vị để ước lượng bất định. | [Word](../../reports/dispatch/word/Dispatch_Review.docx) · [Slide 2, 4, 5, 10–13](../../reports/dispatch/slides/Dispatch_Brief.pptx) |

[100 lượt đánh giá của 16 bài gốc](../evidence/README.md) có bảng kiểm riêng. Các mốc cùng mang tên P04, P09 hay P10 ở nhiều bộ có thể dùng chính sách, kỳ đo, đơn vị và đối chứng khác nhau. Không ghép thành một mẫu chung hoặc dùng kết quả của bộ này để thay bộ khác.

## Các kết luận cần giữ đúng phạm vi

**P01.** [Phép cộng sổ](scale.py) kiểm chuỗi băm, số cạnh, bậc sản phẩm, ngân sách và công suất từng tiền tố. 178.689.244 đề xuất hợp lệ cho 99.453.222 biến dương và 2.795.762 liên hệ theo phương án giải. Từ tổng phần dư và giá tài nguyên đã lưu, cận trên là 17.162.512,47 nghìn đồng. Khoảng cách so với mục tiêu dự báo 17.160.752,40 là 0,01026%. Điểm chấm sau đó 17.267.557,71 có thể cao hơn cận trên của **dự báo**. Tách hai đại lượng tránh kết luận sai về cận. Chưa có chứng nhận tối ưu toàn cục. [Thời gian và bộ nhớ](../../FINAL.md) 333,776 giây, 197,08 MiB là số đo cũ trên máy chạy. Lần gốc tái tạo có chọn mẫu các khối 0, 499 và 999. Bộ kiểm hiện tại không tái sinh mười triệu khách.

**Studio.** [Tính theo từng hạt](cohorts.py) ở cơ sở, hiệu ứng viên trừ đối chứng chính dương và qua Holm 5% ở P08, P10, P13. P09 giảm 1,80 hồ sơ đúng hạn mỗi ngày. Khi cao điểm tới sớm, P09 hơn đối chứng chính 310,48 nhưng kém cách đổi ca dùng EDF 1,13. Cách so thứ hai dùng trung bình đã lưu. P04 có khoảng riêng dương nhưng p hiệu chỉnh 0,06267. Liên thông có p hiệu chỉnh 0,9817. Chưa đủ căn cứ khẳng định lợi thế ở hai bài này. Trong 600 cặp cùng hạt, 400 cặp trùng dấu đầu vào và 200 cặp khác dấu ở hàng đợi và liên thông. Ghép cặp theo hạt vẫn đúng thiết kế, gọi cả 600 là dữ liệu y hệt sẽ sai. [Đợt liên thông dừng sau 173 lượt](../../evidence/round1/README.md) không góp điểm.

**Adaptive.** [Trung bình ba hiệu trong một hạt](adaptive.py) cho bốn hiệu chính dương và một âm ở P02. Khi cầu dịch chuyển, P02 hơn đối chứng nhưng lỗ đủ 100 lần. P04 tăng 257,35 nghìn đồng mỗi danh mục 12 tháng nhưng giảm 376,72 khi so hai mức thấp nhất. Hai mức thấp nhất có thể ở hai tình huống khác nhau. [Điểm P04](../../adaptive/REPORT.md) đã phản ánh chi phí sau biến động. Tần suất vượt trần vốn khi nhu cầu tăng là 43, 76, 13 trên 100 ở ứng viên, đệm 5%, đệm 10%. Ba tần suất này đến từ đối chiếu chỉ tiêu tổng hợp, không suy ra từ một cột điểm.

**Điều phối.** [Chọn đối chứng](dispatch.py) bằng điểm kế hoạch trong năm cách trước khi đọc thực chi, giữ quy tắc ưu tiên nếu hòa. Lập lại từ đầu được chọn 357 lần và giữ lịch 43 lần. Luôn chấm ứng viên gốc. Có 138/400 lần dự báo tăng mà cuối kỳ giảm. Bình quân bốn hiệu trong mỗi danh mục cho 70 thắng, 30 thua. Khoảng t 95% của trung bình là [3.274,73 đến 10.716,41] đồng. Giữ nguyên lịch, hiệu trung bình bằng −3.561,3075 cộng 10.556,875 nhân hệ số phí. Điểm hòa vốn khoảng 33,73% mức phí gốc.

**Ca 3701 nằm ngoài mẫu xác nhận.** [Lịch](../../docs/desk/examples/3701-combined.json) có 60 mã bị chặn, trong đó 52 mã từng đồng ý và 8 mã chưa đồng ý. Chỉ 16 khách có lịch phải hủy. 44 mã không có lịch gồm 36 từng đồng ý và 8 chưa đồng ý. Tên tình huống cũ `withdrawals` trong [bảng đã khóa](../../dispatch/evidence/REPORT.md) chỉ danh sách chặn mô phỏng. Không diễn giải mọi mã trong danh sách là khách vừa rút đồng ý. Ở ca kết hợp, lịch ứng viên hơn đối chứng 8.422 đồng theo kế hoạch rồi [thua 7.277 đồng](../../docs/desk/examples/3701-combined-outcomes.json) sau chấm.

## Sai ở đâu, còn dùng được số nào?

- **P03.** [Ca bị loại](../../pilots/round1/invalid.json) có mục tiêu danh nghĩa 56.190,62 nghìn đồng toàn kỳ hạn, bộ giải báo độ hở bằng 0. [Tính lại từng hồ sơ](challenge.py) với ràng buộc nguyên và cùng dự báo cho danh mục khác đạt 60.248,80. Chỉ cần hơn 4.058,18 đã đủ bác kết luận tối ưu. Không đưa 186 lượt đầu vào mẫu cuối. Kiểm tra cả [kế hoạch ban đầu](../../pilots/round1/pilot-plan.json) và kế hoạch thay toàn bộ 100 hạt P03. Bốn dãy hạt còn lại giữ nguyên.
- **P05 và P11.** [Mẫu dùng lại](../../research/customer_revision/reused.json) cho chênh P05 so với chính sách cuốn chiếu ở cơ sở +0,09 lượt trên 180 hồ sơ trong bảy ngày. Biên riêng ở hạt 6101 sửa số liên hệ ngoài lịch từ 0 thành 1, giữ nguyên lựa chọn và điểm. P11 loại 18.162 ô hộ-ngày, chênh trung bình ba bối cảnh từ −281,85 thành −289,60 nghìn đồng mỗi 320 hộ trong 90 ngày. Vẫn thua đối chứng.
- **P06.** Từ [30 hạt phát triển](../../research/cashback_revision/development/pairs.json), lấy ba mức hụt lớn nhất so với lịch phẳng khi đảo chiều. Bình quân giảm từ 16,479 còn 0,498 triệu đồng, phương án mới vẫn thua 26, hòa 3 và thắng một lần.
- **P09.** [Ghi nhận ca đêm](../../commercial/operations/REPORT.md) có 850 dòng lượt, 662 có thời điểm bắt đầu. Công gốc 20.270 phút chưa tính làm lại. Giảm một nửa nhân sự còn 11.730 phút. Lô lỗi dừng trước khi đo. Lô sạch chỉ được phép diễn tập.
- **P12.** [Bảng hiệu chỉnh](../../research/trial_revision/corrected.json) đổi sai số chuẩn và bỏ khoảng suy biến tại 27/1.482 ô, giữ nguyên trung bình. Một lượng cố định **trong từng hạt** vẫn có thể biến thiên giữa các hạt. [Nhiễu ở biên thử](../../research/trial_revision/drift.json) cho 12.208 và 45.591 báo nhầm trên 300.000 lượt ở bands và guard, tương ứng 4,069% và 15,197%. Không coi lượt lặp trên 30 hạt là 300.000 mẫu thị trường mới.

## Mức bảo đảm

[Thống kê](statistics.py) dùng 100 hiệu theo hạt, phân phối t với 99 bậc tự do, khoảng riêng theo từng hàng. Hiệu chỉnh Holm hai phía trong hai họ riêng gồm sáu và năm phép chính. Các đính chính hậu kiểm chỉ mô tả mẫu đã xem. [Bộ đọc Office](office.py) ghép văn bản trong XML, đối chiếu các ô được chỉ rõ và dò cách diễn đạt cũ. Không khóa byte ZIP Office, không nhận diện chữ trong ảnh hay đánh giá bố cục. Nội dung và số thứ tự bảng có thể cần cập nhật bộ kiểm ở bản mới. Dấu SHA-256 chuẩn hóa LF giúp nhận diện dữ liệu kiểm khi đối chiếu [biên bản](results.json). Cần có bản kho đáng tin để đối chiếu dấu.

Đã chạy tại Windows với Python 3.10.7, cả hai lệnh kiểm, gồm một lượt chỉ dùng thư viện chuẩn với `-S`. Cả 21 ca kiểm thử [hồi quy](test_claims.py) đạt qua unittest và pytest. Đây là hai cách chạy cùng bộ thử. Nhóm dự án tự kiểm tra bằng phép tính riêng. Chưa xác minh bằng dữ liệu thật hoặc thẩm định bên ngoài.
