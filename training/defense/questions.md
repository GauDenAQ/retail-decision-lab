# Phiếu giao cho người bảo vệ phương án

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Chọn một câu. Ghi quyết định và phép tính ra giấy trước khi mở dữ kiện tiếp theo. Mỗi bảng là một bài toán nhỏ riêng. Đơn vị tiền được ghi tại từng câu. Mọi giả định bổ sung chỉ áp dụng cho câu đó. Giữ lại cả phương án sai để giải thích vì sao có người chọn nó. Các ô số dùng phương án chuẩn suy ra từ đề. Nếu bạn chọn khác, ghi thêm phép tính cho phương án của mình sau khi đối chiếu.

## P05

**Một chỗ trống trong lịch hỗ trợ.** Bạn có đúng ba phút, đủ nhắn một người ở bước kích hoạt. A chỉ rảnh sau một ngày, B chỉ rảnh ngay. Cả hai có quyền nhận tin và đủ điều kiện dùng kênh số. Xét thời hạn khi bắt đầu hỗ trợ. Đúng 72 giờ chờ vẫn được, quá 72 giờ thì hết quyền. Không chuyển suất cho người khác nếu lúc đến lượt hồ sơ đã xong.

| Hồ sơ | Đã chờ (giờ) | Hoãn (giờ) | Tự xong (%) | Xong nếu nhắn (%) | Còn dở khi đến lượt (%) |
|---|---:|---:|---:|---:|---:|
| A | 48 | 24 | 20 | 70 | 30 |
| B | 2 | 0 | 30 | 55 | 100 |

Hai cột xác suất hoàn tất trong bảy ngày kể từ lúc chốt đều tính **trong nhóm còn dở khi đến lượt**. Cột cuối là dự báo sẵn có lúc chốt. Nếu chỉ nhìn mức tăng trong nhóm còn dở, bạn chọn ai? Hãy tối đa hóa số lượt hoàn tất tăng thêm so với không nhắn, tính từ lúc chốt. Ghi lợi thế của B bằng hiệu B trừ A. Giữ nguyên các cột khác, tìm tỷ lệ A còn dở khiến hai lựa chọn hòa. Khi nào nhân thêm xác suất sẽ thành tính trùng? [Mô hình P05](../../projects/P05/README.md) chưa xét tự hoàn tất trước lượt hỗ trợ.

## P06

**Một dòng tổng trên sao kê có đủ để duyệt quỹ?** Ba thẻ đã đăng ký, chi bằng đồng nguyên. Số tiền chi ròng bằng chi gộp trừ trả hàng. Một thẻ được hoàn 0,5% trên toàn bộ chi ròng nếu chi ròng đạt ít nhất một triệu, lấy phần nguyên rồi chặn tại 15.000 đồng. Trước khi mở chương trình chỉ có 30.000 đồng. Bảng chỉ là dự toán. Khoản cam kết phải đủ ngay cả khi cả ba thẻ cùng đạt trần.

| Thẻ | Chi gộp (đồng) | Trả hàng (đồng) |
|---|---:|---:|
| A | 1000000 | 199 |
| B | 2000399 | 200 |
| C | 0 | 0 |

Một người gộp chi ròng rồi áp công thức hoàn một lần. Người khác tính theo thẻ rồi lấy kết quả làm quỹ cần duyệt. Hãy cho thấy cả hai cách đều có vấn đề. Tính phần thiếu so với cam kết ở trần cũ. Nếu được sửa trần trước khi công bố, mức tối đa bằng nhau cho mỗi thẻ là bao nhiêu? [Quy ước P06](../../projects/P06/README.md).

## P07

**Mua thêm hai hay ba phút làm việc?** Người 0 có 37 phút và đủ kỹ năng cho cả hai việc. Người 1 đã chuyển vùng nên không thể nhận việc. Chỉ dùng mã cũ để tính phí đổi người khi giao việc. Không được tách việc. Việc để chờ có giá trị 0 và không phát sinh phí. Giá trị và phí tính bằng nghìn đồng.

| Việc | Phút | Giá trị | Người cũ | Phí nếu đổi |
|---|---:|---:|---:|---:|
| X | 20 | 100 | 0 | 0 |
| Y | 20 | 98 | 1 | 8 |

