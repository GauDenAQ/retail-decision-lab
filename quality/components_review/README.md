# RDL-102 · Kiểm chứng độc lập bộ lập lịch RDL-92

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Giữ bộ mặc định hiện tại.** Trên cả 30 đề từ bộ sinh chiến dịch, v3 hòa v2 về điểm và cận, đồng thời mất nhiều thời gian hơn ở từng đề trong lượt đo đã lưu. Phần bổ sung có ích trên một số cấu trúc nhân tạo và cho việc giải thích chứng cứ. Một tác nhân khác trong cùng phiên thực hiện phản biện kỹ thuật nội bộ.

## Hồ sơ và cách kiểm

Từ thư mục gốc của dự án, trong môi trường đã cài theo tệp khóa, chạy riêng từng lệnh.

```powershell
.venv/Scripts/python.exe -B -m pytest -q -p no:cacheprovider quality/components_review
.venv/Scripts/python.exe -B -m quality.components_review.review --check
.venv/Scripts/python.exe -B -m quality.components_review.market --check
.venv/Scripts/python.exe -B -m quality.components_review.residual --check
```

- [Hồ sơ gốc](../../research/portfolio_components/development.json) có 63 dòng và [giao thức đã chốt](../../research/portfolio_components/PROTOCOL.md). SHA-256 sau chuẩn hóa LF của tệp kết quả là `dd216d0ae79eaa9dd44609e2ad41cbc5acce26765d5ed61fd6b462126a364d21`.
- [Biên bản số và cây chứng minh](evidence.json) chứa dấu tổng hợp của 28 tệp đã khóa và dấu bổ sung tại thời điểm kiểm, gồm bộ nạp mô-đun, các bài P02–P04 và mã phản biện. Lệnh `review --check` kiểm cây đã lưu bằng số nguyên, chạy lại bộ kiểm nhỏ và các ca đối nghịch. Lệnh `review --rebuild` thử tìm cây mới trong bộ nhớ. Đường đi trong cây có thể thay đổi theo bản thư viện. Lệnh `--write` chỉ dùng để lập hồ sơ lần đầu và từ chối ghi đè.
- [Bảng kiểm chiến dịch](market.json) ghi riêng số khách được xếp, phút, tiền giữ chỗ, điểm và cận theo hợp đồng. Lệnh `market --check` chạy lâu hơn vì phải lấy lại lịch v0 và v2. Mã băm đủ để đối chiếu đúng nội dung khi đã có bản gốc đáng tin. Nó không chứng minh tác giả hoặc tính xác thực nếu thay đồng thời cả mã, hồ sơ và mốc đối chiếu.
- [Sáu đề thị trường còn mở](residual/README.md) có hồ sơ, lịch và chứng cứ riêng. Lệnh `residual --check` chỉ dùng giá và lịch lưu cùng các kiểm tra số nguyên, không gọi LP hoặc MILP. Các hồ sơ trước giữ nguyên.

## Điều đã đối chiếu

[panel.py](panel.py) kiểm danh sách hạt phát triển, kích thước, thứ tự luân phiên, quan hệ các cận, nhãn và giới hạn từng bước. Mã tính lại toàn bộ bảng tổng hợp từ các dòng gốc, gồm thời gian, trung vị, chênh lệch điểm, số lần cận giảm và số lần đạt cận. Các tổng thời gian lấy từ một lần đo trên Windows với Python 3.10.7, NumPy 2.2.6, SciPy 1.15.3. Đỉnh bộ nhớ thuộc toàn tiến trình. Đơn vị điểm là đồng dự báo ròng cho 30 ngày.

| Nhóm | Số đề | v3 thắng / hòa v2 | v3 đạt cận mạnh nhất trong hồ sơ | Điểm v3 bằng tối ưu theo bộ kiểm nhân tạo |
|---|---:|---:|---:|---:|
| Chiến dịch từ bộ sinh | 30 | 0 / 30 | 24 | Không thuộc tập nhân tạo |
| Ca hồi quy và liên kết | 13 | 11 / 2 | 13 | 13 |
| Bốn vùng tách rời | 5 | 0 / 5 | 5 | 5 |
| Nguồn lực chung | 5 | 0 / 5 | 0 | 5 |
| Quỹ lẻ | 10 | 10 / 0 | 5 | 10 |

Không có lượt v3 kém v2. Trên nhóm chiến dịch, v0, v2, v3 lần lượt tốn 34,136, 45,574 và 70,404 giây. So với v0, v3 chỉ cải thiện một đồng trên hai đề ban đầu 10.000 khách ở hạt 7502 và 7505. V2 đã đạt đúng hai cải thiện đó. Đây là các ca phát triển có liên hệ trong từng hạt. Không cộng tỷ lệ thắng trên nhóm gây khó vào tỷ lệ thắng của bộ sinh.

