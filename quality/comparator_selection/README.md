# Chọn đối chứng trên các hạt khác có làm đổi kết luận?

**Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận**

**Không bài nào đổi dấu chênh lệch trung bình.** Cả 4 cột dưới đây đều có 11 bài cao hơn, 2 hòa (P02, P06) và 3 thấp hơn (P08, P09, P13). Khi giữ lại một hạt, chỉ P16 đổi đối chứng. Chia gần nửa còn làm P12 và P14 đổi đối chứng. Điểm đề xuất giữ nguyên trong mọi phép so.

Đây là phân tích mô tả hậu nghiệm trên **100 cặp bài–hạt đã công bố**, gồm 100 điểm đề xuất và 235 điểm của 37 đối chứng tính theo bài. Toàn bộ chỉ có 10 giá trị hạt khác nhau. Các cách chia dùng lại dữ liệu và chồng lặp. Không có mẫu xác nhận mới, huấn luyện lại mô hình, suy luận nhân quả hay khoảng tin cậy từ các phần chia này.

## Kết quả cho từng bài

Mỗi bài có `n` lượt cỡ `standard`. Điểm càng cao càng tốt. Với từng cách chia, lấy **trung bình các hiệu điểm đề xuất trừ điểm đối chứng trên các hạt để chấm**. Mỗi cột lấy trung bình đều các cách chia cùng cỡ. Số trong ngoặc là số lần đổi tên đối chứng so với cột cố định trên tổng số cách chia. Không có ngoặc tức là không đổi lần nào. Mỗi dòng có đơn vị riêng.

- **Cố định** chọn một lần theo trung bình toàn bộ `n` lượt rồi chấm trên chính các lượt đó. Đây là cột `delta` của [bảng nghiệm thu](../../runs/summary.csv).
- **Giữ lại 1** chọn trên `n − 1` hạt rồi chỉ chấm hạt còn lại, lần lượt cho mọi hạt. [Kiểm tra cũ trên trang chủ](../../publication/portal/QA.md) giữ nguyên đối chứng và tính lại trung bình sau khi bỏ một lượt. Hai phép tính trả lời hai câu hỏi khác nhau.
- **Chia gần nửa** xét mọi tập con dùng để chọn và chấm trên phần bù. Với `n = 5`, cột ⌊n/2⌋ chọn 2 chấm 3, cột ⌈n/2⌉ chọn 3 chấm 2, mỗi cột 10 cách. Với `n = 10`, chọn 5 chấm 5, đủ 252 cách có hướng, kể cả khi đổi vai hai nửa. Dấu gạch ngang tránh đếm lại cùng 252 cách ở cột cuối.

<!-- table:begin -->
| Bài | Đơn vị | Đối chứng cả mẫu | Δ cố định | Δ giữ lại 1 | Δ chọn ⌊n/2⌋ | Δ chọn ⌈n/2⌉ |
|---|---|---|---:|---:|---:|---:|
| P01 | nghìn đồng / kỳ | greedy | +2.582,5896 | +2.582,5896 | +2.582,5896 | — |
| P02 | nghìn đồng/12 tháng | coordinate | 0 | 0 | 0 | — |
| P03 | nghìn đồng / toàn kỳ hạn | marginal | +23.133,4627 | +23.133,4627 | +23.133,4627 | — |
| P04 | nghìn đồng / 12 tháng | density | +621,6313 | +621,6313 | +621,6313 | — |
| P05 | lượt / 7 ngày | per_minute | +0,2471 | +0,2471 | +0,2471 | +0,2471 |
| P06 | nghìn đồng / kỳ | best_flat | 0 | 0 | 0 | 0 |
| P07 | nghìn đồng / ca | greedy | +1.898,8721 | +1.898,8721 | +1.898,8721 | +1.898,8721 |
| P08 | triệu đồng quy đổi / năm | baseline | −0,7698 | −0,7698 | −0,7698 | −0,7698 |
| P09 | hồ sơ / ngày | roster_edf | −15,4 | −15,4 | −15,4 | −15,4 |
| P10 | nghìn đồng/90 ngày | response | +2.517,4835 | +2.517,4835 | +2.517,4835 | +2.517,4835 |
| P11 | nghìn đồng/90 ngày | greedy | +33.718,5415 | +33.718,5415 | +33.718,5415 | +33.718,5415 |
| P12 | nghìn đồng/90 ngày | neyman | +601,6149 | +601,6149 | +1.297,1897 (4/10) | +601,6149 |
| P13 | nghìn đồng / kỳ | buffered | −1.822,8 | −1.822,8 | −1.822,8 | −1.822,8 |
| P14 | khách / ngày | baseline | +0,8 | +0,8 | +1,3 (3/10) | +1,5 (3/10) |
| P15 | điểm cảnh báo / 7 ngày | planned | +21,96 | +21,96 | +21,96 | +21,96 |
| P16 | triệu đồng / 6 quý | baseline | +94,9061 | +132,0711 (3/5) | +109,9275 (5/10) | +113,4886 (3/10) |
<!-- table:end -->

