# Điều kiện bảo vệ điểm và cách kiểm chứng

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

[Thuật toán v0](../../dispatch/ALGORITHM.md) và [nghiên cứu v1](../scheduling/ALGORITHM.md) có thể cùng trả lịch khả thi nhưng điểm khác nhau. Cả hai cùng tuân thủ [hợp đồng điểm dự báo](../../dispatch/CONTRACT.md). Bộ điều phối chọn lịch trước khi biết kết quả thực hiện, không sử dụng nhãn tương lai hoặc điểm của đề khác.

## Lúc nào được bỏ qua v0?

Gọi $Z$ là điểm tối ưu của đề hiện tại, $s_0$ là điểm của v0 và $L$ là điểm cao nhất trong số lịch đã được kiểm. Mọi lịch ở đây phải qua bộ kiểm chung về quyền liên hệ, khách trùng, nhân viên, khoản giữ chỗ và phí xáo trộn. Bộ điều phối giữ hai loại cận.

- Cận chuẩn $U$ nhỏ nhất trong số các chứng nhận giá đã kiểm bằng số nguyên. Cận này đi vào `ceiling` cùng bộ giá của nó, kể cả khi giá đến từ một phương án có điểm thấp hơn lịch chọn.
- Cận phụ $V$ nhỏ nhất đã kiểm, gồm cả $U$. Mỗi cận phụ dùng cây chia nhánh của v1, phép liệt kê độc lập hoặc một lớp bài toán nguyên đặc biệt. `summary.upper` ghi $V$. Không dùng cận của bài con tìm nguyên bị giới hạn nút.

Nếu $V=L$, ta có $s_0\le Z\le V=L$. Chỉ cần giả thiết v0 trả một lịch khả thi nếu chạy, không cần biết cách nó phá hòa. Khi $V>L$, `guard` bắt buộc lấy và kiểm lịch v0. Lúc ấy $L\ge s_0$ theo cách chọn cực đại. Nếu v0 chưa chạy được mà cũng chưa chứng minh tối ưu, chế độ thường trả lịch có nhãn `degraded` và không công nhận bất đẳng thức. `strict=True` dừng bằng `ReferenceUnavailable`. Mọi mâu thuẫn giữa cận đã nhận và lịch khả thi đều làm dừng.

Nếu phải chạy v0, bảo đảm áp dụng cho đúng lần chạy trên cùng dữ liệu và cùng phiên bản. Muốn đối chiếu với một lần v0 khác cần kiểm tra tính lặp lại. Kết quả có thể thay đổi theo phiên bản thư viện, giới hạn nút hay cách phá hòa. Khi các lịch đồng điểm, ưu tiên v0 nếu có mặt. `compare` luôn gọi v0 nên thích hợp để điều tra những trường hợp cần giữ nguyên lịch gốc lúc hòa. `guard` có thể dừng trước khi thấy lịch ấy và trả bộ lượt khác cùng điểm.

## Tăng mức kiểm khi chứng cứ còn lỏng

[solver.py](solver.py) gọi v1 rồi đối soát. Nếu chưa chạm cận chuẩn, dùng [bộ kiểm cây](../scheduling/certificate.py) để thử loại mọi lịch tốt hơn. Lần đầu giới hạn 8.192 trạng thái mỗi nửa, 204.800 lần xét nhóm tại mỗi lá. Nếu còn bất định chỉ vì chạm trần trạng thái hoặc số phép ghép, tăng lên 32.768 trạng thái và 819.200 lần xét nhóm. Ngừng tăng khi số khách tự do vượt giới hạn cố định hoặc bài nới lỏng còn phương án đạt ngưỡng. Duyệt nhiều hơn cùng cách khi đó không loại được phương án này.

Nếu chưa đủ, thử một trong ba lớp giải nguyên bên dưới. Đối chiếu điểm bằng chương trình kiểm độc lập trước khi coi là bằng chứng. Nếu vẫn chưa đủ, gọi v0. Khi lịch mới làm tăng $L$, một cận phụ chưa kết luận được có thể trở thành chứng cứ. Thử lại cây với ngưỡng $L+1$, giữ cả cận tốt nhất trước đó và thử giá của v0 khi cần. Nếu v1 gặp lỗi hoặc đã tự chuyển sang v0, gọi v0 trực tiếp để xác định nguồn. Lỗi bằng chứng không được phép thay thế một lần so sánh hợp lệ. Khi cả hai cách lập lịch lỗi và không có nghiệm đặc biệt, lịch trống với giá 0 là phương án khẩn cấp.

