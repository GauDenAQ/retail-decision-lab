# Điều phối lại một chiến dịch đã có lịch dự kiến

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Đã chọn gói, ưu đãi tái tục hoặc việc rà soát và dự kiến ai sẽ thực hiện từng cuộc gọi. Nếu nhân sự thay đổi, ngân sách bị cắt hoặc khách rút đồng ý **trước khi thực hiện**, có thể giữ bao nhiêu giá trị mà không làm xáo trộn quá nhiều việc đã lên lịch? Không có kết nối gửi việc, tiếp thị hoặc phê duyệt thực. Không mô phỏng lại một hành động đã thực hiện.

## Dữ liệu chuyển cho bộ lập lịch

Hàm `dispatch.optimizer.solve(problem)` nhận một dict chuẩn JSON, chỉ có các trường sau. Mọi trường số là int Python chính xác, không dùng bool thay số. Mọi mã khách, nhân viên và đề xuất đánh từ 0. Các đơn vị tiền là **đồng** trên cùng kỳ 30 ngày. Mọi danh sách là list.

```json
{
  "n": 2,
  "budget": 5000,
  "capacity": [1, 1, 0],
  "staff": [{"region":0,"skills":[0,1,2],"minutes":60}],
  "offers": [
    {"client":0,"product":0,"region":0,"channel":0,"minutes":12,"gain":4800,"reserve":3000},
    {"client":0,"product":0,"region":0,"channel":1,"minutes":0,"gain":3100,"reserve":700},
    {"client":1,"product":2,"region":0,"channel":0,"minutes":20,"gain":5000,"reserve":3000}
  ],
  "prior": [[0,0]],
  "blocked": [],
  "penalties": [600,200,50]
}
```

- `n` từ 1 đến 10000. `budget` từ 0 đến 10¹¹. `capacity` ba hạn ngạch từ 0 đến n cho gọi, tin nhắn, ứng dụng. Tối đa 120 người, mỗi người có vùng 0–3, tập kỹ năng tăng nghiêm ngặt là tập con khác rỗng của 0, 1, 2 và 0–60 phút khả dụng trong kỳ. Nhân viên vắng giữ nguyên chỉ số, còn 0 phút.
- Tối đa 9n đề xuất. Mỗi bộ (client, product, channel) xuất hiện một lần tối đa. Mọi đề xuất cho cùng khách có cùng vùng. Sản phẩm 0, 1, 2 tương ứng P02, P03, P04. P04 chỉ là **rà soát** qua kênh 0. Gọi cần 12, 16, 20 phút tùy sản phẩm, hai kênh kia cần 0 phút. Giá trị ròng `gain` từ −10⁹ đến 10⁹, có thể không dương. Khoản giữ chỗ `reserve` từ 0 đến 10⁹. Chi phí đã trừ trong gain. Tuyệt đối không trừ reserve lần thứ hai.
- `prior` là lịch cũ, mỗi cặp [chỉ số đề xuất, chỉ số nhân viên hoặc null] tăng nghiêm ngặt theo chỉ số đề xuất, mỗi khách tối đa một cặp. Lịch cũ cần đúng vùng, kỹ năng và quy tắc kênh. Nó có thể vi phạm giới hạn mới về phút, ngân sách, số lượt hoặc chứa khách vừa rút đồng ý. Dữ liệu đầu kỳ đã lọc quyền liên hệ, thời hạn và tần suất qua luồng P02–04. `blocked` là danh sách chỉ số khách tăng nghiêm ngặt vừa mất quyền liên hệ hoặc bị loại khi xem xét. Không được phép chọn dù từng có trong prior.

## Tối ưu và đầu ra

Chọn lịch `rows` cùng cấu trúc và thứ tự như prior. Một khách tối đa một đề xuất, mỗi cuộc gọi phải gán đúng một nhân viên đủ kỹ năng cùng vùng, các kênh khác bắt buộc null. Không vượt số phút từng người, lượt từng kênh và tổng khoản giữ chỗ. Không chọn khách bị chặn. Luôn cho phép lịch rỗng.

Tối đa hóa `score = sum(gain) − sum(penalty)`. Ba số trong `penalties` là số nguyên trong 0–10⁶. Với từng khách **đã có** trong prior và **không nằm trong blocked**, chỉ trừ một khoản theo sự kiện đầu tiên đúng trong ba trường hợp sau.

1. Bỏ hẳn khách khỏi lịch, trừ penalties[0].
2. Phục vụ khách theo đề xuất khác, trừ penalties[1].
3. Giữ nguyên đề xuất nhưng đổi người, trừ penalties[2].

Không trừ tiền cho khách mới, khách bị chặn và khách giữ nguyên cả đề xuất lẫn người. Ví dụ trên chọn [[1,null],[2,0]], điểm 7900. Đổi kênh đã trừ 200. Lịch trống −600.

`solve` trả dict đúng 6 trường. `rows` như trên, `score` điểm int, `ceiling` cận trên nguyên hợp lệ kể cả khi dừng sớm, `status` là `BOUND_MET` khi điểm bằng cận hoặc `FEASIBLE` khi còn khoảng cách, `strategy` nhãn kỹ thuật ASCII [a-z0-9_]{1,48} và `proof` dict JSON phục vụ tính lại cận. Không tin trạng thái do thư viện tối ưu tự báo. Không nhận nhãn tương lai, không ghi tệp hoặc thay đổi problem trong bộ giải. Bộ kiểm sẽ từ chối dữ liệu sai bằng ValueError.

### Chứng nhận cận trên

`proof` chỉ có các trường `budget` (số nguyên), `capacity` (list 3 số nguyên) và `staff` (list một số nguyên cho mỗi nhân viên). Đây là giá tài nguyên không âm nhân với D = 1.000.000, mỗi số tối đa 10¹⁸. Không cần chứng minh giá đối ngẫu tối ưu. Có thể dùng giá 0, kể cả để dự phòng.

Đặt S₀ là điểm lịch rỗng. Với mỗi cặp hợp lệ (đề xuất j, người a hoặc null), r là điểm lịch chỉ chứa cặp đó trừ S₀. Loại cặp bị chặn, không đủ kỹ năng, sai vùng, vượt phút, kênh có hạn mức 0 hoặc riêng một đề xuất vượt ngân sách. Tính lãi giảm trừ theo giá bằng D nhân r trừ tổng tích giá với tài nguyên cặp đó dùng (khoản giữ chỗ, một lượt kênh và số phút nếu gọi). Lấy giá trị lớn nhất giữa 0 và các lãi giảm trừ của từng khách. Cộng các số lớn nhất đó với D nhân S₀ và tổng tích các giá với hạn mức tương ứng rồi chia D **lấy sàn** bằng số nguyên Python để ra ceiling. Cận đúng vì mỗi khách dùng tối đa một cặp, mọi giá đều không âm và điểm lịch là số nguyên. Không thay cận bằng cận MIP. Nếu bộ giải không chứng nhận bằng cận trên thì luôn ghi FEASIBLE kể cả khi đã khớp tối ưu trong kiểm nhỏ.
