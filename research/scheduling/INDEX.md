# Có nên thay bộ lập lịch?

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Đề xuất giữ v0 làm mặc định cho luồng mô phỏng.** Trong 30 đề chiến dịch, v3 hòa v0 ở 28 đề. Ở hai đề đầu kỳ với hạt 7502 và 7505, v3 hơn v0 đúng 1 đồng dự báo mỗi đề. V2 đã đạt hai mức tăng đó. V3 có giá trị rõ hơn trong việc tìm lỗi trên các đề khó dựng tay và giải thích khi nào có thể chứng minh một lịch đã tốt nhất.

[Bảng điểm 63 đề](../../quality/scheduling_release/comparison.csv) · [Hướng dẫn kiểm](../../quality/scheduling_release/VERIFY.md) · [Kiểm chứng độc lập trong dự án](../../quality/certificate_review/README.md)

## Thử một lịch bằng ba tệp

Có một suất gọi, một suất nhắn và quỹ 5.000 đồng. [Lịch ban đầu](../certificate_engine/example/schedule.json) dùng cuộc gọi cho khách 0 và đạt 4.800 đồng. Nếu chuyển khách 0 sang nhắn, có thể dành cuộc gọi cho khách 1. Hai hành động giữ chỗ 700 + 3.000 = 3.700 đồng. Giá trị sau phí đổi kênh là 3.100 + 5.000 − 200 = **7.900 đồng**. Trừ 3.700 lần nữa sẽ tính sai chi phí.

Chạy từ gốc kho với Python 3.10. Lệnh dưới chỉ đọc [đề](../certificate_engine/example/problem.json), lịch và [chứng thư đã lưu](../certificate_engine/example/certificate.json). Thư viện chuẩn là đủ.

~~~sh
python -B -S -m research.certificate_engine verify --problem research/certificate_engine/example/problem.json --schedule research/certificate_engine/example/schedule.json --certificate research/certificate_engine/example/certificate.json
~~~

Đọc `original_score`, `best_score` và `upper`. Đề xuất tăng 3.100 đồng, đổi hai khách. Cận trên tính từ giá trong lịch ban đầu là 9.800. Chứng thư bổ sung hạ cận còn 7.900, bằng điểm của một lịch hợp lệ. Như vậy không thể đạt 7.901 trên đúng đề này. `verified` chỉ xác nhận hồ sơ hợp lệ. Muốn biết đã khép cận hay chưa, xem `certified_best` và `open_gap`.

## Từ chọn hành động đến chứng minh

Mỗi khách có thể nhận tối đa một đề xuất qua điện thoại, tin nhắn hoặc ứng dụng. Điểm của lịch là tổng giá trị ròng dự báo của các đề xuất đã chọn trừ tiền phạt khi thay lịch cũ. Đơn vị là đồng trong 30 ngày. Cuộc gọi cần một người cùng vùng, đủ kỹ năng và còn phút. Tổng khoản giữ chỗ, lượt từng kênh và phút từng người đều có giới hạn. Nếu khách rút đồng ý trước khi thực hiện, loại khỏi lịch và miễn phạt hủy. Với khách cũ còn đủ điều kiện, tính tối đa một khoản phạt theo thứ tự hủy, đổi đề xuất, đổi người. Mô hình chưa phân giờ gọi trong ca. [Hợp đồng đầy đủ](../../dispatch/CONTRACT.md).

| Phiên bản | Câu hỏi kỹ thuật | Đọc tiếp |
|---|---|---|
| v0 | Tạo một lịch khả thi khi chưa đủ thời gian duyệt hết bằng cách nào? | [Bài toán và thuật toán](../../dispatch/ALGORITHM.md) |
| v1 | Giá tài nguyên, gom nhóm và ghép hai nửa tiết kiệm được bao nhiêu thời gian? | [Phương pháp](ALGORITHM.md) · [Phản ví dụ](../../quality/scheduling_review/README.md) |
| v2 | Khi chưa chứng minh được tối ưu, gọi lại v0 và giữ lịch có điểm cao hơn có giúp tránh tụt điểm? | [Chế độ guard](../portfolio_solver/README.md) · [Kiểm việc cô lập đầu vào](../../quality/portfolio_review/README.md) |
| v3 | Tách nhóm khách cạnh tranh cùng tài nguyên có cứu được một lịch yếu? | [Ví dụ 601 tin nhắn](../portfolio_components/README.md) · [Đối chiếu các nhóm](../../quality/components_review/README.md) |
| Hậu kiểm | Với lịch đã nhận, còn cách nào tăng ít nhất một đồng? | [Cơ sở toán](../certificate_engine/THEORY.md) · [Bộ kiểm](../../quality/certificate_review/README.md) |

