# Kiểm tra tài liệu học và đề xuất thử nghiệm

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Kết quả chính.** Cả 16 bài có lệnh chạy mẫu, ví dụ tính tay kiểm lại được và liên kết trực tiếp tới mã, trình kiểm và kiểm thử. Hai sai khác do làm tròn ở bảng phát triển P01, P03 đã được sửa và có kiểm thử hồi quy. Bắt đầu với [bài nộp hai kênh](../../training/submission/README.md) hoặc [lộ trình bốn tuần](../../training/README.md). Khi báo cáo, tách điểm trên tình huống dùng để phát triển khỏi điểm trên tập đánh giá nhiều hạt.

Đây là rà soát chéo nội bộ. Tiêu chí áp dụng ở cấp tài liệu và bài thực hành, không dùng điểm số này để phê duyệt sản phẩm hay thay thế đánh giá độc lập ở môi trường triển khai.

## Kiểm lại

Chạy trong môi trường dự án, tại gốc kho.

```sh
python -B -m quality.education_review.review
python -B -m pytest -p no:cacheprovider -q quality/education_review
python -B -m quality.education_review.smoke
python -B -m quality.education_review.replay
python -B -m commercial.pricing
```

- **Hai lệnh đầu** thích hợp cho CI. [review.py](review.py) kiểm câu hỏi mở đầu, lệnh mẫu, các phần bắt buộc, liên kết tệp cục bộ, ví dụ, bảng CSV và giá. Để kiểm một cây tài liệu khác, thêm `--root <thư-mục-gốc>` vào lệnh đầu. Bộ kiểm không thực thi nội dung lấy từ Markdown. [Chín ca pytest](test_examples.py) tính lại đáp án, kiểm tính hợp lệ và đưa trở lại từng sai số cũ để chứng minh có thể phát hiện.
- [smoke.py](smoke.py) sao chép mã và cấu hình vào thư mục tạm, chạy 35 lệnh con trên một luồng và tự dọn bản sao. Có 16 lệnh `run --profile small --seed 42` với 16 tệp kiểm định không ghi vi phạm. Lệnh tạo đề và hai lần chấm P01 loại bài trống, nhận đáp án 30/30. Các bộ P03, P04, P07 và bài đánh giá chính sách giữ chân đều loại bài trống 0/100 và nhận lời giải 100/100. Chạy bằng mã đã rà soát, không nhập bài nộp của người lạ.
- [replay.py](replay.py) chạy tại chỗ bộ giải và trình kiểm sẵn có trên các mẫu phát triển nhỏ. Đối chiếu những bảng đã chỉ ra bên dưới. Đây là phép tái lập riêng, có thể nhạy với phiên bản bộ giải, nghiệm hòa và giới hạn thời gian. Không ghi đè kết quả gốc.
- Lệnh cuối đối chiếu bảng dự toán của nhóm dịch vụ. Bộ kiểm còn tính lại số ngày công, giá vốn mỗi ngày theo vai trò, chi phí khác, dự phòng và biên của chín phương án. Đơn giá bán trước thuế được tính ở bước cuối.

## Sai khác được lưu để kiểm hồi quy

| Đề tài và phép đo | Ô cũ | Số gốc | Ô sau khi làm tròn |
| --- | ---: | ---: | ---: |
| [P01](../../projects/P01/study.csv), hạt 42, `milp.solve_s` | 0,423 | 0,42245379999803845 giây | 0,422 |
| [P03](../../projects/P03/study.csv), hạt 17, `wide.kpi` | 8.359,93 | 8.359,924667011102 nghìn đồng | 8.359,92 |

Đọc trực tiếp hai CSV, làm tròn **một lần** theo số chữ số của cột. Lệnh kiểm trên bản cũ trả mã 1 với đúng hai chỗ lệch. Bản sửa trả mã 0. Không có thay đổi thứ tự phương án, mục tiêu hay điểm gốc. Khi tái lập kết quả đã công bố, so với thời gian trong tệp nguồn. Không buộc lần chạy mới có cùng thời gian.

## Ma trận rà soát

