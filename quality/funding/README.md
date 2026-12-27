# Phản biện độc lập P03 và P04

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Kết luận ngày 27/12/2026.** Tính lại 180 lượt phát triển, gồm 540 quyết định tiền gửi và 450 quyết định dự phòng vốn. Cả 990 quyết định khớp sổ độc lập và thỏa giới hạn cứng lúc lập kế hoạch. P04 còn cần chạy lại để xác minh chính xác phương án đã lập. Đã tìm thấy một thay đổi nhỏ hợp lệ về số học mà kiểm riêng từng bản ghi chưa thể phân biệt. Kết quả không thay thế vòng xác nhận.

Dữ liệu gồm 30 hạt P03 từ 4501 đến 4530 và 30 hạt P04 từ 4201 đến 4230. Mỗi hạt dùng ba tình huống liên hệ với nhau. [Quy ước chương trình](../../pilots/CONTRACT.md) dùng trung bình ba chênh lệch trong từng hạt. Các số tiền là nghìn đồng, theo kỳ hạn ở P03 và theo 12 tháng ở P04. Không cộng hai bài.

## Kết quả giải lại và tái dựng sổ

| Bài | Cơ sở | Dịch chuyển | Đảo chiều | Trung bình ba hiệu, thắng / hòa / thua | Chênh hai cực tiểu, thắng / hòa / thua |
|---|---:|---:|---:|---:|---:|
| [P03](deposits.json) | +3.014,09 | +1.629,83 | +14.690,30 | +6.444,74 với 30 / 0 / 0 | +14.690,30 với 30 / 0 / 0 |
| [P04](reserves.json) | −425,01 | +1.587,01 | −372,27 | +263,24 với 18 / 0 / 12 | −372,27 với 1 / 0 / 29 |

Mỗi hiệu lấy điểm mới trừ đối chứng chính. Cột cuối lấy điểm thấp nhất của từng phương án trong ba tình huống trên cùng một hạt rồi trừ, sau đó lấy trung bình theo hạt. Tập này đã được dùng để phát triển các phương án. Các con số mô tả thiết kế giả lập, chưa ước lượng tần suất biến động hay hiệu quả kinh doanh thật.

**P03.** Phương án mới đạt 2.007,24 ở đảo chiều, vẫn lỗ 9/30 hạt. Ưu đãi đồng loạt đạt 3.034,45 và lỗ 4/30. Trong điều kiện cơ sở, riêng lãi ưu đãi cho người vốn đã tái tục chiếm 55.828,34 trên tổng chi phí bình quân 77.832,98. Có 392 đường lỗ trong 7.680 đường chấm cơ sở, dù điểm bình quân không âm ở cả 30 hạt. Các đường đối dấu cùng hạt không phải 7.680 quan sát độc lập.

**P04.** Điểm trung bình ba tình huống tăng nhưng chênh hai cực tiểu giảm ở 29/30 hạt. Khi dịch chuyển, 16/30 danh mục mới nằm ngoài tập vốn bảo vệ, 14/30 vượt trần tổng, không danh mục nào vượt trần vùng. Đối chứng chính giữ 5% dự phòng còn 23/30 lượt vượt tổng. Đệm 10% chỉ còn 8/30 và đạt 43.017,00 điểm, nhỉnh hơn mức 42.287,37 của phương án mới. Không xem dự phòng theo vùng là bảo đảm chống mọi cú sốc.

## Các ca sai và bản sửa

| Ca phát triển | Kiểm lần đầu | Kiểm sau sửa |
|---|---|---|
| P03, hạt 4501, chép danh mục danh nghĩa vào phương án mới và tính lại toàn bộ số liên quan | Qua dù mục tiêu giảm 5.480,92 | Từ chối |
| P03, hạt 4501, chiều ngược lại | Qua dù mục tiêu giảm 4.556,22 | Từ chối |
| P04, hạt 4201, tráo lịch gốc và phương án Studio, hoặc chép đệm 10% vào lịch gốc | Qua | Từ chối |
| P04, hạt 4201, thay đối chứng chính bằng phương án mới | Qua | Từ chối |
| P04, hạt 4201, đổi sang trạng thái hết thời gian rồi bỏ chứng nhận | Qua | Từ chối |
| P04, hạt 4201, thay phương án mới bằng danh sách rỗng, tính lại đầy đủ chỉ tiêu | Qua cả sau lần sửa đầu | Từ chối sau khi bổ sung điều kiện sàn |
| P04, hạt 4201, thay đề xuất rà soát số 1550 bằng 2348 và tính lại đầy đủ | Sổ và cận vẫn khớp | Kiểm bản ghi còn chấp nhận, giải lại phát hiện sai khác |

Các ca trên đều ở cơ sở. Thay đổi chỉ thực hiện trên bản sao trong bộ nhớ. Khi thay quyết định, kiểm thử cập nhật cả số kiểm tra tương ứng để đi qua kiểm tra định dạng và thử logic kinh tế. Không sửa bằng chứng gốc.

