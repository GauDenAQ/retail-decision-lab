# P04 · Nếu lấy mẫu hạt không hoàn lại, ngưỡng 38 có đổi?

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Ngưỡng vẫn là 38** nếu chọn đều một tập 1.000 mã trong 2 tỷ mã và mỗi mã có một kết quả nhị phân cố định cho từng phương pháp. Quét đủ 1.001 giá trị đếm ở biên 5% cho cùng quyết định với quy tắc nhị thức đã chốt. Đây là phép kiểm độ nhạy của thiết kế. Không đọc danh sách hạt hoặc kết quả chạy, không đổi cổng.

[Phép tính số nguyên](exact.py) · [Kết quả cho số đếm giả định](evidence.json) · [Kiểm thử](test_finite.py)

## Hai cách đặt câu hỏi

Giao thức `research/reserve_trial/PROTOCOL.md` và hàm `gates` trong `statistics.py` dùng một chỉ báo mới cho mỗi danh mục. Theo giả định 1.000 chỉ báo độc lập cùng phân phối với xác suất p, số lần xảy ra biến cố có luật nhị thức. Cận trên 95% một phía giải phương trình đuôi trái bằng 0,05, bằng 1 khi cả 1.000 lượt đều xảy ra. Xem phần phương pháp trong [NIST, Exact Binomial](https://www.itl.nist.gov/div898/software/dataplot/refman2/auxillar/exacbino.htm).

Với tổng thể hữu hạn, mỗi mã nguyên trong [100.000.000, 2.100.000.000) mang một nhãn cố định. Gọi K là số mã mang nhãn 1, N = 2.000.000.000, n = 1.000. Khi mọi tập n mã có xác suất như nhau, tỷ lệ cần suy luận là K/N. Theo [tài liệu R về luật siêu bội, mục Details](https://stat.ethz.ch/R-manual/R-devel/library/stats/html/Hypergeometric.html), xác suất thấy nhiều nhất x nhãn 1 là

$$
F_K(x)=\frac{\sum_{j=0}^{x} \binom K j \binom{N-K}{n-j}}{\binom N n}.
$$

Các tổ hợp ngoài miền có giá trị 0. Chuyển một mã từ 0 sang 1 mà giữ nguyên tập bốc không làm số đếm giảm. Vì thế đuôi trái lớn nhất dưới giả thuyết K/N ≥ 5% nằm ở K = 100.000.000.

| x giả định | Đuôi trái nhị thức | Đuôi trái siêu bội | Cận trên nhị thức 95% | Cận trên hữu hạn 95% |
|---:|---:|---:|---:|---:|
| 38 | 0,043348190607 | 0,043348152235 | 4,9512870256% | 4,9512867% |
| 39 | 0,059814879052 | 0,059814833452 | 5,0634006795% | 5,06340035% |

Cận hữu hạn lấy K lớn nhất sao cho `20 × F_K(x) > 1`, rồi chia N. Trường hợp bằng đúng 0,05 thuộc miền bác bỏ. Với 38 và 39, hai K lớn nhất là 99.025.734 và 101.268.007. Mã kiểm cả K lẫn K + 1 bằng số nguyên. Với K thật, sự kiện cận bỏ sót K chính là đuôi trái quan sát được không vượt 0,05. Xác suất sự kiện này tối đa 0,05 vì chỉ gồm các số đếm đến ngưỡng bác bỏ lớn nhất. Xem [F. Scholz, 2007, mục 6.1 và ví dụ trang 53](https://faculty.washington.edu/fscholz/DATAFILES/ConfidenceBounds.pdf#page=52).

## Kiểm nhanh bằng xác suất trùng mã

Rút đều độc lập có hoàn lại. Nếu không trùng thì giữ nguyên dãy, còn khi trùng thì bốc lại một dãy đều không hoàn lại. Dãy cuối có đúng luật đích. Xác suất của bất kỳ biến cố nào trên hai dãy chỉ có thể khác nhau tối đa bằng xác suất trùng trong dãy đầu.

$$
1-\prod_{i=0}^{999}(1-i/N)
\approx 0{,}000249718857
\le \binom{1000}{2}/N = 0{,}00024975.
$$

Cộng cận này vào đuôi nhị thức tại 38 vẫn dưới 0,05. Trừ nó tại 39 vẫn trên 0,05. Tính trực tiếp còn cho chênh lệch tuyệt đối lớn nhất giữa hai hàm phân phối ở biên 5% là khoảng **6,33 × 10⁻⁸**, tại x = 43. Cận ghép ở đây nói về xác suất trùng **mã đầu vào giả định khi có hoàn lại**. Nó không đo xác suất trùng chuỗi giả ngẫu nhiên hay kết quả mô phỏng.

## Điều kiện sử dụng

- **Phải bốc đều tập mã.** Chia 2 tỷ mã thành 2 triệu khối 1.000 mã. Đặt toàn bộ nhãn 1 vào 100.000 khối đầu. Chọn đều một khối rồi xáo thứ tự. Mọi vị trí đều có phân phối đều và không mã nào lặp, nhưng tại tỷ lệ thật 5%, xác suất thấy 0 biến cố là 95%. Chỉ kiểm mã phân biệt chưa đủ.
- **Phải cố định nhãn trước phép bốc.** Cần cùng thuật toán, thông số, luồng nhiễu và cách phá hòa cho mỗi mã. Cam kết danh sách từ trước giúp phát hiện thay đổi. Nó không tự chứng minh cách chọn đều. Sau khi cố định cả danh sách và nhãn, số đếm đã xác định. Độ tin cậy hữu hạn xét trên các lần bốc danh sách lặp lại.
- **Phải phân biệt tính tái lập với độc lập.** [NumPy 2.2, phần SeedSequence spawning](https://numpy.org/doc/2.2/reference/random/parallel.html) mô tả các luồng giả ngẫu nhiên có khả năng độc lập rất cao. Nếu có ánh xạ cố định từ mã sang nhãn thì lập luận siêu bội không đòi hỏi các nhãn độc lập. Nếu tải máy hoặc mốc 4 giây mỗi LP làm đổi nghiệm tùy thứ tự, ánh xạ cố định có thể mất. Không loại ca khó hoặc suy luận trên phần chạy xong.
- **Cổng giữ nguyên.** Cả scalar và conditional phải có số đếm ≤ 38. Nếu ít nhất một phương pháp có rủi ro từ 5% thì qua cả hai đòi hỏi bác sai phương pháp ấy. Không cần độc lập giữa hai cách. Các cận 95% là cận riêng. [Cận 38/1.025](../reserve_trial/BOUND.md) xét bước hiệu chỉnh trên một danh mục và có giả định riêng. Phép tính ở đây không xác nhận kiểm t ghép cặp hay rủi ro ngoài bộ sinh.

## Tự kiểm

Từ gốc dự án với Python 3.10 và thư viện chuẩn. Thay các số đếm minh họa bằng số nguyên từ 0 đến 1.000.

~~~sh
python -B -S -X utf8 -m quality.reserve_finite 38 39
python -B -S -X utf8 -m quality.reserve_finite --check
python -B -S -X utf8 -m unittest -v quality.reserve_finite.test_finite
~~~

So sánh đuôi với ngưỡng dùng phân số chính xác. Cận nhị thức được kẹp trong một ô lưới rộng 10⁻¹⁶. Các chuỗi thập phân khác được làm tròn để đọc. Đã chạy 10 kiểm thử, gồm duyệt tập con nhỏ, phép cộng tổ hợp trực tiếp, kiểm điểm bằng ngưỡng, thử 0 và 1.000, tái hiện ví dụ cận K = 841 của Scholz. Cả bộ kiểm và `--check` trả mã 0 trên Windows, CPython 3.10.7. Các nguồn liên kết được tra cứu ngày 27/12/2026.