Mỗi hàng đã kiểm câu hỏi, lệnh mẫu, ví dụ, đề bài, liên kết mã giải và kiểm định, thí nghiệm, triển khai và điều kiện dừng. Cột thứ ba chỉ ra cách người đọc có thể kiểm tiếp. Dấu **bộ riêng** chỉ dùng cho bộ luyện có chấm bài tách khỏi lời giải. Các thí nghiệm sửa mô hình trong README còn cần người học bổ sung kiểm thử và thảo luận, kể cả ở bài đã có bộ riêng.

| Bài | Phép tính đối chiếu ở đầu bài | Bằng chứng thực hành | Điểm cần làm rõ khi hướng dẫn |
|---|---|---|---|
| [P01](../../projects/P01/README.md) | 27 lựa chọn, tốt nhất 225, không gọi đạt 135 | [Bộ riêng](../../training/starter/README.md), 5 hàng hạt 42 | Bài hai kênh chưa có quỹ và 50 bậc. Đừng dùng kết quả của bài nhỏ để chứng nhận nghiệm chia khối. |
| [P02](../../projects/P02/README.md) | (12 + 10 + 14)/5 − 12/3 = 3,2 | [Bộ riêng](../../training/labs/p02/README.md), 5 hàng trung bình ba hạt | Tách phí vận hành khỏi phí liên hệ. Cần tự viết ca chống đếm trùng. |
| [P03](../../projects/P03/README.md) | 39,45 − 14,79 ≈ 24,66 nghìn | [Bộ riêng](../../training/labs/p03/README.md), 4 hàng hạt 17 | Nhóm A của bộ riêng dùng xác suất 65%, ví dụ chính dùng 60%. Không thể chép cùng đáp số. |
| [P04](../../projects/P04/README.md) | 40 − 7,2 − 5 − 6 = 21,8 | [Bộ riêng](../../training/labs/p04/README.md), [39 hàng phát triển](../../projects/P04/study.csv) | Bảng phát triển được dẫn trực tiếp từ đề. Cần đặt bên cạnh [vốn sau biến động](../../research/p04_audit/README.md). |
| [P05](../../projects/P05/README.md) | (0,7 − 0,4) × 0,6 = 0,18 | Tái lập 3 điểm hạt 473 | Tối ưu dự báo cho 29,566, thấp hơn tham lam 29,595 khi chấm. Kiểm ràng buộc riêng hai ngày cần ca mới. |
| [P06](../../projects/P06/README.md) | 10.000 đồng, thêm một đồng trả lại thì bằng 0 | Tái lập hạt 473, phí và quỹ | Đổi chính sách sang hoàn phần vượt ngưỡng cũng buộc đổi bộ tính lại. |
| [P07](../../projects/P07/README.md) | Giao đúng kỹ năng cho 170 | [Bộ riêng](../../training/labs/p07/README.md), hạt 473 với 1.800 việc | Bài lịch 155 đã trừ phí chuyển 15. Cần tách mục tiêu số việc khỏi giá trị ròng. |
| [P08](../../projects/P08/README.md) | (10 + 0,5 × 4)/1,5 = 8 | Thay hệ số phạt và tương quan | Đơn điệu của rủi ro trên tập tối ưu không tự áp dụng khi chấm trên bộ sốc khác. |
| [P09](../../projects/P09/README.md) | A trước đạt 1, B trước đạt 2 | Đối chiếu 4 quy tắc ở hai phân bố giờ đến, hạt 473 | Chỉ thử B trước khi B đã tới. Đừng gộp lợi ích đổi ca và đổi ưu tiên. |
| [P10](../../projects/P10/README.md) | −4 so với +5, chênh 9 | [Bộ riêng về đánh giá chính sách](../../training/impact/DE_BAI.md), bảng 6 trạng thái | Bài luyện ước lượng hai lịch đã chốt. Không chứng nhận mô hình tự học tác động ngoài mẫu. |
| [P11](../../projects/P11/README.md) | 40 + 30 = 70 nghìn-ngày | Thêm thiết bị theo vùng | Tách số dư từ bên ngoài và tiền chuyển cùng hệ thống. |
| [P12](../../projects/P12/README.md) | 1 − 0,95⁶ ≈ 26,49% khi độc lập | [Lượt 42](../../docs/evidence/P120.json), báo nhầm 4,78% | 5.000 lần lặp trong cùng kịch bản chưa cho 5.000 môi trường độc lập. |
| [P13](../../projects/P13/README.md) | So lịch hai ngày, chi phí 19, 7 và tối ưu 4 | 105 dòng, 35 cặp cấu hình và hạt | Phải đổi dấu điểm âm khi giải thích chi phí. Trần từng ngày cần mô hình mới. |
| [P14](../../projects/P14/README.md) | 2 chỗ so với 3 chỗ, đường đi 1 m | Đối chiếu bảng hạt 42, 5 hiệu cho trung bình +4 | Tách lượt đặt trước khỏi số người đến và giữ mẫu số vùng xa. |
| [P15](../../projects/P15/README.md) | Thứ hạng 2 và 3 cho −5 và 0 | Đối chiếu bảng hạt 42, 5 hiệu cho trung bình +17,56 | Cần chặn sai số lịch sử chưa đủ thời gian quan sát. Chạm 0 chưa phải thiếu. |
| [P16](../../projects/P16/README.md) | 5 × 5 − 5 = 20, chuỗi đạt 50 | Tính lại năm trung bình từ 75 hàng | Cắt quỹ làm điểm chấm tăng ở một mẫu không có nghĩa giảm ngân sách tạo thêm giá trị. |

