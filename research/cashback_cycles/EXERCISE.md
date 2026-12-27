# Bài tự học P06 · Từ hóa đơn một đồng đến quyết định nhiều kỳ

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Dùng quy tắc giả định D của [mô hình](METHODS.md). Làm phần đề trước khi mở lời giải. Có thể tính tay ba câu đầu, dùng Python chuẩn cho câu 4. Bài cuối đọc kết quả đã lưu, không cần tạo dữ liệu mới. Tất cả số tiền là đồng nguyên trừ khi đề quy định đơn vị khác.

## Đề thực hành

### 1. Biên làm tròn và điều kiện hưởng · 15 điểm

Một thẻ có tổng mua 1.010.000, tỷ lệ 100 điểm cơ bản, ngưỡng 1.000.000 và trần 15.000. Tính thưởng nếu hủy sớm lần lượt 9.999, 10.000, 10.001. Khi đổi sang luật phẳng 25 điểm cơ bản, trần 15.000, tính thưởng cho chi ròng 399, 400, 5.999.999 và 6.000.001. Mô tả cách kiểm lỗi làm tròn.

### 2. Dồn chi rồi hoàn muộn · 25 điểm

Kỳ 1 dùng luật có ngưỡng ở câu 1. Mỗi kỳ thẻ có 720.000 chi thông thường và hóa đơn 80.000 cố định. Khách định chuyển một giao dịch 140.000 từ ví khác sang thẻ và được mua sớm hóa đơn kỳ 2 nếu còn thiếu tối đa 9% ngưỡng, đủ tiền bù. Sau sao kê, giao dịch 140.000 bị hủy toàn bộ. Thu lại phần nguyên 80% chênh thưởng. Kỳ 2 không hứa ưu đãi.

Tính chi trước hủy, chi còn lại từng kỳ, số và giá trị tăng thêm của cả hai kỳ, thưởng chi ngay, đáng hưởng, thu hồi và lỗ sau quyết toán. Chi mở kỳ là 600/thẻ, phí giao dịch chuyển ban đầu là 120, phí điều chỉnh thưởng là 200. Biên thu bằng 1,8% giá trị chuyển ví còn lại. Nếu bỏ hẳn kỳ 2 khỏi sổ thì sai ở đâu?

### 3. Quỹ chung · 15 điểm

Quỹ thưởng 140 triệu cho 1.000 thẻ. Trần từng kỳ tính theo nghìn đồng mỗi thẻ. Xét ba lịch `[35,0,60,35]`, `[35,60,35,15]`, `[35,35,35,35]`. Lịch nào được phép nếu tiền thực trả hai kỳ đầu chỉ bằng 10% trần? Chứng minh bằng bất biến trên cây tín hiệu. Giảm tổng quỹ lịch thứ ba đi đúng một đồng thì sao? Phân biệt chi vận hành với tổng cam kết thưởng.

### 4. Tự dựng phép vét cạn hai kỳ · 30 điểm

Đơn vị quy ước. Trạng thái đầu $z$ mạnh hoặc yếu có xác suất bằng nhau, ký hiệu 0 hoặc 1. Sau kỳ đầu, tín hiệu $s$ trùng $z$ với xác suất $7/8$. Trạng thái kỳ sau $w$ trùng $z$ với xác suất $3/4$. Hai phép rút độc lập khi biết $z$. Ba hành động 0, 1, 2 có chi cam kết bằng chỉ số hành động. Lãi sau chi phí theo trạng thái là

| Trạng thái | 0 | 1 | 2 |
|---|---:|---:|---:|
| Mạnh | 0 | 7 | 12 |
| Yếu | 0 | −5 | −3 |

Dùng cùng bảng ở kỳ hai nhưng trừ thêm 3 khi kỳ đầu mạnh, đã chọn 2 và kỳ sau chọn khác 0. Điều chỉnh này đại diện hóa đơn đã dồn. Tổng quỹ bằng 3. Một chính sách là bộ $(a,b_0,b_1)$ với $a$ dùng ngay và $b_s$ dùng khi đã nhận $s$.

1. Đếm số chính sách và số chính sách khả thi. Tìm giá trị lớn nhất khi cố định từng $a$.
2. So với khi không nhận tín hiệu. Giải thích vì sao có thể có lợi ích ở một cây con mà giá trị tối ưu toàn bài không tăng.
3. Viết phép vét cạn dùng phân số. Đối chiếu với `test_exact_two_period_tree`. Khi thay quỹ từ 0 đến 4 cần kiểm cả trường hợp hòa.

### 5. Bảo vệ kết luận · 15 điểm

Từ gốc kho chạy các lệnh sau, hoặc đọc [bảng kết quả](README.md).

```powershell
$env:PYTHONUTF8 = $env:PYTHONDONTWRITEBYTECODE = "1"
$env:OPENBLAS_NUM_THREADS = $env:OMP_NUM_THREADS = $env:MKL_NUM_THREADS = "1"
.venv/Scripts/python.exe -m research.cashback_cycles.demo --seed 5107 --scenario reversal
.venv/Scripts/python.exe -m research.cashback_cycles.demo --seed 5109 --scenario shift
.venv/Scripts/python.exe -m pytest research/cashback_cycles/test_cycles.py -k "one_dong or moved_bill or all_caps or two_period_tree" -q -p no:cacheprovider
```

