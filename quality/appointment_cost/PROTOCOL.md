# P07 · Nguyên tắc hậu kiểm chi phí giữ hẹn

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

## Phạm vi đã xem trước

Đây là nghiên cứu **sau khi đã quan sát kết quả phát triển**. [Biên bản kiểm chéo](../shift_review/README.md) đã cho biết ở ca nghỉ người, ứng viên tăng điểm, có thêm 46 hẹn hủy hoặc bắt đầu trễ trên 30 phút và ngưỡng đổi dấu thực hiện khoảng 12.966 đồng. Cũng đã biết ba ca đảo dấu kỳ vọng điểm dưới nhiễu chung. Các quan sát ấy gợi ra câu hỏi này. Chốt nội dung dưới đây trước khi tính đường bao kỳ vọng mới. Không coi đó là đăng ký trước khi xem dữ liệu, không mở thêm hạt, không dùng để kiểm định xác nhận.

Giữ nguyên 30 hạt 19701–19730 cỡ `small` trong [kho phát triển](../../research/shift_assignment/development/manifest.json) đã kiểm. Mỗi hạt qua bốn tình huống `base`, `absence`, `slowdown`, `cluster`. Không gộp các tình huống. Chỉ xét bốn lịch cố định `reference`, `candidate`, `p07`, `baseline`. Thứ tự vừa liệt kê cũng là thứ tự ưu tiên khi hòa tuyệt đối. Không điều chỉnh việc, khách hay người giữa các lịch.

## Mục tiêu và thông tin có sẵn

Ở phút 125 chỉ nhận thông tin hiển thị trong `problem` và các dãy mã việc `routes`. Không nhận tên tình huống, hạt, thời lượng ẩn, điểm kỳ vọng hay kết quả mô phỏng. Lịch công bố ban đầu tính từ phút 0 theo phút gốc của từng việc, trước khi có chậm hệ thống. Mọi việc đã bắt đầu trước mốc đều khóa. Việc kết thúc đúng phút 125 đã xong, việc đang làm chỉ cho biết đã bắt đầu và chưa xong, do đó phải loại các thời lượng không tương thích khi tính kỳ vọng.

Tại mỗi ngưỡng h thuộc 0, 15, 30, 45, 60 phút, chỉ đếm các hẹn có trong lịch cũ nhưng chưa bắt đầu vào mốc. Đếm một lần nếu cuối ca không phục vụ hoặc bắt đầu **sau** giờ hẹn cũ cộng h. Đúng ngưỡng không tính. Hồ sơ mới, hẹn đang dở hay đã xong không thuộc mẫu. Giữ nguyên giá trị ròng toàn ca S và bốn khoản trừ cũ. Với Nₕ là số hẹn bất lợi, quy đổi mục tiêu phụ thành S − c Nₕ. Điểm cao hơn tốt hơn. Tính theo đồng mô phỏng, mỗi phí c tính cho một hẹn.

Chỉ tiêu khám phá chính chọn `absence`, h = 30, c = 14.000, so phương pháp thận trọng với `reference`. Chọn 14.000 theo tổng hai hệ số giả định đã có cho thay đổi và tồn (6.000 + 8.000), mức thấp c = 6.000 theo hệ số thay đổi. Bổ sung c = 0 để tách tác động đổi tiêu chí khỏi tác động chọn lịch. Đây là **giá bóng thêm** để thử mức ưu tiên, có thể trùng một phần thiệt hại đã tính, không phải chi phí ước lượng hay phí cho khách.

## Quy tắc chốt trước khi chạy phép tính mới

Hai mô hình dùng cùng phân phối biên nhiễu −5, 0, +5 phút có trọng số 1, 3, 1. Mô hình I độc lập theo việc. Mô hình C dùng chung một nhiễu cho mọi việc chưa nhận trong từng vùng, các vùng độc lập. Hai mô hình giữ nguyên hậu nghiệm việc dở, chậm hệ thống công khai và cùng điều kiện đủ phút trước khi nhận việc. C là mô hình nhạy cảm giả định cả khi chậm hệ thống bằng 0. Ở dữ liệu đã lưu, chỉ `cluster` thực sự dùng C.

1. Với từng mô hình m, lịch j, tính chính xác Uₘⱼ = Eₘ[Sⱼ] − c Eₘ[Nₕⱼ] theo thông tin công khai. Lập đường bao trên cho mọi c ≥ 0, gồm cả hòa tại điểm gãy. Quy tắc I chọn cực đại dưới I. Quy tắc C là đối chiếu độ nhạy.
2. Quy tắc thận trọng R chọn j tối đa hóa minₘ (Uₘⱼ − Uₘ,reference). Vì có thể giữ `reference`, giá trị tối ưu luôn không âm. Kiểm từng luật, từng c và từng điểm gãy. Bảo đảm chỉ áp dụng cho kỳ vọng của các phương án cố định trong hai luật và hỗn hợp của chúng. Không bảo đảm kết quả từng lần, mức dịch vụ cứng hay phân phối ngoài hai luật.
3. So với cận biết mô hình khi ra quyết định bằng maxⱼ Uₘⱼ. Sau khi đóng lựa chọn, mới đối chiếu với chấm thực hiện trên cùng bốn lịch đã lưu và cận biết trước kết quả là maxⱼ(Sⱼ − c Nₕⱼ) ở từng đường. Không so điểm thực hiện với cận kỳ vọng như một vi phạm.
4. Theo từng tình huống, h và c, công bố mức trung bình trên 30 ca, số thắng/hòa/thua, lựa chọn, thay đổi hẹn, chênh lệch điểm, thiếu hụt so với hai cận, ca thua và tệp có thể nạp theo từng hạt. Chênh lệch luôn trừ `reference`. Mục tiêu là minh họa đánh đổi, không chọn tham số dựa trên kết quả đẹp.
5. Dừng diễn giải nếu thiếu ca, dấu nguồn thay đổi, sai tính khả thi, kỳ vọng ròng không khớp sổ riêng, chọn khác khi tín hiệu giống nhau, có lỗi ưu thế thận trọng theo kỳ vọng hoặc sai cận biết trước. Vét cạn các ca nhỏ kiểm xác suất, khóa hẹn, trễ bằng ngưỡng, chặn việc và đường bao. Đo lại thời gian một luồng và phân biệt thời gian tính quy tắc với kiểm toán toàn bộ.