## Cách dùng bản rà soát

1. **Đã sửa ở bản 2.4.1.** Hai ô đã được làm tròn lại, có kiểm thử cả hai giá trị cũ. P04 đã đặt liên kết đến [39 dòng đối chứng](../../projects/P04/study.csv) cạnh kết luận. Dự báo thỏa trần tại thời điểm lập kế hoạch vẫn có thể dẫn tới vượt vốn sau biến động. Tách hẳn phép đo 6/10 ở hồ sơ chuẩn khỏi thí nghiệm độ nhạy.
2. **Trước buổi tự học.** Với [bài P01](../../training/submission/README.md), giữ riêng mã bài và dấu biên nhận. Mốc 30/30 đếm số ca cố định đạt. [Bốn bài P02, P03, P04, P07](../../training/labs/README.md) và [đánh giá chính sách P10](../../training/impact/README.md) chấm riêng theo thang 100, cần ít nhất 80 điểm và không mắc lỗi loại. Mức 75/100 trong [lộ trình bốn tuần](../../training/README.md) dành cho hồ sơ tổng kết.
3. **Trước buổi bảo vệ.** [Bộ phản biện](../../research/CHALLENGE.md) tập hợp bốn góc nhìn cho P01–P04. Sau đợt rà soát ban đầu, kho đã bổ sung [12 phiếu P05–P16](../../training/defense/README.md). Chọn [một đề](../../training/defense/questions.md), ghi quyết định trước khi mở dữ kiện bổ sung rồi so với [đáp án](../../training/defense/answers.md). Giải thích bẫy dữ liệu và điều kiện dừng. Lệnh `python -B -m training.defense` đối chiếu 62 kết quả tính tay.
4. **Trước thử nghiệm ở đơn vị sử dụng.** [Ba đề xuất P07, P01, P03](../../commercial/README.md) có [kịch bản trình bày 10 phút](../../commercial/DEMO.md) và [ba mức dự toán](../../commercial/COSTS.md). Đối chiếu được số học theo giả định. Vẫn cần xác nhận phạm vi, nhân lực, chi phí và tiêu chí dừng cùng bên triển khai.

Phạm vi kiểm tự động gồm các phép tính và bảng nêu trên. Việc có tiêu đề hay liên kết đúng chỉ xác nhận cấu trúc. Chưa kiểm mọi con số trong phần diễn giải, chưa quan sát người học làm bài và chưa đo hiệu quả đào tạo. Không chạy lại thí nghiệm lớn, không kiểm liên kết ra ngoài hay thử trên dữ liệu vận hành.
