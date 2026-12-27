# P16 · Quý nào nên bắt đầu từng sáng kiến số?

```sh
python extended.py run P16 --profile small --seed 42
python extended.py run P16 --profile standard --seed 43 --set cut_pct=50
python -m pytest projects/P16 -q
```

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**[Tự phản biện · Nên dời dự án lãi cao hay thấp?](../../training/defense/questions.md#p16)**

## Kiến thức cần biết

Đầu năm, hội đồng danh mục giả định chọn các sáng kiến có thể hoàn thành trong bốn quý. Có thể không đầu tư. Không được vượt ngân sách, ngày công phát triển, ngày công phân tích của từng quý hoặc khởi động khi dự án tiền nhiệm chưa hoàn tất. Đo tổng lợi ích trong sáu quý trừ toàn bộ chi phí triển khai, triệu đồng. So với thứ tự theo tỷ suất lợi ích ròng trên chi phí (ROI) và thứ tự theo lợi ích ròng. Cả ba cách dùng cùng thông tin.

Một dự án hạ tầng chi 5 trong quý đầu và không sinh lợi riêng. Dự án sau cần hạ tầng này, chi 5 ở quý hai và đem lại 15 mỗi quý từ quý ba. Một lựa chọn độc lập chi 5 và đem lại 5 mỗi quý. Với trần 5 mỗi quý trong hai quý xây dựng, xếp ROI chỉ chọn dự án độc lập, lời 20 qua năm quý hưởng lợi. Chấp nhận tiền đề lỗ 5 để làm cả chuỗi thu ròng 4 × 15 − 10 = 50.

## Đề bài giao cho kỹ sư

Mỗi hàng projects có id nguyên, requires là các mã nhỏ hơn phải làm trước, phases chứa một hoặc hai bộ ba (triệu đồng, ngày công phát triển, ngày công phân tích), benefit là lợi ích mỗi quý sau khi hoàn thành. caps là các bộ ba khả dụng, horizon là số quý chấm điểm. Kết quả rows ghi id và start đếm từ 0. Không làm một phần, gián đoạn hay kéo dài qua quý xây dựng cuối. Nộp cả sổ chi, điểm dự báo, giá trị chấm, lợi ích bị chậm và trạng thái giải. Mã nhân sự, chi phí và lợi ích hoàn toàn hư cấu, mức D.

## Bài giải tham khảo

Trong [model.py](model.py), biến nhị phân xᵢₜ chỉ sáng kiến i bắt đầu quý t. Với thời lượng dᵢ, tổng chi cᵢ và lãi quý bᵢ, hệ số mục tiêu là bᵢ(6 − t − dᵢ) − cᵢ. Mỗi dự án có tổng x theo t không quá một. Với mỗi tiền nhiệm j, xᵢₜ không vượt tổng xⱼᵤ trên các u có u + dⱼ ≤ t. Mỗi quý cộng đúng tài nguyên của những giai đoạn đang hoạt động. Giữ cả hệ số âm vì có thể mở khóa dự án tốt hơn. Lịch trống luôn hợp lệ khi trần không âm.

HiGHS giải quy hoạch nguyên trên tối đa 4n biến, trường hợp xấu có độ phức tạp hàm mũ. Hệ số nguyên, không làm tròn tiền. Nếu có nhiều lịch tối ưu, giữ một lịch từ thứ tự cột đã sắp, không dùng kết quả ẩn để chọn. Đối chứng hòa điểm ưu tiên mã nhỏ. Giới hạn thời gian mặc định 3 giây. Nếu hết giờ, giữ phương án khả thi tốt hơn giữa nghiệm hiện tại và hai cách xếp hạng. [audit.py](audit.py) lập sổ lại theo quý và kiểm mối phụ thuộc. [test_p16.py](test_p16.py) vét cạn lịch nhỏ và thử sửa nghiệm.

Khi chấm, hệ số ẩn demand nhân bᵢ. delay_loss cộng t × bᵢ sau nhân hệ số cho dự án được chọn. Đây là lợi ích chưa thu do khởi động muộn so với khởi động tất cả ngay đầu kỳ, một mốc thường bất khả thi. Số này đã nằm trong công thức, không trừ lần nữa.

## Thí nghiệm tự làm

Đặt PYTHONPATH bằng src rồi chạy `python -m projects.P16.experiment`. [75 dòng thử phát triển](study.csv) gồm 5 seed × 5 cấu hình × 3 phương pháp, mỗi danh mục 36 sáng kiến. Tổng ròng chấm trung bình là 1.341,46 triệu ở cấu hình chuẩn, 1.360,01 khi cắt một nửa quỹ từ quý ba, 1.210,05 khi cắt hết quỹ hai quý cuối và 1.097,98 khi mất nửa số ngày phát triển. Kết quả chấm có thể tăng khi thu hẹp tập lựa chọn do sai số dự báo. Không suy ra cắt quỹ tạo giá trị. Ở seed 43, tối ưu chung dự báo 1.160 nhưng chấm 1.080,08, thấp hơn 1.084,86 của ROI.

Thời gian giải trung bình ở mẫu này khoảng 0,182 giây so với dưới 0,001 giây khi đặt thời hạn 0 và chuyển sang lịch dự phòng. Lịch dự phòng đạt 1.289,50 triệu trung bình. Thử cho phép thêm một quý xây dựng với ngân sách xác định. Chấm 40 điểm nếu không đếm sai số quý hưởng lợi, 30 điểm cho kiểm đúng tiền nhiệm và 30 điểm nếu chứng minh bằng vét cạn rằng mục tiêu dự báo tối ưu không giảm khi mở rộng tập lịch cũ.

## Thực tế triển khai

Cần tách lợi ích trùng giữa sáng kiến, phân biệt ngân sách phê duyệt với dòng tiền và hiệu chỉnh ước lượng theo lịch sử trì hoãn. Mô hình chưa tính chiết khấu, phát sinh chi phí và lựa chọn hủy sau khi bắt đầu. Khi dữ liệu nguồn lực thiếu hoặc yêu cầu thay đổi giữa kỳ, giữ lịch đã duyệt và trình lại người phụ trách. Không có thao tác giải ngân.
