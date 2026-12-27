# P02 · Khi cùng một quy tắc chọn gói cho hai số đếm khác nhau

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Kết luận.** Khi đổi nhân tính toán OpenBLAS trên cùng máy, số ô mà phép kiểm chọn lại một mã khác thay đổi ở hạt 4620 và 4623. Cả hai là ô ở sát ngưỡng xử lý hòa. Các kế hoạch lưu trên đĩa giữ nguyên. Cả 3.456 dòng điểm, các kiểm tra lựa chọn và kết luận chính đều đạt trong dung sai ban đầu. Phạm vi gồm 18 hạt dựng lịch sử 4601–4618 và 12 hạt phát triển 4619–4630 của [nghiên cứu gốc](../../research/menu_stress/README.md).

## Hiện tượng trên CI

Lần kiểm ban đầu của PR #27 dừng ở tác vụ 161079040058, trường `/details/2/plan/edge_ties` của hạt 4621. Bảng dưới dùng số liệu chẩn đoán `P02_PROBE` của lần chạy 52095542362, trước khi áp dụng phép đối chiếu bổ sung. Cả hai máy CI báo NumPy 2.2.6, OpenBLAS 0.3.29, SkylakeX. Mỗi hạt được liệt kê có đúng một ô khác mã chọn lại, các hạt còn lại có số đếm bằng 0.

