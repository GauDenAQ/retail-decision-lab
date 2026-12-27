# Đáp án và câu hỏi nối tiếp

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Mở sau khi đã nộp quyết định. Bốn góc nhìn là vai để nhóm tự diễn tập. Mỗi kết quả trong đoạn mã ngắn được [tính riêng](proofs.py) từ đề nhỏ. [Bộ kiểm thử](test_defense.py) nêu những phần đã đối chiếu với mã dự án. Các điều kiện dừng dưới đây là đề xuất cho tình huống học.

## P05

**Sản phẩm · Nhắn B ngay.** Nếu chỉ nhìn người còn dở, A hơn B vì mức tăng của A là 50 điểm phần trăm, của B là 25. Hiệu ứng trong nhóm còn dở của A là 70% − 20%, nên `A có điều kiện = 0,5`. Xét 100 hồ sơ giống A, chỉ khoảng 30 còn dở lúc hẹn. Có tin thì kỳ vọng 21 trong số này hoàn tất, không có tin thì 6. Phần tăng là 15 trên **100** hồ sơ ban đầu. Vậy `A lúc chốt = 0,15` lượt và `B lúc chốt = 0,25` lượt. So ở cùng thời điểm, `Lợi thế B = 0,1` lượt.

**Kỹ thuật · Đâu là mẫu số?** Giữ nguyên các xác suất có điều kiện, gọi r là tỷ lệ A còn dở. Giải 0,5r bằng 0,25 cho `Điểm hòa = 0,5`. [Bộ giải gốc](../../projects/P05/model.py) nhận mức tăng áp dụng cho hồ sơ đưa vào. Với hai cột trong đề, phải quy về mẫu lúc chốt trước. Nếu cả hai xác suất ban đầu đã tính trên mọi hồ sơ lúc chốt thì nhân r lần nữa sẽ hạ thấp giá trị. Không dùng cờ còn dở quan sát ngày mai để chọn hôm nay.

**Tài chính.** Giữ đủ ba phút kể cả khi A có thể tự xong. Phần hoàn tất tự nhiên ở hai nhóm triệt tiêu khi lấy hiệu. Con số 0,1 chưa quy đổi ra tiền.

**Rủi ro.** A đúng biên 48 + 24 giờ. Chậm thêm một giờ, đã tự hoàn tất, rút đồng ý hoặc không tải được trạng thái mới nhất thì hủy lượt tự động, chuyển hỗ trợ viên kiểm tra. Đừng tự lấp suất bằng một khách chưa được duyệt.

## P06

**Tài chính · Sai ở đâu dù phép cộng không sai?** Ròng các thẻ là 999.801, 2.000.199 và 0 đồng. Tổng ròng đúng 3.000.000 đồng, nhân 0,5% cho `Gộp sai = 15000`. A thiếu 199 đồng so với ngưỡng. Chỉ B được trả, lấy phần nguyên của 10.000,995 đồng cho `Theo thẻ = 10000`. Áp ngưỡng, làm tròn và chặn trần trên từng thẻ trước khi cộng. Đối chiếu hàm [cashback_vnd](../../projects/P06/model.py).

**Sản phẩm.** Chưa duyệt mức trần đề xuất. Kịch bản cả ba cùng đạt trần cho `Cam kết = 45000`, nên `Thiếu quỹ = 15000` đồng. Nếu được phép sửa điều khoản **trước khi hứa**, chia quỹ theo ba thẻ cho `Trần an toàn = 10000` đồng. Đây là giới hạn số học. Việc chọn trần còn phải tuân tập chính sách cho phép.

**Kỹ thuật.** Một tệp hủy có thể đến sau sao kê hoặc được gửi lại. Ghép theo mã giao dịch gốc, thẻ, kỳ và lần điều chỉnh có hiệu lực. Không cộng cả bản gốc và bản phát lại. Đầu vào ở đây giả sử đã đối soát xong.

