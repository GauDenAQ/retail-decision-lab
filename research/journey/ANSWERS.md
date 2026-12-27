# Đối chiếu bài thực hành

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

1. Tự qua sớm có xác suất 0,4 × 0,525 = 0,21. Chưa qua sớm là 0,79. Trong nhóm này 0,19/0,79 ≈ 0,2405 tự đi tiếp. Mức tăng khi được giúp lúc đó là 0,5 × 0,60/0,79. Trước khi biết còn dở và còn quyền, giá trị chỗ đặt là 0,92 × 0,79 × 0,5 × 0,60/0,79 = 0,276 lượt. Bốc U mới trên toàn [0,1] rồi dùng 0,4 sẽ quên thông tin người này chưa qua ở mốc trước.
2. Mức tăng sớm lần lượt là 0,15, 0,24, 0,18. Chỗ đặt muộn có giá trị 0,276, 0,1104, 0,1656. Hai cực đại ở hai người khác nhau nên đạt được tổng cận trên 0,516 bằng cách chọn người 1 rồi 0, đánh số từ 0. Tại mỗi hồ sơ chỉ lấy một phương án từ hàng quy hoạch động trước. Hai tin ngày đầu cần 6 phút vượt 3 phút dù tổng hai ngày cho phép 6.
3. Chỉ người 1 tự hoàn tất. Hỗ trợ người 1 sớm không tăng thêm lượt. Tin cho người 0 muộn nâng ngưỡng lên 0,70 nên có thêm một lượt. Trong 13 lịch, duy nhất chọn 2 rồi 0 tăng hai lượt. Lệnh `python -B -m research.journey.cli tiny` liệt kê đủ, mỗi dòng là người ngày đầu, người ngày hai và số tăng thêm. null trong hai cột đầu là không hỗ trợ.
4. Chạy trong môi trường dự án ở gốc.

~~~python
import lab
from copy import deepcopy
from research.journey.api import run, audit

a = run(6101, "base")
b = run(6101, "late_harm")
print(a["disclaimer"])
assert not audit(a)
for method, d in a["decisions"].items():
    for field in ("now", "reserved", "observed", "later"):
        assert d[field] == b["decisions"][method][field]
bad = deepcopy(a)
bad["decisions"]["candidate"]["later"][0][1] += 1
assert audit(bad)
bad = deepcopy(a)
bad["methods"]["rolling"]["cost_kvnd"] += 1
assert audit(bad)
~~~

Với late_harm, bất lợi chỉ xảy ra sau quyết định muộn. Không được đổi cả hai lịch. Với fast, tốc độ tự đi tiếp thay đổi trước giờ 24, nên lịch đầu giống nhau nhưng lịch sau có thể khác. Xem thêm kiểm thay đồng thời toàn bộ số đều và quyền trong [bộ thử](test_journey_protocol.py).

5. Trung bình trên base, candidate hơn FIFO 3,47 lượt, hơn rolling 0,09 lượt và hơn booked 0,53 lượt. Chỉ hiệu cuối tách riêng quyền lập lại lịch do có cùng quyết định đầu ngày. Khoảng chính chứa 0. Ở late_harm, lập lại lịch chênh −0,21 so giữ đặt trước và có lô tăng ròng âm. Dừng nếu sai quyền hoặc có tín hiệu gây hại vượt tiêu chí đã chốt, giữ kênh hỗ trợ theo yêu cầu. Không kết luận doanh thu hoặc nhân quả cá nhân từ thế giới mô phỏng.
