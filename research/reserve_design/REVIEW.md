# Vì sao kết quả Adaptive chưa trả lời câu hỏi xác suất?

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Đây là đọc lại **báo cáo đã có**, chỉ dùng bảng tổng hợp công khai trong kho. Không mở tập xác nhận, hồ sơ hoặc lịch hạt của các vòng đó. Tiền P04 và P02 là nghìn đồng trên 12 tháng của mỗi danh mục. P03 dùng toàn kỳ hạn. Không xếp hạng các bài theo độ lớn chênh lệch.

## Từ lập kế hoạch đến vượt trần

1. [P04 gốc](../../projects/P04/README.md) giới hạn vốn dự báo. [Kiểm độc lập](../p04_audit/README.md) thấy cả ba cách cùng vượt vốn sau biến động ở 6/10 lượt mặc dù tất cả đạt khi chốt. Với trần hạ thấp phải tách trần kế hoạch khỏi trần chấm. Biến động sử dụng có thể tăng cả thu lẫn vốn. PD thay đổi EL và thu, không trực tiếp đi vào K khi giữ nguyên EAD.
2. [Thử đệm cố định](../p04_buffer/README.md) có 10.000 hồ sơ mỗi lượt. Đệm 5% vượt tổng 1/20 ở gốc và 7/20 khi hệ số sử dụng tăng 10%. Đệm 10% không vượt lần nào trên mẫu này. Ngay nếu coi đây là 20 thử độc lập của một chính sách chốt trước thì cận trên nhị thức một phía 95% khi 0/20 là 1 − 0,05^(1/20) ≈ 13,91%. Không thể đọc con số 0 thành bảo đảm 5%.
3. [Kịch bản RDL-21](../../studies/capital/RESULTS.md) giảm còn 3.000 hồ sơ mỗi danh mục. So với đệm 5%, hiệu điểm +66,02 khi gốc và −151,74 khi tăng đều 10%. Chỉ cần đổi giá phạt trong cùng nghiệm, dấu có thể đổi. Ba lưới cùng hai mômen đầu cho kết quả khác nhau. Chú ý đệm 10% đã có 2/30 lần vượt tổng khi dịch chuyển.
4. [Bảo vệ vùng RDL-39](../../pilots/reserves/PROTOCOL.md) đặt cú sốc chung 16% cộng thêm 16% cho tối đa một vùng theo **nội suy vốn sau chặn**. [Chứng minh](../../pilots/reserves/MATH.md) đúng trong tập bảo vệ. Phép chấm lại nhân nhu cầu ẩn 1,20 hoặc 1,45 sau chặn nhiễu, có nhân tố chung và riêng. Gọi chúng cùng tên “shift” với thử +10% trước sẽ gây hiểu sai. [Phát triển](../../pilots/reserves/RESULTS.md) thua đệm 5% ở base 425,01 nhưng hơn 263,24 nếu bình quân đều ba thế giới. Mức dự phòng bình quân tăng lên 7,32%. Tần suất vượt tổng khi tăng mạnh còn 14/30 so với 23/30 ở đệm 5% và 8/30 ở đệm 10%.
5. [Adaptive P04](../../adaptive/REPORT.md#p04--vốn-dự-phòng) báo hiệu điểm so với đệm 5% lần lượt −556,28, +1.705,04 và −376,72. Bình quân đều +257,35, khoảng riêng [140,60 đến 374,09], nhưng chênh hai điểm thấp nhất là −376,72. Tỷ lệ vượt **tổng** khi tăng mạnh là 43/100 thay vì 76/100. [So sánh phụ với 10%](../../adaptive/README.md) cho 13/100, điểm của cách vùng thấp hơn đệm này 350,14 trong tình huống tăng. Biến cố hợp cả vùng có xác suất ít nhất bằng biến cố vượt tổng. Không thể cộng tỷ lệ vượt tổng với số vùng vượt bình quân để có xác suất hợp.

Nếu chia đều hai thế giới còn lại và gọi w là trọng số tăng mạnh, hiệu kỳ vọng xấp xỉ 1.705,04w − 466,50(1−w). Mốc hòa khoảng 21,48% là độ nhạy từ bảng đã làm tròn, không phải xác suất do thị trường cung cấp. Một thế giới tăng mạnh có thể vừa đạt điểm cao nhất vừa dễ vượt vốn nhất. Kiểm định Holm cho hiệu điểm trong [bảng Adaptive](../../adaptive/REPORT.md) không kiểm định một tỷ lệ rủi ro.

## P02 và P03 cho hai đối chứng tư duy

| Bài | Câu hỏi đã kiểm | Kết quả đáng giữ | Hệ quả thiết kế P04 |
|---|---|---|---|
| [P02](../../pilots/pricing/PROTOCOL.md) | Giảm hối tiếc lớn nhất khi chọn biểu hay tối đa kỳ vọng danh nghĩa? | [Adaptive](../../adaptive/REPORT.md) báo −594,38 bình quân nhưng +1.857,37 khi trừ hai đáy. Tình huống bất lợi vẫn âm ở 100/100 lượt của phương án mới. | Chặn xác suất theo mức tuyệt đối trước khi so lợi ích. Một phương án đỡ lỗ vẫn có thể vượt ngưỡng. Giữ phương án không dùng thêm vốn và phương án bão hòa làm phép thử biên. |
| [P03](../../pilots/deposits/PROTOCOL.md) | Giá trị vốn dưới nhiều đường cong với ràng buộc cam kết cứng | [Adaptive](../../adaptive/REPORT.md) có +6.625,06 so với tối ưu danh nghĩa, nhưng thua mời đồng loạt 1.225,08 ở đảo chiều. [Sự cố cận](../../repair/deposits/README.md) cho thấy trạng thái thành công chưa chứng minh tối ưu. | So với đệm đều có quyền hiệu chỉnh cùng ngân sách, kiểm lại cận bài lập kế hoạch, bảo toàn bản ghi lỗi. Bằng chứng tối ưu dự báo và chứng nhận xác suất là hai phép kiểm riêng. |

[Thí nghiệm quyền chờ P02](../menu_option/README.md) đảo dấu lợi ích khi phản hồi bị sai nhãn. P04 không có kênh nhận thêm quan sát hợp lệ trong kỳ. Nhiễu hiệu chỉnh ở đây là mẫu từ luật đã giả định, tuyệt đối không phải quan sát trước về vùng nóng của danh mục. Đổi luật sẽ đổi mức bảo vệ. Không chuyển kết luận của P02 về quyền chờ sang P04 nếu chưa quy định tín hiệu, chi phí và thời điểm.

## Những kết luận dễ bị lạm dụng

- Một quan sát ẩn trên mỗi danh mục có thể ước lượng tần suất biên qua nhiều danh mục độc lập. Không thể lấy một 0 hoặc 1 để ước lượng chính xác xác suất có điều kiện trên chính danh mục đó. Các hồ sơ trong một danh mục cùng chịu cú sốc chung. Dùng 3.000 hồ sơ như 3.000 lần thử là sai đơn vị.
- Với 100 lượt độc lập và một chính sách đã chốt, 1 lần vượt cho cận trên một phía 95% xấp xỉ 4,66%, 5 lần cho 10,23%, 13 lần cho 19,87%. Các con số này chỉ minh họa độ phân giải cho **một** biến cố đã chọn. Chúng không phải chứng chỉ mới cho những phương án đã được chọn sau khi xem điểm.
- Mức thiếu E bị trừ theo số tiền, không theo số lần. Ví dụ A thiếu 1 ở 90% lượt, B thiếu 100 ở 2% lượt. Phạt bình quân tương ứng 0,9 và 2. Nếu các khoản còn lại bằng nhau, A thắng điểm nhưng thường xuyên vượt. B có ít lần vượt hơn, song mức thiếu đuôi 5% bằng 40 so với 1 của A. Phải báo cả tần suất và độ lớn.
- Số lần vượt EL sau biến động bằng 0 ở lô phát triển chưa bảo đảm cho EL. Chi phí rà soát, 2% phí giữ chỗ, hệ số phạt 1 và cả xác suất mục tiêu đều là giả định. Luôn báo G, H, E riêng. Không trừ EL hai lần, không ghi thêm khoản mất thu đã tính trong G.
- [Phản biện RDL-46](../../pilots/reserves/REVIEW46.md) cho thấy thay nhãn hoặc bỏ chứng nhận cận có thể qua một kiểm tra chỉ tính lại tiền. Cần tái lập chính sách từ sổ đầu kỳ và tách vai trò tái kiểm nguồn gốc khỏi tính lại dòng tiền. Không bỏ danh mục thất bại rồi chọn hạt khác.

Kết quả chỉ phục vụ thiết kế mô phỏng. Không thiết lập chính sách cho vay, chấm điểm cá nhân, khuyến nghị tăng hạn mức hay suy diễn tuân thủ.