**Rủi ro.** Nếu tổng nghĩa vụ lớn hơn quỹ hoặc không khớp sổ hủy, khóa đăng ký mới và chuyển đối soát. Vẫn phải xử lý các quyền lợi đã cam kết.

## P07

**Kỹ thuật · Tại sao không làm tròn lên?** X đáng 100, Y đáng 98 − 8 bằng 90 nghìn. Hai việc dài bằng nhau. Trong bài cho chia nhỏ, mỗi phút X mang lại 5 nghìn, mỗi phút Y mang lại 4,5 nghìn. Chuyển một phút từ Y sang phần X còn dở làm tăng giá trị 0,5 nghìn. Vì vậy lấy X đủ 20 phút rồi lấy 17/20 Y, được `Cận chia nhỏ = 176,5`. Mọi lịch nguyên đều thuộc tập lịch chia nhỏ. Cận này đúng chiều nhưng phần Y được đề xuất không thể bàn giao.

**Sản phẩm.** Chỉ có thể chọn rỗng, X hoặc Y khi còn 37 hay 39 phút. Tối ưu `Việc nguyên = 100`. Có đủ 40 phút thì giao được cả hai, thu 190 trước tiền mua thêm phút. [P07](../../projects/P07/model.py) chỉ giải sau khi chốt số phút.

**Tài chính.** Tính ròng sau khi mua, `Gói hai phút = 60`, `Gói ba phút = 110`, nên mua gói ba phút nếu được duyệt. So với không mua, `Lãi thêm = 10` nghìn. Trừ phí đổi người thêm lần nữa sẽ làm sai phép so sánh.

**Rủi ro.** Trường người phụ trách cũ chỉ dùng để tính phí. Nếu dữ liệu vùng và chứng nhận nghề chưa đồng bộ hoặc phút bổ sung chưa được xác nhận, dừng giao Y, ghi Y vào hàng chờ và báo trưởng ca. Không coi làm thêm giờ là quyền tự cấp của phần mềm.

## P08

**Sản phẩm · Lợi nhuận và điểm xếp hạng có thể đi ngược nhau.** Giữ X cho lãi 10 − 4 bằng 6 triệu. Hai tổn thất lớn nhất đều là 8. Trừ một nửa mức lỗ đuôi cho điểm `Giữ X = 2`. Chia đôi giữ mức lỗ 4 triệu ở cả bốn dòng. Do phí chuyển một triệu, `Lãi chia đôi = 5` triệu. Với `Đuôi gốc = 4`, ta có `Điểm gốc = 3`. Chọn chia đôi nếu đã chốt hàm điểm có phạt rủi ro.

**Kỹ thuật.** Khi ghép sai, Y trở thành 0, 0, 8, 8 như X. Mỗi tài sản vẫn có tỷ lệ tổn thất bình quân 4%. Danh mục chia đôi lúc này cùng mất 8 ở hai cú sốc lớn. Kết quả `Đuôi ghép sai = 8` và `Điểm ghép sai = 1`, thấp hơn giữ X. Hai phân bố biên khớp nhau chưa xác định được biến động đồng thời. [Phép tính danh mục](../../projects/P08/model.py) nhân ma trận theo hàng trước khi lấy đuôi.

**Tài chính.** Chuyển 50 triệu, không cộng 50 bán và 50 mua thành 100 để tính phí. Mức phạt là cách xếp hạng, không ghi nó vào sổ chi sau khi tổn thất bình quân đã được trừ.

**Rủi ro.** Khi mã cú sốc bị mất, trùng hoặc ghép lệch kỳ, ngừng tái cân bằng tự động. Khôi phục bảng theo nguồn cùng thời điểm và trình lại người chịu trách nhiệm. Không thể suy ra cặp đúng chỉ bằng sắp cột.

## P09

