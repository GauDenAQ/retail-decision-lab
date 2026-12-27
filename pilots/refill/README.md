# RDL-41 · Khi máy cạn, số bó đã rút cho biết gì về cầu?

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Kết quả phát triển.** Trên cùng 30 hạt giả lập, cập nhật lịch từ số bó có sẵn và đã rút giúp giảm chi phí trung bình so với lịch nhiều kịch bản cố định ở cả ba tình huống. Phần xử lý cạn máy hữu ích nhất khi cầu bật tăng sau một tuần thấp. Khi cầu giảm kéo dài, lịch đơn giản rẻ hơn. Ở mức gốc, cập nhật riêng tồn kho đã cho chi phí trung bình thấp hơn cả phương pháp đề xuất. Chưa có kết quả xác nhận độc lập.

Câu hỏi phát sinh từ [lịch cố định RDL-23](../../studies/inventory/README.md). Lịch dự trữ để tránh thiếu có thể tốn kém khi cầu giảm. Nhưng nếu giảm dự báo theo mọi lần số rút thấp, mô hình có thể tự củng cố sai lầm của mình. Nạp ít làm số rút bị chặn, số rút bị chặn lại dẫn tới nạp ít. Thử nghiệm tách riêng ba quyết định là cập nhật tồn, đổi dự báo và nhận biết kiểm duyệt.

## Thông tin theo thời gian

Dùng [P13](../../projects/P13/model.py) và [bộ sinh RDL-23](../../studies/inventory/spec.py) ở cấu hình chuẩn. Mỗi hạt sinh 180 máy hư cấu, sức chứa 15–39 bó, tồn ban đầu trong sức chứa và 42 ngày lịch sử. Số −1 là ô chưa có dữ liệu do trễ hoặc thiếu. Lịch sử P13 sinh từ cầu Poisson, chưa mô phỏng kiểm duyệt trước kỳ. Có kiểm duyệt ở 14 ngày thực thi. Các chỉ số ngày và máy đều bắt đầu từ 0. Không có địa chỉ, tuyến đường, mã tài sản thật hay dữ liệu nghiệp vụ.

| Chốt đầu ngày | Chính sách cập nhật đã biết | Quyết định không được đổi tiếp |
|---|---|---|
| 0 | Lịch sử đã che, tồn đầu, sức chứa, mục tiêu, phí và quỹ lượt | Ngày 0–3 của lịch `reference` |
| 4 | Có sẵn và phục vụ ngày 0–3, quỹ còn lại | Ngày 4–6 |
| 7 | Cửa sổ ngày 4–6, quỹ còn lại | Ngày 7–9 |
| 10 | Cửa sổ ngày 7–9, quỹ còn lại | Ngày 10–13 |

Tại mỗi mốc, lịch dự kiến cho toàn phần còn lại cũng được giữ làm phương án tiếp tục. Đổi phần chưa thực hiện miễn phí. Mọi chuyến trong khối đã chốt đều tính lượt và phí. Cùng thông tin đầu kỳ, các chính sách có thể thấy số rút khác nhau do chính mức nạp của mình.

Bộ chấm lấy mức từng máy bằng 75% trung bình quan sát lịch sử cộng 25% trung bình tuần gần nhất, nhân hệ số mùa chuẩn hóa P13 và hai cú sốc lognormal kỳ vọng 1 (độ lệch chuẩn trên thang log theo ngày 0,19 và theo máy 0,14). Sau khi nhân cường độ kịch bản, bộ chấm sinh số đếm Poisson. Trong mỗi cặp hạt và kịch bản, mọi phương pháp cùng một dãy cầu.

| Kịch bản | Ngày 0–6 | Ngày 7–13 |
|---|---:|---:|
| `base` | 100% | 100% |
| `shift`, giảm 60% | 40% | 40% |
| `reversal` | 40% | 160% |
| `moderate`, chỉ dùng khi phát triển để đối chiếu mức cũ | 60% | 60% |

