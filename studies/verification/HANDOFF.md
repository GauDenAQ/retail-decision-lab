# RDL-26 · Biên bản kiểm tra độc lập trong nhóm

**Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận**

Kiểm tra do một agent khác với nhóm viết mô hình thực hiện. Kết quả chỉ phản ánh các ca đã thử trong mô phỏng. Chưa có kiểm toán bên ngoài, xác nhận từ tổ chức tài chính hoặc căn cứ chọn chính sách thật.

## Vòng 1 · Bản đã công bố v1.1.0

[Tổng hợp tái kiểm](retrospective.json) đối chiếu 335 tệp quyết định của 100 lượt thuộc 16 bài, cùng 5 lượt liên thông. Khớp số đã công bố. Chưa thấy mâu thuẫn giữa cận và nghiệm cạnh tranh trên cùng bài toán. Bộ kiểm giữ `global_optimality_proven=false`. Cận phù hợp với các nghiệm đã thấy chưa đủ chứng minh tối ưu toàn cục.

| Ca kiểm | Điều quan sát được trên v1.1.0 | Cách kiểm thêm |
|---|---|---|
| Sửa lời khai về nghiệm | 16/16 hàm kiểm bắt mục tiêu sai một đơn vị. Khi thay nhãn đối chứng bằng `OPTIMAL`, tự khai cận bằng mục tiêu và độ lệch 0, mười hàm vẫn chấp nhận dù đã có nghiệm tốt hơn. P04, P05, P06, P08 còn chấp nhận cận dưới giá trị của chính nghiệm và độ lệch âm. | [Kiểm chéo](certify.py) từ chối cận sai chiều, độ lệch âm và lời khai bị bác bỏ. Riêng P06 chỉ so `best_flat` với chính sách không ngưỡng. |
| Sửa số sau phân bổ | Kiểm khả thi liên thông không đọc lại tiền thực chi, thu ròng mô phỏng, tỷ lệ tải cao nhất hoặc số xung đột còn lại. | Đối chiếu nguồn lực, phí, số dư cam kết, tiền đã chi và thu ròng từ từng dòng, so cả báo cáo và kế hoạch. |
| Bỏ lần sửa hồ sơ | Ca tay EDF, một hồ sơ cần sửa đúng lúc sát hạn. Nếu tự xóa nhu cầu sửa và lập lại nhật ký, cổng khả thi đếm hai hồ sơ đúng hạn thay vì một. | [Đồng hồ phút](minute_ref.py) dựng lại yêu cầu sửa từ luồng chấm, phát lại điều phối và băm nhật ký. Khớp 24/24 ca gồm hai độ trễ, bốn chính sách và ba hạt. |
| Dùng lại ví dụ P04 | Hạt 2301 của phân tích đệm vốn từng xuất hiện ở phụ lục thử riêng. Ba tệp quyết định trùng mã băm và KPI, tệp đầu vào khác mã băm. | Tách hạt kiểm tra khỏi hạt phát triển. Chỉ gọi 20 hạt nghiên cứu đệm vốn là mới so với 10 hạt đánh giá ban đầu. |

[Các phản ví dụ](v1_findings.json) dùng bản sao trong bộ nhớ. Không có dấu hiệu thay đổi dữ liệu gốc. Cổng kiểm mã băm của các dự án đơn lẻ vẫn bắt được sửa tệp đơn lẻ. Tại P04, P08, P10 và P13, 12/12 lần đổi biến chỉ phục vụ chấm đều giữ nguyên quyết định, điểm chấm thay đổi.

## Vòng 2 · Sáu nghiên cứu

[Bản ghi kiểm tra](api_checks.json) dùng hai hạt riêng mỗi nghiên cứu, mỗi hạt có hai tình huống. Kiểm lại 104 tổ hợp phương pháp và tình huống. Tái tạo trực tiếp 46 đối chứng từ v1.1.0. Một quyết định chốt trước dùng cho hai tình huống chỉ tính một lần khi đối chiếu đối chứng. Xem [sổ tính lại](cross_scores.py), [cách nối đối chứng](legacy.py) và [các phép thử](test_review_api.py).