**Kỹ thuật · Nhật ký có hai lần kết thúc trong ca gốc, tại sao chỉ một hồ sơ xong?** A làm từ phút 330 đến 341. Tại 341 mới biết phải sửa. Cộng 12 phút cho `A quay lại = 353`. Làm tròn 11/2 lên được `Lần sửa = 6` phút, cần kỹ năng 1. B đến lúc 350 và làm liền tới 355. A chưa trở lại lúc nhận B. Phút 353, A vào hàng chờ trong lúc nhân viên kỹ năng 1 đang bận. Nếu bỏ giới hạn cuối ca, A có thể bắt đầu lúc 355. Phút xong giả định là `Sớm nhất = 361`. Vì 361 vượt 360, thực tế không được bắt đầu sửa A. Xem [hàng đợi theo sự kiện](../../projects/P09/queueing.py).

**Sản phẩm.** Kết thúc ca còn A trong hàng chờ, chỉ B xong. `Đúng hạn = 1`. Khi B mất bốn phút, người xử lý rảnh từ 354. Sửa A đến đúng 360 thì vẫn hợp lệ. `Khi rút một phút = 2`. Đây là hai giả định về thời lượng, chưa có biện pháp thực tế nào được chứng minh là tiết kiệm một phút.

**Rủi ro.** Nếu nhật ký kết thúc lần đầu thiếu trạng thái cần sửa hoặc chưa có người nhận việc tồn, ngừng tự động đóng hồ sơ. Bàn giao A theo mã hồ sơ và số lần xử lý. Không suy đoán sửa xong từ sự kiện giải phóng nhân viên.

**Tài chính.** Lần đầu và lần sửa tiêu tốn phút riêng nhưng cùng một hồ sơ. Đếm hai lần sự kiện hoàn tất thành hai lượt phục vụ sẽ thổi phồng năng suất. Không có doanh thu cho mỗi lần sửa trong đề.

## P10

**Sản phẩm · Chốt trước khi xem đáp án.** Với biên 100 nghìn, tăng một điểm phần trăm đáng một nghìn. Trừ 6 nghìn, M cho A ngày 1 lợi ích 8 − 6 nên `Dự báo M = 2`. B ngày 1 chỉ hòa phí. N cho B ngày 1 lợi ích 10 − 6 nên `Dự báo N = 4`. Ngày 7 không có lợi ở cả hai mô hình. [Quy tắc chọn P10](../../projects/P10/model.py) loại các lựa chọn không dương.

**Kỹ thuật.** Với nhãn Y bằng 1 có xác suất p và dự báo q, kỳ vọng bình phương sai lệch là p(1−q)² + (1−p)q². Khai triển được p(1−p) + (p−q)². Hạng đầu là sai số khi dự báo đúng p. Lấy trung bình sáu ô trong bảng mở, mốc này bằng 12763/60000. M chỉ sai hai ô ngày 1, mỗi ô 0,04. Trung bình phần vượt so với biết p là `Brier tăng M = 1/1875`, tính bằng 2 × 0,04² / 6. N lệch đều 0,10 ở cả sáu ô nên `Brier tăng N = 0,01`. Cộng lại mốc chung, Brier kỳ vọng đầy đủ của M bằng 0,21325 và của N bằng 13363/60000. M dự báo xác suất tốt hơn theo tiêu chí này. Nhưng sai số của N triệt tiêu khi lấy hiệu so với không liên hệ, còn sai số của M đảo thứ tự ưu tiên.

**Tài chính.** Dùng xác suất sau mở phiếu cho đúng người đã chốt, `Lãi chấm M = -2`, `Lãi chấm N = 4`, `Chênh lãi = 6` nghìn. Cụ thể, với A ngày 1 ta có 74 − 70 − 6, còn B ngày 1 cho 40 − 30 − 6. Số tiền là kỳ vọng của mô phỏng. Nếu bạn đã chọn B ngày 1 cho M, lãi của lựa chọn riêng là 4 nghìn, khác lãi của danh sách chuẩn M. Không lấy cả 74% xác suất còn hoạt động làm lợi ích tăng thêm.