Giữ cùng cú sốc máy và ngày giữa các tình huống. Đảo pha dùng lại nguyên dãy cầu thấp tuần đầu rồi rút lại số đếm tuần sau. Lịch ngày 7–9 buộc giống nhau giữa `shift` và `reversal` vì chưa ai quan sát ngày 7. Không gán nhãn kịch bản, hạt, cầu thật, cờ thiếu hoặc cú sốc cho bộ lập lịch. Chỉ [môi trường](engine.py) rút cầu và cắt cửa sổ. [Chính sách](policy.py) nhận hai mảng mới chứa lượng khả dụng và lượng đã phục vụ. Không truyền mảng dùng chung bộ nhớ với cầu.

## Tồn thật và mục tiêu

Gọi $I$ là tồn trước lượt, $y$ là đích nạp (0 nếu không ghé), $D$ là cầu thật. Đặt

$$
q=(y-I)^+,\quad A=I+q,\quad S=\min(A,D),\quad I'=A-S,\quad L=D-S.
$$

Mỗi máy được ghé tối đa một lần trong ngày, $0\le y\le C$ nguyên. Tổng số lượt $V\le604$ cho 14 ngày, không có hạn mức riêng từng ngày. Quỹ lần sau bằng 604 trừ số lượt **đã thực hiện**, kể cả khi $q=0$. Không lấy tiền ra khi tồn vượt đích. Thiếu cầu mất ngay, không chuyển thành nợ. Bộ lập lịch chỉ biết $A,S$ sau thực hiện. Bộ chấm mới tính được $L$.

