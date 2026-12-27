# P13 · Vì sao dừng dù toàn mạng đạt 98%?

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Quyết định đề xuất cho trưởng nhóm.** Dùng P13 để diễn tập cách bác bỏ một lịch tiếp quỹ. Giữ nguyên quy trình hiện có. Trong 23 phương án đã thử, số kỳ đạt ở hướng cầu bất lợi nhất của từng phương án **cao nhất cũng chỉ là 23/32**, thiếu 6 kỳ so với ngưỡng 29. Chưa có căn cứ chuyển sang thí điểm vận hành.

[Mở bàn xem lịch](../../docs/refill/index.html) · [Xem báo cáo và trang trình chiếu](../../reports/refill/README.md) · [Đọc quy tắc dừng](../../research/contingent_refill/PILOT.md)

P13 đứng riêng với [ba hồ sơ ước tính P01, P03 và P07](../README.md). Các khoản dưới đây là hệ số và kết quả của mô hình. Chưa có dữ liệu về chi phí triển khai, giá trị phục vụ thêm một bó tiền hoặc tác động lên hoạt động thật. Không dùng chúng để định giá, tính doanh thu, quy đổi theo năm hay tư vấn tài chính.

## Ba phút để người xem tự kiểm kết luận

| Thời gian | Thao tác trên bàn xem lịch | Điều cần giải thích |
| --- | --- | --- |
| 0:00–0:35 | Bấm **Ví dụ máy 65**, giữ lịch A, kỳ 1, đường cầu **Giảm rồi bật tăng**. Hỏi người xem có nên chấp nhận lịch khi tổng mạng đạt 98% không. | Mạng giao **11.453/11.683 bó** (98,031%). Máy 65 chỉ giao **57/77 bó** (74,026%). Tỷ lệ tính theo lượng yêu cầu. Tổng mạng che khuất một máy bị thiếu. |
| 0:35–1:15 | Mở sổ ngày của máy 65, lần lượt xem ngày 9, 12 và 13. | Ngày 9 còn 4 bó, nạp thêm 29 để đạt đích 33. Ngày 12 có 2 bó cho 15 bó yêu cầu. Ngày 13 không còn bó nào cho 7 bó yêu cầu. Hai ngày thiếu **13 + 7 = 20 bó**. Sổ không cho biết số giờ máy cạn. |
| 1:15–1:55 | Đổi sang lịch B, rồi xem **So lịch**. Giữ nguyên kỳ và hướng cầu. | Lịch A giao ít hơn B **5 bó** và tốn thêm **2.959 nghìn đồng** trong kỳ này. Hai lịch có cùng sổ máy 65. Trên cả 32 kỳ bật tăng, A lại có nhiều kỳ đạt hơn B. Một kỳ minh họa không thay được so sánh ghép cặp. |
| 1:55–2:30 | Quay lại A, mở **Mốc chốt**. So hai hướng giảm ở ngày 7 và 10. | Đầu ngày 7 cùng thông tin, hai hướng cùng chốt **170 chuyến** cho ngày 7–9, giống cả máy lẫn mức đích. Đến ngày 10 mới có thêm quan sát, chốt **284 chuyến** khi bật tăng và **6 chuyến** khi giảm kéo dài. |
| 2:30–3:00 | Xem bảng 32 kỳ. Yêu cầu người xem nêu quyết định và một điều kiện có thể bác bỏ nó. | A đạt 26, 23 và 32 kỳ. Thiếu ngưỡng ở hai hướng. Kết luận **dừng ở diễn tập**. Muốn xem lại phải có phương án đạt cả ba ngưỡng, qua kiểm tra ràng buộc và được thẩm định riêng. |

Nguồn đối chiếu gồm [sổ ngày của máy 65](../../atm_view/sample.json), [bảng từng kỳ](../../research/contingent_refill/observations.csv) và [hướng dẫn các nút](../../atm_view/README.md). Số ngày bắt đầu từ 0. Một bó tương đương 5 triệu đồng giả định. Tiền luân chuyển qua máy tách riêng khỏi chi phí lịch.

## Đổi đối chứng có thể đổi kết luận

