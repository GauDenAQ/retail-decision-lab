# P07 • Ai có thể tiếp nhận từng hồ sơ trong ca làm việc?

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**[Tự phản biện · Gói thêm phút nào cho lãi cao nhất?](../../training/defense/questions.md#p07)**

Chạy `.\.venv\Scripts\python.exe lab.py run P07 --profile small --seed 42` tại thư mục gốc.

**[Bài tự chấm · Phân công dưới ràng buộc](../../training/labs/p07/README.md)**

## Kiến thức cần biết

Trưởng ca chốt phân công trước ca. Mỗi hồ sơ được giao trọn vẹn cho một người đủ kỹ năng tại địa bàn hoặc đưa vào hàng chờ. Tối đa hóa giá trị phục vụ dự báo sau chi phí đổi người, đơn vị nghìn đồng. Số phút khả dụng là ràng buộc cứng, hạn xử lý là chỉ số giám sát. So với chia đều theo số việc và ưu tiên giá trị mỗi phút trên cùng hồ sơ.

Ví dụ hai chuyên viên cùng vùng có 30 phút mỗi người. Người 0 có kỹ năng A lẫn B, người 1 chỉ có A. Việc A trị giá 90 và B trị giá 80 đều mất 30 phút. Giao A cho người 0 trước sẽ bỏ lại B. Đổi A sang người 1 và dành người 0 cho B thu 170. Một suất người đa năng có giá trị cơ hội lớn hơn khi kỹ năng B đang thiếu.

## Đề bài giao cho kỹ sư

Dữ liệu gồm danh sách hồ sơ và chuyên viên. Mã chuyên viên bằng vị trí trong danh sách, bắt đầu từ 0. Hồ sơ i có mã duy nhất, vùng, kỹ năng bắt buộc, số phút tᵢ dương, giá trị vᵢ, người phụ trách cũ nếu có và phí chuyển sᵢ. Chuyên viên j có danh sách kỹ năng, vùng, số phút khả dụng bⱼ. Địa bàn khác nhau không ghép được.

Gọi E là các cặp (i,j) khớp kỹ năng và vùng, tᵢ ≤ bⱼ. Đặt cᵢⱼ bằng sᵢ nếu có người cũ khác j, bằng 0 nếu không. Với mỗi cạnh dùng biến nhị phân xᵢⱼ. Tối đa hóa Σ (vᵢ − cᵢⱼ)xᵢⱼ, mỗi i có Σⱼ xᵢⱼ ≤ 1, mỗi j có Σᵢ tᵢ xᵢⱼ ≤ bⱼ. Không thưởng cho việc né hạn. Khi bⱼ không âm, việc cho tất cả chờ luôn khả thi. Khi nghiệp vụ đòi giải quyết hết, một hồ sơ không có cạnh đã đủ chứng minh vô nghiệm.

Nộp `rows` gồm các cặp `id, staff` được giao, `queue` liệt kê mã chờ, tổng giá trị và cận nếu có. Hồ sơ không được thất lạc hoặc xuất hiện ở cả hai nơi. Tính tỷ lệ quá hạn sau khi sắp việc theo hạn tăng dần trong từng ca.

## Bài giải tham khảo

[Điều phối](model.py) • [Kiểm định lại](audit.py) • [Kiểm thử](test_p07.py)


`from_jobs(jobs, staff)` nhận `jobs` gồm `id, region, skill, minutes, value` và ba trường tùy chọn `previous, switch, due`. Danh sách `staff` có `region, skills, minutes`. Cùng một người đã chuyển vùng vẫn có thể mang mã cũ, không tạo quyền tiếp nhận hồ sơ tại vùng mới. Kịch bản liên thông do P01 xác nhận người được tiếp thị, P07 chỉ xếp việc. Không cấp quyền liên hệ thông qua kết quả phân công.

* Chia đều chọn người đang ít hồ sơ nhất, hòa điểm thì ưu tiên giá trị cao, sau đó mã nhỏ. Tham lam chọn giá trị sau chuyển giao mỗi phút lớn nhất. Loại các cặp không tạo giá trị dương vì luôn có quyền để chờ.
* Đến 140 cạnh, dùng HiGHS giải mô hình nguyên 0–1. Khi số cạnh lớn, cho phép x liên tục trong [0,1] để lấy cận trên. Sắp cạnh theo x giảm dần, giá trị trên phút, giá trị, mã khách rồi mã người. Chỉ giao nếu đủ thời lượng và khách chưa được nhận. So với nghiệm tham lam, giữ phương án dự báo cao hơn. Không giao một phần công việc.
* Bộ giải nguyên nhận nghiệm tối ưu đầu tiên theo thứ tự cột ổn định nếu hòa. Mốc hai giây áp dụng cho HiGHS. Nếu hết thời gian khi chưa có nghiệm, dùng tham lam có kiểm tra công suất. Khi không có cận thì xuất null. Duyệt cạnh với chỉ mục vùng và kỹ năng tiết kiệm ô nhớ so với bảng khách × người. Bộ nhớ lưu đồ thị O(|E| + số người + số khách), khâu sắp xếp O(|E| log |E|). Bài nguyên có thể cần xét số nhánh tăng theo hàm mũ.
* Chấm trên giá trị đã nhân hệ số nhu cầu ẩn, chi phí chuyển giao giữ nguyên. Tải cao nhất bằng tỷ lệ phút đã giao trên công suất người đó. Hồ sơ được xếp theo hạn rồi mã, hoàn tất đúng phút đến hạn vẫn tính đúng giờ. Hàng chờ được tính là trễ sau khi kết thúc kỳ đánh giá của mô phỏng. Không có dòng đến giữa ca. Thời gian xử lý lại và ca cuốn chiếu thuộc P09.

Chạy thử n = 1.800 ở seed phát triển 473 cho kết quả minh họa dưới đây. Hàng chờ của cách làm tròn nhiều hơn tham lam ba khách, dù giá trị cao hơn. Nếu mục tiêu ưu tiên số hồ sơ, cần đổi hàm mục tiêu.

| Cách giao | Đã giao | Chờ | Đổi người | Quá hạn | Chấm ẩn (nghìn đồng) |
|---|---:|---:|---:|---:|---:|
| Chia đều | 1.379 | 421 | 689 | 478 | 87.095,75 |
| Tham lam | 1.445 | 355 | 460 | 414 | 102.957,61 |
| Làm tròn nghiệm liên tục | 1.442 | 358 | 314 | 414 | 105.394,76 |

Bảng tái tạo với `.\.venv\Scripts\python.exe lab.py run P07 --profile standard --seed 473`. Giá trị dự báo của phương án làm tròn kém cận trên khoảng 1,85% tính theo giá trị khả thi. Không suy ra mức sai số tương tự trên dữ liệu ngân hàng.

## Thí nghiệm tự làm

Chuyển thành tối đa số hồ sơ trước rồi mới tối đa giá trị với số hồ sơ đó. Cho người đa năng vắng mặt. Đo chênh lệch hàng chờ và đổi người trên cùng seed. Dùng `.\.venv\Scripts\python.exe -m pytest projects/P07 -q` rồi thêm ca phản ví dụ ở phần đầu. 40 điểm cho tính khả thi, 30 điểm đối chiếu vét cạn, 20 điểm cho hai tiêu chí và 10 điểm giải thích. Không đạt nếu mất hồ sơ, ghép sai kỹ năng, sai vùng hoặc quá tải.

## Thực tế triển khai

Cần đối chiếu lịch nghỉ, thời lượng theo loại việc, chứng nhận kỹ năng còn hiệu lực, địa bàn, cam kết phục vụ và quyền truy cập hồ sơ. Thử trên các ca lịch sử, chưa thay phân công đang dùng. So riêng ca thiếu chuyên viên và ca có việc gấp. Theo dõi tỷ lệ trễ, công bằng chia tải và số lần đổi người. Khi lịch hay kỹ năng chưa cập nhật, chuyển trưởng ca duyệt hàng chờ và phục hồi phương án cũ sau khi kiểm lại công suất.
