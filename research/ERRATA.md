# Khi nào phải sửa một kết quả đã công bố?

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Một hồ sơ đổi trạng thái lúc đang chấm, một bảng ghi sai số lần liên hệ và một mô hình thua đối chứng có hậu quả khác nhau. Nhật ký này chỉ ra kết quả nào cần đọc lại và quyết định nào còn đứng vững. Các bảng ban đầu vẫn nằm ở đường dẫn cũ để đối chiếu.

## Bản 2.4.1

- [P01, hạt 42, MILP](../projects/P01/study.csv) có thời gian 0,4224538 giây, hiển thị 0,422 thay cho 0,423. [P03, hạt 17, quỹ 10 điểm](../projects/P03/study.csv) có điểm chấm ẩn 8.359,924667 nghìn đồng, làm tròn 8.359,92 thay cho 8.359,93. [Bộ kiểm số liệu bài học](../quality/education_review/README.md) đối chiếu trực tiếp với tệp gốc. Giữ nguyên dữ liệu, lịch chọn và xếp hạng.
- [Lỗi phản hồi trên Windows](https://github.com/GauDenAQ/retail-decision-lab/issues/23) khiến một yêu cầu mới đôi khi gặp báo bận sau khi đã nhận kết quả trước. Đã chuyển thao tác nhả khóa tính toán lên trước thao tác trả phản hồi ở ba ứng dụng cục bộ. [29 phép thử](../tests/test_compute_lock.py) quan sát khóa ngay trước khi gửi dữ liệu. Trên Windows, chạy tách từng yêu cầu có 21 trường hợp lỗi trước sửa, không còn lỗi sau sửa. Đây là bộ tình huống chủ động tạo, tỷ lệ lỗi trên máy người dùng chưa được đo.

## Các đợt trước

| Bài | Điều đã kiểm | Điều thay đổi | Cách dùng |
|---|---|---|---|
| [P09 · hàng đợi](../commercial/operations/README.md) | Một ngày 750 hồ sơ, 68 người, 850 dòng sổ lượt của ca đêm (gồm hồ sơ gốc, sửa và tồn) | Dữ liệu thiếu hoặc sai phải chặn trước khi đo. Cắt một nửa nhân sự khiến nhu cầu gốc 20.270 phút, chưa kể làm lại, vượt 11.730 phút hữu dụng | Đọc [phiếu kiểm lô](../commercial/operations/REPORT.md). READY chỉ cho phép diễn tập |
| [P05 · hai lần liên hệ](customer_revision/README.md) | Lịch đặt trước rỗng nhưng có một liên hệ mới ở phiên sau | Hạt 6101, 9 hồ sơ, quỹ (0, 3). Số liên hệ mới là 1. Điểm và lựa chọn giữ nguyên | So hai tập mã khách, kể cả khi tập trước rỗng |
| [P06 · hoàn tiền](cashback_revision/README.md) | 30 hạt phát triển, 1.000 thẻ, bốn bối cảnh | Khi đảo chiều, bình quân ba mức hụt nặng nhất so với lịch phẳng giảm từ 16,479 còn 0,498 triệu đồng. Chính sách mới vẫn thua 26, hòa 3 và thắng 1 lần | Giảm mức hụt ở đuôi phân phối chưa đủ để chọn chính sách. Xem thêm [ba ca phản biện](../quality/cashback_revision_review/README.md) |
| [P11 · thanh toán hộ kinh doanh](customer_revision/README.md) | Dùng lại 100 danh mục, mỗi danh mục 320 hộ trong 90 ngày | Loại 18.162 ô hộ-ngày bị ghép sai. Chênh lệch trung bình từ −281,85 thành −289,60 nghìn đồng. Kết luận thua đối chứng giữ nguyên | Dùng [kiểm tổng dòng tiền](customer_revision/rdl94/README.md). Không cộng giá trị ghép nhầm vào lợi ích |
| [P12 · phân bổ thử nghiệm](trial_revision/README.md) | 27 trong 1.482 ô thống kê cần đính chính. Kiểm riêng chứng nhận tối ưu và lịch từng phương pháp | Trong từng hạt với thiết kế cố định, đại lượng không biến thiên có sai số chuẩn bằng 0, bỏ khoảng suy biến. Giá trị giữa các hạt có thể khác nhau. Khi nhiễu thay đổi, tỷ lệ báo nhầm ở biên thử là 4,069% với bands và 15,197% với guard | Kết luận phụ thuộc mô hình nhiễu. Dùng [bảng hiệu chỉnh](trial_revision/corrected.json), [giả định](trial_revision/MATH.md) và kiểm lịch bổ sung |

## Tách các loại bằng chứng

- **Thông tin biết lúc chốt** quyết định khách nào còn quyền được liên hệ, người nào có mặt và ngân sách có đủ không. Dữ liệu phát sinh sau đó chỉ phục vụ chấm kết quả. Cách tính lý tưởng biết trước tương lai chỉ là mốc tham khảo.
- **Hậu kiểm** dùng lại các mẫu từng được xem. Các bản sửa P05, P06, P11 và P12 ở trên không tạo thêm một tập xác nhận độc lập. Với P11, 100 hạt từng được giữ riêng nay đã được dùng lại. [Bộ kiểm khác tác giả](../quality/customer_revision_review/README.md) kiểm cả cách tính cũ và mới.
- **Thử nghiệm điều phối lại** có [giao thức và cam kết riêng](../dispatch/PROTOCOL.md) cho 100 danh mục mới. Mỗi danh mục đi qua bốn tình huống và sáu cách xử lý. Khi tính khoảng tin cậy, đó là 100 cặp độc lập theo thiết kế mô phỏng. Cộng bốn tình huống thành 400 quan sát độc lập sẽ làm sai độ bất định.

## Thử kiểm lại ở máy cá nhân

Từ gốc kho sau khi [cài môi trường](../README.md), chạy trên dữ liệu mô phỏng kèm theo. Bộ kiểm lớn có thể cần vài phút.

```sh
python -m tools.trial --seed 42
python -m research.trial_revision report --verify
python -m research.trial_revision drift --verify --portable
python -m pytest -q commercial/operations quality/customer_revision_review quality/cashback_revision_review quality/trial_revision_review
```

Lệnh đầu ghi biên nhận mới vào thư mục của lượt chạy. Hai lệnh sau kiểm các tệp hiện có. Bản kiểm nhiễu khả chuyển liệt kê mọi mã băm khác bản gốc, dù kết quả chấm giữ nguyên. Muốn kiểm cả từng byte nhiễu, bỏ cờ `--portable`. [Biên bản P12](../quality/trial_revision_review/README.md) lưu các ca đã từng qua kiểm mặc dù không hợp lệ.

## v2.4.0 · Ba tệp thuyết trình và báo cáo được sửa cách diễn đạt

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

| Tệp | Nội dung sửa | Căn cứ |
|---|---|---|
| [Slide Decision Studio](../reports/studio/Decision_Studio.pptx) | 600 cặp tình huống ghép theo hạt. Chỉ 400 cặp có tệp đầu vào trùng dấu. 200 cặp hàng đợi và liên thông có đầu vào đổi theo tình huống. | [Thiết kế và kiểm từng hạt](../publication/claims/cohorts.py) |
| [Word](../reports/dispatch/word/Dispatch_Review.docx) và [slide điều phối](../reports/dispatch/slides/Dispatch_Brief.pptx) | Ở ca 3701, 60 mã vào danh sách chặn. 52 mã từng có quyền liên hệ, 8 mã vốn đã thiếu quyền. Chỉ 16 việc đã có lịch phải hủy. | [Kiểm dữ liệu 3701](../publication/claims/examples.py) |

Giữ nguyên các tệp lịch sử ở [v2.0.0](https://github.com/GauDenAQ/retail-decision-lab/releases/tag/v2.0.0) và [v2.2.0](https://github.com/GauDenAQ/retail-decision-lab/releases/tag/v2.2.0). Đính chính này không thay điểm thí nghiệm. Dùng [quy trình tái kiểm](../publication/claims/README.md) để đối chiếu số đã công bố.
