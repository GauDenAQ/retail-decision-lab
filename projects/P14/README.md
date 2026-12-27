# Mở điểm phục vụ ở đâu để khách vùng xa vẫn có chỗ?

```powershell
python extended.py run P14 --profile small --seed 42
python -m pytest projects/P14 -q
```

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**[Tự phản biện · Bốn ghế cho bốn người có chắc đủ?](../../training/defense/questions.md#p14)**

## Kiến thức cần biết

Trước một ngày phục vụ, nhóm vận hành chọn đúng số điểm được duyệt và quyết định đặt trước chỗ cho ai. Có thể để khách chưa có chỗ. Không vượt số suất của bất cứ điểm nào, quãng đường một chiều không vượt giới hạn và ít nhất một tỷ lệ đã chốt của khách vùng xa phải có chỗ. Mục tiêu kế hoạch là bố trí nhiều chỗ nhất, rồi rút ngắn tổng đường đi. Khi chấm, đo số khách có nhu cầu được phục vụ trong ngày. So với ưu tiên nơi đông khách và ưu tiên phủ nhiều khách khác nhau.

Ví dụ trên một đường thẳng, ba khách và ba điểm có cùng tọa độ 0, 1 và 20 mét. Mỗi điểm có hai chỗ, bán kính 1 mét. Chọn hai điểm đông nhất ở 0 và 1 sẽ chỉ bố trí được hai khách dù còn chỗ. Mở ở 0 và 20 phục vụ được cả ba với tổng đường đi 1 mét. Nếu khách ở 20 thuộc nhóm vùng xa duy nhất và phải bố trí 50% nhóm này, cả đối chứng cũng phải dành một điểm ở 20.

## Đề bài giao cho kỹ sư

Bản đồ đường vuông góc tổng hợp, đơn vị mét. Hai bảng `people` và `sites` có mã riêng liên tiếp từ 0 và tọa độ nguyên `x, y`. Khách có cờ vùng xa `remote` và xác suất xuất hiện giả định `prob`. Điểm có công suất nguyên `capacity`. Bản đồ mẫu có tám điểm, bốn cụm dân cư, trong đó một cụm tách biệt. Dân số phân theo vùng trong thế giới chung. Xác suất tới giảm theo mức dùng dịch vụ số và tăng nhẹ theo hoạt động. Không dùng mã khách để dự báo.

Với $n$ khách, $m$ điểm, $p=\min(m,\text{open_count})$, $D$ là bán kính, đặt $d_{ij}=|x_i-x_j|+|y_i-y_j|$. Biến nhị phân $y_j$ chỉ điểm mở và $a_{ij}$ chỉ lượt đặt. Giữ $\sum_j y_j=p$, $\sum_j a_{ij}\le1$ và $\sum_i a_{ij}\le c_j y_j$. Loại mọi cạnh dài hơn $D$. Với tập khách xa $R$, bắt buộc $\sum_{i\in R,j}a_{ij}\ge\lceil|R|q/100\rceil$ khi tỷ lệ là $q$ phần trăm. Tối đa hóa

$$\sum_{ij}a_{ij} - \frac{\sum_{ij}d_{ij}a_{ij}}{nD+1}.$$

Tổng đường không vượt $nD$ nên một chỗ tăng thêm luôn quan trọng hơn mọi tiết kiệm đường đi. Chọn tập điểm theo thứ tự mã tăng nếu hòa. Các cách xếp khách cùng điểm và cùng giá trị đều hợp lệ. Nộp `opened`, `rows` chứa cặp `id, site`, `metres`, `objective`, trạng thái và cận nếu có. Nếu không thể đạt mức tiếp cận như khi đặt 0 điểm và có khách xa cần chỗ, báo `INFEASIBLE`, không tự nới và không tính KPI.

## Bài giải tham khảo

[Chọn điểm và ghép chỗ](model.py) · [Tính lại từ JSON](audit.py) · [Đối chiếu vét cạn](test_p14.py)

Duyệt từng tập gồm $p$ điểm. Thay mỗi điểm bằng các cột đại diện chỗ trống. Ghép mỗi khách vào một cột có khoảng cách hợp lệ hoặc một cột giả giá $nD+1$ dành cho người chưa có chỗ. Chỉ có $|R|-\lceil|R|q/100\rceil$ cột giả cho khách xa. Khách thường có thêm $n-|R|$ cột. Mọi phân công hợp lệ đều biểu diễn được bằng một phép ghép, và chiều ngược lại cũng đúng. Bài toán phân công chi phí nhỏ nhất cho đúng mục tiêu. Trong từng tập đã chọn, cả ba cách dùng cùng phép ghép.

- `baseline` xếp theo tổng mật độ, một khách có thể được đếm ở nhiều điểm. `unique` chỉ đếm một lần trong hợp các vùng phủ. Hai cách lấy tập khả thi xếp đầu.
- `solve` xét mọi tập còn có thể cải thiện. Số chỗ không quá số khách trong vùng phủ và tổng công suất. Khi chỉ có thể hòa số chỗ, cộng các khoảng cách gần nhất nhỏ nhất để có cận dưới tổng đường. Cận không cải thiện thì bỏ tập này. Ràng buộc cứng vẫn giữ nguyên.
- Với $s$ cột gồm cả chỗ giả, mỗi phép ghép dùng bộ nhớ $O(ns)$ và thời gian đến $O(n^2s)$ khi $s\ge n$. Có tối đa $\binom{m}{p}$ tập. Giới hạn cho bản học là 12 điểm, 1.000 người và tối đa 8 điểm mở. Cỡ thử lần lượt 3, 30, 80, 180 và 420 người. Không đặt bộ đếm thời gian hoặc dùng phương án thay thế. Chứng nhận tối ưu chỉ áp dụng cho kế hoạch đặt chỗ.

Người có nhu cầu khi biến ngẫu nhiên ẩn nhỏ hơn `prob`. Tất cả phương án dùng chung biến đó. Suất bỏ trống không được bán lại. Bộ chấm báo khách có nhu cầu không được phục vụ, khách chưa đặt, người vắng mặt, công suất, số khách xa, tổng và trung bình kilômét người thực sự tới. Tỷ lệ chỗ vùng xa đo trước ngày phục vụ. Tỷ lệ tới thật có thể khác. Khi sửa `capacity_pct` phải sinh lại công suất, nếu dùng lại dữ liệu cũ trình kiểm từ chối.

### Kết quả phát triển

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Cỡ chuẩn 180 người, hạt 42, mở ba điểm công suất 44 mỗi điểm, bán kính 3.500 m. Có 133 người thực sự cần dịch vụ trong ngày.

| Cách chọn | Điểm mở | Chỗ đặt | Khách phục vụ | Khách bị bỏ sót | km mỗi khách tới |
|---|---|---:|---:|---:|---:|
| Mật độ | 1, 3, 6 | 129 | 93 | 40 | 1,759 |
| Hợp vùng phủ | 1, 4, 6 | 129 | 98 | 35 | 1,643 |
| Phủ tối đa | 0, 4, 7 | 129 | 101 | 32 | 1,628 |

Năm hạt 42–46 cho chênh so với mật độ lần lượt +8, +3, 0, +7, +2 khách, trung bình +4, độ lệch chuẩn mẫu 3,39. Hạt 110 ở cỡ 80 là phản ví dụ tìm riêng trong dải 100–119. Phủ tối đa giảm đường đặt trước từ 102,253 xuống 93,975 km với cùng 59 chỗ nhưng chỉ phục vụ 50 khách so với 52.

Khi bỏ ngưỡng vùng xa ở hạt 42 cỡ chuẩn, phương án chọn 132 chỗ nhưng không có chỗ cho 41 khách xa. Tăng ngưỡng từ 50% lên 100% không đổi kết quả vì cả 41 người đã có chỗ. Nếu giảm `capacity_pct` từ 24 xuống 12, chỉ còn 66 suất và 53 khách thực sự được phục vụ.

Trên cùng hạt 42 cỡ chuẩn, lệnh giải đầu trong tiến trình sau hai đối chứng mất khoảng 10,4 ms. Trung vị chín lượt giải xen kẽ một luồng với `_choose(data, {}, "exact", prune=False)` và `prune=True` giảm từ 17,85 xuống 10,34 ms. Số tập phải ghép giảm từ 56 xuống 22. Không đổi điểm mở hoặc phân công. Phép đo chỉ gồm thời gian chọn điểm và ghép chỗ.

## Thí nghiệm tự làm

Cho một tuyến đường tạm đóng làm thay đổi đường ngắn nhất. Thay mô hình khoảng cách và kiểm tra độc lập. Chạy `python -m pytest projects/P14 -q`. 30 điểm cho đường đi và ngưỡng vừa chạm, 30 điểm đối chiếu nghiệm nhỏ, 20 điểm bảo toàn công suất và mức phục vụ vùng xa, 20 điểm đo khách mất dịch vụ. Không đạt nếu âm thầm bỏ khách vùng xa khỏi mẫu số.

## Thực tế triển khai

Đây là giả định nghiệp vụ mức D. Chưa xác nhận chi phí mở điểm, mạng đường, nhu cầu theo ngày, điều kiện đi lại hoặc quyền dùng vị trí. Trước khi dùng cần dữ liệu vùng đã tổng hợp, thời gian di chuyển thật, công suất theo ca và tiêu chí phục vụ tối thiểu được phê duyệt. Chạy lại theo ngày, giám sát theo vùng và kiểm tra khi một điểm đóng. Dừng đề xuất nếu thiếu dữ liệu hoặc vi phạm mức tiếp cận, trả quyết định về người phụ trách và đối chiếu lịch cũ.
