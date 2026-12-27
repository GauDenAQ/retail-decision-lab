# P03 · Lời giải mẫu sau khi tự nộp

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Xem [đề bài và các lệnh](../README.md) trước. Mã tham khảo nằm trong [solution.py](solution.py). Không có bảng đáp án dùng sẵn trong trình chấm.

## Đối chiếu đề 42

Quỹ 364 nghìn đồng. Một nghiệm tối ưu có bảng dòng tiền dưới đây. Tiền tính bằng nghìn đồng, làm tròn ở bước hiển thị.

| Nhóm | Gói | Ngày | Tăng sản phẩm | Nội bộ | Tăng ròng | Giữ quỹ | Chi kỳ vọng | Lợi ích vốn | Giá trị ròng |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| A | 3M+10 | 90 | 15.000 | 3.000 | 12.000 | 24,658 | 16,027 | 59,178 | 43,151 |
| B | 6M+10 | 182 | 19.800 | 0 | 19.800 | 89,753 | 74,495 | 212,267 | 137,772 |
| C | KEEP | — | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| D | 6M+10 | 181 | 33.600 | 3.360 | 30.240 | 79,342 | 64,267 | 322,408 | 258,141 |
| E | 12M+10 | 365 | 20.400 | 2.040 | 18.360 | 170,000 | 144,500 | 431,460 | 286,960 |
| F | KEEP | — | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| **Tổng** | | | **88.800** | **8.400** | **80.400** | **363,753** | **299,290** | **1.025,313** | **726,023** |

Điểm 100. Trần gốc kỳ 3, 6 và 12 tháng lần lượt dùng 100.000/318.500, 340.000/382.200 và 170.000/291.200. Chỉ còn khoảng 0,247 nghìn đồng chưa cam kết. Hai nhóm cùng kỳ sáu tháng vẫn có số ngày khác nhau vì mốc bắt đầu khác nhau.

**Hai bẫy khi tự kiểm.** Nếu chỉ ưu đãi D với `12M+25`, gốc 160.000 và 365 ngày tạo mức cam kết 400. Dự kiến chỉ chi $0{,}8\times400=320$, nhưng 400 vượt quỹ 364. Nếu đồng thời chọn B và C với `3M+10` thì gốc kỳ ba tháng là 370.000, vượt trần 318.500 dù ngân sách còn dư. Cả hai bài đều nhận 0 điểm.

## Thuật toán và chứng minh

Với mỗi nhóm, tính sẵn giá trị $V$ và mức cam kết $R$ của từng gói. Nhân cả hai với $10^8Y$ để tính bằng số nguyên, trong đó $Y=365$. Hai hệ số phần trăm có thể tạo mẫu $10^4$ ở tiền chuyển nội bộ, và lãi theo bp tạo thêm mẫu $10^4Y$. Dùng hệ số chung này giữ đúng mọi so sánh sát giới hạn.

Bỏ gói có $V\le0$. Chuyển sang `KEEP` luôn giải phóng tài nguyên và không giảm mục tiêu. Xét lần lượt các nhóm, thử các gói dương theo giá trị giảm dần rồi `KEEP`. Hòa giá trị thì xét gói cần ít quỹ trước, sau đó xét mã tăng dần. Khi phát hiện vượt quỹ hoặc trần gốc, bỏ nhánh vì các lựa chọn còn lại không hoàn trả tài nguyên.

Gọi $v$ là giá trị đã chọn và $M_j$ là giá trị lớn nhất của nhóm chưa xét $j$, kể cả `KEEP`. Mọi phần mở rộng đều có giá trị không vượt $v+\sum_j M_j$ vì cận này đã bỏ qua cạnh tranh về quỹ và kỳ hạn. Nếu cận không vượt nghiệm tốt nhất hiện có, dừng nhánh. Các nhánh bị bỏ không thể làm mất một nghiệm tốt hơn. Khi duyệt xong, nghiệm giữ lại đạt tối ưu. Nhiều nghiệm cùng giá trị đều được điểm tối đa.

Bộ chấm [grading.py](../grading.py) tính lại bằng phân số, duyệt tích Descartes của các tập gói còn lại và không nhập mô-đun lời giải. [Kiểm thử](../test_p03_lab.py) còn có một phép tính độc lập dùng bảng số ngày tính sẵn, duyệt cả $7^6=117\,649$ chính sách ở đề 42, kể cả mọi gói không sinh lợi.

## Mở rộng và câu hỏi bảo vệ

- Nếu $I=\Delta>0$ thì vốn ròng mới bằng 0. Giá trị gói chỉ còn âm chi phí lãi cộng thêm.
- Ví dụ nhỏ phản bác xếp hạng $V/R$ có quỹ 10, ba nhóm khác nhau có các cặp $(R,V)$ là $(6,12),(5,9),(5,9)$, các trần khác đủ rộng. Lấy gói tỷ lệ cao nhất trước chỉ đạt 12. Ghép hai gói còn lại đạt 18.
- Với $G$ nhóm và $K$ gói ưu đãi mỗi nhóm, duyệt thô cần tối đa $O(G(K+1)^G)$ phép tính. Bộ giải nhánh cận vẫn có thể tăng theo hàm mũ, với bộ nhớ $O(GK+G)$ khi duyệt sâu và số kỳ hạn cố định. Khi mở rộng, dùng $x_{ig}$ nhị phân cho từng nhóm $i$ và gói $g$. Tối đa hóa $\sum V_{ig}x_{ig}$ với $\sum_g x_{ig}\le1$, $\sum R_{ig}x_{ig}\le B$ và $\sum_{i,g:\ t(g)=t} A_i x_{ig}\le C_t$ cho từng kỳ $t$. Không chọn gói nào tương ứng `KEEP`.
- Có thể lấy nghiệm thư giãn tuyến tính làm cận trên $U$, nghiệm khả thi tốt nhất làm cận dưới $L$, báo cả $U-L$ và trạng thái hết thời gian khi chưa chứng minh được tối ưu. Kiểm nghiệm khả thi bằng số chưa làm tròn. Không dùng chính sách chưa chứng minh tối ưu làm mẫu số cho thang điểm yêu cầu tối ưu chính xác.