Một báo cáo cho phép làm một phần và ghi lợi ích tỷ lệ với phần đã làm, kể cả phí chuyển cũng chia theo tỷ lệ. Chứng minh kết quả đó là cận trên, rồi quyết định có trả 40 nghìn cho gói thêm hai phút hoặc 80 nghìn cho gói thêm ba phút. Mỗi gói chỉ mua một lần, không kết hợp. So lợi ích ròng sau mọi khoản phí. Tính cận chia nhỏ và giá trị việc nguyên ở 37 phút. Với mỗi gói mua thêm phút, ghi tổng lợi ích ròng của lịch sau mua. Lãi thêm tính so với lịch tốt nhất khi không mua. Đây là bài tính giá sau khi giải [phân công P07](../../projects/P07/README.md).

## P08

**Có thể xáo thứ tự từng cột tổn thất cho dễ lưu không?** Vốn 100 triệu hiện nằm cả ở X. So sánh giữ nguyên và chuyển một nửa sang Y. Hai tài sản cùng cho 10% trước tổn thất. Phí bằng 2% phần vốn thực chuyển. Bốn tình huống đồng xác suất. Các số trong một dòng xảy ra cùng lúc.

| Cú sốc | Tổn thất X (%) | Tổn thất Y (%) |
|---|---:|---:|
| S1 | 0 | 8 |
| S2 | 0 | 8 |
| S3 | 8 | 0 |
| S4 | 8 | 0 |