Đã duyệt đủ 100 cách giữ lại một hạt và 4 × 252 + 12 × (10 + 10) = 1.248 cách chia gần nửa. Trường hợp `n = 10` dùng lại cùng kết quả khi đếm dấu ở hai cột gần nửa. Đếm theo bài, không cộng tiền hay điểm giữa các bài. Số hiển thị làm tròn tối đa 4 chữ số thập phân. Phân loại hòa khi trị tuyệt đối của chênh lệch trung bình trước khi định dạng không quá 10⁻⁸, theo quy ước báo cáo. Số 11 không có nghĩa là 11 bài thắng trên từng hạt.

Khi giữ lại từng hạt, P04, P05, P12, P14 và P15 đều có một lượt âm dù trung bình dương. P14 còn có hai lượt hòa. P08 có một lần dương dù trung bình âm. Riêng P09 và P13 thua trong cả năm lượt giữ lại một hạt và cả hai nhóm chia gần nửa.

## Đọc thử P16

Trên cả năm lượt, `baseline` đạt 1.457,6410 và `value_first` đạt 1.450,2656 triệu đồng/6 quý. Đối chứng cố định là `baseline`. Giữ lại hạt **9001**, trung bình trên bốn hạt kia là 1.498,6777 và 1.504,1971. Chọn `value_first` trước khi chấm hạt 9001.

| Hạt 9001 | Điểm triệu đồng/6 quý | Chênh với đề xuất, tính bằng đề xuất trừ đối chứng |
|---|---:|---:|
| Đề xuất | 1.332,0062 | — |
| Đối chứng cố định `baseline` | 1.293,4938 | +38,5124 |
| Đối chứng chọn trên bốn hạt `value_first` | 1.234,5398 | +97,4664 |

Cùng một đề xuất được so với mức thấp hơn. Hai hạt 207 và 954 cũng đổi sang `value_first`. Chênh trung bình của năm lượt tăng thêm 37,1650 triệu đồng/6 quý do đổi mốc so sánh. [Xem điểm gốc P16](../../reports/extended/P16.json).

## Chọn khi đồng hạng

Chỉ xét đối chứng, bao gồm `baseline` và loại `solve`. Chọn trung bình cao nhất trên phần chọn. Nếu bằng nhau, P01–P12 lấy tên đứng trước theo thứ tự chữ cái như [bộ tổng hợp gốc](../../tools/release.py), P13–P16 theo thứ tự đầu tiên trong sổ như [phần mở rộng](../../tools/extended_release.py). Ngưỡng 10⁻⁸ dùng để phân loại hiệu sau chấm. Hai trung bình gần bằng nhau vẫn được xếp theo giá trị khi chọn.

Trong các cỡ chia nêu trên, [P14](../../reports/extended/P14.json) là bài duy nhất có đồng hạng ở bước chọn. Giữ lại hạt 62, `baseline` và `unique` cùng đạt 93,5 khách/ngày trên bốn hạt. Quy tắc gốc chọn `baseline`. Hạt 62 có điểm đề xuất 93, hai đối chứng 93 và 90. Nếu ưu tiên `unique`, hiệu ở hạt này sẽ tăng từ 0 lên 3, còn trung bình năm lượt tăng từ 0,8 lên 1,4. Chọn 2 chấm 3 cũng có một lần hòa, khiến trung bình tùy cách phá hòa nằm từ 1,3 đến 1,4. Hai biên trong JSON là kiểm tra độ nhạy sau chấm. Không chọn theo điểm trên các hạt chấm.

## Vì sao đổi đối chứng chỉ có thể làm chênh lệch tăng hoặc giữ nguyên?