Trong [5 lượt nghiệm thu P13 ban đầu](../../reports/extended/P13.json), lịch `solve` rẻ hơn lịch định kỳ `baseline` cả 5 lượt, bình quân **4.383,4 nghìn đồng**. Cũng lịch đó đắt hơn `buffered` cả 5 lượt, bình quân **1.822,8 nghìn đồng**. [Lịch có dự phòng](../../projects/P13/README.md) giữ ngày ghé và nâng mức đích thêm tối đa hai bó. Bài này chốt cả kỳ từ đầu, chi phí gồm phạt thiếu sàn tồn cuối kỳ.

**Thí nghiệm riêng dưới đây cho sửa lịch ba lần.** Mỗi phương án dùng lại cùng 32 kỳ phát triển, cùng 180 máy, 14 ngày và trần 604 chuyến. Hướng gốc giữ cơ chế ban đầu. Hai hướng còn lại cùng giảm xuống 40% trong tuần đầu, tuần sau một hướng lên 160%, hướng kia giữ 40%. Bốn kỳ đầu đã dùng để [chọn tham số](../../research/contingent_refill/GRID.md). Không cộng với 5 lượt cũ. 23 phương án × 32 kỳ × 3 hướng là 2.208 lượt ghép trên cùng mẫu.

- **A** (`p180-w75-c1-s1`) tính giá trị tồn khi sang ngày 4 và xét cả hai hướng ở đầu ngày 7 nếu tuần đầu thấp.
- **B** (`p180-w75-c0-s0`) tắt hai thay đổi đó. Giữ cùng các tham số còn lại để so tác động kết hợp.
- **J** (`joint-180-150`) là [đối chứng khác](../../research/early_service/README.md), lập cả kỳ từ đầu và cũng được sửa ở ngày 4, 7, 10. Giữ kết quả của cả ba lịch ở mọi hướng.

Các cột A, B, J đếm kỳ mà mạng giao đủ ít nhất 98% nhu cầu, mẫu số đều là 32. “Có máy yếu” đếm trong số kỳ A đạt mà vẫn có ít nhất một máy với nhu cầu dương được phục vụ dưới 90%. Hai cột cuối là **chênh chi phí chính bình quân, nghìn đồng mỗi kỳ cho toàn mạng**. Dấu dương nghĩa là A đắt hơn.

| Hướng cầu | A | B | J | Có máy yếu / A đạt | A − B | A − J |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Gốc | 26 | 20 | 29 | 24/26 | +119,59 | +1.296,25 |
| Giảm rồi bật tăng | 23 | 20 | 12 | 23/23 | +2.647,00 | −271,47 |
| Giảm kéo dài | 32 | 32 | 32 | 13/32 | +1.680,75 | −491,44 |

Khi cầu bật tăng, A đạt thêm 3 kỳ so với B và tốn thêm chi phí. Đổi sang J thì A đạt thêm 11 kỳ và rẻ hơn. Khi cầu gốc, J vừa rẻ hơn A vừa đạt nhiều kỳ hơn. Không được nhìn hướng đã xảy ra rồi chọn lịch thắng ở hướng đó.

[Quy tắc đã đặt](../../research/contingent_refill/PILOT.md) xét riêng số kỳ đạt của từng hướng. Để thấy giới hạn, nếu hỏi có bao nhiêu **mã kỳ giống nhau** đạt ở cả ba hướng, kết quả chỉ là 19/32 với A và 14/32 với B. Đây là phép đếm bổ sung sau khi xem sổ, không dùng thay ngưỡng 29 cho từng hướng. Mốc 90% ở từng máy chỉ dùng để chọn điểm cần rà soát.

## Đề xuất một buổi chạy song song ngoại tuyến

Chỉ phát lại các kỳ giả lập đã công bố. Không mở thêm mẫu, kết nối hệ thống vận hành, gửi lệnh, chuyển tiền, phân tuyến hoặc thay đổi lịch thật. Có thể chạy tuần tự trên cùng máy tính. “Song song” có nghĩa ba lịch A, B, J được so trên cùng yêu cầu giả định, mỗi lịch có sổ tồn và số chuyến còn lại riêng.

