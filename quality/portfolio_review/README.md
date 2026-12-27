# RDL-90 · Khi nào có thể bỏ qua lịch đối chiếu?

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

[Quy tắc bài toán](../../dispatch/CONTRACT.md) · [Giao thức phát triển](../../research/portfolio_solver/PROTOCOL.md) · [Đo sau cô lập](../../research/portfolio_solver/development_isolated.json) · [Đo lại](benchmark.json) · [Kiểm nhỏ](tiny.json)

**Điều kiện cần giữ.** Ưu tiên `guard` với `strict=True` nếu yêu cầu là điểm dự báo không thấp hơn một lịch v0 hợp lệ trên cùng đề. Dùng `compare` nếu cần ưu tiên nguyên lịch v0 khi hòa. Cần kiểm lại bằng chứng và chạy v0 độc lập để kiểm nguồn gốc trước khi nghiệm thu. Cả hai chế độ vẫn có thể cách xa tối ưu. Kết quả chỉ áp dụng cho một lần xếp lịch giả lập, đơn vị đồng dự báo trong 30 ngày.

## Kết quả sau sửa và chi phí kiểm chứng

Đã đối chiếu đủ 51 đề, các trường xác định khớp bản đo sau sửa của tác giả, kể cả dấu của sổ. Đối chiếu thêm hai bản của tác giả trước và sau sửa cũng thấy 51 đề trùng tất cả các trường ngoài thời gian. Bản sau sửa đã qua ca chèn lỗi mà bản cũ không qua. Cả hai chế độ nghiêm ngặt đều giữ điểm v0 trong lần chạy lại. Các cận phụ cuối đều có cận độc lập ít nhất chặt bằng.

| Nhóm | Số đề | Điểm guard hơn / hòa / thấp hơn v0 | Tối ưu có chứng nhận | Gọi v0 | Trung vị v0/guard của tác giả | Đo lại | Đo lại kèm kiểm ngoài |
|---|---:|---:|---:|---:|---:|---:|---:|
| 80 khách | 10 | 0 / 10 / 0 | 10 | 0 | 4,00× | 3,91× | 2,99× |
| 1.000 khách | 10 | 1 / 9 / 0 | 8 | 2 | 1,10× | 0,87× | 0,66× |
| 10.000 khách | 10 | 2 / 8 / 0 | 6 | 4 | 0,99× | 0,98× | 0,75× |
| Đề đối nghịch | 21 | 15 / 6 / 0 | 18 | 3 | 0,35× | 0,39× | 0,34× |

Tỷ số được tính theo từng đề rồi lấy trung vị. Trên 1 nghĩa là guard nhanh hơn. Cột kèm kiểm ngoài cộng thời gian rà hợp đồng, đối soát nguồn nếu có và kiểm lại sổ khi có cho từng phương pháp, trước khi chia. Chưa tính công tạo đề và phân tích bổ sung của reviewer. Chi phí gọi v0 khi cần đã nằm trong thời gian guard.

**30 đề từ luồng dự án.** Hai chế độ cùng điểm với v1. Chỉ tăng 1 hoặc 2 đồng dự báo ở ba đề so với v0. Cả sáu đề guard cần gọi v0 đều có ít nhất một lá vượt hạn mức quy hoạch động độc lập. Việc giữ cận giá và đối chiếu v0 ở những đề này vẫn đúng. Chế độ compare chậm hơn v0 ở cả 30 đề. Tổng thời gian lập lịch đo lại lần lượt là v0 42,73 giây, v1 19,64 giây, guard 58,02 giây và compare 88,70 giây. Riêng kiểm ngoài tốn thêm 1,82 giây với v0 và 20,14 giây với guard. Ở 1.000 khách, guard chậm hơn v0 trên 7/10 đề, so với 4/10 ở lần đo của tác giả. **Chưa có căn cứ thay mặc định bằng guard trên các đợt lớn.**

**21 đề đối nghịch.** V0 khớp 4 tối ưu, v1 khớp 7, cả guard và compare khớp 19. Hai đề chưa đạt tối ưu là last_48 và last_64. Điểm guard lần lượt 159.798.919 và 214.198.047 so với tối ưu 163.086.710 và 217.484.078. Cả hai đều ghi compared. Đề hai cuộc gọi đạt 40, đúng tối ưu nhưng chỉ có cận 60, nên cũng ghi compared.

