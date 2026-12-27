# Bài tự học · Tiết kiệm chi phí hay bỏ sót cầu?

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Đọc [quy tắc](README.md) rồi giải trên giấy trước khi mở mục đối chiếu. Chỉ dùng máy hư cấu và hạt phát triển.

## Đề

1. **Sổ tồn, 20 điểm.** Máy bắt đầu có 3 bó, đích nạp hai ngày đầu lần lượt 2 và 3. Cầu lần lượt 1 và 4. Không nạp và không có cầu về sau. Mục tiêu cuối là 2. Tính chi phí, lượng nạp, tỷ lệ phục vụ và số máy-ngày cạn. Đổi số 4 thành 3. Bộ lập lịch có thể phân biệt hai tình huống không?
2. **Ước lượng, 20 điểm.** Một ô có mức dự báo, lượng có sẵn và lượng phục vụ cùng bằng 1. Dùng $h=1/2$. Chứng minh hệ số kiểm duyệt lớn hơn 1. Nếu sổ chỉ có các ô không có bó nào để rút thì sao?
3. **Vét cạn, 20 điểm.** Một ngày cuối, hai máy cùng trống, sức chứa 4, mục tiêu cuối 0, được tối đa một chuyến. Ba khả năng đồng xác suất cho cặp cầu là $(3,0),(4,2),(4,4)$. Liệt kê cả 9 phương án, tính tổng chi phí qua ba trường hợp. So sánh với `test_single_day_exhaustive`.
4. **Phản ví dụ, 25 điểm.** Chỉ một máy, 42 ngày lịch sử đều có 4 bó cầu. Dự báo điểm mỗi ngày 4, tồn đầu 0, sức chứa 12, tối đa 7 lượt, mục tiêu cuối 4. Cầu thực hiện là bốn số 0, ba số 6 rồi bảy số 4. Tính tay chi phí hai lịch đích 12 vào các ngày $(0,3,6,9,12)$ và $(0,3,7,9,12)$. Xác định quyết định gây thua, thông tin còn thiếu tại mốc đó và kiểm lại bằng mã dưới đây.
5. **Bảo vệ, 15 điểm.** Giữ nguyên kế hoạch và thêm một khoản cho mỗi lần lập lại lịch. Bao nhiêu thì lợi thế trung bình so với `reference` biến mất ở mức gốc và theo cách gộp ba kịch bản? Tại sao không dùng 90 quan sát độc lập? Tại sao đổi lịch cùng toàn bộ điểm và nhật ký có thể qua một bộ kiểm chỉ cộng tiền?

Để tự kiểm mục 4 từ gốc kho, chạy đoạn sau bằng Python của dự án.

```python
import lab
import numpy as np
from projects.P13 import model
from pilots.refill import engine, policy
from pilots.refill.spec import DISCLAIMER

data = model.from_forecast([[4]*14], [0], [12], 7, terminal=[4])
data.update(source="simulation", history=[[4]*42], cutoff=-1, first_day=-42)
forecast, locked = policy.initial(data)
hidden = np.array([[0]*4 + [6]*3 + [4]*7])
out = engine.evaluate(data, forecast, locked, hidden)
print(DISCLAIMER)
for key in ("reference", "candidate"):
    print(key, out["decisions"][key], out["methods"][key]["score"])
```

Đây là ca kiểm tay sau phát triển dùng trực tiếp môi trường nhỏ. API chính thức luôn có 180 máy.

## Đối chiếu

1. Tồn cuối hai ngày lần lượt là 2 và 0. Chỉ nạp 1 bó, vẫn trả hai chuyến. Chi phí 88, tỷ lệ 4/5, cạn 13 máy-ngày, thiếu thực 1 máy-ngày. Cầu 3 thay 4 cho cùng quan sát. Chi phí lúc đó giảm 12, tỷ lệ thành 1.
2. Đuôi Poisson cho xác suất $1-e^{-r}$. Đạo hàm nhân $r$ bằng $(1-r)/2+r/(e^r-1)$. Ở 1 biểu thức dương, ở 2 âm, giảm nghiêm ngặt. Với mọi $A=0$, chỉ còn hạng phạt nên chọn 1. Không thể kết luận cầu đã ổn định.
3. Với mỗi đích $y>0$, cộng 75 phí cho ba trường hợp, rồi tính tiền tồn và thiếu từng máy. Chi phí dưới đây là **tổng** qua ba đường.

| Đích máy thứ nhất | Đích máy thứ hai | Tổng chi phí |
|---:|---:|---:|
| 0 | 0 | 204 |
| 1 | 0 | 243 |
| 2 | 0 | 207 |
| 3 | 0 | 171 |
| 4 | 0 | 148 |
| 0 | 1 | 256 |
| 0 | 2 | 233 |
| 0 | 3 | 223 |
| 0 | 4 | 213 |

4. Lịch cố định nạp ngày 6, còn 6 sau khi phục vụ. Ngày 7 còn 2, ngày 8 thiếu 2. Lịch cập nhật thấy bốn ngày đầu không có cầu nên chọn hệ số 0,2 ở ngày 4. Còn 12 bó, đủ cho ngày 4 và 5 nhưng hết vào ngày 6. Chỉ đến ngày 7 mới được lập lại. Cả hai lịch có năm chuyến, gồm chuyến rỗng ngày 3, cùng đạt tồn cuối 4. Lịch cố định tốn $125+86+24=235$. Lịch cập nhật tốn $125+90+72=287$, thua 52.
5. Ba lần lập lại cho mức hòa vốn $2580{,}133/3\approx860{,}04$ và $9297{,}678/3\approx3099{,}23$ nghìn đồng mỗi lần. Đây là ngưỡng tính lại sổ, chưa tính chuyện thay lịch khi biết phí. Mỗi hạt tạo chung thế giới và một phần cú sốc, nên ghép ba tình huống trước khi ước lượng bất định. Sổ khớp chỉ chứng minh điểm phù hợp với lịch. Cần kiểm cả tên phương pháp, cam kết, quan sát theo thời gian và thử thay tương lai. Mã băm công khai không xác thực danh tính người tạo.

## Mở rộng để thảo luận

- Nếu số máy tăng gấp mười và quỹ lượt tăng cùng tỷ lệ, vì sao phần phân bổ quỹ có thể tăng bậc hai? Đề xuất chia khối tính chi phí từng máy, giữ phép phân bổ toàn cục. Chứng minh việc chia khối không làm đổi thứ tự xử lý khi hòa.
- Nếu chỉ biết số rút và không biết tồn, hãy dựng hai thế giới tạo ra cùng số rút nhưng có cầu khác nhau. Giải thích vì sao ghi thêm số bó khả dụng quan trọng hơn tăng số đường mô phỏng.
- Nếu buộc không giảm phục vụ so với lịch cố định, có thể chọn lịch dựa vào tỷ lệ phục vụ thực sau kỳ không? Đề xuất một ràng buộc theo tập đường dự báo trước khi chấm và nêu cách đo sai lệch ngoài mẫu.