[market.py](market.py) dùng lại đầu vào từ `market.eligible`, tự dựng đề sau biến động bằng thứ tự ưu tiên đã quy định, quỹ 80%, một nhân viên vắng và 6% khách vừa rút quyền. Từng đề phải có cùng dấu với bảng đã khóa. Chạy lại v0 và v2. Khi v3 hòa điểm theo quy tắc giữ lịch v2, có thể dựng lại kết quả v3 bằng lịch, giá và bằng chứng v2 cùng nhãn đã ghi. Kiểm dấu của cả lịch và chứng cứ trước khi tính lại từng khoản tiền, điều kiện nhân viên, phút, kênh và cận `ceiling` từ các phương án hợp lệ. Cách này kiểm trực tiếp lịch lưu theo dấu băm, không tái lập đường chạy nội bộ v3 hay tự chứng minh tất cả cận phụ của v2. Quy trình [tái lập của tác giả](../../research/portfolio_components/benchmark.py) đảm nhiệm phần chạy lại v3.

## Vì sao cách ghép hoạt động và khi nào phải dừng

- **Loại lựa chọn.** Với giá tài nguyên không âm, tổng lỗ so với cận chưa làm tròn bằng tổng phần giảm so với phương án tốt nhất từng khách và giá phần tài nguyên còn thừa. Từng phần đều không âm. Có thể bỏ lựa chọn nếu riêng phần giảm ấy đã vượt dư địa để tăng thêm một đồng. Khi chỉ biết cận lấy sàn, bộ kiểm dùng ngưỡng lớn hơn hoặc bằng dư địa thật. Chặn một khách từng có lịch làm mất cả quyền liên hệ và phí hủy. Một cuộc gọi lãi âm vẫn có thể tốt hơn chịu phí hủy cao.
- **Tách nhóm.** Trừ lượng dùng tối thiểu của từng khách ở từng chiều rồi bỏ hạn mức mà mọi lựa chọn cộng lại vẫn không thể vượt. Với cùng hai cách dùng tài nguyên, chọn đúng q khách chuyển sang cách thứ hai thì chỉ cần q chênh lệch điểm lớn nhất. Hai thành phần đã hết tài nguyên dùng chung có thể tối ưu riêng. Nếu cùng một khách có thể đổi giữa hai kênh thì phải giữ cạnh nối qua khách đó.
- **Gói số nguyên.** Với sức chứa C và m là số bit của C, dùng thêm một bit báo vượt. Trạng thái cũ và lượng thêm đã qua lọc đều không vượt C. Cộng độ lệch 2^m − 1 − C vào tổng, giá trị lớn nhất bằng C + 2^m − 1 và nhỏ hơn 2^(m+1). Không có nhớ sang trường kế tiếp. Bit báo đúng khi tổng vượt C, kể cả C bằng 0.
- **Ghép một tài nguyên.** Mỗi nửa giữ lợi ích lớn nhất ứng với từng tổng chi. Khi duyệt nửa trái theo chi giảm, khoảng chi có thể ghép ở nửa phải chỉ rộng thêm. Giữ giá trị tốt nhất của tiền tố khả thi bên phải cho nghiệm chính xác nếu hai bảng còn đủ trạng thái. Quy tắc giữ 4.096 mức mỗi nửa hoặc 96 trạng thái nhiều chiều có thể mất nghiệm. Chỉ bộ kiểm riêng loại được khả năng tăng một đồng mới có quyền chứng nhận.

## Kiểm độc lập trên các cấu trúc nhân tạo

[controls.py](controls.py) nhận 33 đề từ bộ sinh của tác giả, kiểm dấu đầu vào rồi giải lại 28 đề có nhãn bằng cách riêng. Nhóm SMS đơn lẻ chưa có lịch được tách theo mức giữ chỗ và số suất. Các khách có lịch sử hoặc nhiều lựa chọn đi qua quy hoạch động trên lượng dùng thật. Riêng các cuộc gọi đồng thời luôn đủ chỗ, bộ kiểm dùng tập các chi phí có thể đạt biểu diễn bằng bit khi điểm bằng chi phí, hoặc cộng dần từ cuộc gọi rẻ nhất khi mỗi cuộc được cùng một điểm. Nhãn cũ chỉ dùng để so sau phép tính.