**720 đề mới.** [controls.py](controls.py) tạo 360 đề nhiều kênh từ chỉ số 100.000–100.359 của bộ sinh RDL-82 và 360 đề kênh số với hạt 2⁴⁸ + i, i từ 0 đến 359. Tổng cộng 85.143 lịch khả thi qua phép duyệt độc lập. Bốn phương pháp đều đạt tối ưu trong cả 720 đề. Mỗi chế độ xác nhận được 712 đề. Guard có 82 trường hợp hòa điểm nhưng khác lịch v0, còn compare không có trường hợp nào. Kiểm trực tiếp các lớp chuyên biệt được 229 đề lưới, 155 đề ghép cặp và 153 đề trạng thái thưa. Một số đề còn lại có cuộc gọi sinh lợi hoặc không có lựa chọn dương phù hợp.

Đề kênh số có chỉ số 237 có điểm rất chênh lệch và xuất hiện lỗi giải tuyến tính của v1. Bộ kiểm ban đầu dừng vì thấy báo lỗi. Điều tra cho thấy v1 đã tự chuyển sang v0. Bộ kiểm được điều chỉnh để chấp nhận riêng đường dự phòng này khi toàn bộ kết quả trùng v0 ngoài tiền tố chiến lược, sổ ghi lỗi v1 và có lần so v0 riêng. Không bỏ đề. Cả hai chế độ trả đúng 2.000.000.212 và khớp tối ưu. Guard vì thế ghi nhận v0 ở 9 đề, gồm 8 đề chưa chứng minh và đề dự phòng này.

Đo trên Windows, Python 3.10.7, NumPy 2.2.6 và SciPy 1.15.3. Thư viện số đặt một luồng. Có tải nền đồng thời, không giữ riêng một lõi vật lý. Tổng thời gian của chương trình kiểm 51 đề là 370,49 giây, gồm cả thời gian sinh đề, đo bốn phương pháp và rà độc lập. CPU 292,56 giây, bộ nhớ tiến trình đỉnh 204,95 MiB. Lần đo của tác giả có tổng guard 33,45 giây và v0 24,66 giây cho 30 đề. Tải máy và thứ tự chạy có thể ảnh hưởng đáng kể, nhất là tỷ số gần 1.

## Lỗi phát hiện trước khi đo lại

Trong bản trước cô lập, gọi bộ phụ v1 với chính đối tượng đề gốc. Trên `cases.phone()`, hai cuộc gọi cùng giá trị 40 cần 12 phút mỗi cuộc, chỉ có một người rảnh 18 phút. V0 xếp được một cuộc, tối ưu 40. Thay v1 trong bộ nhớ bằng một hàm đặt hạn mức gọi về 0 rồi ném `RuntimeError`. Cả `guard` và `compare` với `strict=True` đều trả 0 và `BOUND_MET`, vì v0 và bộ kiểm cùng nhận đề đã đổi. Tính lại trên bản đề giữ riêng phát hiện sai cận. Đây là lỗi được kích hoạt bằng chèn sự cố. Chưa thấy bộ giải thực tự sửa đề trong các lượt đã đo.

Sau khi báo tác giả, bản mới cấp bản sao sâu cho v0, v1 và bộ chuyên biệt. Hàm trả về còn phải giữ nguyên dữ liệu và dạng biểu diễn JSON của bản sao. Điều này bắt được trường hợp giá trị nguyên 0 bị thay thành `false` dù trong Python chúng so sánh bằng nhau. Nếu v1 sửa dữ liệu rồi lỗi hoặc hết thời gian, v0 vẫn nhận đề gốc, trả 40 trong cả hai chế độ. Tệp `development.json` cũ chỉ dùng lưu dấu trước sửa. Tất cả số đo làm căn cứ dưới đây dùng bản `development_isolated.json`.

## Phản ví dụ mới sau cô lập

Chạy `python -m quality.portfolio_review example`. Một đề có 601 tin nhắn, mỗi khách một lựa chọn, không phạt, quỹ 101.000.000 đồng, kênh đủ chỗ. Các khoản giữ chỗ lần lượt là 52 triệu cho mã 0, 51 triệu cho mã 1 đến 599 và 50 triệu cho mã 600. Điểm dự báo tương ứng là 5.200.000, 5.100.000 trừ mã và 4.975.000.

Ba tin bất kỳ vượt quỹ. Mọi cặp khả thi phải có mã 600. Ghép mã này với mã 1 thì dùng vừa quỹ và đạt 10.074.999, hơn mọi lịch một tin. Bộ chuyên biệt giải bằng lưới quỹ tìm đúng cặp. V0 và v1 riêng lẻ cùng chọn mã 0.