Bảo đảm của v2 trong chế độ `guard` với `strict=True` chỉ liên quan đến điểm dự báo trên cùng đề. Phải có lịch v0 hợp lệ để so hoặc bằng chứng rằng phương án đã tối ưu. Chính sách không bảo đảm cùng mức xáo trộn khi hòa điểm, không bảo đảm thời gian tối đa và không chứng minh hiệu quả kinh doanh.

## Ba đợt phát triển có hạt khác nhau

| Đợt | Hạt | Đề chiến dịch | Đề nhân tạo | Điều quan sát trên 30 đề chiến dịch |
|---|---|---:|---:|---|
| [v1](development.json) | 7101–7105 | 30 | 0 | Nhanh hơn v0 ở 28 đề. Điểm tốt hơn 6, hòa 23, kém 1 |
| [v2 sau sửa cô lập](../portfolio_solver/development_isolated.json) | 7201–7205 | 30 | 21 | Guard gọi lại v0 ở 6 đề. Điểm tốt hơn 3, hòa 27 |
| [v3](../portfolio_components/development.json) | 7501–7505 | 30 | 33 | Hòa điểm v2 cả 30 đề, chậm hơn ở cả 30 |

Mỗi đợt dùng 5 hạt ở 3 cỡ 80, 1.000 và 10.000 khách với 2 trạng thái. Sau biến động, còn 80% quỹ làm tròn xuống, một người vắng được gán 0 phút và 6% số khách bị chặn, lấy phần nguyên. Mọi phương pháp dùng lịch v0 ban đầu làm lịch cũ chung. Các đề cùng hạt hoặc dùng chung lịch cũ có liên hệ với nhau. Hai đề nhân tạo lặp giữa v2 và v3. Có 144 dòng đo và **142 đề phân biệt**. Mọi so sánh bốn phiên bản dưới đây chỉ dùng 63 đề của v3. Các lần tạo lại lịch, kiểm cận hoặc đo lại thời gian không tăng mẫu số.

## So sánh bốn phiên bản trên cùng 63 đề

Số lịch đạt mức tối ưu xác định sau tất cả các bước kiểm, kèm tổng thời gian lập lịch tính bằng giây trong đợt v3.

| Nhóm | v0 | v1 | v2 | v3 |
|---|---:|---:|---:|---:|
| 30 chiến dịch, số lịch đạt | 26 | 28 | 28 | 28 |
| 30 chiến dịch, giây | 34,136 | Không đo riêng | 45,574 | 70,404 |
| 33 đề nhân tạo, số lịch đạt | 11 | 10 | 12 | 33 |
| 33 đề nhân tạo, giây | 1,263 | Không đo riêng | 6,911 | 18,344 |

V1 được [khôi phục từ hồ sơ v2](../../quality/scheduling_release/recovered_v1.json), cùng dấu đề và lịch v2. Thời gian v3 đã bao gồm lần gọi v2 bên trong. Các tổng không bao gồm sinh đề, kiểm ngoài hay chứng nhận sau cùng. [Chi tiết ghép bảng và đơn vị](../../quality/scheduling_release/README.md).

**Một ca gây nhầm lẫn.** Với 601 tin nhắn, cặp tốt nhất vừa đủ quỹ 101 triệu gồm một khoản 51 triệu và một khoản 50 triệu. Thêm một cuộc gọi riêng, không giữ chỗ, giá trị 1 đồng, làm v2 mất điều kiện dùng thuật toán chuyên cho kênh số. V2 chỉ đạt 5.200.001 đồng. V3 tách cuộc gọi khỏi nhóm tin nhắn và đạt 10.075.000, cao hơn 4.874.999 đồng. Đây là hàng `phone` của nhóm dựng tay. V3 cao hơn v2 ở 21/33 đề nhân tạo. Không dùng tỷ lệ này làm xác suất gặp lỗi trong chiến dịch thực tế.

## Một đề có thể có nhiều cận đúng