$$
\mathrm{score}=-\left(25V+\sum_{i,t} I'_{it}+12\sum_{i,t}L_{it}
                     +12\sum_i(T_i-I'_{i,13})^+\right).
$$

Mỗi bó tồn cuối ngày tính một lần, kể cả ngày cuối. $T_i$ là mục tiêu cuối kỳ của P13. Hụt mục tiêu là khoản phạt riêng. Đơn vị chi phí và điểm là nghìn đồng mỗi kỳ. Lớn hơn là tốt hơn. Thiếu cầu hoặc hụt cuối kỳ là hậu quả tính vào chi phí, không phải vi phạm lịch. Từ $I'=I+q-S$, cộng dồn trên từng máy có tồn đầu cộng lượng nạp đúng bằng số đã phục vụ cộng tồn cuối. Vì $I' \in [0,\max(I,y)]$, giới hạn sức chứa được bảo toàn bằng quy nạp. Cộng số lượt từng khối bảo toàn hạn mức.

**Kiểm tay.** Máy có 3 bó, sức chứa 4, mục tiêu cuối 2. Ngày 0 hẹn đích 2, cầu 1. Chuyến rỗng vẫn mất 25, cuối ngày còn 2. Ngày 1 hẹn đích 3, nạp 1, cầu 4, phục vụ 3. Sau đó cầu và nạp đều bằng 0. Tổng chi phí $50+2+12+24=88$, phục vụ 4/5. Trên ngày 1, cầu 3 và cầu 4 đều cho cùng quan sát $(3,3)$.

## Sáu phương pháp và phần mới

| Khóa | Dự báo | Cách lập lịch |
|---|---|---|
| `baseline` | Điểm P13 | `model.solve` v1 cố định cả kỳ |
| `reference` | 128 đường học từ lịch sử | Đúng `candidate` cố định của RDL-23 |
| `simple` | Tỷ số rút thô đã làm trơn | Giải dự báo điểm rồi thêm hai bó có chặn trần |
| `state` | Giữ hệ số bằng 1 | Tối ưu lại theo tồn và quỹ còn lại |
| `naive` | Cùng tỷ số như `simple` | Cùng bộ lập lịch nhiều đường như `state` |
| `candidate` | Ước lượng Poisson có kiểm duyệt | Cùng bộ lập lịch nhiều đường như `state` |

Bốn dòng cuối có chung lịch mở đầu và lịch quan sát. [Dự báo RDL-23](../../studies/inventory/forecast.py) ước lượng mức $\mu_{it}$ từ nhịp 14 ngày gộp và tốc độ từng máy, đặt trọng số gấp đôi cho tuần cuối. Sai số dự báo cuốn chiếu ở ba mốc lịch sử tạo độ phân tán theo máy và 128 đường giả định $P_{ist}$. Chúng hoàn toàn tách khỏi dãy cầu bộ chấm rút.

### Ước lượng ở mỗi mốc

Trong cửa sổ vừa đóng với $w$ ngày, đặt $h=\sum\mu/(2w)$, bằng nửa lượng dự báo một ngày. Tỷ số thô là $(h+\sum S)/(h+\sum\mu)$. Mọi hệ số đều chặn trong $[0.2,2]$. Nếu tổng dự báo bằng 0, giữ 1. Với mô hình kiểm duyệt, chỉ dùng ô có $\mu>0$. Đặt $X\sim\mathrm{Poisson}(r\mu)$ riêng cho từng ô. Tối đa hóa tổng log hợp lý có phạt

$$
\ell(r)=\sum_{S<A}\log \Pr(X=S)+
        \sum_{S=A>0}\log\Pr(X\ge A)-h(r-\log r-1).
$$

Nếu $A=0$ thì mọi cầu đều sinh $S=0$. Hạng xác suất luôn bằng 1 nên không đóng góp. Nếu $S=A>0$, không phân biệt được vừa đủ với thiếu. Với $a=A$ và $\lambda=r\mu$, lấy đạo hàm đuôi Poisson theo $\lambda$ được $\Pr(X=a-1)$. Do đó

$$
r\ell'(r)=h(1-r)+\sum_{S<A}(S-r\mu)
     +\sum_{S=A>0}a\,\frac{\Pr(X=a)}{\Pr(X\ge a)}.
$$

Chia chuỗi đuôi cho khối lượng tại $a$ cho mẫu số $1+\lambda/(a+1)+\lambda^2/((a+1)(a+2))+\cdots$. Mẫu tăng nên mỗi số hạng kiểm duyệt giảm theo $r$. Khi $h>0$, toàn vế phải giảm nghiêm ngặt. Nếu dấu ở hai đầu không kẹp nghiệm, chọn đầu biên tương ứng. Nếu có nghiệm trong khoảng, chia đôi 36 lần, độ rộng cuối dưới $3\cdot 10^{-11}$. Bộ giải dùng gamma không đầy đủ chuẩn hóa và chuỗi dự phòng. Bộ kiểm dùng chuỗi dương để kiểm dấu biên hoặc điều kiện dừng ngay tại hệ số đã báo. Khi không có kiểm duyệt và mọi mức dương, công thức trở lại tỷ số thô. Đây là mô hình làm việc chung theo cửa sổ, có thể lệch do tương quan và biến động riêng của từng máy.

### Cập nhật lịch và độ phức tạp

Ba lịch nhiều đường biến từng đường tương lai thành
$\lfloor\max(0,r\mu+\sqrt r(P-\mu))+0.5\rfloor$.
[Lựa chọn của RDL-23](../../studies/inventory/policy.py) xây một lịch mỗi máy cho mỗi số lượt khả dĩ bằng quy hoạch động theo đoạn, tạm giả định tồn được đặt về đích ở đầu đoạn. Thêm lịch dự kiến từ mốc trước, tính lại chi phí **với tồn chuyển tiếp thật trên từng đường dự báo**, giữ lịch rẻ nhất từng số lượt, rồi phân bổ quỹ chung bằng quy hoạch động. Phương án tiếp tục vẫn khả thi nên tổng chi phí trên chính tập đường vừa cập nhật không tệ hơn giữ nguyên dự kiến. Kết luận này chỉ áp dụng cho tập đường hiện tại, không bảo đảm chi phí thực hiện giảm hay tối ưu toàn cục.

Với $n$ máy, $H$ ngày còn lại, $K\le H$ lượt mỗi máy, $B$ lượt còn lại, sức chứa lớn nhất $C$, $M$ đường, bước nhiều kịch bản tốn cỡ $O(nH^2(M+C)+nKH^2+nKHM+nKB)$ thời gian. Lưu các đoạn, đường, chi phí và truy vết cần cỡ $O(n(H^2+HM+KM+KH+B+C))$ phần tử. Bước ước lượng thêm $O(36nw)$ phép xử lý ô nếu coi phép tính đuôi là hằng số. Mỗi lần lập lại chỉ xử lý phần chưa chốt.


## Kết quả phát triển trên các hạt 4401–4430

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

[Giao thức riêng](PROTOCOL.md) có trước lượt tính đầu tiên và đặt câu hỏi ở mức gốc. [Giao thức chung](../CONTRACT.md) quy định phép so sánh chính toàn vòng là trung bình ba hiệu điểm trong từng hạt. Bổ sung cách gộp này sau lượt phát triển đầu, giữ nguyên kết quả riêng và mô hình. Trong 30 hạt có **30 cụm**, mỗi cụm trọng số bằng nhau. Ba tình huống cũng có cùng trọng số theo quy ước, không diễn giải như xác suất gặp ngoài đời. `moderate` đứng riêng. Khoảng t hai phía 95% dùng 29 bậc tự do, chỉ mô tả độ biến động giả lập. Chưa thực hiện kiểm định xác nhận liên nhóm.

**Hiệu điểm ứng viên trừ lịch nhiều kịch bản cố định**, nghìn đồng mỗi kỳ. Giá trị dương biểu thị tiết kiệm. Tất cả các dòng có 30 thắng, 0 hòa, 0 thua với dung sai $10^{-8}$ trên tập phát triển. Hiệu hai cực tiểu lấy điểm nhỏ nhất mỗi phương pháp trong ba kịch bản rồi mới trừ.

| Chỉ tiêu | Trung bình | Độ lệch chuẩn | Trung vị | P10 | Nhỏ nhất – lớn nhất | Khoảng t 95% |
|---|---:|---:|---:|---:|---:|---:|
| Trung bình ba hiệu | 9 297,7 | 1 112,2 | 9 353,8 | 7 893,8 | 6 824 – 11 695 | 8 882,4 – 9 713,0 |
| Hiệu hai cực tiểu | 8 389,8 | 3 414,6 | 8 199,5 | 5 247,3 | 1 719 – 15 771 | 7 114,8 – 9 664,8 |
| Gốc | 2 580,1 | 713,7 | 2 699,5 | 1 919,4 | 252 – 3 785 | 2 313,6 – 2 846,6 |
| Giảm | 16 923,1 | 850,0 | 17 045,5 | 15 795,5 | 14 702 – 18 768 | 16 605,7 – 17 240,5 |
| Đảo pha | 8 389,8 | 3 414,6 | 8 199,5 | 5 247,3 | 1 719 – 15 771 | 7 114,8 – 9 664,8 |
| Bổ sung còn 60% | 10 649,7 | 1 321,2 | 10 875,0 | 8 792,5 | 8 039 – 13 878 | 10 156,4 – 11 143,1 |

**Chi phí thực hiện trung bình**, nghìn đồng mỗi kỳ. Cột lượt gồm cả chuyến rỗng. Cột phục vụ là trung bình tỷ lệ theo bó của từng hạt. Làm tròn độc lập.

| Cầu | Lịch | Lượt | Rỗng | Chuyến | Tồn | Thiếu | Cuối kỳ | Tổng | Phục vụ |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Gốc | baseline | 604 | 1,2 | 15 100 | 19 756 | 14 114,8 | 2 938,8 | 51 909,6 | 90,20% |
| | reference | 604 | 0,4 | 15 100 | 23 738,4 | 8 526,8 | 1 472,8 | 48 838,0 | 94,08% |
| | simple | 601,1 | 0,2 | 15 028,3 | 20 639 | 9 421,2 | 2 351,2 | 47 439,7 | 93,45% |
| | state | 603,8 | 0,2 | 15 095 | 22 829,4 | 6 789,2 | 1 340,4 | 46 054,0 | 95,29% |
| | naive | 601,5 | 0,1 | 15 038,3 | 21 976,5 | 7 744,8 | 1 653,2 | 46 412,8 | 94,61% |
| | candidate | 601,8 | 0,2 | 15 045,8 | 22 644 | 7 166,8 | 1 401,2 | 46 257,8 | 95,02% |
| Giảm | baseline | 604 | 51,9 | 15 100 | 35 443,2 | 52,8 | 19,6 | 50 615,6 | 99,91% |
| | reference | 604 | 27,7 | 15 100 | 39 858,1 | 28,8 | 2,4 | 54 989,3 | 99,95% |
| | simple | 319,9 | 1,7 | 7 998,3 | 28 361,1 | 1 007,2 | 503,2 | 37 869,8 | 98,26% |
| | state | 485,5 | 16,4 | 12 136,7 | 34 654,1 | 37,2 | 2,4 | 46 830,3 | 99,93% |
| | naive | 327,0 | 2,6 | 8 175,8 | 28 560,7 | 839,2 | 431,6 | 38 007,3 | 98,55% |
| | candidate | 329,2 | 2,9 | 8 230,8 | 28 632,5 | 814 | 388,8 | 38 066,1 | 98,60% |
| Đảo | baseline | 604 | 30,9 | 15 100 | 24 032,3 | 29 867,2 | 8 102 | 77 101,5 | 79,02% |
| | reference | 604 | 17,0 | 15 100 | 27 652,5 | 21 767,6 | 6 515,6 | 71 035,7 | 84,75% |
| | simple | 474,0 | 0,4 | 11 850,8 | 22 608,7 | 32 865,2 | 7 045,2 | 74 369,9 | 76,84% |
| | state | 554,7 | 0,5 | 13 868,3 | 25 070,1 | 20 223,6 | 5 334,4 | 64 496,4 | 85,81% |
| | naive | 484,9 | 0,4 | 12 122,5 | 23 207,7 | 29 239,6 | 5 810,8 | 70 380,6 | 79,39% |
| | candidate | 551,3 | 0,5 | 13 783,3 | 25 315,8 | 21 294,4 | 2 252,4 | 62 645,9 | 84,96% |

**Đóng góp từng thay đổi.** Mỗi ô ghi hiệu trung bình `candidate` trừ đối chứng và số thắng/hòa/thua theo cặp.

| Đối chứng | Gốc | Giảm | Đảo pha |
|---|---:|---:|---:|
| baseline | +5 651,8 (30/0/0) | +12 549,4 (30/0/0) | +14 455,5 (30/0/0) |
| simple | +1 181,9 (28/0/2) | −196,3 (2/0/28) | +11 724,0 (30/0/0) |
| state | −203,8 (12/2/16) | +8 764,2 (30/0/0) | +1 850,5 (23/0/7) |
| naive | +155,0 (21/0/9) | −58,8 (7/0/23) | +7 734,6 (30/0/0) |

- **Cầu gốc.** Chỉ cập nhật tồn và quỹ đã giảm 2 783,9 so với lịch cố định. Thêm hệ số kiểm duyệt làm chi phí tăng trung bình 203,8 so với `state`, khoảng t của hiệu điểm từ −416,2 đến +8,6. Ở hạt 4404, ứng viên tốn 51 265 so với 49 099. Ước lượng hệ số từ một cửa sổ ngắn có thể phản ứng quá mức.
- **Giảm kéo dài.** So với lịch cố định, phần lớn mức giảm chi phí đến từ ít lượt và ít tồn. Phục vụ giảm 1,354 điểm phần trăm. So với `simple`, ứng viên phục vụ thêm 0,335 điểm phần trăm nhưng tốn thêm 196,3. Ở mức bổ sung còn 60%, ứng viên vẫn tốn hơn `simple` trung bình 87,7 và kém lịch cố định 2,246 điểm phần trăm phục vụ.
- **Đảo pha.** So với `reference`, lợi ích theo bốn khối là 0, +4 874,3, **−7 378,3**, +10 893,8. Cầu tăng ở ngày 7, lịch chỉ đổi được từ ngày 10. Hệ số bình quân của `naive` và ứng viên lúc đó lần lượt là 0,955 và 1,400. 7 683,7 trong 7 734,6 lợi ích so với `naive` xuất hiện ở khối cuối, gồm cả phạt tồn cuối. So với `state`, ứng viên trả ít hơn 3 082 chi phí hụt cuối nhưng nhiều hơn 1 070,8 chi phí thiếu cầu, phục vụ ít hơn 0,847 điểm phần trăm. Riêng hạt 4420 ứng viên thua `state` 2 918. Đổi trọng số phạt có thể đổi kết luận.
- **Phản ví dụ đối chứng chính.** Không có cặp phát triển thua `reference`. [Bài tự học](EXERCISE.md) dựng riêng một máy với cầu bật tăng ngay sau lần chốt đầu, ứng viên tốn 287 so với 235. Ca này không tính vào bảng.

### Khi giảm quan sát hoàn toàn do thiếu tiền

Cố định đúng cầu gốc ngày 0–3, chỉ thay trần có sẵn trong phép thử bộ ước lượng. Lần không chặn lấy $A=D+1$ để tạo đầy đủ quan sát chính xác. Chỉ thí nghiệm chẩn đoán này dùng cách dựng đó. Không thay lịch đã chấm. Đếm số hạt chuyển từ hệ số ít nhất 0,8 khi đủ cung xuống dưới 0,8 khi giới hạn cung.

| Giới hạn mỗi máy-ngày | Tỷ số thô | Hệ số kiểm duyệt | Giảm nhầm thô | Giảm nhầm có kiểm duyệt |
|---|---:|---:|---:|---:|
| Đủ cung | 0,979 | 0,979 | 0/30 | 0/30 |
| 2 bó | 0,447 | 0,938 | 30/30 | 0/30 |
| 0 bó | 0,200 | 1,000 | 30/30 | 0/30 |

Khi còn hai bó, độ lệch tuyệt đối trung bình so với hệ số lúc đủ cung là 0,532 và 0,047. Vẫn còn sai lệch. Khi không còn bó nào, giá trị 1 hoàn toàn do điều chuẩn. Không có thông tin để phân biệt cầu thấp và cầu cao. Cách xử lý này cũng có thể bỏ sót một đợt giảm thật.


## Tái lập và đọc kết quả

Từ gốc kho, dùng môi trường có [các phiên bản đã khóa](../../requirements.lock). Ví dụ PowerShell dưới đây hạn chế ghi tệp phụ và đặt một luồng trước khi nhập thư viện số.

```powershell
$env:PYTHONDONTWRITEBYTECODE = "1"
$env:OPENBLAS_NUM_THREADS = $env:OMP_NUM_THREADS = $env:MKL_NUM_THREADS = "1"
.venv/Scripts/python.exe -m pytest pilots/refill -q -p no:cacheprovider
.venv/Scripts/python.exe -c "import lab,json; from pilots.refill.api import run,audit; r=run(4401,'reversal'); print(r['disclaimer'],r['methods']['candidate'],audit(json.loads(json.dumps(r,allow_nan=False))))"
.venv/Scripts/python.exe -m pilots.refill.study
```

Lệnh cuối chỉ chạy dãy phát triển cố định trong [study.py](study.py). Mỗi lần tạo thư mục mới có dấu thời gian UTC dưới `.cache/refill/`, giữ bản ghi JSON, dấu vân tay trước lượt, các bảng và thống kê tài nguyên. Lỗi sẽ dừng lượt và giữ tệp đã ghi. Không tiếp tục từ tệp cũ.

- [pairs.json](pairs.json) lưu theo hạt các điểm, chi phí bốn khối, hệ số ba mốc, thí nghiệm giới hạn cung, SHA-256 đầu vào và từng tệp bản ghi UTF-8 gọn có LF cuối. [summary.json](summary.json) lưu đầy đủ KPI và thống kê tính từ các cặp. Phân vị nội suy tuyến tính theo vị trí $(n-1)p$.
- [manifest.json](manifest.json) ghi phiên bản, mã nguồn chuẩn hóa CRLF về LF và băm hai tệp kết quả theo byte LF. So sánh phần `source` và `output` khi tái lập cùng môi trường. Thời gian và bộ nhớ tùy máy. Lượt cuối dùng Python 3.10.7, mỗi thư viện số một luồng. 90 lần gọi API mất trung bình 0,652 giây, P95 0,754 giây, tối đa 0,845 giây. Kiểm độc lập trung bình 0,036 giây. Bản ghi lớn nhất 48 157 byte. Cả đợt kể thêm 30 lượt chẩn đoán cầu còn 60% mất 85,42 giây thực, 83,83 giây CPU và đỉnh bộ nhớ tiến trình 72,52 MiB. Từng có lượt đơn 1,279 giây trong đợt phát triển đầu. Không cam kết độ trễ dưới một giây mọi lần.
- [api.py](api.py) nhận hạt số nguyên không âm dưới $2^{63}$ và một trong ba tên chính thức. `input_hash` chỉ phụ thuộc dữ liệu trước quyết định. `decisions` lưu bộ ba `[id, day, target]` xếp theo ngày rồi mã máy. `updates` ghi ngày chốt, lượt còn lại, hệ số, băm cửa sổ đã thấy và khối đã chốt. `methods` ghi `status=FEASIBLE`, `violations` là số lỗi cứng, `initial_hash` ràng buộc lịch gốc, `decision_hash` là dấu vân tay lịch thực hiện.
- Các trường đuôi `_k` đo nghìn đồng mỗi kỳ. `_bundles` đo số bó, `idle_bundle_days` đo bó-ngày, `trips` và `empty_trips` đo lượt. `depleted_days` đếm máy-ngày kết thúc hết bó, `zero_supply_days` đếm máy-ngày bắt đầu phục vụ với 0 bó, `machine_days_short` đếm máy-ngày thiếu thực. `fill_rate` là số bó phục vụ chia tổng cầu, trả `null` nếu không có cầu.

### Phạm vi kiểm độc lập

[audit.py](audit.py) dựng lại dữ liệu từ bộ sinh chung, tự sinh lại đường cầu, tự tính trung bình dự báo và kiểm điều kiện của hệ số. Sổ vô hướng kiểm từng ngày, cả chuyến rỗng, phần cuối kỳ, điểm và các mốc. Chỉ nhận đúng tập khóa đã công bố, sai số cho hệ số là sai số số học. [Kiểm thử](test_refill.py) có 34 ca, bao gồm vét mọi cặp đích ở kỳ cuối cho hai máy, đối chiếu hợp lý bằng lưới, thay cầu không quan sát được, thay toàn tương lai sau mốc cuối và ngăn mọi lời gọi bộ giải khi kiểm. Lượt chính qua `audit` sau khi ghi rồi đọc JSON. Ca bổ sung `moderate` nằm ngoài API, được đối chiếu độc lập bằng sổ và các cam kết mở đầu.

**Sửa F01.** Trước khi rút cầu, `initial_hash` băm JSON gọn của danh sách `["P13/opening/v1", input_hash, method, source, triples]`. Nguồn `baseline` chỉ thuộc lịch gốc P13. Năm lịch còn lại cùng xuất phát từ `reference`. Bộ kiểm lấy toàn bộ hai lịch cố định trong bản ghi để tính lại vì chúng không được phép sửa dù chỉ phần cuối. Lịch thích nghi chỉ buộc bằng `reference` ở bốn ngày đầu, nhưng cam kết ban đầu vẫn trỏ tới lịch nguồn đủ 14 ngày. Hoán đổi cả ba bảng giữa các nhãn trước kia qua kiểm, nay 15 cặp đều bị bắt. Mọi khóa thừa cấp bản ghi cũng bị từ chối. Kiểm thêm đích sau cộng hai bó của `simple`.

Dấu vân tay kiểm nhất quán khi truyền và đối chiếu hồ sơ. Người tự viết lại đồng bộ mọi trường có thể tự tính lại mã băm. `audit` không chứng thực thời điểm tạo cam kết hay việc bộ giải đã chạy, không chứng minh mọi hành động khả thi đều được chọn bởi thuật toán đã nêu. Đối chiếu trực tiếp với bộ giải cũ nằm trong kiểm thử riêng, ngoài `audit`. Tính không nhìn trước còn dựa vào việc tách luồng thông tin trong mã và các thử nghiệm phản thực.

## Căn cứ và giới hạn

Đọc trực tiếp ngày 27/12/2026. Các nguồn chỉ hỗ trợ cách đặt vấn đề và mô hình thông tin. Hệ số, giới hạn, đường cầu, ngưỡng chẩn đoán và kết quả đều là giả định hoặc kết quả mô phỏng của dự án.

- [Huh, Levi, Rusmevichientong và Orlin, bản thảo về kiểm soát tồn kho với cầu bị kiểm duyệt](https://faculty.marshall.usc.edu/Paat-Rusmevichientong/psfiles/km-myopic.pdf). Đã đọc phần mô hình trang 7–8 và giả định thay thế, Phụ lục A trang 31. Phụ lục giải thích trường hợp không phân biệt được vừa hết và thiếu. Ở đây dùng hợp lý Poisson có phạt, không chuyển bảo đảm của phương pháp Kaplan–Meier với cầu độc lập cùng phân phối sang hệ thống có tồn chuyển kỳ.
- [Castro, A stochastic programming approach to cash management in banking](https://citeseerx.ist.psu.edu/document?doi=5b8381ee45a0302844139c9a3fec5b66d0c7aa17&repid=rep1&type=pdf). Đã đọc tóm tắt, đoạn cuối mục 2 và phần liên quan ở mục 3.3 về cùng quyết định khi chung lịch sử. Áp dụng nguyên tắc đó cho **lịch sử quan sát được**. Thử nghiệm lập lại lịch ở từng mốc, không giải toàn cây tối ưu nhiều giai đoạn.
- [Tạp chí Ngân hàng, Tự động hóa và tối ưu Logistics trong quy trình tiếp quỹ ATM](https://tapchinganhang.gov.vn/tu-dong-hoa-va-toi-uu-logistics-trong-quy-trinh-tiep-quy-atm-9441.html), 03/01/2023. Đã đọc tóm tắt và mở đầu mục I để đối chiếu câu hỏi chi phí và chất lượng phục vụ. Không lấy số liệu, lịch hay mức phí từ bài.

Giả định biết chính xác số bó còn, ghi nhận ngay lượng phục vụ, không mất dữ liệu trong kỳ, không thay đổi cầu vì khách chuyển máy và không tốn chi phí tổ chức lại lịch tương lai. Chưa mô hình hóa nguồn lực trong ngày, tuyến vận chuyển, sự cố hay yêu cầu phục vụ tối thiểu. Mục tiêu tuyến tính cho phép đổi chất lượng phục vụ lấy chi phí. Nếu thêm chi phí cố định mỗi lần lập lại, khi giữ nguyên quyết định, cần trừ ba lần chi phí đó khỏi mỗi hiệu điểm so với lịch cố định. Đọc [bài tự học](EXERCISE.md) để thử điểm hòa vốn, kiểm tra giả định và phản ví dụ.