**Rủi ro.** Nếu lịch sử không có xác suất nhận một nhánh cần đánh giá ở nhóm đích, dừng ngoại suy cho nhóm đó. Một phương án đo là thử ngẫu nhiên trên đối tượng phù hợp sau phê duyệt, ghi xác suất phân nhánh trước can thiệp, đợi đủ 90 ngày, ước lượng hiệu hai lịch đã khóa và báo độ bất định. [Bài thực hành chấm từ nhật ký](../impact/README.md) chỉ rõ vì sao không cần thấy cả ba kết quả tiềm năng trên một người.

## P11

**Tài chính · Có phải cứ cấp thêm quỹ là tăng lãi theo đúng giá phụ?** Lợi ích sau phí của A là 40 − 30 bằng 10 nghìn, của B là 38 − 30 bằng 8 nghìn. Chọn cả hai cần bốn đơn vị trong khi chỉ có ba. Bỏ cả hai cho 0, chọn riêng A cho 10, riêng B cho 8. Vì vậy `Lãi khả thi = 10` nghìn, từ A.

**Kỹ thuật.** Đặt U(λ) bằng 3λ + max(0,10−2λ) + max(0,8−2λ). Với bất cứ tập hợp hợp lệ nào, trừ λ nhân phần đã dùng rồi cộng 3λ không làm giảm lãi vì λ không âm. Tối đa riêng từng hộ chỉ tăng thêm cận. Từ 0 tới 4, U bằng 18−λ. Từ 4 tới 5, U bằng 10+λ. Từ 5 trở đi U bằng 3λ. Điểm nhỏ nhất ở `Giá phụ = 4`, bằng `Cận trên = 14` nghìn. Có thể hình dung 14 là lãi lấy A và nửa B, một lịch bị cấm. [Mã P11](../../projects/P11/model.py) vẫn tách phương án hợp lệ khỏi cận.

**Sản phẩm.** Khi cấp thêm đúng một đơn vị, có thể nhận cả B. `Lãi tăng = 8` nghìn. Giá phụ cho bài nới lỏng không đo chính xác giá trị của đơn vị nguyên cuối cùng. Lợi ích từng gói đã trừ chi phí một lần.

**Rủi ro.** Một hộ có thể có nhiều mã nhận tiền. Nếu chưa thống nhất được mã đại diện hoặc chưa đối soát cam kết đang mở, dừng phân bổ mới và rà danh sách theo hộ. Không coi mỗi tài khoản là một suất riêng.

## P12

**Tài chính · Chi bình quân vừa quỹ vẫn có thể phải từ chối.** Mỗi đợt có 40 cặp, mỗi ngày nhận 8 nên `Ngày mỗi đợt = 5`. Phí một đợt là 40 + 5 × 4 bằng 60 nghìn. Nếu mở cả hai, `Cam kết = 120` nghìn. Quỹ 119 không đủ.

**Kỹ thuật.** Khi tác động bằng 0, mỗi đuôi có xác suất a bằng 1/120. Xác suất đi tiếp là 1 − 2a bằng 59/60. Hai cách báo thắng rời nhau là thắng ngay và đi tiếp rồi thắng trên đợt độc lập. Cộng a + (1−2a)a cho `Báo thắng sai = 119/7200`. Đây là xác suất của G trong kịch bản đề, không phải tỷ lệ đo từ một lần chạy. Hai phân khúc kia không tuyển. Không đổi ngưỡng sau khi nhìn kết quả.

**Sản phẩm.** Trung bình chi 60 × (1 + 59/60), tức `Chi kỳ vọng = 119` nghìn. Hễ mở đợt hai là thiếu, nên `Xác suất vượt = 59/60`. Từ chối kế hoạch này. [Bộ lập kế hoạch](../../projects/P12/design.py) nhận lô 20 cặp, hai đợt phải bằng nhau. Giảm một cặp không hợp lệ. Muốn đổi thiết kế phải tính lại cả thời gian, khả năng phát hiện và lợi ích.