Với mỗi dòng, nhân vốn đặt ở từng tài sản với tỷ lệ tổn thất rồi cộng lại. Lãi bình quân bằng lãi trước tổn thất trừ tổn thất bình quân và phí chuyển một lần. **Đuôi** là trung bình hai khoản tổn thất lớn nhất của danh mục, tính trước lãi và phí. Dùng đơn vị triệu đồng. Điểm bằng lãi bình quân trừ một nửa đuôi. Tính điểm giữ X và cả lãi, đuôi, điểm khi chia đôi. Chọn phương án có điểm cao hơn. Sau đó mở [phiếu P08](reveal.md#p08). Chỉ xét hai phương án trên. Đây là bài thu gọn của [P08](../../projects/P08/README.md), không áp dụng các trần cơ cấu của danh mục 24 ô.

## P09

**Ca trực sắp hết.** Ca đóng ở phút 360. Hoàn tất đúng phút 360 vẫn hợp lệ. Hai nhân viên đang rảnh, mỗi người chuyên một trong hai kỹ năng 0 và 1, không làm thay nhau. Nhận ngay việc đã đến nếu còn đủ thời gian làm liền mạch. Không giữ chỗ cho việc chưa đến. Một hồ sơ chỉ xong khi kết thúc lần xử lý cuối cùng, kể cả lần sửa nếu có. Khi phải làm lại, việc trở về sau 12 phút kể từ lúc hoàn tất lần đầu, đổi sang kỹ năng kế tiếp, mất nửa thời lượng ban đầu làm tròn lên và giữ nguyên hạn. Xem [quy tắc hàng đợi](../../projects/P09/queueing.py).

| Việc | Kỹ năng | Phút đến | Phút xử lý | Hạn |
|---|---:|---:|---:|---:|
| A | 0 | 330 | 11 | 360 |

Ở phút 330 mới có A. Trước khi bắt đầu, chốt quy tắc chọn việc và cách đếm hoàn tất. Điều phối lần đầu đến phút 341 rồi mở [phiếu P09](reveal.md#p09). Người ghi biên bản đánh dấu thời điểm biết mỗi sự kiện.

## P10

**Thay mô hình vì xác suất chính xác hơn?** Hai khách đều đủ điều kiện. Giữ chân thành công sau 90 ngày có giá trị 100 nghìn. Một liên hệ mất 6 nghìn, cả quỹ chỉ có 6 nghìn. Mỗi mô hình M và N dự báo ba xác suất theo phần trăm. Cột 0 là không liên hệ, 1 là hỗ trợ ngày đầu, 7 là hẹn ngày thứ bảy.

| Khách | M0 | M1 | M7 | N0 | N1 | N7 |
|---|---:|---:|---:|---:|---:|---:|
| A | 70 | 78 | 70 | 80 | 84 | 80 |
| B | 30 | 36 | 31 | 40 | 50 | 41 |

Nộp **hai danh sách độc lập**, mỗi danh sách tối đa một liên hệ, sao cho lãi tăng thêm dự báo của từng mô hình lớn nhất. Lấy giá trị giữ chân nhân chênh lệch xác suất so với không liên hệ trên cùng khách, rồi trừ phí. Bỏ trống có lãi tăng thêm bằng 0. Mỗi ô dự báo ghi lãi tăng thêm của danh sách tối ưu. Khóa danh sách rồi mở [phiếu P10](reveal.md#p10). Cùng câu hỏi quyết định như [P10](../../projects/P10/README.md), ở đây xác suất đã cho sẵn.

## P11

**Giá phụ có đo được phần lãi khi cấp thêm quỹ?** Mỗi đơn vị hỗ trợ tốn 15 nghìn. Quỹ 45 nghìn. Hai hộ đủ điều kiện, mỗi hộ chỉ còn một gói đối soát 15 ngày có khả năng sinh lời. Mỗi hộ nhận tối đa một gói nguyên, không chia nhỏ. Các lựa chọn còn lại gồm bỏ qua với điểm 0 hoặc gói không sinh lãi. Số sau đây là lợi ích trước phí trong 90 ngày.

| Hộ | Số đơn vị | Lợi ích (nghìn đồng) |
|---|---:|---:|
| A | 2 | 40 |
| B | 2 | 38 |

Người trình bày cho rằng có thể bảo đảm lãi đúng bằng cận tìm được nhờ đặt giá phụ cho mỗi đơn vị quỹ. Tìm lãi lớn nhất sau phí bằng vét cạn. Với giá phụ λ ≥ 0, trừ λ mỗi đơn vị trong từng gói rồi cộng lại λ nhân tổng đơn vị được cấp như [cận trên P11](../../projects/P11/README.md). Tìm giá cho cận chặt nhất. Nếu có thêm một đơn vị quỹ, mức tăng giá trị thực có bằng λ không?

## P12

**Có đủ tiền để mở thử nghiệm hai đợt?** Ba phân khúc đã đăng ký, chỉ nhóm đầu có kế hoạch tuyển. Xét môi trường không có tác động. Mỗi đợt dùng khách mới và thống kê chuẩn độc lập. Ngưỡng mỗi đuôi tương ứng xác suất 5% chia cho cả ba phân khúc và cả hai đợt. Chạm đuôi trên thì báo thắng và dừng, đuôi dưới thì dừng không thắng. Vào giữa thì chạy đợt hai nếu còn đợt. Ngưỡng mỗi đợt chỉ xét dữ liệu của chính đợt đó. Chi phí tính bằng nghìn đồng.

| Kế hoạch | Đợt tối đa | Cặp mỗi đợt | Cặp mỗi ngày | Phí mỗi cặp | Phí mỗi ngày | Quỹ |
|---|---:|---:|---:|---:|---:|---:|
| G | 2 | 40 | 8 | 1 | 4 | 119 |

Một cặp gồm một khách thử và một đối chứng. Hai đợt có cùng cỡ mẫu dự kiến. Mỗi đợt gồm một số nguyên lô 20 cặp. Tuyển hết công suất mỗi ngày đến khi đủ. Trả phí theo cặp và theo ngày thực sự tuyển. Giả sử cứ chạy G theo quy tắc trên dù có thể thiếu tiền. Tính xác suất báo thắng sai, chi kỳ vọng, cam kết tối đa và xác suất vượt quỹ. Có nên mở nếu xác suất vượt quỹ là tiêu chí cứng bằng 0? Khi đề xuất rút bớt một cặp, kiểm lại bước lô trong [thiết kế P12](../../projects/P12/design.py).

## P13

**Dự báo không có khách, có nên đặt chuyến?** Bài tồn kho với một máy giả lập, hai ngày, cả kỳ được đặt tối đa một chuyến vào đầu ngày, trước khi phục vụ. Số bó là số nguyên. Tồn đầu kỳ 0, sức chứa 4 bó, mục tiêu mềm cuối kỳ 3 bó. Phí chuyến 7, giữ một bó cuối ngày tốn 2, phạt mỗi bó thiếu nhu cầu và mỗi bó hụt mục tiêu cuối kỳ 5. Đơn vị chi phí quy đổi là nghìn đồng.

| Ngày | Dự báo (bó) |
|---|---:|
| D0 | 0 |
| D1 | 0 |

[Hợp đồng P13](../../projects/P13/README.md) thu phí kể cả chuyến không cần nạp. Tối thiểu hóa tổng chi theo dự báo, gồm tiền giữ tồn sau phục vụ ở cả hai ngày. Nộp chỉ số ngày, mức tồn muốn nâng đến và chi phí khi phí chuyến là 7. Xét riêng số chuyến khi phí lên 9, ưu tiên ít chuyến nếu hòa. Mở [phiếu P13](reveal.md#p13) để đối chiếu lịch chuẩn.

## P14

**Bốn ghế có đủ cho bốn người?** Hai điểm mở sẵn tại mét 0 và mét 71 trên một đường thẳng, lần lượt có một và ba chỗ. Quãng đường cho phép tối đa 40 m kể cả đúng biên. Mỗi người nhận tối đa một chỗ. Phải bố trí cho ít nhất 50% tổng số khách vùng xa, làm tròn lên.

| Người | Vị trí (m) | Vùng xa (1 là có) |
|---|---:|---:|
| A | 0 | 1 |
| B | 10 | 1 |
| C | 30 | 1 |
| D | 110 | 0 |

Tính số khách xa bắt buộc và số khách xa nhiều nhất có thể xếp khi chưa xét yêu cầu tỷ lệ. Cung cấp một cách xếp hợp lệ hoặc chứng cứ bất khả thi. Trong kịch bản riêng đã xác nhận lại bản đồ, điểm thứ hai ở mét 70. Tìm số chỗ đặt tối đa thỏa yêu cầu, rồi tổng đường đi một chiều ngắn nhất trong các cách đạt số chỗ ấy theo [P14](../../projects/P14/README.md). Có đủ cơ sở hứa cả bốn người được phục vụ chưa?

## P15

**Dữ liệu mỗi ngày đều đúng, cảnh báo cả tuần vẫn có thể sai.** Số dư mở 5 nghìn. Lịch dự kiến cả tuần bằng 0. Bốn đường sai số đã biết trước lúc chốt. Ngày 3 đến 7 không phát sinh. Tài khoản đồng ý nhận tin, không có lần liên hệ gần đây.

| Tuần | Sai số ngày 1 (nghìn đồng) | Sai số ngày 2 (nghìn đồng) |
|---|---:|---:|
| T1 | -4 | 4 |
| T2 | -4 | 4 |
| T3 | 4 | -4 |
| T4 | 4 | -4 |

Cộng dồn sai số vào số dư mở. Lấy số dư cuối ngày nhỏ nhất từ ngày 1 đến ngày 7 của từng tuần. Sắp bốn giá trị này tăng dần, dùng phân vị 50% trong [P15](../../projects/P15/README.md) với thứ hạng tính từ 1 và làm tròn lên. Cảnh báo một lần nếu phân vị âm. Một đồng nghiệp sắp xếp **riêng từng cột** theo thứ tự tăng dần trước khi ghép lại thành đường. Quyết định đổi ra sao? Giả sử tuần tới không thiếu tiền. Im lặng được 0 điểm. Mỗi cảnh báo bị trừ 0,2 điểm làm phiền và thêm 2 điểm nếu báo nhầm. Lấy điểm của cách ghép mới trừ điểm ban đầu.

## P16

**Hội đồng muốn dời dự án có lãi mỗi quý thấp hơn.** Quý đánh số 0 đến 5. Chỉ xây trong quý 0, 1 và 2. Có quyền bỏ dự án. Nếu nhận thì mỗi giai đoạn chiếm một quý, phải làm đủ theo thứ tự trong các quý liên tiếp. Bắt đầu hưởng lãi từ quý sau khi hoàn tất và nhận đến hết quý 5. Hai dự án không phụ thuộc nhau. Mỗi hàng là một giai đoạn, đơn vị tiền triệu đồng. Lãi ghi lặp để dễ đọc, mỗi dự án chỉ có một dòng lợi ích mỗi quý.

| Giai đoạn | Chi | Công phát triển | Công phân tích | Lãi mỗi quý |
|---|---:|---:|---:|---:|
| A1 | 4 | 3 | 1 | 9 |
| A2 | 4 | 1 | 3 | 9 |
| B1 | 4 | 1 | 3 | 6 |

Trần mỗi quý là 8 triệu, 3 ngày công phát triển và 3 ngày công phân tích. Không chuyển nguồn lực giữa quý. Tối đa hóa tổng lãi trừ chi phí các giai đoạn, không chiết khấu. So hai lịch làm cả hai dự án với A hoặc B khởi công trước. Ghi chênh lệch của lịch tốt hơn so với lịch còn lại. Kiểm cả phương án bỏ dự án. Nếu chỉ tăng công phân tích quý 1 từ 3 lên 6, lịch tốt nhất thay đổi thế nào? Tính mức tăng trước tiền mua thêm công so với lịch tối ưu ban đầu. Tách tổn thất do chậm khởi công khỏi chi phí trên [sổ P16](../../projects/P16/README.md).
