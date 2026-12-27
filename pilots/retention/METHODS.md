# RDL-29 · Định nghĩa, giả định và kiểm chứng

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

[Báo cáo](README.md) · [Giao thức chốt trước](PROTOCOL.md) · [Sổ nguồn ngày 27/12/2026](sources.csv)

## Vì sao dùng hai đợt?

[Đánh giá lợi ích cả khi thử và khi mở rộng](https://arxiv.org/pdf/1811.00457) nêu chi phí cơ hội của việc dùng một phần quần thể để học. Ở đây hai đợt gồm hai nhóm người riêng, kích thước cố định. Không dùng mô hình cỡ mẫu tối ưu của nghiên cứu đó. [Nghiên cứu thay đổi theo thời gian giữa thử nghiệm](https://arxiv.org/pdf/2511.21282) gợi ý xem lại giả định đồng nhất giữa các kỳ. Các độ sốc cụ thể trong bài đều là giả định D, tách khỏi các nguồn phương pháp mức C.

[Bộ sinh](population.py) tách một hạt thành bốn luồng. Một luồng sinh thử nghiệm lịch sử P10, hai luồng cho hai quần thể bằng `make_world`, một luồng cho đồng xu và thời điểm nhãn trưởng thành. Mỗi quần thể có biến động nhu cầu chung riêng và hệ số riêng từng người. Dữ liệu hai đợt độc lập khi tạo, còn danh sách cùng dùng một mô hình đã học. Cùng mã số ở hai đợt không chỉ cùng một người. Thay biến ẩn ở đợt sau không thể thay sổ quan sát ở đợt đầu.

[API](api.py) dùng nguyên [bộ học và quy tắc giá trị RDL-25](../../studies/retention/METHODS.md). Không dùng lại kết quả hoặc hạt đã đánh giá. Với $m_i=70+\min(200,0{,}009\,s_i)$, $s_i$ là chi tiêu tháng tính theo nghìn đồng, giá trị dự báo của nhánh $a$ so với không hỗ trợ là $m_i(q_{ia}-q_{i0})-5$. Chỉ xét người đồng ý, ít hơn hai liên hệ gần đây, mức hoạt động tối đa 0,65 và mức giảm từ 0,08. Lấy nhánh tốt nhất của mỗi người, xếp các lãi dương giảm dần, phá hòa theo ngày sớm rồi mã nhỏ. Giới hạn lần lượt là 260 và 1.300.

## Đại lượng ước tính trong thí điểm

Gọi $I$ là toàn bộ danh sách ưu tiên ở đợt đầu, $n=|I|$, $a_i$ là hành động dự kiến. Nhánh đối chứng không hỗ trợ. Mỗi người có xác suất nhận hỗ trợ $1/2$. Ghép người có cùng nhóm quen số và cùng nhánh dự kiến theo $m_i q_{i0}$, mỗi cặp nhận một đồng xu. Người lẻ là một khối riêng với đồng xu riêng. Không bỏ hồ sơ lẻ. Tối đa bốn người lẻ, vì vậy khi $n=260$ có nhiều nhất 132 liên hệ. Tổng chi khi đó tối đa $132\times5+120+0{,}5\times260=910$ nghìn, dưới 1.300. Đối chứng làm ngay dùng tối đa 260 liên hệ, không mất phí quản lý thử.

[Bài về hiệu chỉnh trong thử nghiệm ghép cặp](https://arxiv.org/pdf/2302.04380) mô tả phân công dựa trên đặc trưng có trước can thiệp. Mô phỏng này dùng cặp và khối lẻ, cùng sai số theo khối tự tính. Không áp dụng kết luận tối ưu từ bài báo. Giả định một phiên bản mỗi hành động, không lan truyền tác động, không bỏ nhãn và không đổi cách chọn sau khi đọc kết quả. Đồng xu độc lập với mọi kết quả tiềm năng. Xác suất $p_{ia}$ ở dưới có điều kiện trên cả nhu cầu ẩn của lượt. Chỉ bộ chấm biết đại lượng này.

Mục tiêu là lãi tăng thêm trung bình trên **toàn danh sách được chọn** nếu tất cả nhận hỗ trợ dự kiến, so với tất cả không làm.

$$
D=\frac{1}{n}\sum_{i\in I}\{m_i(p_{ia_i}-p_{i0})-5\}.
$$

Đây là giá trị biên để xét mở đợt sau. Toàn bộ chi phí quản lý thử được trừ trong sổ lợi ích hai đợt, không tính lại vào $D$. Ký hiệu $Z_i$ là chỉ định hỗ trợ và $Y_i$ là nhãn quan sát của đúng nhánh được phân công. Dùng dự báo lịch sử $q$ đã khóa, tính

$$
R_i=2m_i\{Z_i(Y_i-q_{ia_i})-(1-Z_i)(Y_i-q_{i0})\},
$$

$$
\widehat D=\frac1n\sum_{i\in I}\{m_i(q_{ia_i}-q_{i0})-5+R_i\}.
$$

Khi cố định danh sách, dự báo và xác suất phản thực, $\mathbb E[2Z_iY_i]=p_{ia_i}$ và $\mathbb E[2(1-Z_i)Y_i]=p_{i0}$. Suy ra $\mathbb E[\widehat D]=D$, kể cả khi $q$ dự báo kém. Điều này chỉ đúng cho mẫu đợt đầu và người được chọn. Tác động lên khả năng duy trì dùng cùng công thức với $m_i=1$ và phí bằng 0. Xem [căn cứ AIPW và phân biệt hiệu chỉnh với giá trị chính sách](../../studies/retention/METHODS.md).

## Hai cận dưới cho một lần xem

Với khối $b$ có một hoặc hai người, đặt $T_b=\sum_{i\in b}R_i$. Hai chỉ định trong một cặp phụ thuộc nhau. Các khối độc lập khi cố định toàn bộ đặc trưng và nhiễu nhu cầu chung, do đồng xu và biến đều tạo nhãn độc lập giữa khối.

**Cận chuẩn xấp xỉ.** Dùng

$$
L_N=\widehat D-z_{1-\alpha}\frac{\sqrt{\sum_b T_b^2}}n.
$$

Kỳ vọng của $\sum_b T_b^2$ không nhỏ hơn $\sum_b\operatorname{Var}(T_b)$. Tính chất này không bảo đảm bao phủ đúng ở mẫu nhỏ. Một mẫu ít biến thiên thậm chí có thể cho sai số ước lượng bằng 0. Chỉ tính khi có ít nhất 12 khối và có cả hỗ trợ lẫn đối chứng. Ngưỡng 12 là quy ước mô phỏng, không phải điều kiện đủ của xấp xỉ chuẩn.

**Cận Hoeffding.** Với từng dòng, bốn giá trị có thể của $R_i$ thuộc tập

$$
2m_i\{-q_{ia_i},1-q_{ia_i},q_{i0}-1,q_{i0}\}.
$$

Gọi $w_i$ là hiệu lớn nhất trừ nhỏ nhất và $W_b=\sum_{i\in b}w_i$. Miền giá trị của $T_b$ không rộng hơn $W_b$. Áp dụng [bổ đề Hoeffding và bất đẳng thức cho tổng độc lập](https://ai.stanford.edu/~gwthomas/notes/concentration.html) ở cấp khối cho một phía cho

$$
L_H=\widehat D-\frac{\sqrt{\tfrac12\log(1/\alpha)\sum_b W_b^2}}{n},
\qquad \Pr(L_H>D)\le\alpha.
$$

Tính tổng độ rộng từng người có thể rộng hơn miền thực sự của một cặp, vì không thể cùng nhận hỗ trợ. Điều này làm cận bảo thủ. Cận áp dụng cho $D$ ở một mốc cố định, dưới các giả định đã nêu. Cận không dự báo kết quả kỳ sau và không dùng cho việc xem liên tục.

**Quy tắc nhiều chỉ số.** [Nghiên cứu quyết định nhiều chỉ số](https://arxiv.org/pdf/2402.11609) tách các mục tiêu quyết định và kiểm soát nguy cơ. Trong bài này `group` yêu cầu cả lãi ròng và tác động duy trì dương ở từng nhóm được mở. Chia 0,05 cho bốn cận một phía nhằm xét đồng thời hai chỉ số tại hai nhóm. Đây là cách bảo thủ cho cả họ cận. Vì từng cận dùng xấp xỉ chuẩn, quy tắc không có bảo đảm Bonferroni chính xác trên mẫu hữu hạn. Không thử lại khi thiếu nhãn hoặc bỏ người có nhãn muộn.

## Sổ lợi ích, chi phí và phản tác dụng

Nếu $C_1,C_2$ là người thực sự nhận hỗ trợ mỗi đợt và $H$ là phí quản lý thí điểm, điểm chính là

$$
S=\sum_{j=1}^2\sum_{i\in C_j}
\{m_i(p_{ia_i}-p_{i0})-5\}-H.
$$

Đặt $H=0$ cho làm ngay và không làm, $H=120+0{,}5n$ cho bốn cách thử. Dù dừng mở rộng, lợi ích và tổn thất trên người nhận hỗ trợ ở đợt đầu vẫn được tính. Đây là cách chấm dựa trên danh sách thực sự chọn và xác suất ẩn, giảm nhiễu so với chỉ đếm kết quả phát sinh. Không dùng $S$ để ra quyết định. Trung bình qua các lần mô phỏng và cách ra quyết định mới là đối tượng so sánh. Không diễn giải riêng các lượt đã quyết định mở như một thử nghiệm không qua chọn lọc.

[Bộ chấm](experiment.py) công bố thêm tiền phát sinh nếu thay xác suất bằng nhãn nhị phân $\mathbf1\{U_i<p_{ia}\}$, dùng chung $U_i$ cho các nhánh của một người. `harmful` đếm $p_{ia_i}<p_{i0}$. `realized_backfire` đếm trường hợp nhãn có hỗ trợ bằng 0 và nhãn không hỗ trợ bằng 1 trong phép ghép này. Đổi cách ghép có thể đổi chỉ số sau dù xác suất biên không đổi. `unprofitable` đếm lợi ích chưa bù phí liên hệ riêng. Không trừ tiếp một khoản hại khi lãi đã dùng hiệu xác suất.

Trong [tệp tổng hợp](summary.json), `pilot` và `later` là trung bình theo hạt, nhưng `groups` là **tổng số đếm và tổng giá trị** của từng nhóm qua tất cả hạt. Phí quản lý dùng chung không chia cho nhóm. `opened_negative` đếm đợt sau thực sự lỗ dù đã mở, `closed_positive` đếm dừng toàn bộ khi đợt sau có thể lãi nếu hỗ trợ toàn danh sách. Trường `group_decisions` xét từng nhóm. `later_gap_if_group_effects_known` lấy tổng phần dương của lãi hai nhóm trên toàn danh sách đợt sau, trừ lãi theo quyết định thực tế. Đây là chênh so với người biết trước giá trị ẩn từng nhóm, không thể dùng ở ngày quyết định.

Mục `posthoc_break_even` là kiểm tra riêng sau lượt 4101. Mỗi hạt dùng luồng bổ sung để thay đồng xu và nhãn 64 lần, không đưa các lần lặp vào 30 cặp so chính. Khi đặt xác suất đối chứng 0,4 và nhánh còn lại $0{,}4+5/m_i$, mọi người đều có lãi kỳ vọng biên bằng 0. Phí quản lý vẫn có thật trong mô phỏng nhưng không ảnh hưởng quy tắc mở vì đã chi. Trường hợp này chỉ thử quyết định ở ranh giới hòa vốn, không thay thế thử nghiệm về tác động âm.

## Khả năng tái kiểm

- [Nguồn dữ liệu](population.py) sinh hồ sơ, nhãn lịch sử, biến ẩn và đồng xu. `input_hash` bao gồm thông tin hai đợt, lịch sử và đồng xu, không gồm nhãn mới hoặc dữ liệu ẩn. Đây là dấu dữ liệu để phát lại, không phải thông tin được đưa cho quy tắc mở.
- [Bộ kiểm](validator.py) đọc trọng số đã lưu và dùng phương trình gradient của [bộ kiểm RDL-25](../../studies/retention/audit.py). Sau đó tính lại thứ tự, điều kiện, nhánh, phân công cặp, phân bố kết quả, cận từng nhóm theo số học vô hướng, sổ tiền và số người. Nó không gọi bộ học, bộ xếp hạng hay quy tắc mở. Dùng cùng trình sinh dân số nên không xác minh được mọi giả định chung.
- [Lệnh tái lập](development.py) kiểm JSON từng hạt, tổng hợp và so lại toàn bộ số với dung sai của bộ kiểm. CSV được so sau làm tròn sáu số thập phân. `summary.json` ghi dấu của mã, giao thức và phụ thuộc, không tính hướng dẫn hoặc tệp kiểm thử.
- Với $h$ dòng lịch sử, $n_1,n_2$ hồ sơ hai đợt và $k$ người thí điểm, sau chi phí học trên $h$ dòng như RDL-25, xếp hạng tốn $O(n_1\log n_1+n_2\log n_2)$, ghép và lập thống kê $O(k\log k)$, bộ nhớ tuyến tính khi số cột và quy tắc cố định. Các lần thử hòa vốn chỉ dùng sổ thí điểm. Không đo tải sản xuất.
