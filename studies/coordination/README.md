# P01 + P07 · Lập lịch ngay khi chọn kênh

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Mỗi cuộc gọi cần một người đủ kỹ năng, có mặt đúng vùng và còn đủ phút để phục vụ. Nếu chỉ phát hiện thiếu người sau bước lựa chọn, lịch phải bỏ bớt cuộc gọi. Cách mới tính cả quyết định liên hệ lẫn năng lực phục vụ trong một lần lập kế hoạch.

```sh
python studio.py run coordination --seed 3701 --scenario shift
python -m pytest studies/coordination -q
python -m studies.coordination.compare
```

## Mô hình

Chỉ giải trên những đề xuất được phép của [luồng gốc](../../docs/INTEGRATION.md). Mỗi khách nhận tối đa một hành động. Quyền liên hệ, giới hạn tần suất, thời hạn, ngân sách dự phòng và công suất kênh đều giữ nguyên. P04 chỉ tạo việc xem xét. Không cộng thêm mục tiêu riêng của P07. Không chứng minh tối ưu cho quyết định tạo sản phẩm thượng nguồn.

Biến nhị phân xⱼ cho biết có chọn đề xuất j với giá trị dự báo vⱼ và chi phí dự phòng bⱼ. Mỗi người có 60 phút. Ba nhóm dịch vụ tiêu tốn lần lượt 12, 16 và 20 phút. Ví dụ mẫu (2, 1, 1) vừa đủ 60 phút. Tại vùng r, gộp thành nhóm g những người có cùng kỹ năng và số phút. Mỗi mẫu p trong nhóm g có số lượt pₖ cho kỹ năng k. Kiểu không hỗ trợ phải có pₖ bằng 0.

Chọn số người nguyên không âm zᵍₚ cho từng mẫu. Cực đại hóa Σ vⱼ xⱼ với các giới hạn sau.

- Σ xⱼ theo khách ≤ 1. Σ bⱼ xⱼ ≤ B. Σ xⱼ theo kênh c ≤ C(c).
- Σₚ zᵍₚ không vượt số người trong nhóm g.
- Σ xⱼ của các cuộc gọi tại (r,k) không vượt Σ pₖ zᵍₚ trên các mẫu và nhóm thuộc vùng r.

**Vì sao phép gộp đúng?** Mỗi lịch chi tiết tạo ra một mẫu cho từng người. Có thể bổ sung các lượt trống cho đến khi không chứa thêm được bất cứ việc nào và chỉ giữ các mẫu tối đại. Chiều ngược lại, cấp cho mỗi người trong nhóm một mẫu đã chọn rồi lấy bất kỳ ô trống đúng vùng và kỹ năng cho mỗi cuộc gọi. Các bất đẳng thức trên bảo đảm đủ ô. Hai cách có cùng giá trị vì trong thí nghiệm này giá trị không phụ thuộc vào mã nhân viên. Nếu tính phí đổi người, có hạn riêng theo phút hoặc không thể hoán đổi người cùng nhóm thì phải đổi mô hình.

## Kiểm tra cận độc lập

Gọi λ, μ(c) và ηᵣₖ là các giá không âm cho vốn, kênh và ô phục vụ. Với mỗi đề xuất tính wⱼ = vⱼ − λbⱼ − μ(c) − ηᵣₖ, bỏ hạng cuối cho kênh không cần chuyên viên. Đặt aᵢ bằng giá trị lớn nhất giữa 0 và các w của khách i.

Một cận trên của thu ròng **dự báo** là U = λB + Σ μ(c)C(c) + Σ aᵢ + Σₛ maxₚ Σₖ ηᵣₖpₖ. Mỗi người s chọn mẫu p phù hợp. Bất đẳng thức suy ra bằng cách tách giá liên hệ, phí tài nguyên và dùng lần lượt bốn giới hạn ở trên. Tính giá bằng thư giãn tuyến tính. [Bộ kiểm](audit.py) tính lại phần của từng người bằng quy hoạch động theo phút, độc lập với cách liệt kê mẫu. Cận vẫn đúng với mọi giá không âm. Khoảng từ giá trị đã đạt đến U khác khoảng cách nội bộ của bộ giải nguyên.