Năm đề `mixed` chưa có nhãn đòi hỏi kiểm sâu hơn. [mixed.py](mixed.py) dùng HiGHS để đề xuất lịch, giá và nhánh. [certificate.py](certificate.py) dùng số nguyên và [oracle.py](oracle.py) để kiểm lịch và cận. Các công việc 12 và 20 phút không thể cùng nằm trong ca 29 phút. Trong ca 37 phút, nếu có việc 16 phút thì chỉ còn chỗ cho tối đa một việc 12 phút. Mọi bộ ba gồm hai việc ngắn chỉ định và một việc dài đều bất khả thi. Bất đẳng thức được thêm theo từng nhân viên và đúng loại ca. Các kiểm thử duyệt mọi tập con của tám công việc với bốn độ dài ca.

Mỗi nút phân nhánh bắt buộc nhận hoặc loại một phương án cho một khách. Hai nhánh rời nhau, phủ hết miền trước đó. Chỉ cho phép lá rỗng khi riêng phần bắt buộc đã vượt hạn mức. Các lá còn lại dùng giá không âm trên thang 10⁹. Cận lá là tổng giá hạn mức cộng với phần lợi ích đã trừ giá tốt nhất từng khách, lấy sàn sau khi cộng. Cận toàn cây là giá trị lớn nhất trên các lá còn khả thi. Chỉ ghi tối ưu khi cận khớp điểm một lịch đã kiểm. Giới hạn tìm là 512 lần giải LP và độ sâu 80.

| Hạt | Điểm lịch = cận hậu kiểm | Số nút cây |
|---|---:|---:|
| 7601 | 333.691 | 7 |
| 7602 | 333.158 | 11 |
| 7603 | 341.433 | 31 |
| 7604 | 326.430 | 55 |
| 7605 | 320.438 | 29 |

Cả 33 điểm v3 bằng mức tối ưu trong kiểm nhân tạo. Hồ sơ gốc chứng minh được 23, còn năm `mixed` và năm `odd_36` vẫn giữ nhãn `open`. Các lịch nhân tạo gốc chỉ có dấu trong hồ sơ và điểm được so với bộ kiểm riêng. Bộ kiểm không phục dựng từng lịch của 33 ca này. Các lịch mới lưu trong năm cây chứng minh có thể khác lịch gốc khi hòa điểm.

## Ca đối nghịch và lỗi đã sửa

- [probes.py](probes.py) thử 1.500 đề nhỏ, gồm 481 đề mà điểm tốt nhất vẫn âm. Ba lịch khởi đầu và hai bộ giá mỗi đề tạo 9.000 phép hỏi có thể tăng thêm một đồng hay không. Một số lịch lặp lại trong cùng đề. Mọi kết luận khớp vét cạn, 5.502 lượt không thể tăng điểm. Hai lượt tìm cho mỗi phép hỏi tạo 18.000 đối chiếu, không cắt trạng thái trong các ca nhỏ này. Thêm 36 phép ghép một tài nguyên khớp quy hoạch động theo quỹ. Có 33 đề gọi trực tiếp cả ba bộ giải và so được cả điểm lẫn chứng nhận với vét cạn.
- [test_cases.py](test_cases.py) tách ca mô phỏng bước bổ sung với lịch v2 cố tình yếu. Với 26 SMS, mỗi khoản có chi phí và điểm bằng 2^i, quỹ 2^25 + 8, lấy khách 3 và 25 đạt đúng quỹ. Ghép sau khi loại 4.098 trạng thái chọn 0, 2, 25, được 33.554.437 và thiếu 3 đồng. Bộ kiểm bác bỏ tuyên bố tối ưu. Phản ví dụ này không dùng lịch v2 thực.
- Bản trước khi khóa từng nhận bản đối chiếu v2 bên ngoài có chỉ số `False` thay cho `0` hoặc điểm `5.0` thay cho `5`. Tác giả đã yêu cầu đúng cặp kết quả và cho đối chiếu đi qua kiểm kiểu và kiểm hồ sơ. Ca hồi quy hiện bác cả hai, cùng kiểu sai trong bằng chứng lồng. Các ca khác kiểm lịch trùng khách, nhân viên vắng, giá âm, thay lịch khi hòa, sửa đầu vào, nhánh thiếu và tràn ngân sách tính.

Cả 50 kiểm thử trong thư mục, gồm sáu kiểm thử bổ sung tại `residual`, đã qua bằng môi trường dự án. Chưa xác nhận khả năng tái lập trên hệ điều hành hoặc phiên bản thư viện khác. Tất cả số liệu phục vụ nghiên cứu giả lập.
