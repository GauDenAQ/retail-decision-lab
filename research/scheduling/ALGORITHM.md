# Thuật toán lập lại lịch và giới hạn chứng minh

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Bản nghiên cứu dùng cùng [hợp đồng](../../dispatch/CONTRACT.md) và [mô hình của bản gốc](../../dispatch/ALGORITHM.md). Một khách chỉ nhận một đề xuất. Mỗi cuộc gọi phải gán đúng một nhân viên có kỹ năng, cùng vùng và còn đủ phút. Phí liên hệ đã trừ trong lợi ích. Khoản giữ chỗ là ràng buộc. Mỗi khách cũ còn quyền liên hệ bị tính tối đa một khoản phí xáo trộn. Lập kế hoạch cho một kỳ 30 ngày, không xếp giờ gọi hay biết trước hiệu quả khi thực hiện.

## Dùng cấu trúc chung giữa các khách

Đặt $S_0$ bằng điểm lịch trống. Điểm cả lịch là $S_0+\sum r_{ia}$ với $r_{ia}$ là lợi ích tăng thêm khi ghép đề xuất $i$ với người $a$. Dùng người rỗng cho tin nhắn hoặc ứng dụng. Với khách cũ, cộng lại phí hủy rồi trừ phí đổi tương ứng. Có thể bỏ cột tăng điểm không dương khi tìm điểm cao nhất vì cho phép bỏ khách và mọi lượng tài nguyên tiêu thụ đều không âm. Không bảo đảm tìm tất cả lịch đồng hạng.

Nếu chỉ còn kênh số và có nhiều khách lặp mẫu, [blocks.py](blocks.py) gom theo **toàn bộ** danh sách bộ ba (kênh, khoản giữ chỗ, điểm tăng), giữ cả số lần lặp. Vùng không ảnh hưởng kênh số. Hiệu ứng của lịch cũ đã vào điểm tăng. Nhóm $h$ khách tạo một biến đếm nguyên không âm cho mỗi vị trí trong danh sách, với tổng không vượt $h$.

Mọi lịch gốc cho một hệ đếm hợp lệ. Ngược lại, duyệt các vị trí, giao đúng số lượng cho những khách riêng biệt chưa được dùng trong nhóm. Như vậy giữ nguyên cả điểm lẫn tài nguyên. Bài tuyến tính nới lỏng cũng tương đương vì có thể chia đều tỷ lệ giữa các khách cùng nhóm. Bật gộp khi có ít nhất 96 cột, không có cuộc gọi và số nhóm tối đa bằng nửa số khách có cột. Giới hạn tìm nguyên là 32 nút.

## Cố định tạm rồi kiểm lại bằng giá

[relaxation.py](relaxation.py) tìm giá khởi đầu cho quỹ và ba hạn mức kênh trong bài có hơn 850 cột. Trước hết bỏ qua nhân sự. Chuẩn hóa quỹ theo chi phí trung bình, điểm theo trung vị điểm tăng, mỗi mẫu số ít nhất một. Nếu $a_{ij}$ là tài nguyên đã chuẩn hóa của phương án $j$ cho khách $i$, $H$ là hạn mức và $v_{ij}$ là lợi ích đã chuẩn hóa, tối thiểu hóa xấp xỉ trơn dưới đây trên $\lambda\ge 0$.

$$
F(\lambda)=
\frac{H^\top\lambda+\theta\sum_i
\log\left(1+\sum_j\exp((v_{ij}-a_{ij}^\top\lambda)/\theta)\right)}{n}.
$$