Gọi $F$ là đối chứng tốt nhất trên cả mẫu $A$, $C$ là đối chứng tốt nhất trên phần chọn $T$ có $k$ hạt, $H$ là phần chấm còn lại. Ký hiệu $m_S(j)$ là trung bình điểm của phương án $j$ trên $S$. Trên **cùng phần chấm** $H$, điểm của đề xuất triệt tiêu trong hiệu của hai chênh lệch.

$$
\Delta_H(C)-\Delta_H(F)=m_H(F)-m_H(C)
=\frac{n[m_A(F)-m_A(C)]+k[m_T(C)-m_T(F)]}{n-k}\ \geq\ 0.
$$

Hai ngoặc đều không âm theo định nghĩa của $F$ và $C$. Bất đẳng thức đúng cho từng phần chấm so với **chính phần đó** dùng đối chứng cố định. Một phần chấm riêng lẻ vẫn có thể cho chênh lệch thấp hơn trung bình cả mẫu. Khi duyệt đủ mọi cách chia cùng cỡ, mỗi hạt xuất hiện ở phần chấm đúng $\binom{n-1}{k}$ lần. Do đó trung bình của $\Delta_H(F)$ bằng chênh lệch cố định cả mẫu. Sự tăng ở cột chọn lại phản ánh phép chọn mốc so sánh. Không thể dùng nó để kết luận đề xuất đã cải thiện.

## Kiểm lại từ bản tải về

Đứng ở gốc kho với Python 3.10. Các lệnh sau chỉ đọc, dùng thư viện chuẩn và chạy không cần mạng.

~~~powershell
python -B -S -X utf8 -m quality.comparator_selection --check
python -B -S -X utf8 -m quality.comparator_selection --folds P16
python -B -S -X utf8 -m quality.comparator_selection --table
python -B -S -X utf8 -m quality.comparator_selection --json
python -B -S -X utf8 -m unittest quality.comparator_selection.test_selection
~~~

- `--check` là mặc định. Mã 0 khi đủ dữ liệu, khớp [bản tổng hợp](selection.json) và bảng 16 bài ở đây. Mã 1 khi thiếu hoặc sai dữ liệu, mã 2 khi cú pháp sai. Ba tùy chọn xuất ra màn hình tính từ nguồn đã kiểm, không dùng kết quả lưu sẵn. Nếu có pytest, cũng có thể chạy `python -B -m pytest -q quality/comparator_selection`.
- [Bước kiểm nguồn](../acceptance/README.md) bắt buộc chạy trước phép chia. Bước này đối chiếu phiên bản, trạng thái, hạt, đơn vị, danh sách phương pháp, điểm KPI và dấu hồ sơ đã lưu, gồm [12 bài gốc](../../reports/evaluation.json), [P13](../../reports/extended/P13.json), [P14](../../reports/extended/P14.json), [P15](../../reports/extended/P15.json) và [P16](../../reports/extended/P16.json). Chỉ đọc các điểm và dấu quyết định trong hồ sơ công khai. Không mở 335 tệp quyết định gốc, giải lại hay chấm từng khách.
- [Phép chia](selection.py) giữ chính xác giá trị số nguyên và số thực nhị phân đã đọc bằng phân số, kiểm đẳng thức trên từng phần chia. Bộ kiểm dừng nếu thứ tự đồng hạng cao nhất khác phép `fsum/n` của báo cáo hoặc trung bình cố định sau chuyển về số thực khác bản gốc. Kết quả số thực khi xuất có thể khác chữ số cuối so với làm tròn sớm ở từng phần chia.
- Trong [JSON](selection.json), `loo`, `half`, `half_plus` lần lượt chỉ giữ một, chọn ⌊n/2⌋ và chọn ⌈n/2⌉ khi `n` lẻ. `selected` đếm lượt chọn từng đối chứng. `delta` là trung bình chênh, `difference` là mức thay đổi so với cố định, `split_counts` đếm dấu **trung bình của từng phần chấm**. `min_mean_over_ties` và `max_mean_over_ties` là hai biên nếu thay quy tắc phá hòa. Dấu `splits_sha256` tính trên toàn bộ đối tượng `--folds` sau khi sắp khóa JSON, bỏ khoảng trắng ngoài chuỗi và mã hóa UTF-8. `cost_all` và `lead_train` trong từng cách chia là hai số hạng bên phải đẳng thức sau khi chia cho $n-k$.
