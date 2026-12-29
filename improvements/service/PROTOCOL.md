# P07 · Lịch hẹn sau R30

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

## Điều đã biết trước khi kiểm tra

Quy tắc [R30](../../reports/appointment/README.md) chọn cả lịch cho một ca. Một ca có ít hẹn bất lợi hơn vẫn có thể làm xấu kết quả của một người cụ thể. Thử trên 64 ca phát triển đã dẫn tới lựa chọn hoán vị đoạn đầu đủ giờ, có bảo vệ độ lệch tuyệt đối, thay cho tìm kiếm từng thay đổi nhỏ. Tập phát triển được ghi lại để xem chi phí của từng ràng buộc. Loại tập này khỏi kết luận kiểm tra.

Đây là đăng ký nội bộ, có dấu thời gian máy và mã băm. Nó không tự chứng minh thời điểm bằng một dịch vụ độc lập. Thí nghiệm là phần bổ sung, giữ nguyên các lô P07 đã công bố.

## Cố định đầu vào

| Nhóm | Hạt liên tiếp, tính cả hai đầu | Kịch bản | Số ca |
|---|---|---|---:|
| Phát triển | 71840101–71840164 | absence | 64 |
| Kiểm tra chính | 71842101–71842612 | absence | 512 |
| Kiểm tra khác điều kiện | 71843101–71843228 | cluster | 128 |

Dùng bộ sinh [market.prepare](../../research/shift_assignment/market.py), cỡ small, 144 việc, 12 nhân viên, 4 vùng, xếp lại phút 125 trên ca 360 phút. Trong absence mỗi vùng thiếu một người. Trong cluster đủ người, mỗi việc còn lại dài thêm 5 phút và cùng vùng có chung nhiễu. Kiểm các hạt rời hai lô P07 1.024 ca trước đây. Không loại ca theo kết quả. Chạy một tiến trình và một luồng số học, giữ solver v2 của [thí nghiệm cũ](../../research/appointment_trial/PROTOCOL.md), SciPy 1.15.3, trần 2 giây cho mỗi bộ giải, 160 nút mỗi vùng, 4 vòng cải thiện cũ. Lưu trạng thái khi đã chạm giới hạn.

Chốt phiên bản mã quyết định và bộ sinh trước khi lập lịch kiểm tra. Mọi lịch chỉ nhận dữ liệu công khai của ca, mọi phương án cùng dùng bốn lịch gốc. Chỉ lấy phần quan sát từ bộ sinh khi ra quyết định. Niêm phong toàn bộ 704 quyết định trước khi chấm các hạt kiểm tra. Giữ nguyên quyết định cả khi chạy lại bộ giải có thể gặp giới hạn thời gian khác nhau.

## Phương pháp và đối chứng

Dùng lịch R30 đã chọn làm đối chứng chính. Ghi riêng các lịch reference, candidate, baseline và p07. Phí giả định 14.000 đồng mỗi hẹn chưa bắt đầu tại phút 125 bị hủy hoặc bắt đầu trễ **hơn** 30 phút so với lịch đã công bố. Điểm sau phí bằng điểm gốc của cả ca trừ khoản này.

Mỗi nhân viên chỉ đổi thứ tự tối đa 12 việc đầu chắc chắn hoàn tất trong ca, kể cả khi mọi thời lượng đều dài nhất. Tập việc giữ nguyên, đuôi giữ nguyên. Tối đa hóa trung bình kỳ vọng điểm sau phí theo hai luật I và C của R30. Khi hòa, ưu tiên tổng độ dịch vị trí nhỏ hơn rồi dãy mã việc lớn hơn theo thứ tự từ điển. Đánh giá năm biến thể cùng cách tối ưu.

- **free** cho mọi hoán vị trong đoạn.
- **late** giữ mọi hẹn đang tốt và mọi việc có khả năng bị trừ tiền do quá hạn nếu trước đó đúng hạn.
- **window** thêm bảo vệ phần lệch ngoài cửa sổ ±30 phút về mỗi phía và cấm làm muộn việc chưa hẹn.
- **aligned** là phương án chính. Ngoài các điều kiện trên, độ lệch tuyệt đối so với giờ hẹn không được tăng cho từng người. Kiểm theo cùng thời lượng của từng việc ở hai lịch, với mọi nhiễu trong tập {−5, 0, 5} phút.
- **bounded** thêm giới hạn thay đổi giờ bắt đầu mỗi việc tối đa 60 phút ở cả hai phía.

## Tiêu chí và phép thử phản biện

Đơn vị thống kê là ca. Chỉ kết luận có cải thiện trên tập kiểm tra chính nếu chênh lệch điểm sau phí của aligned so với R30 có cận dưới khoảng t hai phía 95% lớn hơn 0 và không vi phạm điều kiện bảo vệ. Khoảng t là xấp xỉ coi ca mô phỏng gần độc lập. Báo trung bình, thắng, hòa, thua, mức thấp nhất, số lượt bất lợi mới xét theo từng người, lệch tuyệt đối tăng, hẹn sớm mới và trễ thêm với việc chưa hẹn. Chi phí của điều kiện bảo vệ và các kịch bản khác chỉ để mô tả. Không dùng để chọn lại phương án chính.

Thử lại 512 ca chính khi ép mọi việc chưa bắt đầu cùng nhanh 5 phút hoặc chậm 5 phút. Giữ quan sát, việc đang làm và quyết định như cũ. Hai phép thử phụ thuộc ca gốc, không tăng cỡ mẫu. Chấm chéo hai cách tính sổ ca độc lập, dừng nếu khác về từng giao dịch hoặc điểm. Nêu ca bất lợi và độ dịch giờ lớn nhất kể cả khi chỉ số tổng tốt lên.

Giả thiết mọi người đã sẵn sàng ngay từ lúc xếp lại. Độ lệch tuyệt đối ít hơn có thể đi kèm chờ lâu hơn. Thiếu mô hình khách chưa tới, sự đồng thuận và thời gian thông báo. Không suy ra chi phí tiền thật hay khả năng triển khai của ngân hàng.