Số 1 trong log tương ứng bỏ khách. Để tránh tràn, trừ giá trị cực đại trước khi lấy hàm mũ. Đạo hàm bằng chênh lệch giữa hạn mức và mức dùng bình quân theo trọng số mũ, chia cho $n$. Dùng [L-BFGS-B của Byrd và cộng sự, 1995](https://epubs.siam.org/doi/10.1137/0916069) tối đa 22 vòng với $\theta=0{,}006$. Giá này chỉ giúp chọn nhóm khách để giải thật.

Chỉ tạm chốt một đề xuất số hoặc bỏ khách nếu lợi thế so với lựa chọn thứ nhì lớn hơn 2% đơn vị điểm chuẩn hóa. Không tạm chốt cuộc gọi. Phần còn lại vào LP thưa của bản gốc. Dùng đơn hình đối ngẫu dưới 3.000 cột lựa chọn và phương pháp điểm trong từ ngưỡng đó trở lên. Thử lại với tiền xử lý nếu lần đầu không thành công. Khi đã chốt cuộc gọi và cần tính lại giá cho kênh số, có thể dùng giá LP trước với cửa sổ bằng 1,6% điểm tăng trung bình.

**Điều kiện mở lại.** Ở giá tài nguyên $p$ từ bài con, xét từng lựa chọn đầy đủ, kể cả bỏ khách với giá trị 0. Nếu một khách cố định có lợi nhuận sau giá thấp hơn phương án khác hơn $10^{-7}$, mở lại tất cả phương án của khách đó. Khi tính chính xác, nếu không cần mở ai và đã giải tối ưu LP con thì ghép các lựa chọn cố định vào cho một nghiệm tối ưu LP gốc. Thật vậy, giá trị đối ngẫu tốt nhất của từng khách cố định bằng phần lợi thêm đã chọn trừ chi phí tài nguyên. Cộng lại hạn mức và giá trị đối ngẫu của khách làm tăng cận đúng bằng điểm ghép thêm. Bài gốc có nghiệm khả thi đạt giá trị này. Đây là ứng dụng nguyên lý tách phần riêng và ràng buộc chung của [Dantzig và Wolfe, 1960](https://doi.org/10.1287/opre.8.1.101). Mã thực thi mở theo khách.

Nếu dùng quá tài nguyên, LP con lỗi, không còn cột để định giá hoặc sau ba lần vẫn còn vi phạm, mở toàn bộ. Cố định tạm **chỉ áp dụng trong LP**. Các bước nguyên vẫn xét toàn bộ cột hợp lệ trước khi lọc. Sai số số thực có thể làm giá kém đi. Luôn tính lại cận theo đúng hợp đồng bằng số nguyên Python với $D=10^6$.

## Đề xuất có khoản giữ chỗ lớn

Giả sử LP chọn 35% một đề xuất cần giữ chỗ 220.000 đồng. Nhận hay từ chối nguyên lượt sẽ thay đổi mức quỹ còn lại khoảng 143.000 hoặc 77.000 đồng so với nghiệm phân số. Những thay thế nhỏ ở sát giá tối ưu cũ có thể không đủ bù. [solver.py](solver.py) phát hiện cột số có trọng số trong $(10^{-7},1-10^{-7})$ và mức giữ chỗ lớn hơn sáu lần trung vị toàn bộ cột còn lại, với trung vị sàn bằng một đồng.

Tách đôi ở cột như vậy có chi phí lớn nhất, thử nhánh gần trọng số LP trước. Nhận cột thì trừ quỹ và lượt, loại mọi cột cùng khách, cộng lại điểm tăng của cột. Bỏ cột chỉ loại chính cột đó. Khi rút quỹ hay hạn mức, loại tiếp các cột không còn thực hiện riêng lẻ được. Tính lại giá mỗi nhánh và dừng chia sau ba tầng. Có thể dừng tìm lịch ở nhánh nếu cận nguyên không vượt điểm đã biết. Cả hai nhánh gồm mọi khả năng và rời nhau. Chứng nhận phụ kiểm cả hai, kể cả nhánh đã dừng.

## Phân nhân viên và ghép hai nửa khách kênh số

Nếu LP chỉ định nguyên các cuộc gọi và ghép đủ, dùng tập gọi đó làm điểm xuất phát. Nếu không, trừ giá giữ chỗ và lợi ích sau giá tốt nhất của các kênh số khỏi điểm mỗi cuộc gọi. Giải bài nguyên riêng các cuộc có phần tăng thêm dương, tối đa 1.200 cột và 12 nút. Khi quá ngưỡng, dựng lịch từ trọng số LP. Kiểm từng lượt bằng số nguyên, sau đó có thể tính lại giá kênh số cho quỹ còn lại. Bước này không giả định phân rã bài nguyên theo kênh là chính xác.

Với tập gọi đã ấn định, [digital.py](digital.py) chọn cho mỗi khách còn lại phương án có lãi cao nhất sau giá, kể cả bỏ khách. Gọi đó là phương án mốc. Mỗi thay thế có tổn thất $d\ge0$ bằng hiệu giữa lãi mốc và lãi thay thế. Mốc độc lập có thể vượt quỹ hoặc lượt. Chỉ dùng các hiệu tài nguyên có dấu khi ghép rồi kiểm lại lịch thật.

Sắp khách theo tổn thất nhỏ nhất khi thay đổi, chia xen kẽ thành hai nửa. Dùng ý tưởng chia đôi bài ba lô của [Horowitz và Sahni, 1974](https://doi.org/10.1145/321812.321823) và mở rộng cách liệt kê tổng con nhỏ nhất của [Chao Xu, 2017](https://chaoxu.prof/posts/2017-04-20-list-the-smallest-k-subset-sums.html) sang nhiều phương án loại trừ nhau.

- Một trạng thái là dãy khách thay đổi với chỉ số tăng và một lựa chọn thay thế cho mỗi khách. Khởi đầu bằng dãy trống rồi thay khách đầu bằng phương án rẻ nhất về tổn thất.
- Từ dãy kết thúc ở khách $i$, có thể tăng hạng phương án cuối, nối khách $i+1$ với phương án rẻ nhất, hoặc thay vị trí cuối thành $i+1$ nếu vị trí cũ cũng dùng phương án rẻ nhất.
- Mỗi con có tổn thất không giảm. Mỗi dãy không rỗng có duy nhất một cha. Nếu phương án cuối không đứng đầu thì giảm hạng. Nếu đứng đầu và chỉ số trước liền kề, bỏ vị trí cuối. Trường hợp còn lại lùi chỉ số cuối một đơn vị. Riêng dãy một khách đầu, phương án đầu là con của dãy trống. Hàng đợi ưu tiên vì vậy sinh theo thứ tự mà không cần tập đánh dấu.

Nhóm nửa phải theo đúng thay đổi lượt tin nhắn và ứng dụng. Trong mỗi nhóm, sắp chi tăng dần và giữ các điểm cực đại liên tiếp. Với từng trạng thái trái, dùng tìm kiếm nhị phân lấy điểm phải tốt nhất còn vừa quỹ và hạn ngạch. Thử trước trường hợp dùng hết lượt. Nếu để thừa một lượt đã tốn nhiều hơn khoảng cách có thể cải thiện, bỏ qua các nhóm thừa lượt. Lấy lần lượt tối đa 64, 512 và 4.096 trạng thái mỗi nửa. Dừng sớm khi cả phần chưa sinh lẫn các nhóm đã bỏ đều không thể cải thiện. Chặn 160.000 lần xét nhóm phụ trong mỗi lượt ghép. Nếu chạm giới hạn mà chưa loại hết khả năng, giữ lịch tốt nhất tìm được.

Để sinh $K$ trạng thái trên một nửa sau khi sắp khách, cần $O(K\log K)$ thời gian và $O(K)$ bộ nhớ cho hàng đợi cùng các liên kết cha. Nếu có $G$ nhóm phải, chi phí ghép không chặn tối đa $O(KG\log K)$ ngoài chi phí sắp xếp. Số cấu hình đầy đủ vẫn tăng theo hàm mũ.

## Kiểm lại lựa chọn cuộc gọi

Ở quy mô đến 1.600 khách, nếu chỉ còn tối đa năm khách có nhiều lựa chọn về cuộc gọi trong ngưỡng có thể cải thiện, [patterns.py](patterns.py) thử các tổ hợp. Bỏ ngay tổ hợp có tổng tổn thất tối thiểu vượt ngưỡng. Với số cuộc từng sản phẩm $(d_0,d_1,d_2)$ ở một vùng đã biết, xét nhân viên lần lượt. Trạng thái quy hoạch động là số cuộc mỗi loại đã xếp, lưu số cuộc cũ tối đa có thể giữ đúng người.

Mỗi nhân viên được thử tất cả mẫu $(b_0,b_1,b_2)$ đáp ứng kỹ năng và $12b_0+16b_1+20b_2\le T_a$. Nếu có $h_{ak}$ cuộc cũ loại $k$ thuộc người này vẫn giữ đúng đề xuất, nhận thêm $\sum_k\min(b_k,h_{ak})$ cuộc khớp. Các cuộc khớp ở từng người rời nhau. Mọi cuộc còn lại hoán đổi tự do trong nhóm vùng và sản phẩm. Vì vậy công thức đạt cực đại chính xác cho tập cuộc gọi đã cho. Mỗi tầng có tối đa $\prod_k(d_k+1)$ trạng thái.

Bỏ bước này nếu một vùng quá 24 cuộc hoặc 16 nhân viên đủ điều kiện. Tối đa sáu lần giải tiếp phần kênh số với 1.024 trạng thái mỗi nửa. Khi chưa loại hết khả năng, thử bài nguyên chung theo hai cửa sổ 42 và 150 khách có tổn thất thay đề xuất thấp, lần lượt 16 và 32 nút. Khi quá 600 khách tự do thì thu về một lân cận, không bảo đảm giữ nghiệm tối ưu. Cuối cùng rà toàn bộ khách chưa có lịch theo phần lợi tăng thêm từ cao xuống thấp để tận dụng quỹ và lượt thừa. Nếu gặp lỗi số, bộ nhớ hay thư viện, thử lại bằng bộ giải gốc và ghi nhãn `v0_`. Không sử dụng trạng thái kết thúc MIP như một chứng nhận.

## Cận gốc và chứng nhận riêng

Đầu ra chuẩn vẫn có sáu trường. Đặt $p$ là dãy giá không âm đã nhân với $D$, $H$ là hạn mức và $u_{ij}$ là lượng tài nguyên của phương án $j$ cho khách $i$. Xét cả phương án bỏ với điểm và chi phí bằng 0. Gọi $M_i=\max_j(Dr_{ij}-p^\top u_{ij})$ và $U=DS_0+p^\top H+\sum_i M_i$. Cận chuẩn là $\lfloor U/D\rfloor$. Đối với mọi lịch khả thi có điểm $S$,

$$
U-DS=\sum_i\left(M_i-Dr_{ij(i)}+p^\top u_{ij(i)}\right)
+p^\top\left(H-\sum_i u_{ij(i)}\right)\ge0.
$$

Chỉ ghi `BOUND_MET` nếu điểm chạm cận này. [certificate.py](certificate.py) không nhập mã tìm nghiệm hay thư viện số. Trước hết gọi bộ kiểm chuẩn của dự án. Sau đó, nếu có cây, kiểm mỗi phép chia nhận hoặc bỏ một đề xuất số chưa bị loại. Khi nhận, kiểm đủ quỹ và hạn mức, tự tính điểm tăng cả phí thay đổi, cập nhật hạn mức và loại khách tương ứng. Khi bỏ, chỉ xóa một đề xuất. Duyệt cả hai nhánh hoặc từ chối cây. Kiểm cấu trúc, miền của từng giá và dựng lại tử số từng lá bằng cách trực tiếp thử mọi nhân viên đủ điều kiện trên mỗi đề xuất. Cận chia nhánh là giá trị nhỏ hơn giữa cận chuẩn và cận lớn nhất trong các lá.

**Phép loại trừ ở lá.** Với điểm đã tìm được $L$, một lịch tốt hơn phải đạt tối thiểu $L+1$. Nếu $U<D(L+1)$ thì chứng cứ giá đã đủ. Nếu chưa, mỗi mất mát so với lựa chọn tốt nhất của khách sau giá không được vượt $T=U-D(L+1)$. Tổng các mất mát cũng không vượt $T$ vì vế phải đẳng thức vừa nêu có từng số hạng không âm.

Cho mỗi đề xuất, thay tác động của nhân viên bằng giá trị tốt nhất sau giá phút, xét cả phí bàn giao. Gọi $w_{ij}$ là giá trị này trên thang $D$. Bỏ ràng buộc phút và cộng $p_\text{phút}^\top H_\text{phút}$ vào hằng số. Mọi lịch khả thi có điểm trên thang $D$ không vượt hằng số đó cộng $DS_0+\sum_i w_{ij(i)}$. Giữ nguyên ngân sách và lượt. Nếu ngay cả bài nới lỏng này không đạt $D(L+1)$ thì không có lịch tốt hơn trong lá.

Kiểm bằng cách lọc các phương án có mất mát trên $T$. Tách các lựa chọn bắt buộc khi khách còn đúng một phương án. Chia các khách còn lại thành hai nửa và liệt kê đầy đủ bằng cách nhân lần lượt với từng danh sách lựa chọn. Mỗi nửa đã dùng các lượng tài nguyên không âm, nên nhánh vượt quỹ, lượt hoặc tổng mất mát không thể trở lại khả thi. Ghép theo ba hạn mức kênh và truy vấn điểm cao nhất ứng với quỹ còn lại. Không gọi hàng đợi ưu tiên của bộ tìm lịch. Phép tính chỉ dùng số nguyên.

- `price`, `forced`, `enumerated` lần lượt là cận giá đủ chặt, lựa chọn bắt buộc tự mâu thuẫn hoặc đã loại được mọi cải thiện bằng liệt kê.
- `open` nghĩa là bài nới lỏng còn đạt ngưỡng. Có thể cách ghép người thật không thực hiện được.
- `width_limit`, `state_limit`, `pair_limit` tương ứng quá 400 khách tự do, quá 16.384 trạng thái một nửa hoặc quá 409.600 lần xét nhóm ở một lá theo mặc định. Khi chạm giới hạn, giữ nguyên cận giá lá đó.

Chỉ báo `proved` ngoài hợp đồng khi lấy lớn nhất trên mọi lá đã kiểm rồi giao với cận chuẩn cho cận bằng đúng $L$. Chứng cứ này xác nhận điểm tối ưu của mô hình dự báo. Không xác nhận lịch là duy nhất, thời lượng thực tế, hiệu quả ngân hàng hay mức tối ưu sau khi thực hiện. Cách diễn giải không thay đổi nhãn của bộ lập lịch.