| Nguồn | Hạt có ô khác mã | Sai số điểm lớn nhất so với CSV | Trung bình chỉ tiêu chính | Số hạt thắng |
|---|---|---:|---:|---:|
| [Bằng chứng đã lưu](evidence.json) | 4620, 4621, 4626, 4629 | 8,1491 × 10⁻¹⁰ | 971,4866106393365 | 12/12 |
| [Windows · Python 3.10.11](https://github.com/GauDenAQ/retail-decision-lab/actions/runs/52095542362/job/161084150395) | 4620, 4626, 4629 | 5,7480 × 10⁻¹⁰ | 971,4866106392943 | 12/12 |
| [Ubuntu 26.04 · Python 3.10.22](https://github.com/GauDenAQ/retail-decision-lab/actions/runs/52095542362/job/161084150694) | 4620, 4621, 4626 | 5,7480 × 10⁻¹⁰ | 971,4866106392998 | 12/12 |

Đơn vị tiền là **nghìn đồng cho 1.000 hồ sơ trong 12 tháng**. Độ lệch chuẩn mẫu của chỉ tiêu chính trên Windows CI là 248,32566256612398. Chỉ tiêu này đo mức giảm tổn thất cơ hội xấu nhất từ `option` sang `robust` theo thứ tự gộp của giao thức. Số dương có lợi cho `robust`. Trung bình trên không đo doanh thu thực và cũng không bảo đảm mọi kịch bản đều có lợi.

## Một ô thay đổi như thế nào?

Ở hạt 4620, hai bảng quyết định `robust` sau thử 144 hồ sơ chỉ khác tại **K = 6**. Mã bên trái là 0, mã bên phải là 1119. Hai trọng số tìm bằng chia đôi cách nhau 2⁻⁴⁸. Với mỗi trọng số w, đặt q = 0,25 + 0,75w. Điểm của mã a là q nhân giá trị trung bình hậu nghiệm trừ (1 − q) nhân phí cố định.

Quy tắc lấy mã nhỏ nhất có điểm ≥ điểm đỉnh − 10⁻⁹. Ở đầu trái, điểm mã 1119 trừ điểm mã 0 bằng 1,0127223504 × 10⁻⁹ với nhân Haswell và 0,9999894246 × 10⁻⁹ với nhân Nehalem. Trong lần đầu, ô lưu mã 0 khác mã chọn lại. Trong lần sau, ô này khớp. Hạt 4623 đổi theo chiều ngược ở K = 8, hai mã 1756 và 1760.

Vì vậy `edge_ties` đếm số ô có mã lưu khác mã chọn lại trong một lần tính cụ thể. Hai điểm vẫn chênh dương ở hai bên ngưỡng. Không thể coi số đếm này là số nghiệm tối ưu bằng điểm. Việc đổi nhân đã đủ để tái hiện hiện tượng cục bộ. Nhật ký CI không xác định phép toán riêng lẻ nào gây khác biệt giữa hai hệ điều hành.
## Kiểm chứng độc lập

1. [frontier.py](frontier.py) kiểm toàn bộ bảng và cộng mọi ô khác mã. Giữ nguyên ngưỡng chọn 10⁻⁹, giới hạn sai lệch so với điểm đỉnh 2 × 10⁻⁹ cho hai phương án `robust` và 10⁻⁸ cho trường hợp khác, cùng điều kiện khoảng cách tới ngưỡng < 5 × 10⁻¹⁰ cho ô khác mã.
2. [boundary.py](boundary.py) tự tìm ô duy nhất khác nhau giữa hai bảng `robust` của mỗi hạt và kiểm hai trọng số kề nhau. Viết 54 xác suất đầu vào dưới dạng pᵢ = aᵢ/D với D là mẫu số chung dạng lũy thừa của 2. Cho trước K, dùng trọng số nguyên aᵢᴷ(D − aᵢ)¹⁴⁴⁻ᴷ. Hệ số tổ hợp, tiên nghiệm đều và D¹⁴⁴ triệt tiêu khi chuẩn hóa.
3. Tính trung bình hậu nghiệm của hai mã bằng số hữu tỉ. Cả giá trị tham chiếu lẫn giá trị hiện tại phải cách kết quả này dưới 5 × 10⁻¹⁰. Tính riêng toàn bộ 1.873 mã bằng `math.fsum` với xác suất chuẩn hóa. Mã đứng thứ ba phải kém cả hai mã trên hơn 10⁻⁶ ở cả hai trọng số trên cả hai cách tính bảng điểm.
4. Kiểm khoảng cách từ chênh điểm tới ngưỡng 10⁻⁹ dưới 5 × 10⁻¹⁰ bằng cả số hữu tỉ, số thực tham chiếu và số thực hiện tại. Khi tái hiện mã chọn, giữ đúng thứ tự trừ ngưỡng khỏi điểm đỉnh trong binary64. Số đếm từ cặp mã hiện tại phải bằng đúng **tổng** số ô khác mã của lần kiểm toàn bảng. Sai khác ở ô khác sẽ làm kiểm tra thất bại.
5. So khớp riêng hai số đếm nguyên với hai phép dựng lại, sau đó đối chiếu tất cả trường còn lại bằng [replay.compare](replay.py) như cũ. Giữ các dung sai tiền 10⁻⁶ và xác suất 10⁻¹⁰. [Kiểm thử hồi quy](test_boundary.py) có cả ca làm sai mã, trọng số, trung bình hậu nghiệm, đối thủ thứ ba, số đếm hoặc chỉ tiêu chính.

[edge_reference.json](edge_reference.json) chứa **phép đo bổ sung** trên Haswell, tái hiện đúng số đếm của 12 hạt đã lưu. Tệp ghi 24 giá trị trung bình bằng `float.hex` để tái dựng chính xác hai điểm mỗi ô. Báo cáo cũ không chứa 24 giá trị trung gian này. Dấu SHA-256 chuẩn hóa LF là `1e5b7c8799fb0b09a14562a0b01e102900c1e3c746e96bbbf0c5cf35a0d0fc4f`. Các phép tính hữu tỉ chỉ chính xác có điều kiện theo các đầu vào binary64 đã nhận. Tệp tham chiếu bổ sung không phải mẫu xác nhận mới.

## Tự chạy từ gốc kho

```powershell
$env:PYTHONUTF8 = '1'
$env:OPENBLAS_NUM_THREADS = $env:MKL_NUM_THREADS = $env:OMP_NUM_THREADS = '1'
python -B -m quality.menu_review --check
python -B -m pytest -p no:cacheprovider -q quality/menu_review
```

Đọc `boundary.reference` và `boundary.current` để biết các hạt có ô khác mã. `changed` nêu các hạt đổi phía có sai khác. `max_distance` là khoảng cách lớn nhất từ chênh điểm tới ngưỡng 10⁻⁹, tính trên hai phía của cả hai bộ số binary64. Lệnh kiểm trả mã 1 nếu thiếu chứng cứ hoặc vi phạm điều kiện. Xem thêm [biên bản ban đầu](README.md).

Trên máy Windows Python 3.10.7, NumPy 2.2.6, SciPy 1.15.3, một luồng, chạy từng tiến trình riêng với `OPENBLAS_CORETYPE` đã đặt trước khi nạp NumPy cho kết quả sau. Đây là các nhân số học trên cùng máy.

| Nhân OpenBLAS | Hạt có ô khác mã | Sai số điểm lớn nhất | Khoảng cách lớn nhất tới ngưỡng | Mã thoát `--check` |
|---|---|---:|---:|---:|
| Haswell | 4620, 4621, 4626, 4629 | 8,1491 × 10⁻¹⁰ | 9,5032 × 10⁻¹¹ | 0 |
| Nehalem | 4621, 4623, 4626, 4629 | 7,4215 × 10⁻¹⁰ | 1,0049 × 10⁻¹⁰ | 0 |
| Sandybridge | 4620, 4621, 4626, 4629 | 8,1491 × 10⁻¹⁰ | 9,5032 × 10⁻¹¹ | 0 |

Bộ kiểm thử đạt 25/25 với Haswell và 25/25 với Nehalem, cùng mã thoát 0. Các số liệu CI trong bảng đầu mô tả lỗi trước sửa. Kết quả kiểm cục bộ không thay cho việc chạy lại trên các máy CI.