Đổi **một điều duy nhất về cơ hội phục vụ** bằng cách thêm một khách có thể gọi 12 phút, một nhân viên riêng rảnh 12 phút và một lượt gọi. Cuộc gọi không cần quỹ và có giá trị 1 đồng. Vì hoàn toàn độc lập, mọi lịch tối ưu phải chứa cuộc gọi, nâng tối ưu đúng 1 đồng. Nhưng một cuộc gọi dương khiến bộ chuyên biệt cho kênh số không còn được phép chứng nhận cả đề. Hai cách tìm còn lại cùng dừng ở lịch gồm mã 0 và cuộc gọi.

| Dữ liệu | V0 và v1 | `guard` và `compare` | Tối ưu | Kết luận phụ |
|---|---:|---:|---:|---|
| 601 tin | 5.200.000 | 10.074.999 | 10.074.999 | `optimal` |
| Thêm một cuộc gọi độc lập | 5.200.001 | 5.200.001 | 10.075.000 | `compared` |

Điểm vẫn bằng hoặc hơn v0 trong cả hai đề. Mức mất so với tối ưu ở đề thứ hai là **4.874.999 đồng dự báo**. Nhãn `compared` hợp lệ. Hướng thử tiếp là tách thành phần không dùng chung quỹ, kênh, nhân viên hoặc khách trước khi xét điều kiện dùng bộ chuyên biệt. Trường hợp dựng tay này chỉ chỉ ra điểm yếu, không ước lượng tần suất.

## Ý nghĩa của lời bảo đảm

Gọi L là điểm chọn, V là cận phụ, Z là tối ưu, s₀ là điểm của một lịch v0 hợp lệ trên đúng đề. Có hai đường hợp lệ để bảo vệ điểm.

- Khi `optimal`, bằng chứng chứng minh L = V và s₀ ≤ Z ≤ V. Không cần giả định cách v0 phá hòa.
- Khi `compared`, cần có kết quả v0 được xác minh. Lấy điểm lớn nhất cho L ≥ s₀, có thể L < Z. Khi hòa, lịch v0 có ưu tiên nếu đã được gọi.
- `degraded` thông báo thiếu cả bằng chứng tối ưu lẫn v0 hợp lệ. Chế độ nghiêm ngặt phải dừng bằng lỗi trong trường hợp này. Trường hợp vừa có bằng chứng tối ưu từ bộ chuyên biệt vừa thiếu v0 vẫn bảo vệ được điểm.

Trạng thái `BOUND_MET` yêu cầu chạm **cận giá chuẩn** ghi trong `ceiling`. `FEASIBLE` vẫn có thể đi cùng kết luận `optimal` khi cận mạnh hơn nằm trong `summary.upper`. Kết quả mỗi kỳ không bảo đảm hiệu quả sau thực chi, quyết định qua nhiều kỳ, tốc độ trên hệ thống khác hay danh sách khách trùng khớp.


## Phạm vi và phép kiểm

[replicate.py](replicate.py) không gọi bộ chạy đo của tác giả. Chỉ dùng đầu vào lập lịch. Làm nóng với 7022, đo các hạt phát triển 7201–7205 tại quy mô 80, 1.000, 10.000 khách. Mỗi quy mô và hạt tạo đề đầu kỳ cùng đề biến động. Dựng lại đề biến động bằng cách lấy lịch v0 đầu kỳ, 80% quỹ làm tròn xuống, một nhân viên vắng và phần nguyên của 6% số khách bị chặn. So dấu dữ liệu, lịch, điểm, trạng thái, sổ chứng nhận và các trường xác định với tệp của tác giả. Từng lịch còn được đối soát theo nguồn đề xuất. Mỗi chế độ chạy một lần, đảo thứ tự của tác giả trong từng đề. Đếm số lần gọi v0 thực tế bằng hàm bao trong bộ nhớ.

[Kiểm độc lập](independent.py) rà lại ngân sách, kênh, nhân sự, phạt, điểm và cận bằng [số nguyên và quy hoạch động của RDL-82](../scheduling_review/proof.py). Kiểm ưu tiên hòa, cận, tên phương pháp và xác nhận mỗi lịch ghi là v0 hoặc v1 khớp lịch thực sự tính trên đề đó. Các mức kiểm phụ của quy trình là 8.192 và 32.768. Kiểm toán học có thể chấp nhận giới hạn khác cho cùng cận, nên bộ kiểm này còn đối chiếu quy trình gọi.

Bộ kiểm độc lập duyệt các trạng thái sử dụng quỹ và ba kênh cho từng nhánh của cây giá. Một lá vượt ngưỡng thì giữ cận giá đã kiểm. Nếu có nghiệm chuẩn từ phép duyệt độc lập, dùng nghiệm đó để đối chiếu cận cuối. Trường `supported` có nghĩa cận độc lập cuối cùng không lớn hơn cận phụ được báo. Nó không khẳng định mọi lá đều có thể kiểm hết bằng quy hoạch động hoặc hai thuật toán đã thăm cùng các trạng thái.

