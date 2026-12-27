# RDL-107 · Phản biện độc lập khả năng giữ vốn P04

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Phạm vi phát triển.** Chỉ dùng 30 hạt công khai 4201–4230 của RDL-100 và lô khô 4201–4210. Không có lô xác nhận nào trong bộ kiểm này. Hai cổng suy luận của lô khô đều tắt. Mốc kiểm khô ở đây là bản **sơ bộ** với dấu đuôi `cb975b5581168402d18f801ca402c35e03c3eed098a6b740eeec97c728c03a48`. Thay lô khô hoặc thuật toán phải kiểm lại.

## Kết quả đối chiếu

- [RDL-100](../../research/reserve_design/PROTOCOL.md) và [phép bổ sung](../../research/reserve_design/FOLLOWUP.md) khớp cả 30 hàng mỗi bảng, 1.290 phương án có cận, 270 bộ kết quả chính sách, 810 sổ theo thế giới, hai bảng tổng hợp và chênh lệch giữa chúng. [Hồ sơ tái lập](archive.json) chỉ lưu thông tin tổng hợp và dấu nhận dạng. Mức chênh trung bình theo vùng trừ đều là +175,63 nghìn đồng trên 12 tháng ở thiết kế ban đầu, +154,54 khi chuyển sang hiệu chỉnh theo bao. Đây là so sánh phát triển cùng mẫu. Không dùng chúng làm ước lượng xác nhận.
- [Lô khô RDL-106](dry_preliminary.json) khớp 430 nghiệm và cận, 80 dãy dừng ở bốn mức mục tiêu, 150 bộ kết quả, 900 sổ kinh tế ở hai mức độ lệch chuẩn chung, 150 hàng CSV và toàn bộ bảng tổng hợp. Mã quyết định khớp cả 43 phương án mỗi hạt tái lập từ RDL-100 và năm đối chứng. Mỗi sổ dùng thu ròng đã trừ tổn thất kỳ vọng một lần, chấm trên trần ban đầu, tính phần thiếu bằng số lớn hơn giữa vượt tổng và tổng vượt từng vùng. Giữ nguyên mọi khách có điểm −3.300 nghìn đồng do chừa toàn bộ vốn.
- [Kiểm số học tách riêng](math_preliminary.json) khớp 430 cận theo cách làm tròn bảo thủ. [Chứng minh rủi ro và các giới hạn](BOUND.md) cho cận trung bình $38/1025$ trong mô hình lý tưởng của từng dãy cố định. Không chuyển cận đó thành kết luận về từng lịch, thu nhập, rủi ro EL hay dữ liệu bên ngoài.

## Chứng cứ cận trên LP nói được gì?

Với phương án $j$ thuộc khách $i$, đặt $g_j=\operatorname{net}_j+K_j/50$. Ma trận không âm $A$ có 15 dòng theo [quy cách](../../research/reserve_trial/SCHEMA.md). Bốn trần tổng dưới từng vị trí nóng, bốn trần vùng khi chính vùng đó nóng, trần tổng và bốn trần vùng danh nghĩa, trần EL, số lần rà soát. Với $x_j\ge0$, $\sum_{j\in i}x_j\le1$, $Ax\le b$, bất kỳ giá $p\ge0$ nào cũng cho

$$
g^\top x-C/50\le p^\top b + \sum_i\max\left(0,\max_{j\in i}(g_j-p^\top A_j)\right)-C/50.
$$

Tách $g^\top x=p^\top Ax+(g-A^\top p)^\top x$ rồi chặn từng hạng. Nếu phần vốn chừa tính bằng phần dương, mục tiêu tuyến tính bên trái vẫn là cận trên tại điểm vượt nhẹ trần tổng. Công thức cũng chặn mọi nghiệm nguyên. Cận này đánh giá điểm dự báo trên từng mô hình, không chứng minh nghiệm nguyên tối ưu hoặc thuật toán đã thực sự sinh danh sách đó.

[book.py](book.py) dựng lại dân số, chính sách tạo đề xuất, tổn thất, điểm và vốn từ luồng giả lập gốc. Để tính kỳ vọng sử dụng, đặt $Y=\exp(d-\sigma^2/2+\sigma Z)$, $\sigma=0{,}27$, $a=u f$ và $h=\min(2,1/a)$. Khi $0<a<1/0{,}3$, dùng biểu thức độc lập

$$
\mathbb E[\min(1,a\,\operatorname{clip}(Y,0.3,2))]
=a\{0.3+\mathbb E[(Y-0.3)_+]-\mathbb E[(Y-h)_+]\}.
$$

