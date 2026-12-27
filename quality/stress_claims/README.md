# Đọc ngược ba báo cáo độ nhạy từ số liệu gốc

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Ba con số chính khớp với ba phép đo khác nhau.** Bảng dưới dùng hiệu theo từng hạt và đơn vị nghìn đồng. Không cộng ba dòng. [Báo cáo Word](../../reports/stress/word/Stress_Review.docx), [PowerPoint](../../reports/stress/slides/Stress_Brief.pptx) và [trang tương tác](../../docs/stress/index.html) đều dùng [cùng bảng tổng hợp](../stress_release/summary.json).

| Vị trí | Phép tính từ quan sát | Kết quả và khoảng t 95% |
|---|---|---|
| P02 · Word 2–3, slide 3–4 | Mức bỏ lỡ lớn nhất của `option` trừ `robust`, trên 1.000 hồ sơ trong 12 tháng, 12 hạt | +971,49 [813,71 đến 1.129,27] |
| P03 · Word 4–5, slide 5–6 | Lãi lịch theo ngày trừ lịch gộp, cả kỳ, mức thưởng 20 điểm cơ bản năm, 30 danh mục cơ sở | +2.416,15 [1.362,09 đến 3.470,21] |
| P13 · Word 6–8, slide 7–9 | **Chi thêm** của `premium` so với `simple` trên 180 máy trong 14 ngày khi cầu còn 40%, 150 kỳ | +1.320,67 [1.266,45 đến 1.374,90] |

Đây là đối chiếu nội bộ bằng một cách tính riêng. P02 và P03 sử dụng lại mẫu phát triển. P13 có 32 hạt để chọn phương pháp và 150 hạt khác để đánh giá trong cùng mô hình mô phỏng. Các khoảng mô tả sự phân tán giữa hạt. Việc dùng lại một hạt ở nhiều tình huống không tạo thêm quan sát độc lập.

## Chạy kiểm tra

Từ gốc kho, dùng Python 3.10 trở lên với [phụ thuộc của dự án](../../requirements.lock) và Node.js 20 trở lên trên PATH. Không cần Word, Excel, PowerPoint, trình duyệt, máy chủ hoặc gói npm.

```sh
python -B -X utf8 -m quality.stress_claims
python -B -X utf8 -m quality.stress_claims --check
python -B -X utf8 -m pytest -q -p no:cacheprovider quality/stress_claims
```

Lệnh đầu tính lại, so số liệu và in lưu ý về cách diễn đạt. Sai đối chiếu trả mã 1. Lệnh `--check` còn trả 1 khi thiếu chỉ dẫn làm tròn quanh mốc phí hoặc vẫn mô tả nhu cầu dồn vào một ngày. Nên dùng lệnh này trước khi phát hành. Bộ kiểm chỉ đọc tệp trong kho. [Các ca hồi quy](test_claims.py) sửa bản sao trong bộ nhớ, gồm tráo ô bảng tính ngầm, tráo cả bảng tính lẫn dữ liệu biểu đồ, sửa ghi chú, đổi dấu và thay kết quả trên thanh trượt.

## Bốn bẫy khiến kết luận đổi nghĩa

**1. P02 · Đổi thứ tự lấy trung bình và lấy mức xấu nhất.** Từ [3.456 dòng](../../research/menu_stress/scores.csv), tách đúng năm độ phủ chính bằng `case`. Có nhiều dòng cùng `q` nhưng khác điều kiện phí và cách đo. Với mỗi hạt và quy tắc, tính mức bỏ lỡ bằng lãi tốt nhất khi biết trước trừ điểm quy tắc. Trong mỗi độ phủ lấy trung bình ba tình huống rồi lấy cực đại. Cuối cùng mới lấy trung bình 12 hiệu. Nếu lấy trung bình cả 12 hạt trước khi chọn độ phủ tệ nhất, hiệu là **1.233,44** thay vì 971,49. Cách thứ hai buộc các hạt cùng chịu một độ phủ. Đó là câu hỏi khác.

Ở hạt 4620, trong trường hợp thiếu đều, có thể nội suy lãi tại 70% bằng 0,4 lần lãi tại 25% cộng 0,6 lần lãi tại 100% do lãi tuyến tính theo độ phủ với quy tắc đã cố định. Kết quả +4.793,99. Hai số −803,46 và −322,09 là [ví dụ tối ưu đối nghịch đã lưu](../menu_review/evidence.json), tương ứng với giữ tỷ lệ trả phí chung và giữ tỷ lệ từng phân khúc. Phép kiểm đọc hai chứng cứ này và hai cực trị riêng của hạt 4629, không giải lại bài tối ưu xây ví dụ.

**2. P03 · Đừng dùng mốc hiển thị như nghiệm chính xác.** [Bảng chính](../../research/funding_stress/development.csv) có 750 dòng. Không trộn mức thưởng cố định và phép thử bổ sung cho phép 10, 20 hoặc 30 điểm. Trong [sổ bù vốn](../../research/funding_stress/bridge/development.json) mỗi dòng là một danh mục. Lấy chênh lệch lãi ban đầu trừ số điểm phí năm nhân chênh lệch lượng vốn thiếu sau đệm, chia 3.650.000. Lượng thiếu phải tính theo nghìn đồng nhân ngày. Dùng chênh lệch đỉnh thiếu thay cho diện tích thiếu sẽ sai đơn vị.