Cận giá công khai dùng giá nguyên không âm cho quỹ, hạn ngạch kênh và phút từng người. Khi cận bằng điểm của một lịch hợp lệ, lịch đó tối ưu. Cận còn cao vẫn có thể đi kèm một lịch tối ưu. Tất cả 63 lịch v3 có nhãn công khai `FEASIBLE`. Trong hồ sơ v3, cận phụ chốt được 47 lịch, gồm 25 trường hợp kế thừa và 22 trường hợp do kiểm thêm. Trong 16 khoảng còn mở, kiểm sau xác nhận 14 lịch đã đạt và tìm được hai lịch tốt hơn. Vì vậy v3 thực sự đạt mức tối ưu ở **61/63 đề**.

Riêng 30 đề chiến dịch, bộ chứng nhận ngoại tuyến nhận [đề gốc và lịch nộp](../certificate_engine/certificates.jsonl.gz). Lịch gồm sáu trường theo hợp đồng. Nó không dùng cận phụ của v3. Bảng đối chiếu hai cách kiểm trên cùng lịch v3 giải thích vì sao số đề còn mở khác nhau.

| Cận phụ khi chạy v3 | Chứng nhận riêng chốt được điểm tốt nhất | Chứng nhận riêng còn mở |
|---|---:|---:|
| Khép ngay | 22 | 2 |
| Còn mở | 6 | 0 |

Trong sáu đề ở hàng cuối, bốn lịch giữ điểm và hai lịch tăng 2 đồng. Hạt 7502 sau biến động đổi 6 khách. Hạt 7504 ban đầu đổi 7 khách. Các con số này phản ánh lịch tìm được, chưa chứng minh số thay đổi tối thiểu. Với mức tăng nhỏ, cần xem chi phí xáo trộn còn thiếu trước khi đề nghị đổi lịch.

Trên cả 30 lịch v0 và 30 lịch v3, bộ chứng nhận riêng khép được 56/60 hồ sơ. Trong số 56 hồ sơ đó, có 50 lịch nộp đã tối ưu và sáu lịch được cải thiện trước khi chứng minh điểm mới tối ưu. Bốn khoảng còn lại thuộc đúng hai đề đầu kỳ cỡ 10.000 khách, hạt 7501 và 7503. V3 đã có cận chặt cho hai đề đó. [Phép kiểm bổ sung](../certificate_engine/followup/after.json) cũng khép được cả bốn bằng cách nới ràng buộc phút và bác bỏ mức tăng một đồng.

## Khi nào kiểm trước giúp tiết kiệm thời gian?

[Đợt đo bổ sung](../certificate_engine/followup/timings.json) so bốn chế độ trên cùng 60 lịch. Tổng thời gian tạo và kiểm chứng thư giảm từ 115,124 giây ở chuẩn `ordinary` xuống 40,359 giây ở `screen30`. Riêng bốn lịch còn mở ở chuẩn chiếm 77,201 giây trước và 2,280 giây sau. Trên 56 lịch còn lại, tổng thời gian **tăng** từ 37,924 lên 38,079 giây. Chỉ 8/20 lịch ở quy mô lớn nhanh hơn.

Đây là phân tích sau khi đã xem đề. Để kiểm giả thuyết tăng tốc trên dữ liệu mới, cần chốt trước cả tiêu chí tổng thời gian lẫn tỷ lệ lịch được chứng minh tối ưu. Xem [cách tính thời gian, kiểm từng lịch và giới hạn của nhật ký](../../quality/certificate_review/README.md) trước khi chọn cấu hình.

## Bài tập kiểm tay

Tìm đề `standard`, hạt 7502, pha `combined` trong [CSV](../../quality/scheduling_release/comparison.csv). So sánh `upper_gap_v3` với `loss_v3`, sau đó tra [hồ sơ sáu đề mở](../../quality/components_review/residual/README.md).

Đáp số là 6 và 2 đồng. Điểm hiện có 14.611.131, cận lúc chạy 14.611.137, mức tối ưu đã tìm 14.611.133. Khoảng cách đến cận chỉ giới hạn mức cải thiện có thể đạt. Khi trình bày kết quả, báo cả mức tăng thực chứng trên đề và số khách phải đổi trong phương án minh chứng.

[Tự kiểm toàn bộ trên máy cá nhân](../../quality/scheduling_release/VERIFY.md) · [Bảng nguồn và thử nghiệm trước khi đóng gói](../../quality/scheduling_release/CI.md)
