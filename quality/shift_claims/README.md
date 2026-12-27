# P07 · Đối chiếu báo cáo phân lịch với từng hồ sơ

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

[Word](../../reports/shift/word/Shift_Review.docx) và [PowerPoint](../../reports/shift/slides/Shift_Brief.pptx) dùng cùng lịch gốc. Khi thiếu người, điểm tăng bình quân **19.881,47 đồng mô phỏng/ca**, nhưng **46 hẹn bất lợi phát sinh ròng** trên 1.959 hẹn. Khoảng mô tả 95% cho chênh lệch từng cặp còn chứa 0. Chưa đủ bằng chứng thay cách xếp lịch.

## Kiểm lại từ gốc kho

Dùng Python 3.10 trở lên với môi trường của dự án theo [requirements.lock](../../requirements.lock). Trong PowerShell, từ môi trường đã kích hoạt, chạy

~~~powershell
$env:OPENBLAS_NUM_THREADS = "1"
$env:OMP_NUM_THREADS = "1"
$env:MKL_NUM_THREADS = "1"
python -B -X utf8 -m quality.shift_claims --check
python -B -X utf8 -m pytest -q -p no:cacheprovider quality/shift_claims
~~~

Lệnh đầu in số bảng, ô, biểu đồ, sổ nhúng, dấu SHA-256 của đúng hai tệp đã mở và của bản kê dữ liệu. Mã thoát khác 0 nghĩa là phải điều tra. Hai lệnh đều chỉ đọc bản gốc. Khi thử sửa sai, bộ kiểm tạo bản sao trong bộ nhớ. Không cần cài Office để đọc các gói XML.

Lần kiểm trên Windows, Python 3.10.7, một luồng, cả hai lệnh trả mã 0 và **34/34 kiểm thử đạt**. Bản kê của lô phát triển có SHA-256 chuẩn LF là **f5ab6de45225bb7fbedc9c6d37a999f104bfeb2624f0b6265498ef87cf0aa59c**. Mã băm của tài liệu có thể thay đổi khi lưu bằng Office. Bộ kiểm dùng nội dung các phần có liên kết với nhau, không buộc mã băm cả tệp Office giữ nguyên.

| Phạm vi | Cách đọc độc lập | Kết quả |
|---|---|---|
| Word | Đọc lần lượt các ô, tiêu đề, đơn vị, các nhận định định lượng chính và chú thích mô phỏng | 15 bảng, 219 ô, 2 biểu đồ, 2 sổ |
| PowerPoint | Theo đúng thứ tự trình chiếu, mỗi trang gắn với bảng, lời trình bày, ghi chú và biểu đồ của nó | 16 trang, 16 ghi chú, 9 bảng, 117 ô, 3 biểu đồ, 3 sổ |
| Biểu đồ | Lần theo quan hệ tới tệp XLSX tương ứng, kiểm tiêu đề chuỗi, thứ tự, nhãn, công thức dẫn cột, độ chính xác hiển thị, bộ nhớ đệm và ô gốc | Đủ 5 cặp, kể cả bảng có hai cột danh mục riêng và biểu đồ tính bằng nghìn đồng |
| Thử sửa dữ liệu | Thay một lỗi mỗi lần ở tài liệu, ghi chú, dữ liệu biểu đồ hoặc ô Excel | Chặn 30/30 bản sai, gồm đảo dấu chi phí, sai đơn vị, cột lệch, sai trường hợp chạm cận và hệ số t bị cắt |

## Từ bản ghi tới kết luận