**Rủi ro.** Nếu mã khách đợt một tái xuất trong đợt hai, không dùng phép nhân xác suất độc lập bên trên. Tạm dừng tuyển và kết luận thắng cho đến khi rà lại phân nhóm và thiết kế. Chưa duyệt đủ quỹ thì không khởi động.

## P13

**Sản phẩm.** Lịch bỏ qua bị phạt 3 × 5 bằng 15. Nạp ngày 0 phát sinh thêm một ngày giữ tồn so với nạp cùng lượng ngày 1, mà cầu dự báo ngày 0 bằng 0. Vậy nếu đặt chuyến thì chọn `Ngày nạp = 1`. Mỗi bó đến bó thứ ba tiết kiệm 5 tiền phạt và chỉ phát sinh 2 tiền giữ. Bó thứ tư chỉ thêm chi phí. Chọn `Mức nạp tới = 3` bó. Cộng phí chuyến cho `Chi dự báo = 13` nghìn. Với phí 9 cả hai cách đều tốn 15, ưu tiên ít chuyến nên `Chuyến khi phí 9 = 0`.

**Kỹ thuật.** Lịch đã chốt nạp ba bó, nhu cầu mở ra là bốn. Phục vụ ba, hết tồn. `Thiếu phục vụ = 1`, `Hụt cuối kỳ = 3` bó. [Sổ P13](../../projects/P13/model.py) cộng hai phần phạt với phí chuyến. `Chi chấm = 27` nghìn. Nếu bỏ qua, thiếu bốn và hụt ba, `Bỏ qua = 35` nghìn. Không cộng chi phí dự báo 13 vào chi phí chấm 27. Nếu trước đó bạn đề nghị nạp 2 bó ở D1, lịch riêng của bạn thiếu 2 bó, hụt định mức 3 bó và tốn 7 + 5 × (2 + 3) = 32 nghìn.

**Tài chính.** Hai thành phần phạt đo hai mục tiêu khác nhau, dịch vụ trong kỳ và dự trữ cuối kỳ. Khi gán giá phải kiểm xem đơn giá thiếu đã hàm chứa chi phí hụt dự trữ hay chưa. Mục tiêu cuối kỳ không phải một lần rút tiền khác.

**Rủi ro.** Nếu sổ chỉ ghi số đã phục vụ thì ngày có cầu bốn có thể bị học thành ngày có cầu ba. Dừng tự cập nhật dự báo khi thiếu nhật ký yêu cầu chưa được đáp ứng hoặc chưa khớp tồn đầu kỳ. Giữ quy trình đối soát thủ công.

## P14

**Kỹ thuật · Chỉ cần xét ba khách xa.** Tỷ lệ áp trên ba người cho `Số xa tối thiểu = 2`. Từ C tới điểm thứ hai là 41 m, A và B còn xa hơn. Cả ba chỉ có chung điểm đầu với một ghế. Do đó `Xa tối đa ở 71 = 1`. Không lịch nào thỏa, dù tổng số ghế bằng số người. [Trình ghép chỗ](../../projects/P14/model.py) phải trả trạng thái bất khả thi.

**Sản phẩm.** Nếu địa điểm thực sự ở mét 70, C tới đó vừa 40 m. A và B vẫn tranh một ghế, nên nhiều nhất ba người. Có thể xếp A vào điểm đầu, C và D vào điểm sau, đạt `Chỗ ở 70 = 3`. Muốn xếp ba người thì bắt buộc có C và D vì điểm đầu chỉ có một ghế và hai người kia không tới được điểm sau. C và D đi 40 m mỗi người, A đi 0. Đạt cận dưới `Tổng mét = 80` cho ba lượt.

**Tài chính.** Điểm đặt chỗ đo trước ngày phục vụ. Một chỗ trống ở điểm thứ hai không thay được chỗ thiếu tại điểm đầu. Không nhân tổng ghế với doanh thu mỗi lượt để chào giá.