## Điều kiện chung cho ba lớp bài toán nguyên

Bộ giải [exact.py](exact.py) lấy những đề xuất riêng lẻ hợp lệ, xét mức tăng $r$ so với lịch trống. Bỏ mọi phương án có $r\le0$ không giảm giá trị tối ưu vì luôn được bỏ khách. Chỉ tiếp tục nếu mọi phương án có lợi còn lại đều dùng tin nhắn hoặc ứng dụng. [review.py](review.py) dựng lại tập này từ dữ liệu đầu vào, thử từng nhân viên nếu có cuộc gọi, bao gồm trường hợp người cũ không còn phút. Chỉ cần một cuộc gọi khả thi có $r>0$ là không được dùng chứng nhận chỉ xét kênh số.

Đặt $B$ là quỹ, $K_c$ là hạn mức kênh $c$, $b_{ij}$ là khoản giữ chỗ của phương án $j$ thuộc khách $i$. Ý tưởng xem mỗi khách là một lớp có nhiều lựa chọn thay thế xuất phát từ bài toán [ba lô nhiều lựa chọn, Kellerer, Pferschy và Pisinger, 2004](https://doi.org/10.1007/978-3-540-24777-7_11). Mỗi lớp có thêm lựa chọn bỏ với điểm và chi phí cùng bằng 0.

### Lưới ngân sách nhỏ

Với từng kênh, lấy chi phí nhỏ nhất của mỗi khách có phương án trên kênh đó. Nếu tổng $K_c+1$ chi phí nhỏ nhất vẫn vượt $B$, hoặc có ít hơn $K_c+1$ khách, hạn mức ấy chắc chắn không ràng buộc. Chỉ bỏ ràng buộc lượt khi cả hai kênh thỏa điều kiện này.

Gọi $g$ là ước chung lớn nhất của các khoản giữ chỗ, dùng 1 khi tất cả bằng 0. Chia chi phí cho $g$ và lấy sàn $B/g$ vì mọi lịch dùng bội số của $g$. Không cần nhiều điểm lưới hơn tổng chi phí lớn nhất từng khách. Gọi $W$ là ngân sách hiệu dụng sau khi thu gọn. Với tổng $m$ phương án, chỉ dùng lưới khi $W\le120\,000$ và $(W+1)m\le2\,500\,000$.

$$
f_i(t)=\max\left\{ f_{i-1}(t),
\max_{j:\,b_{ij}/g\le t}
\left[r_{ij}+f_{i-1}(t-b_{ij}/g)\right]\right\}.
$$

Tất cả lựa chọn cùng khách đọc duy nhất hàng cũ, kể cả chi phí bằng 0. Quy nạp theo số khách cho điểm tăng tốt nhất. Cộng lại điểm lịch trống. Mã lập lịch dùng mảng 64 bit và bảng truy vết 8 bit, đủ vì tổng điểm tăng dưới $1{,}002\times10^{13}$ và mỗi khách có tối đa bốn lựa chọn kênh số. Bộ kiểm dùng số nguyên Python, duyệt ngân sách giảm dần và chỉ giữ một hàng. Thời gian $O(m(W+1))$.

### Chỉ có thể chọn tối đa hai lượt

Khi tổng ba chi phí tối thiểu nhỏ nhất của ba khách khác nhau vượt quỹ, hoặc có dưới ba khách, hoặc hai kênh còn tối đa hai lượt, chỉ cần so lịch trống, từng lượt và các cặp. Sắp phương án theo chi phí trong từng kênh. Mỗi tiền tố lưu hai phương án có điểm cao nhất thuộc hai khách khác nhau. Với một lượt đã chọn, dùng tìm kiếm nhị phân để tìm tiền tố còn đủ quỹ và chọn người khác. Hai ứng viên đủ vì chỉ có một khách cần loại. Không ghép hai lượt cùng kênh nếu kênh đó chỉ cho một lượt. Thời gian $O(m\log m)$, bộ nhớ $O(m)$. Bộ kiểm quét chi phí theo chiều giảm, thêm các lựa chọn vừa quỹ vào hai hàng đợi ưu tiên, tạm lấy ra lựa chọn trùng khách rồi hoàn lại.

### Trạng thái thưa

Nếu hai lớp trên không áp dụng, dùng quy hoạch động chỉ lưu các bộ (số tin nhắn, số thông báo ứng dụng, quỹ đã dùng) đạt được. Đi từng khách, có thể giữ nguyên hoặc thêm đúng một phương án vừa quỹ và lượt. Với cùng số lượt từng kênh, bỏ trạng thái cần nhiều quỹ hơn mà điểm không cao hơn. Mọi cách nối tiếp từ trạng thái bị loại đều áp dụng được cho trạng thái thay thế với điểm ít nhất bằng. Quy tắc này không cho phép so hai trạng thái khác lượt tùy tiện.

Khi mỗi khách chỉ có một lựa chọn có ích, có thể gom theo chi phí và kênh. Với chi phí $b>0$, giữ tối đa $\min(K_c,\lfloor B/b\rfloor)$ ứng viên có điểm cao nhất trong nhóm. Khi chi phí bằng 0, chỉ cần giữ $K_c$. Thay khách bị loại bằng người còn lại cùng nhóm không đổi tài nguyên. Nếu một khách còn lựa chọn khác, lập luận này không luôn đúng, nên mã tắt phép gộp cho cả đề.

Bộ giải dừng chuyên biệt khi đã xét quá 150.000 cặp trạng thái và phương án hoặc vượt 2.048 trạng thái sau lọc. Bộ kiểm duyệt ngược thứ tự khách hoặc nhóm và không cắt theo quan hệ trội. Giới hạn ở 500.000 cặp và 8.192 trạng thái đầu một tầng. Nếu đạt giới hạn mà không xác nhận được giá trị, không dùng kết quả đó để công nhận tối ưu. Cần so với v0 khi chứng cứ khác chưa đủ. Không có bảo đảm đa thức cho bài nguyên tổng quát.

## Cô lập đầu vào khi bộ giải gặp lỗi

Trước khi gọi các bộ giải, kiểm cấu trúc đề bằng `dispatch.audit.validate` rồi giữ biểu diễn JSON chuẩn. Mỗi lần gọi v1, v0 hoặc bộ giải nguyên chuyên biệt nhận bản sao sâu riêng. Nếu trả về thành công, đối chiếu cả cấu trúc với đề gốc và biểu diễn JSON với bản đã lưu. So bằng Python đơn thuần không phân biệt `False` và số nguyên 0. JSON đơn thuần lại có thể mã hóa một bộ giá trị và một danh sách cùng cách. Sai một trong hai phép kiểm thì loại kết quả.

Nếu một bộ giải đổi dữ liệu rồi báo lỗi, bỏ luôn bản sao đó. Những bộ giải còn lại nhận dữ liệu ban đầu. Các lỗi thời gian chờ dưới dạng `TimeoutError` cũng được xử lý theo cách này. Không có đồng hồ cưỡng chế dừng một bộ giải bị treo. Biện pháp này xử lý lỗi trong chương trình tin cậy. Không cách ly tiến trình, không chống thư viện độc hại, không bảo vệ nếu bên gọi tự sửa đồng thời dữ liệu gốc hoặc tiến trình bị hệ điều hành kết thúc.

## Kiểm tra độc lập và nguồn gốc lịch

`review.verify(problem, result, record)` kiểm đầu vào, từng lịch, từng chứng nhận giá, các phép loại trừ, giá trị chính xác nếu có, lựa chọn khi hòa và trường hợp phải gọi v0. Mô-đun kiểm không nhập bộ giải số. Ghi nhận một lịch là v0 trong tệp chưa tự chứng minh đúng nguồn gốc của lịch. Muốn đối chiếu, cung cấp thêm `reference` từ một lần chạy v0 độc lập trên đúng đề. Hàm kiểm sẽ so toàn bộ đầu ra v0 khi có trong sổ, kiểm lại bất đẳng thức điểm và ghi `reference_checked=True`. Đo phát triển luôn thực hiện đối chiếu này.

Kết luận `optimal` chỉ dành cho trường hợp cận phụ chạm điểm. Kết luận `compared` cho biết đã so với lịch v0 hợp lệ nhưng vẫn có thể tồn tại lịch tốt hơn. `degraded` cho biết không đủ điều kiện bảo vệ điểm. Trường `status` chuẩn vẫn chỉ là `BOUND_MET` nếu điểm bằng cận giá chuẩn, còn lại luôn là `FEASIBLE`. Vì vậy `guard_grid_optimal` và `FEASIBLE` có thể cùng xuất hiện, mỗi nhãn thuộc một tầng kiểm khác nhau.