Giải thích một trường hợp báo trạng thái hoàn toàn đúng vẫn chọn sai kỳ. Chỉ ra một trường hợp lãi tạm dương trở thành lỗ. Đề xuất hai phép kiểm khi tăng số kỳ và cho phép tín hiệu xuất phát từ người nhận thưởng. Có nên triển khai chỉ dựa trên chênh trung bình ở mức gốc?

## Lời giải đối chiếu

**Câu 1.** Lấy chi ròng sau hủy rồi so ngưỡng, tính trên toàn bộ số ròng. Ba số ròng là 1.000.001, 1.000.000, 999.999, thưởng lần lượt **10.000, 10.000, 0**. Luật phẳng cho **0, 1, 14.999, 15.000**. Dùng phép chia nguyên `net * rate // 10000`, chặn trần và kiểm hai phía của mọi biên. Đầu vào tiền không nhận số thực hay giá trị logic.

**Câu 2.** Sau ý định chuyển, còn thiếu 60.000, nhỏ hơn 90.000 và hóa đơn 80.000 bù đủ. Tổng sao kê đầu là 1.020.000, trả 10.200. Sau hủy còn 880.000, mất ngưỡng nên đáng hưởng 0. Thu hồi 8.160, còn 2.040 không thu lại. Kỳ sau chỉ chi 720.000 dù không mở ưu đãi. Tổng 1.600.000 bằng hai kỳ nền. Không có thêm giao dịch hay giá trị nào sau hủy. Biên thu bằng 0, phí là $600+120+200=920$, lỗ **2.960**. Không trừ 2.040 lần thứ hai. Bỏ kỳ 2 sẽ thiếu khoản thu hồi, phí điều chỉnh và không thấy hóa đơn mua sớm đã giảm chi kỳ sau.

**Câu 3.** Ba tổng nghĩa vụ lần lượt là 130, 145 và 140 triệu. Chỉ lịch thứ hai vượt, thiếu 5 triệu. Ở mỗi nút, quỹ còn lại bằng quỹ gốc trừ toàn bộ trần đã hứa nhân số thẻ. Chỉ chọn hành động mới với nghĩa vụ không vượt phần còn lại. Suy ra quỹ không âm đến mọi lá và tổng chi gộp không thể vượt tổng nghĩa vụ. Lịch thứ ba phải bị bác nếu thiếu dù chỉ một đồng. Chi vận hành ghi ngoài quỹ thưởng và vẫn trừ vào lãi.

**Câu 4.** Có $3^3=27$ bộ. Điều kiện $a+\max(b_0,b_1)\le3$ cho $9+9+4=22$ bộ. Sau tín hiệu mạnh, xác suất kỳ sau mạnh là $(7/8)(3/4)+(1/8)(1/4)=11/16$. Sau tín hiệu yếu xác suất đó là $5/16$. Lãi kỳ hai của hành động 2 trước điều chỉnh lần lượt là $133/16$ và $27/16$. Hành động 1 cho $13/4$ và $-5/4$.

| $a$ | Lựa chọn sau tín hiệu mạnh, yếu | Lãi kỳ vọng cả hai kỳ |
|---|---|---:|
| 0 | 2, 2 | $9/2$ |
| 1 | 2, 2 | $11/2$ |
| 2 | 1, 0 | $77/16$ |

Khi $a=2$ chỉ còn quỹ 1. Kỳ sau chọn 1 cho lãi có điều kiện $13/4-3(7/8)=5/8$ hoặc $-5/4-3(1/8)=-13/8$. Do đó cây này có lợi khi nhận tín hiệu, tăng từ $9/2$ lên $9/2+(1/2)(5/8)=77/16$. Tuy nhiên lịch **(1,2,2)** vẫn tốt nhất cả khi không quan sát. Mỗi đường $(z,w,s)$ mang trọng số nguyên $(7\text{ nếu }s=z\text{, khác thì }1)(3\text{ nếu }w=z\text{, khác thì }1)$ trên mẫu số 64. Cộng theo đường trước khi lấy cực đại trên các cây. Nếu cực đại riêng cho từng đường thì vô tình dùng thông tin tương lai.

**Câu 5.** Ở 5107 đảo pha, thông tin mô tả kỳ vừa đóng, trạng thái kế tiếp đổi hướng. Ứng viên bỏ hai kỳ mạnh, lỗ 9.821.577. Ở 5109 làn sóng hoàn đơn, lãi tạm 12.149 trở thành lỗ 763.965 sau khi đối chiếu. Khi tăng số kỳ, kiểm sai số gom niềm tin bằng cây nhỏ giải chính xác và kiểm nghĩa vụ trên mọi nhánh, kể cả mốc thu hồi cuối. Nếu tín hiệu phụ thuộc việc có mở, thử luật luôn tắt và điều kiện thiếu quan sát, thay xác suất tín hiệu bằng xác suất có điều kiện theo hành động. Khoảng mô tả của hiệu chính chứa 0, mô hình có tình huống thua và chưa có dữ liệu thực nghiệm.

**Cách tự chấm.** Đạt từ 80/100 và không vi phạm điều kiện cứng. Bác lời giải nếu dùng tương lai để chọn, hứa quá quỹ, tính dồn thành tăng thu hoặc bỏ quyết toán muộn. Với từng câu, dành nửa số điểm cho kết quả, nửa còn lại cho giải thích và kiểm biên. Mã kiểm tham khảo trong [test_cycles.py](test_cycles.py).