**Loại lựa chọn không thể cải thiện.** Nếu đã có lịch giá trị L, đề xuất j của i làm mất ít nhất aᵢ − wⱼ so với cận U. Khi số này lớn hơn U − L thì mọi lịch dùng j đều thua lịch đang có. Tương tự nếu aᵢ lớn hơn U − L thì bỏ qua khách cũng không thể tốt hơn. Đầu tiên thử một bài hẹp với ngưỡng 0,025 nghìn đồng. Nếu kết quả chưa đủ chứng nhận phạm vi này, phải mở lại tất cả lựa chọn còn có thể thắng theo U − L, có phần dư 10⁻⁶ để xử lý số thực. Giới hạn 5 giây từng lần gọi bộ giải. Không suy từ một bài con vô nghiệm rằng toàn bài vô nghiệm. Luôn có lịch rỗng. Bộ giải giữ lại chính sách cũ nếu có thu ròng dự báo cao hơn.

Độ lớn mô hình gồm một biến mỗi đề xuất có ích và một biến mỗi mẫu trên mỗi nhóm. Với K dịch vụ, số tổ hợp cần thử cho một người bị chặn bởi tích các (1 + ⌊T/tₖ⌋). Việc liệt kê hợp lý khi K nhỏ. Quy hoạch nguyên vẫn có thể tốn thời gian theo cấp số mũ. Bộ kiểm cận cho một người chỉ cần O(KT) phép tính và O(T) bộ nhớ.

## Đo trên tập phát triển

[Bảng đo từng lần](timings.csv) và [cấu hình](metadata.json) gồm 10 hạt 3701–3710, ba mức nhân sự và ba kiểu giải. Đảo thứ tự chạy theo tính chẵn lẻ của hạt để giảm ảnh hưởng thứ tự. Cả ba kiểu đạt cùng mục tiêu dự báo ở 30 cấu hình. Trung vị thời gian giải toàn bộ là 0,708 giây. Sàng với ngưỡng 0,18 còn 0,452 giây. Ngưỡng 0,025 còn 0,392 giây, giảm 44,7% so với trung vị toàn bộ. Đây là phép đo trên một máy Windows, một luồng được yêu cầu, bộ nhớ đỉnh cả tiến trình 101,54 MiB. Thời gian chưa tính khâu tạo dữ liệu và kiểm toán.

| Chuyên viên | Chênh dự báo bình quân | Chênh thực hiện bình quân | Thắng / hòa / thua thực hiện |
|---:|---:|---:|---:|
| 40 | +3,09 | −1,81 | 6 / 0 / 4 |
| 12 | +3,09 | −1,81 | 6 / 0 / 4 |
| 4 | +7,20 | +5,57 | 6 / 0 / 4 |

Chênh lệch tính bằng nghìn đồng mỗi danh sách, so với đối chứng chính, cùng hạt ở cả ba mức nên chỉ có 10 cụm dữ liệu. Ở hạt 3701 với 40 chuyên viên, tối ưu tăng dự báo từ 1.616,90 lên 1.642,33 song thực hiện giảm từ 1.338,64 xuống 1.309,62. Cận tối ưu chỉ nói về mục tiêu dự báo. Sai lệch do mô hình phản hồi có thể lớn hơn phần tối ưu thu thêm. Các ràng buộc vùng, kỹ năng, độ dài cố định và kịch bản thiếu người đều là giả định.

## Bài tự làm

Hai người, mỗi người có 20 phút, ba cuộc gọi 12 phút cùng vùng và cùng kỹ năng. Mỗi cuộc có giá trị 10, 9 hoặc 8 và phí bằng 0. Vì sao cấp tổng 40 phút có thể hứa quá nhiều? Thêm lựa chọn nhắn tin giá trị 6 cho khách thứ ba, không tốn phút. Viết một bộ kiểm cho cả hai tình huống trước khi mở lời giải.

<details><summary>Đối chiếu và thang 10 điểm</summary>

Mỗi người chỉ phục vụ được một cuộc, dù 36 nhỏ hơn 40. Gọi hai khách đầu cho tổng 19. Thêm tin nhắn cho khách thứ ba nâng lên 25. Nếu một người còn 11 phút thì chỉ giữ được một cuộc và một tin, tối đa 16. Chấm 3 điểm cho kiểm từng người, 2 cho quyền lựa chọn một kênh, 3 cho nghiệm và cận, 2 cho kiểm thử khi giảm công suất.

</details>

## Nền tảng phương pháp

Ý tưởng dùng một cột cho mỗi cách lấp công suất xuất hiện trong [Gilmore và Gomory, 1961](https://doi.org/10.1287/opre.9.6.849) và được trình bày trong [SCIP Book, Bin packing](https://scipbook.readthedocs.io/en/latest/bpp.html). Ở đây liệt kê mẫu cho một số nhỏ loại dịch vụ, không triển khai sinh cột tổng quát. Xem [SciPy MILP 1.15.3](https://docs.scipy.org/doc/scipy-1.15.3/reference/generated/scipy.optimize.milp.html) về trạng thái dừng, cận và giới hạn thời gian.