Từng phần dương có tích phân chuẩn đóng. Đã kiểm chéo với tích phân số, kể cả các biên $a=0$ và $0{,}3a\ge1$. Sổ chấm và kiểm cận không gọi bộ giải.

### Khi cho phép mỗi dòng lệch một lượng nhỏ

Nếu áp dụng dung sai $\varepsilon=10^{-7}$ từng dòng, lượng tăng cận bảo thủ do nới trần là $\varepsilon\sum_t p_t$. Ví dụ một biến có giá trị 100, dùng $1+5\cdot10^{-8}$ với hạn mức 1. Phương án lấy toàn bộ được chấp nhận dưới dung sai. Với giá $p=100/(1+5\cdot10^{-8})$, cận của bài chưa nới thấp hơn 100 gần $5\cdot10^{-6}$. Không thể mặc định chỉ cộng một lần $10^{-7}$ vào cận là đủ cho mọi bài.

[bounds.py](bounds.py) lấy giá không âm làm tròn xuống lưới $2^{-48}$, làm tròn xuống từng hệ số sử dụng và làm tròn lên các phần thưởng. Tính tổng bằng số nguyên, mở rộng từng trần đúng $10^{-7}$ rồi làm tròn cận lên theo bước $10^{-7}$ nghìn đồng. Mỗi thao tác chọn chiều để phần thưởng giảm trừ không bị đánh giá thấp. Một kiểm thử so đồng thời với phân số chính xác của cả 15 dòng. Với 430 bài khô sơ bộ, mức tăng lớn nhất so với cận lưu là khoảng $1{,}391\cdot10^{-6}$ nghìn đồng. Khoảng cách cận lớn nhất sau điều chỉnh là 44,3733037 nghìn đồng. Đây là chứng cứ trên các hệ số dấu phẩy động do bộ kiểm dựng lại. Không phải chứng minh làm tròn hướng ra ngoài cho bản thân hàm phân phối chuẩn trên số thực.

## Độ tin cậy của kiểm danh tính

RDL-100 chỉ lưu dấu kế hoạch đã chọn. [capture.py](capture.py) bao quanh lời gọi bộ giải gốc trong chính tiến trình thử để lấy lại toàn bộ đề xuất, giá và cận chưa được lưu. Việc đối chiếu lịch sử dùng lại bộ lập kế hoạch, cùng NumPy và SciPy. Phần kiểm điều kiện, tính giá trị, biến cố, dòng tiền và số đếm không sử dụng các hàm chấm của tác giả. Sai lệch ở thư viện ngẫu nhiên dùng chung hoặc sai giả thiết của P04 vẫn có thể tồn tại.

Ở bản đầu được xem xét, thay phương án cuối chưa đi tới bằng rỗng, tính lại giá trị −3.300 và băm lại tệp vẫn có thể thỏa các đẳng thức kế toán. Thay đối chứng baseline bằng lịch rỗng rồi thay sổ tương ứng cũng vậy. [Kiểm thử sửa rồi băm lại](test_replay.py) phân biệt hai lớp bằng chứng. Đầu tiên kiểm cả tính khả thi và cận, sau đó đối chiếu dấu lựa chọn của lần tái lập độc lập. Nếu khác do phá hòa, cần nêu riêng, không tự suy ra rằng cận sai. Dấu liên kết giữa các tệp chỉ có giá trị nhận diện khi đầu hoặc đuôi được giữ riêng. Bộ kiểm này không chứng thực môi trường thực thi hay danh tính kế hoạch tương lai.

## Chạy lại từ thư mục gốc

```powershell
$env:OMP_NUM_THREADS = $env:OPENBLAS_NUM_THREADS = $env:MKL_NUM_THREADS = $env:NUMEXPR_NUM_THREADS = "1"
.venv/Scripts/python.exe -B -m pytest -q -p no:cacheprovider quality/reserve_trial
.venv/Scripts/python.exe -B -m quality.reserve_trial.archive
.venv/Scripts/python.exe -B -m quality.reserve_trial.math_check
```

Lệnh thứ hai sau thiết lập môi trường chạy lại 30 hạt và so `archive.json`. Lệnh cuối so riêng lô khô với mốc sơ bộ. Khi bản khô đã thay, lệnh cuối sẽ báo khác dấu và cần biên bản mới. Không dùng tùy chọn `--write` để ghi đè bằng chứng. Lệnh `python -m quality.reserve_trial.panel --write` dành riêng cho lần ghi mốc mới sau thẩm định, từ chối thay tệp đã có. Các kiểm thử cần dữ liệu khô sẽ báo bỏ qua khi kho không chứa tệp đó. Chỉ [giao thức của tác giả](../../research/reserve_trial/PROTOCOL.md) quy định phép đánh giá chính.