Trên 30 danh mục cho chọn ba mức thưởng, nghiệm trung bình là **237,144499…** điểm. Ở 237,14 điểm, hiệu còn **+0,051599 nghìn đồng**. Ở 237,15 điểm, hiệu là **−0,063084 nghìn đồng**. Cụm “hòa tại 237,14” trong bản đầu dễ bị hiểu là bằng 0 chính xác. Đọc đúng là **xấp xỉ 237,14**. Đảo điều kiện khoảng t của hiệu chứa 0 cho hai đầu 157,672510 và 355,014728 điểm. Tại đúng 157,67 điểm, đầu dưới của khoảng t đã là +0,031643 nghìn đồng. Không dùng các cận hiển thị làm chuẩn duyệt. Trong kịch bản `late`, cả ba nhu cầu bắt đầu từ ngày 31 và còn tiếp diễn theo từng kỳ hạn.

**3. P13 · Đổi dấu, đổi sổ hoặc bỏ kỳ hụt.** [Giao thức](../../research/service_level/PROTOCOL.md) xét khả năng tiết kiệm qua `simple − premium`. Báo cáo đảo chiều để nói **chi thêm**. Hai lịch cùng đủ chứng cứ mới xét kết luận rẻ hơn theo giao thức. Trong [4.050 dòng đánh giá](../../research/service_level/evaluation.csv), khi cầu còn 40%, `premium` đạt 150/150 kỳ, `simple` chỉ đạt 111/150. Thứ tự chi phí trong bảy lịch đủ chuẩn là mô tả trên mẫu.

| Câu hỏi tính lại | Chênh lệch chi phí bình quân, nghìn đồng |
|---|---:|
| Trên cả 150 kỳ, chưa phạt tồn cuối kỳ theo thước đo chính | +1.320,67 |
| Cộng phạt tồn cuối kỳ, vẫn 150 cặp | +1.170,91 |
| Chỉ giữ 111 cặp cùng đạt, chưa phạt tồn cuối kỳ | +1.402,04 |

Việc loại 39 kỳ hụt ở dòng cuối phụ thuộc chính vào kết quả cần đánh giá. Chỉ dùng dòng đó để phát hiện sai mẫu. Số bó được phục vụ lấy từ cầu trừ thiếu. Trường `delivered_bundles` đếm bó nạp vào máy, không dùng làm tử số đo phục vụ.

**4. P13 · Khác mẫu số và khác ngưỡng.** Trung bình 150 tỷ lệ của `simple` là 98,293%. Chia tổng bó được phục vụ cho tổng cầu cho 98,280%, vì lúc đó kỳ cầu cao có trọng số lớn hơn. Với `premium`, 100 kỳ có máy dưới 90%, 15 kỳ có máy thiếu ít nhất ba ngày, 14 kỳ có cả hai dấu hiệu. Hai dấu hiệu trong cùng kỳ có thể thuộc hai máy khác nhau.

Ở mức xác suất hụt 10%, xác suất nhị thức quan sát không quá bốn kỳ hụt là 0,000548. Với năm kỳ là 0,001919, lớn hơn 0,05/27. Do đó, với 150 kỳ, kiểm ngưỡng bằng tỷ lệ nhỏ thứ năm và lấy cả dấu bằng. Ở cầu giảm, ngưỡng của `premium` là 1765/1782. Hai mức 99,04601% và 99,04602% nằm hai phía của ngưỡng. Trang tương tác chỉ cho chỉnh từng 0,1 điểm phần trăm. Dùng phân số để kiểm biên sát hơn. Quét thêm ngưỡng là hậu kiểm.

## Mức bảo đảm

- [measure.py](measure.py) kiểm 30 dấu tệp chuẩn LF do [hồ sơ tổng hợp](../stress_release/sha256_lf.json) cung cấp, cùng hai dấu đầu vào trong sổ bù vốn. Tính từ 8.256 dòng chính, 450 bản ghi cận và 378 hàng tổng hợp theo ngày. Tính khoảng t bằng phân vị SciPy, ngưỡng nhị thức bằng phân số, cận phí bằng nghiệm phương trình bậc hai. So số thực với sai số tuyệt đối tối đa 0,0000002 theo đơn vị của trường để hấp thụ làm tròn dữ liệu nguồn. Nhãn, số đếm, dấu mốc và phân số ngưỡng phải khớp.
- [office.py](office.py) theo liên kết nội bộ đến đúng biểu đồ, trang ghi chú và bảng tính của hai tệp Office. Kiểm các ô công bố, điểm lưu sẵn của năm biểu đồ, nhãn, đơn vị, miền trục, vùng ô dữ liệu và giá trị trong tệp XLSX nhúng. Kiểm các con số nổi bật trong 10 bảng Word, nội dung 10 slide và ghi chú. Cách kiểm không dựa vào mã tạo báo cáo.
- [website.cjs](website.cjs) gọi các hàm trình bày thật từ phiên bản mã trong kho. [web.py](web.py) đối chiếu dữ liệu với JSON, 11 lựa chọn tình huống, hai bộ thưởng nhân năm mức phí và 453 vị trí thanh trượt. Với từng ngưỡng, duyệt lại chín lịch từ tỷ lệ thứ năm, không dùng hàm chọn của giao diện làm chuẩn.
- Kiểm các trường và câu đã nêu, không chứng nhận mọi câu văn. Không kiểm bố cục hiển thị, điều hướng bằng bàn phím hoặc thao tác thực trên trình duyệt. Không tái tạo môi trường giả lập, giải lại thuật toán, xác thực thời điểm khóa hay chứng minh giả định kinh tế. Các dấu tệp đối chiếu với danh sách trong cùng kho, không thay thế xác minh nguồn bên ngoài.