| Phụ trách | Đầu vào tối thiểu và việc cần làm | Bằng chứng cần giữ |
| --- | --- | --- |
| Người chuẩn bị dữ liệu | Dùng mã máy giả, sức chứa, tồn đầu, sàn cuối kỳ, lịch sử 42 ngày tới ngày −1, cơ chế đánh dấu ngày thiếu dữ liệu, trần chuyến và đơn vị chi phí. Giữ riêng nhu cầu theo ngày và tên hướng cho người chấm. | Danh sách đủ 32 mã kỳ, quy tắc đã chốt, dấu tệp và phiên bản. Không có tên, địa chỉ, tuyến hoặc lịch máy thật. |
| Kỹ sư lập lịch | Chốt các đoạn 0–3, 4–6, 7–9, 10–13 vào đầu ngày 0, 4, 7, 10. Sau mỗi đoạn chỉ nhận mức khả dụng, lượng đã giao của các ngày đã đóng và quỹ chuyến còn lại. | Mã máy, ngày và mức đích nguyên trong sức chứa, tối đa một chuyến mỗi máy mỗi ngày. Giữ dấu đoạn đã chốt. Không sửa quá khứ. |
| Người chấm riêng | Chỉ sau khi chốt mới mở cầu để tính giao, thiếu và tồn chuyển tiếp. Khi tiền cạn, lượng đã giao chỉ là cận dưới của nhu cầu đối với người lập lịch. | Sổ trước và sau từng ngày, số chuyến kể cả ghé không nạp, kiểm dấu đoạn và báo cáo đầy đủ cả kỳ trượt. |
| Trưởng nhóm | So A với từng đối chứng theo từng hướng. Xem máy yếu, các kỳ đắt hơn và sổ ngoại lệ. | Biên bản tách kết luận kiểm sổ khỏi quyết định tiếp tục. Khi không đạt, giữ bằng chứng thất bại và đóng diễn tập. |

Chi phí chính trong bảng bằng 25 mỗi chuyến, cộng 1 mỗi bó tồn cuối ngày, 12 mỗi bó thiếu và 100 mỗi lần sửa toàn mạng. A, B, J đều tính đủ ba lần sửa. Ghi riêng phương án tính thêm 12 mỗi bó dưới sàn cuối kỳ. Các hệ số theo nghìn đồng mô phỏng. Hệ số dùng tìm lịch và trọng số giả định khi cầu bật tăng không thay thế đơn giá chấm. Xem [cơ chế quan sát](../../research/contingent_refill/METHODS.md) và [kiểm độc lập trong kho](../../quality/contingent_review/README.md).

**Dừng kiểm ngay** khi thiếu hoặc trùng kỳ, sai dấu, lộ cầu tương lai, hai lịch của cùng phương pháp khác nhau khi thông tin còn giống hệt, sai cân tồn, vượt sức chứa hay vượt quỹ. Không xóa kỳ hỏng để nâng tỷ lệ. **Dừng ở diễn tập** nếu bất kỳ hướng nào có dưới 29 kỳ đạt hoặc có vi phạm. Đủ ngưỡng cũng chưa chứng minh hiệu quả ngoài mẫu. Không có kiểm chứng về thời gian cạn trong ngày, chi phí hậu cần thực tế, xác suất gián đoạn hay chất lượng dịch vụ với khách hàng.

## Kiểm tại chỗ

Chạy từ gốc kho với Python 3.10 trở lên. Chỉ cần thư viện chuẩn. Các lệnh không viết sổ, không chạy bộ giải và không đọc tệp người dùng.

```sh
python -B -S -X utf8 -m commercial.atm_review --check
python -B -S -X utf8 -m commercial.atm_review
python -B -S -X utf8 -m unittest commercial.atm_review.test_check -v
```

- `--check` trả **0** khi chứng cứ và bảng kết quả khớp, kể cả khi phải dừng. Mặc định trả **3** cho quyết định dừng của bản công bố này. Cả hai trả **2** nếu thiếu căn cứ hay có sai lệch.
- [Bộ kiểm](check.py) đối chiếu dấu tệp đã biết, dùng lại [bộ đọc sổ](../../quality/refill_claims/data.py), tính lại điều kiện nguyên `100 × đã giao ≥ 98 × yêu cầu` trước làm tròn, kiểm 23 phương án, đối chiếu các cột so sánh, ví dụ máy 65 và năm lượt cũ. Dấu tệp chỉ có ý nghĩa khi lấy mã từ nguồn tin cậy.
- Lệnh kiểm các kết quả lưu và kiểm sổ chi tiết của ví dụ đầu. Không giải lại từng đoạn, xác minh giao diện đang chạy hoặc chứng minh rằng lựa chọn trên máy khác sẽ giống hệt. Các kiểm tra rộng hơn nằm ở [hướng dẫn tái lập](../../reports/refill/README.md).