1. [data.py](data.py) dùng bộ đọc và kiểm phiên bản của [quality/shift_review](../shift_review/README.md) để mở [lô phát triển](../../research/shift_assignment/development/manifest.json). Kiểm 128 bản ghi gồm 120 lượt chính và 8 lượt đo tải. Trong đó 32 lượt dùng lại quyết định đã có vì cùng thông tin khi chốt. Đối chiếu đầu vào, lịch, cận và nhật ký giữa hai cơ chế chậm. Tính lại 600 dòng điểm của 5 cách trên 120 lượt chính. Chỉ 30 hạt tạo ca, mỗi hạt trải qua cả bốn tình huống.
2. Từ lịch và thời lượng tạo lại bằng bộ sinh chung, dùng sổ độc lập của nhóm kiểm định để xác định việc đã phục vụ. Tự tính lại giá trị hoàn tất và bốn khoản trừ ở từng hồ sơ, kể cả phép lấy phần nguyên của phạt trễ. Kiểm riêng ca 19727. Hai lịch chỉ khác điểm ròng của hồ sơ 26. Khi phút rảnh tăng từ 335 dự kiến lên 340, thời gian còn lại giảm xuống 20 phút, trong khi điều kiện nhận việc là 25 phút. Điểm ròng chuyển từ +57.727 sang −14.000 đồng.
3. Ghép lại hẹn gốc chưa bắt đầu tại phút 125 theo mã hồ sơ. Trễ **đúng** 30 phút chưa bị tính. Giữ hai lịch cố định để so 697 hẹn bất lợi chung, 78 hẹn khắc phục và 124 hẹn bất lợi mới. Đối chiếu [sổ hậu kiểm](../../research/shift_assignment/posthoc/appointments.csv) và [bảng ghép hẹn](../shift_review/appointments.json). Tự tính chênh lệch t theo cặp, giá hòa vốn, thay đổi khi nhiễu chung và riêng, tiền trước và sau của [lần giải lại thứ tư](../../research/shift_assignment/reliability/evidence.json).
4. Đọc [nghiên cứu riêng về chi phí hẹn](../appointment_cost/README.md) và chạy bộ đọc lại 120 ca, 420 dòng thống kê của nghiên cứu đó. Thêm một cách tính độc lập bằng truyền khối lượng xác suất nguyên theo phút rảnh. Khi nhân viên không thể nhận việc tiếp, giữ nguyên phút rảnh. Khi có thể nhận, cộng khối lượng tương ứng vào số hẹn đã phục vụ và từng ngưỡng trễ. Với nhiễu chung, lấy một độ lệch cho cả chuỗi việc của một người, rồi lấy kỳ vọng theo ba độ lệch có thể có. Tính tuyến tính cho phép cộng kỳ vọng của từng người dù họ có cùng nhiễu. Cách này không cho phân phối số hẹn trễ đồng thời của cả vùng. Đối chiếu cả hai giả định, bốn lịch gốc và năm ngưỡng. Kiểm thêm kỳ vọng phần điểm đã khóa.
5. [words.py](words.py) và [slides.py](slides.py) chuyển các kết quả tính lại thành từng bảng và các cụm nhận định cần có. [office.py](office.py) đọc tệp thực tế. Không gọi mã dựng Word, dựng slide hay bộ tối ưu để sinh lại nghiệm khác.

## Những điểm có thể làm sai quyết định

- **Độ chính xác.** Trung bình chênh lệch trong 30 ca có người nghỉ bằng 596.444 / 30. Dùng hệ số t đủ 2,045229642132703 với 29 bậc tự do cho đầu dưới −40,452406 đồng/ca, tức −40,45 sau làm tròn. Thay trực tiếp hệ số hiển thị 2,04523 cho −40,455892, làm tròn thành −40,46. Phần thuyết minh và ghi chú đã nêu rõ hệ số dùng khi tính. Khoảng này có tính mô tả, chưa hiệu chỉnh nhiều so sánh.
- **Chứng nhận.** Trong 30 ca có người nghỉ, hạt 19730 có hai dòng chạm cận 2.037.058 đồng. Lịch theo hạn và bước ghép vùng cho cùng một quyết định. Đây là một lịch ở một ca. Lịch theo thời lượng không có ca nào đạt cận. Cận danh nghĩa chỉ áp dụng cho phần chưa bắt đầu.
- **Hai câu hỏi về phí.** Giữ hai lịch cố định thì chênh lệch cả mẫu là 596.444 − 46c khi bù cả hủy lẫn trễ, hoặc 596.444 − 49c nếu chỉ bù hẹn đã phục vụ muộn. Hai mức nguyên đầu tiên làm chênh lệch âm lần lượt là 12.967 và 12.173 đồng/hẹn. Ở mức 14.000 đồng/hẹn, cách đầu cho −47.556 đồng cả mẫu. Phép kiểm bổ sung chọn một trong bốn lịch trước khi mở kết quả theo quy tắc thận trọng R cho +240.011 đồng cả mẫu. Đây là phép hậu kiểm riêng có quyền chọn lại lịch. Không dùng kết quả đó để thay thế số so hai lịch trong báo cáo.
- **Khả năng tái lập.** Khi giải lại ca 19701 với 288 hồ sơ, lần thứ tư hoán đổi hồ sơ 77 và 252 giữa người 3 và 11. Điểm danh nghĩa giữ nguyên, nhưng chênh lệch thực hiện khi chậm độc lập đổi thêm −119.723 đồng. Bộ kiểm so lịch trong sổ gốc và các lịch giải lại đã lưu, chưa quy nguyên nhân cho giới hạn thời gian hay cách phá hòa.

## Giới hạn

Đây là kiểm chéo nội bộ trên dữ liệu phát triển. Có dùng chung bộ sinh và các thành phần kiểm sổ, cận, kỳ vọng theo vùng và đường chi phí đã nêu. Bộ kiểm so toàn bộ ô bảng và các phát biểu chính đã định danh. Nó không diễn giải mọi câu tự do, không chứng minh quan hệ nhân quả, không thay cho xem bố cục sau kết xuất và không chứng nhận nguồn gốc tài liệu bằng chữ ký số. Nếu sửa nhãn, cách diễn đạt hoặc chia lại trang, cần đối chiếu ý nghĩa với nguồn trước khi cập nhật phép kiểm.