Với 21 đề nhân tạo có giá trị được công bố trước, tính lại bằng cách riêng. Đề chỉ có cuộc gọi nhỏ được duyệt toàn bộ. Trong các đề còn lại mỗi khách có một lượt nhắn và tối đa ba mức giữ chỗ. Sắp giảm dần điểm dương của mỗi nhóm để lấy tổng tốt nhất khi biết số lượt. Duyệt mọi số lượng ở các nhóm nhỏ, lấp nhiều nhất có thể ở nhóm cuối. Vì các lượt trong mỗi nhóm dùng cùng tài nguyên và không chia sẻ khách, phép đổi sang các lượt điểm cao nhất bảo toàn quỹ và số lượt. Phép kiểm này không cần giả thiết công thức đáp số mà tác giả gắn cho mỗi đề.

### Giới hạn của sổ chứng nhận

- **Nguồn gốc.** Sổ chứa hai lịch rỗng hợp lệ, dán nhãn v0 và v1, có thể qua kiểm toán học nếu không cung cấp đối chứng độc lập. Khi kèm `reference` thật, ca sửa bị từ chối. Biên bản này tính lại cả hai lịch.
- **Giới hạn kiểm.** Trên đề hai cuộc gọi, thay ngưỡng đầu bằng 1 cho cùng cận. Hàm kiểm toán học chấp nhận, bộ kiểm quy trình từ chối vì lệch ngưỡng đã định. Thay bằng 0, số âm, số thực, bool hoặc 100.001 bị bộ kiểm gốc từ chối.
- **Độ tin cậy của bộ kiểm.** Khi cố ý thay cả bộ giải v1 bằng lịch rỗng và hàm xác nhận cận trong bộ nhớ bằng hàm sai, `strict=True` riêng lẻ không phát hiện được tuyên bố tối ưu giả. Chạy lại bằng bộ kiểm nguyên vẹn hoặc đối chiếu v0 phát hiện sai. Tình huống này đòi thay thành phần kiểm toán, vượt giả định bộ kiểm đúng. Không có bằng chứng hành vi đó xảy ra ở các lượt đo thường.
- **Dữ liệu cùng kỳ.** Đo mỗi hạt nhiều lần theo quy mô và biến động không tạo ra các mẫu độc lập. Không gọi bước sinh kết quả sau thực hiện, không mở tập xác nhận và không diễn giải điểm mô phỏng như hiệu quả kinh doanh.

### Lệnh tái lập

Từ gốc kho, dùng Python trong môi trường dự án. Các lệnh chạy lại mặc định không ghi đè số liệu đã lưu.

```powershell
.venv/Scripts/python.exe -B -m quality.portfolio_review example
.venv/Scripts/python.exe -B -m quality.portfolio_review tiny
.venv/Scripts/python.exe -B -m quality.portfolio_review benchmark
.venv/Scripts/python.exe -B -m quality.portfolio_review.evidence
.venv/Scripts/python.exe -B -m pytest quality/portfolio_review research/portfolio_solver -q -p no:cacheprovider
```

`tiny` và `benchmark` hỗ trợ `--record` để tạo tệp nếu chưa tồn tại. [evidence.py](evidence.py) kiểm dấu tệp, bảng tóm tắt và tính đồng bộ với hồ sơ tác giả. Đây là phép kiểm nhanh. Lệnh `benchmark` giải lại thực sự, so các trường xác định và đo thời gian mới. Tệp của tác giả sau sửa có SHA-256 sau chuẩn hóa xuống dòng LF là `ff34a77d228dccfd8a557d3e1c030251a74b2cb6798d3f869a8480e29fcdf0c9`.


Đã chạy `example`, `tiny --record` rồi `tiny`, `benchmark --record` để tính lại toàn bộ mẫu của tác giả, `quality.portfolio_review.evidence` và kiểm thử gộp. Đều thoát 0 sau khi xử lý riêng ca 237 và chuẩn hóa dấu tệp LF. Có 87 phép thử qua, 55 của nhóm phản biện và 32 của tác giả. Đo độc lập đầy đủ một lần, chưa chạy thêm lần thứ hai lệnh `benchmark` không cờ. Kiểm nhanh xác nhận 51 dòng đo, 720 đề nhỏ và không còn cận cuối nào thiếu đối chiếu. [Kiểm chèn lỗi](test_review.py) và [kiểm sửa hồ sơ](test_evidence.py) không ghi vào nguồn của bộ giải.