- **Vốn.** Tính lại tiền từ hạn mức, hồ sơ và biến động, áp dụng phí và phần phạt tránh cộng trùng tổng và vùng. Dùng chung cách tái tạo nhiễu của kiểm toán P04 cũ.
- **Danh mục.** Tính riêng phí, lãi, 60 kịch bản đuôi trên 1.200 hàng, thử xáo trộn thứ tự ô. Hệ số 0,60 và 0,90 là tỷ trọng phương sai nhân tố chung. Hai ô cùng sản phẩm, cùng vùng còn chia sẻ hai thành phần khác.
- **Hàng đợi.** Đối chiếu lần sửa, các mốc phục vụ, thời lượng, giới hạn ca, hồ sơ tồn. Đảo danh sách, cắt lượt đến từ phút 317, kiểm quyết định trước đó. Tách ca đến phút 29 và đúng phút 30.
- **Giữ chân.** Thay nhãn chưa đến hạn, đổi đáp án của một phần dữ liệu và kiểm rằng dự đoán cho chính phần đó không đổi ở bước ước lượng phụ. Tính lại tác động và chi phí từ hồ sơ.
- **Tồn quỹ.** Tính tồn từng ngày, lượng thiếu, chuyến rỗng và hụt cuối kỳ. Thử che tương lai ở ba mốc lịch sử.
- **Liên thông.** Đối chiếu lịch cũ độc lập, kiểm năng lực và quyền liên hệ, tính lại thu chi. Vòng đầu phát hiện thiếu kiểm tra mô tả và có thể thay đồng bộ đối chứng cùng số tổng. Nhóm tác giả bổ sung cổng kiểm, reviewer kiểm lại danh tính lịch bằng mã gốc.

Mã băm giúp phát hiện thay đổi so với mốc được giữ. Nếu cả hồ sơ và mốc đối chiếu cùng bị thay, mã băm đơn thuần không xác nhận được nguồn. Hai hạt mỗi bài chỉ dùng tìm lỗi. Hiệu quả và mức bất định phải đánh giá trên tập xác nhận riêng.

## Chạy lại

Tại thư mục gốc, kích hoạt môi trường dự án. Lệnh dưới đã trả mã 0. Có 31/31 kiểm thử qua. Sáu API từ chối 95/95 bản ghi bị sửa. Kiểm gồm đổi hạt, nhãn tình huống, đơn vị, dữ liệu nhận diện, điểm, kế hoạch, ràng buộc, chứng cứ tối ưu hoặc sổ chi tiết, cùng việc xáo thứ tự khóa JSON.

```sh
python -B -m pytest studies/verification -q -p no:cacheprovider
python -B studies/verification/probe_v1.py
python -B studies/verification/review_api.py --check-latest
python -B studies/verification/review_api.py
```

`--check-latest` chỉ so mã băm với nguồn và biên bản đã lưu. Bỏ tùy chọn này để chạy lại. Thêm `--write` để lưu biên bản mới khi mọi ca đều khớp. Với một thư mục lượt chạy đầy đủ, gọi `python studies/verification/certify.py <thư-mục-Pxx-hoặc-integrated>`. Mã 1 báo bằng chứng thiếu hoặc không khớp. Trong Python, nhập `lab` trước rồi dùng `compare(pid, data, decisions, cfg)` hoặc `verify_folder(folder)` từ `studies.verification.certify`. Hàm đầu trả danh sách lỗi, hàm sau ném `ValueError` nếu lỗi.

[Đối chiếu toàn bộ v1.1.0](retrospective.py) cần các thư mục chạy nguyên bản tại máy lưu thí nghiệm. Kho phát hành chỉ kèm kết quả tổng hợp. Không suy ra tác động ngân hàng thật hoặc mức an toàn triển khai từ việc đối chiếu khớp.