**Rủi ro.** Làm tròn vị trí có thể đổi kết luận ngay tại biên 40 m. Nếu sai số bản đồ chưa cho phép xác định cạnh C đến điểm sau, dừng xác nhận tự động. Yêu cầu kiểm tra độc lập quãng đường. Không dịch tọa độ để làm báo cáo đạt.

## P15

**Kỹ thuật · Mỗi đường phải giữ nguyên cả tuần.** T1 và T2 đi từ 5 xuống 1 rồi về 5. T3 và T4 lên 9 rồi về 5. Sắp các cực tiểu được 1, 1, 5, 5. Lấy hạng hai cho `Phân vị gốc = 1`, không báo.

Sau khi sắp từng cột, hai dòng đầu đều mang hai ngày −4 và hai dòng sau mang hai ngày +4. Cực tiểu là −3, −3, 9, 9 vì [P15](../../projects/P15/model.py) xét từ cuối ngày 1 đến cuối ngày 7. Vẫn có đúng hai số âm và hai số dương ở mỗi cột, nhưng `Phân vị ghép lại = -3` nên bật báo. Không dùng trung bình của hai phần tử giữa vì quy tắc chốt là lấy hạng.

**Sản phẩm.** Thay cách ghép đường tự tạo ra hai kịch bản thâm hụt chưa từng xảy ra trong bảng. Nếu tuần tới không thiếu, phát thông báo mới khiến `Hiệu điểm = -2,2` so với im lặng.

**Tài chính.** Điểm trừ gồm một lần báo nhầm và một lần làm phiền. Không lấy hai đường giả gây thiếu nhân đôi số lần gửi. Chưa có phép quy đổi điểm sang tiền hoặc bằng chứng cảnh báo thay đổi số dư.

**Rủi ro.** Khi mất khóa tuần, thứ tự ngày hoặc thời điểm công bố sai số, không tự ghép lại theo độ lớn. Tạm dừng quy tắc học từ sai số, giữ lựa chọn cảnh báo đã được người dùng chấp thuận nếu vẫn đủ dữ liệu.

## P16

**Sản phẩm · Dời dự án có lãi cao hơn.** Nếu A bắt đầu ngay thì không thể thêm B trong quý 0 vì cần 4 công phát triển. Quý 1 cũng không thể vì cần 6 công phân tích. Đặt B ở quý 2, lời 4 × 9 + 3 × 6 − 12 nên `A đi trước = 42` triệu. Cho B làm quý 0, A làm quý 1 và 2, lời 5 × 6 + 3 × 9 − 12 nên `B đi trước = 45`. Lùi A một quý mất 9 nhưng đưa B sớm hai quý được 12, `Chênh lệch = 3` triệu.

**Kỹ thuật.** A chỉ có thể bắt đầu quý 0 hoặc 1. B không thể cùng quý với giai đoạn đầu của A, cũng không thể cùng quý với giai đoạn hai ở trần cũ. Hai lịch trên đã xét hết cách làm cả hai dự án ở trần cũ. Làm riêng A tối đa 28, riêng B tối đa 26, không làm là 0. Khi tăng công phân tích quý 1 lên 6, có thể làm A từ quý 0 và B từ quý 1. Cả hai không thể cùng khởi công quý 0 nên đây là lịch tốt nhất với A làm ngay. Nếu A lùi sang quý 1 thì lịch tốt nhất vẫn là B trước với 45.

**Tài chính.** Lịch mới cho 4 × 9 + 4 × 6 − 12, tức `Sau tăng công = 48`, `Lợi ích tăng = 3` triệu **trước** chi phí bổ sung nguồn lực. Nếu phải mua thêm công, cần so báo giá với khoản tăng này. [Sổ P16](../../projects/P16/model.py) đã rút bớt số quý sinh lợi, không trừ chi phí chậm thêm lần nữa.

**Rủi ro.** Dùng tổng ngày công cả năm hoặc đếm trùng một chuyên viên ở hai dự án sẽ che mất xung đột quý. Chưa xác nhận được ba công bổ sung thì giữ lịch cũ và trình hội đồng xem lại.