- [Bản sửa P03](../../pilots/deposits/proof.py) dùng giá đối ngẫu loại các nhánh không thể cải thiện, kiểm trực tiếp các lá còn lại trong dung sai. Chỉ riêng cận thư giãn có thể lỏng tới 1.274,44 nghìn trên hai phương án tối ưu đã kiểm. Cận này tự nó chưa xác nhận tối ưu nguyên.
- [Bản sửa P04](../../pilots/reserves/verify.py) đối chiếu các phương án dự phòng, kiểm khả năng bổ sung, chặn thông báo hết giờ và dùng cận đối ngẫu. Độ chênh lớn nhất tới cận là 10,16 nghìn cho ứng viên. Chứng nhận này không bảo đảm duy nhất nghiệm hoặc tối ưu nguyên.
- Ca cuối làm mục tiêu kế hoạch giảm khoảng 0,002612 nghìn. Khoản chênh nhỏ nhưng chứng minh được giới hạn của phép kiểm. Nên giữ hai lớp riêng, kiểm ràng buộc và số học không gọi bộ giải, sau đó chạy lại mã đã khóa và so toàn bộ quyết định theo từng hạt. [Bài kiểm thứ 19](test_funding.py) thực hiện bước thứ hai trên ca này. Đây là phép kiểm cục bộ của người phản biện, không xác nhận việc chạy lại toàn chương trình trên tập mới.


## Phương pháp và giới hạn

1. [Kiểm tiền gửi](deposits.py) chỉ dùng bộ sinh chung. Tự lấy các hồ sơ đủ điều kiện, ghép nhóm theo phân khúc, mức hoạt động và nửa tháng. Kiểm bằng ngày thực cả 30 ngày đáo hạn, xác nhận 92, 182 và 365 ngày. Mốc 91 ngày cho cầu chuẩn kỳ ngắn được giữ riêng. Ràng buộc quỹ cam kết và trần từng kỳ dùng số nguyên. Tính lại cả 256 đường tái tục mỗi hạt, tiền lãi trên toàn bộ người nhận, dịch chuyển nội bộ, chi phí nền, vốn dư và vốn hữu ích. Không trừ hai lần lãi hữu cơ. Đối chiếu mục tiêu kế hoạch bằng các nghiệm và trọng số giải tích của đa thức Hermite bậc 5. Tính cận lại từ chín phương án mỗi nhóm cùng lựa chọn giữ nguyên.
2. [Kiểm dự phòng](reserves.py) tự dựng mảng đề xuất từ hồ sơ gốc, tính lại hạn mức tăng, sử dụng, tổn thất, thu ròng, chi phí vốn chưa dùng và phần thiếu. Khi cả tổng và vùng đều vượt, chỉ lấy phần lớn hơn. Xét năm đỉnh gồm mức chung và bốn khả năng tăng thêm một vùng, kiểm cận vốn và cận đối ngẫu. Thử đủ 24 thứ tự phân bổ ngân sách một vùng để tính khoảng cách tới tập bảo vệ. Đối chiếu từng khoản trong cả ba tình huống. Với tập phát triển này, vượt sau khi chốt không làm tăng số lỗi kế hoạch.
3. Thử thay các biến tương lai mà không thay hồ sơ ban đầu ở mỗi hạt đầu. Quyết định giữ nguyên trong khi điểm đổi. So mã băm đầu vào và toàn bộ quyết định ở cả 60 bộ ba lượt. Thử tráo nhãn, thay điểm, sửa chứng nhận, giả trạng thái, trùng nhóm, trùng khách, 61 lượt rà soát, vượt quỹ và danh mục rỗng. Không phát hiện dùng nhãn tương lai trong các phép thử này. Không thể loại trừ sai giả định chung do cả hai đều dùng cùng bộ sinh, các hệ số và điều kiện được công bố.
4. P03 chỉ xét khách đủ điều kiện liên hệ, giả định ưu đãi không làm giảm tái tục và chưa cho phép rút sớm. P04 dùng các quan hệ giả định giữa mức sử dụng, thu nhập và vỡ nợ. Các chỉ tiêu tiền và thiếu vốn chưa đo tác hại lên khách, chất lượng dịch vụ hoặc tác động phân phối theo nhóm. Chưa thể kết luận công bằng hay hiệu quả ngoài mô phỏng.

## Cách tái lập

Chạy tại thư mục gốc trong môi trường dự án. Các kiểm tra dùng `assert` nên không bật chế độ tối ưu `-O`.

```powershell
.\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider quality/funding -q -s
.\.venv\Scripts\python.exe -B -m quality.funding.review both
```

Kiểm thử cuối có 19/19 ca qua, mã thoát 0. Lượt trước đạt 17/18 do danh mục rỗng, sau sửa đạt 18/18. Ca thứ 19 kiểm việc tái giải bắt sai khác khi đổi một đề xuất. [Chương trình kiểm chéo](review.py) chỉ nhận hai dãy phát triển cố định. Lệnh thứ hai tái dựng số liệu, chạy kiểm riêng của mô hình và kiểm chéo, đối chiếu tệp đã lưu. Đã chạy lại cả hai nhóm, mã thoát 0. Hai tệp JSON chứa mã băm nguồn tính sau khi chuẩn hóa xuống dòng. Dùng `deposits --write` hoặc `reserves --write` thay `both` để tạo lại từng bằng chứng khi thật sự cần ghi đè. Nếu bản tái lập khác, đối chiếu nguồn, phiên bản thư viện và số thực trước khi thay bằng chứng.

