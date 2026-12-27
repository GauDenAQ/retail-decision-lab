# RDL-104 · Dữ liệu thực hành phân bổ hỗ trợ P10

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Bài học dùng [bản mở rộng P10](../research/uplift/PROTOCOL.md) và các mô hình đã định nghĩa trong [RDL-96](../research/uplift/METHODS.md). Chỉ dùng hồ sơ tổng hợp. Tất cả giá trị tiền trong giao diện và bộ đối chiếu dùng **đồng cho kỳ 90 ngày**. Trong nghiên cứu gốc cùng các giá trị này tính theo nghìn đồng. Không dùng kết quả để lựa chọn hay liên hệ người thật.

## Thử trong 5 phút

1. Chạy `python -m impact.web` từ gốc kho sau [bước cài đặt](../README.md). Nếu mở bằng `Open_Lab.cmd`, chọn **Giữ chân** trong Studio. Trang công khai dùng ba mẫu. Chương trình trên máy có thêm 29 mẫu, huấn luyện lại tại chỗ và chỉ lắng nghe trên máy cục bộ.
2. Chọn 8801. Giữ quỹ 3.072.000 đồng. Chọn T. Mở bảng khác biệt và xem hồ sơ 40966. T dự báo hướng dẫn số vẫn lãi 1.028 đồng nhưng dành ngân sách cho đề xuất khác. R chọn hỗ trợ hồ sơ này. Tìm các trường hợp tương tự trước khi chốt.
3. Chốt T. Lịch gồm 732 hướng dẫn và 12 cuộc hẹn. Nếu lời mời kém hiệu quả, mức kỳ vọng thay đổi ra sao? Lần lượt chuyển giả định, đối chiếu bảng dưới. Các số đã làm tròn đến đồng.

| Giả định cho mẫu 8801 | Lợi ích sau phí so với không hỗ trợ |
|---|---:|
| Cơ sở | +13.228.660 |
| Cả hai can thiệp yếu đi | −4.399.432 |
| Không có tác động | −3.072.000 |

4. Nhấn **Thử chính sách khác**, so với ưu tiên nguy cơ. Hãy so từng lịch theo cùng giả định. R dùng ước lượng khác T, cần tránh chọn mô hình chỉ bằng số tự dự báo của nó.
5. Thử quỹ 0 rồi tăng dần. Quỹ là giới hạn trên. Các mệnh giá 4.000 và 12.000 đồng cho phép đổi đơn vị của bài toán sang 4.000 đồng mà vẫn giữ nguyên nghiệm. Mỗi lần tính, trình duyệt ghi lại phương án tốt nhất ứng với từng hồ sơ và mức quỹ. Truy ngược các lựa chọn để kiểm chi phí.

**Kiểm lại bằng CSV.** Lọc “Tất cả” để lấy đủ hồ sơ. Mã 0, 1, 2 lần lượt là bỏ qua, hướng dẫn số và hẹn hỗ trợ. Trước chốt chỉ có dự báo. Sau chốt, cộng cột `sim_expected_net_vnd` rồi làm tròn một lần ở tổng. Với từng hồ sơ, lấy `margin_vnd` nhân chênh lệch `sim_chosen − sim_p0` rồi trừ `fee_vnd`. Thử phép tính tương tự với nhật ký chỉ biết kết quả của một hành động trong [bài tự chấm](../training/impact/README.md).

Kết quả 8801 minh họa một trường hợp phát triển. [Bảng xác nhận](../research/uplift/README.md) dùng 100 hạt khác. Trên web, người có kỹ năng kỹ thuật có thể xem dữ liệu cuối kỳ vì các tệp đều công khai. Trang chỉ trì hoãn hiển thị khi làm bài, không phù hợp làm đề thi kín.

## Hai thời điểm

Từ gốc kho, dùng Python của dự án. [examples.py](examples.py) cung cấp ba hàm không ghi tệp.

```python
from impact.examples import prepare, outcomes, generate

case = prepare(8801)
# Chọn và lưu lịch chỉ bằng case, sau đó mới mở kết quả.
truth = outcomes(8801)

# Giao diện tác giả dùng để chuẩn bị hai tệp riêng.
case, truth = generate(8801)
```

- Cả ba hàm chỉ nhận số nguyên Python trong 8801–8832. Hạt nhận diện ví dụ, không dùng làm đặc trưng để xếp lịch. Mỗi hàm trả về dữ liệu JSON chuẩn. `generate` trả tuple hai đối tượng.
- `prepare` học bằng nhật ký đã đủ hạn của kỳ −240 và chọn mức phạt bằng kỳ −120. Ở ngày 0, hàm bỏ trạng thái ẩn của bộ sinh và chỉ chuyển hồ sơ đủ điều kiện cùng mô hình đã học cho bộ dự báo. Không xuất dữ liệu huấn luyện, lịch sử người dùng, nhánh ngẫu nhiên, nhãn đích, biến đều hoặc điểm chấm.
- `outcomes` dựng lại riêng lô ngày 0. Không cần đọc lịch sử học. Chỉ mở sau khi đã lưu lịch. Hai lần gọi phải cùng hạt và cùng thứ tự mã. Không ghép theo mã đơn lẻ giữa hai hạt vì mã có thể lặp lại ở lô khác.
- Giao diện tĩnh chỉ tải tệp đầu vào trước khi chốt. Sau khi chốt mới tải tệp đuôi `-outcomes.json` và dùng lại một lịch cho mọi kịch bản. Không gửi `golden.json` cho người học. Các tệp tĩnh là tài liệu công khai. Việc tách tệp giúp dạy đúng trình tự nhưng người dùng vẫn có thể tự mở tệp kết quả. Không bảo đảm bí mật cho một kỳ thi.

## Hợp đồng JSON v1

Trong [thư mục ví dụ](../docs/impact/examples/) chỉ có ba cặp 8801, 8802, 8803. Tất cả dùng UTF-8, dòng kết thúc LF. Dữ liệu đầu vào gồm đúng `version` bằng 1, `notice` bằng dòng lưu ý ở đầu tài liệu, `seed`, `budget` bằng 3072000 và `rows`. Kết quả có cùng các trường trừ `budget`.

| Hàng | Trường | Ý nghĩa |
|---|---|---|
| Cả hai | `id` | UID gốc kiểu số nguyên, tăng nghiêm ngặt trong lô. |
| Trước | `margin` | Số thực, giá trị đóng góp nếu duy trì hoạt động, đã nhân 1.000 từ nguồn. |
| Trước | `T`, `R` | Mỗi mảng có 3 xác suất dự báo theo thứ tự không liên hệ, hướng dẫn số ngày 1, hẹn hỗ trợ ngày 7. |
| Trước | `t`, `r` | Mỗi mảng có 2 lợi ích ròng nguyên, ứng với hành động 1 rồi 2. Giá trị hành động 0 mặc định bằng 0. |
| Sau | `future`, `shock`, `null` | Mỗi mảng có 3 xác suất thật của bộ sinh cho ba hành động. Theo thứ tự là môi trường cơ sở, cú sốc bất lợi và tác động bằng 0. |
| Sau | `u` | Một số thực trong [0,1), dùng chung cho cả ba hành động lẫn cả ba môi trường của một người. |

Ký hiệu a ∈ {0, 1, 2}, phí c theo thứ tự là 0, 4.000, 12.000 đồng. Với dự báo q và giá trị đóng góp m, lợi ích dự báo của hành động a là m × (q[a] − q[0]) − c[a]. Làm tròn **từng người** đến đồng bằng `np.rint` theo mã nguồn, khi đúng nửa đồng chọn số chẵn. Trên giao diện hãy lấy trực tiếp `t[a-1]` hoặc `r[a-1]` khi a khác 0. Không làm tròn lại bằng `Math.round`. Không trừ phí lần hai.

Ví dụ kiểm tay ở [8801](../docs/impact/examples/8801.json), người đầu có mã 40966, m xấp xỉ 118.131,37 đồng. Dự báo T của gói 1 tăng từ 0,5216527502 lên 0,5642115554. Sau trừ 4.000 đồng và làm tròn còn 1.028 đồng. Gói 2 là −17.998 đồng. Cùng người này, R dự báo lần lượt 2.292 và −16.498 đồng. Một lựa chọn có lãi vẫn có thể bị bỏ qua nếu quỹ dành cho tổ hợp tốt hơn.

## Quy tắc khớp giao diện

[golden.json](golden.json) là một mảng 135 dòng theo thứ tự hạt, quỹ và phương pháp. Mảng dùng chính xác bảy trường bên dưới, không bọc thêm đối tượng. Khi hiển thị số liệu, dùng `notice` của lô tương ứng.

| Trường | Kiểu và ý nghĩa |
|---|---|
| `seed` | Số nguyên trong 8801, 8802, 8803. |
| `budget` | Số nguyên trong 0, 4000, 52000, 768000, 1536000, 2304000, 3072000, 4608000, 6144000. |
| `method` | Theo thứ tự `T`, `R`, `ratio`, `risk`, `none`. |
| `actions` | Chuỗi, mỗi hàng đúng một ký tự 0, 1 hoặc 2 theo UID tăng. Giữ số 0 đầu. |
| `spend` | Số nguyên bằng tổng phí, luôn không vượt quỹ. |
| `projection` | Tổng số nguyên trên các hàng đã chọn. Dùng `r` riêng cho R, `t` cho bốn luật còn lại. Có thể âm. |
| `scores` | Đối tượng có ba tổng kỳ vọng ròng kiểu số thực theo `future`, `shock`, `null`. |

- T và R tối đa tổng lợi ích dự báo đã làm tròn bằng quy hoạch động. Một đơn vị quỹ bằng 4.000 đồng. Xét người theo UID tăng, mỗi lựa chọn chỉ nhìn lớp trước. Khởi tạo bằng bỏ qua, thử gói 1 rồi 2. Chỉ thay phương án khi **lớn hơn**. Không ép tiêu hết. Khi hòa, xét người có mã lớn nhất còn khác hành động và ưu tiên 0, rồi 1, rồi 2.
- `ratio` xếp mọi lựa chọn có `t` dương theo lợi ích trên phí giảm dần. Khóa nguyên tương đương là 3 × t[0] cho gói 1 và t[1] cho gói 2. Hòa thì UID tăng rồi số gói tăng. Bỏ qua gói quá quỹ còn lại hoặc người đã nhận gói khác.
- `risk` lấy T[0] tăng dần rồi UID tăng, cấp gói 1 tới hết quỹ hoặc hết người. Có thể chọn người có lãi dự báo âm. `none` luôn không liên hệ.
- Với xác suất chấm p của từng trường hợp, cộng m × (p[a] − p[0]) − c[a] **không làm tròn**. Giá trị thực hiện trong một lần mô phỏng dùng m × (1{u < p[a]} − 1{u < p[0]}) − c[a]. Không bốc lại u khi đổi môi trường hay hành động. Chỉ giá trị kỳ vọng nằm trong `scores`. Ở `null`, cả hai tổng đều đúng bằng âm số tiền đã chi.
- Khi đối chiếu JavaScript, các mã, hành động, chi và dự báo làm tròn phải trùng tuyệt đối. Tổng kỳ vọng có sai số cộng số thực, ngưỡng so tuyệt đối 0,00001 đồng. Dự báo chưa làm tròn `forecast_k` của nghiên cứu không phải `projection` chia 1.000.

## Tái lập và kiểm tra

Từ gốc kho, dùng trình thông dịch đã có môi trường phụ thuộc của dự án. Cả hai lệnh đầu chỉ hỗ trợ đúng một cờ. Mã thoát 0 khi đạt, 1 khi sai tham số hoặc sai bằng chứng.

```powershell
$env:PYTHONDONTWRITEBYTECODE = $env:PYTHONUTF8 = "1"
$env:OPENBLAS_NUM_THREADS = $env:OMP_NUM_THREADS = $env:MKL_NUM_THREADS = $env:NUMEXPR_NUM_THREADS = "1"
python -B -m impact.examples --write
python -B -m impact.examples --check
python -B -m pytest -p no:cacheprovider -q impact/test_examples.py
```

`--write` chỉ tạo tệp còn thiếu sau khi kiểm toàn bộ đích hiện có. Tệp đã khác bị từ chối, không ghi đè. `--check` không ghi gì. Cả hai dựng lại bộ mẫu, kiểm quỹ chuẩn với [nhật ký phát triển](../research/uplift/development.jsonl), so LF và báo danh sách `numeric_only`. Nếu thư viện số khác làm lệch chữ số cuối, chỉ tệp nguyên gốc có SHA-256 LF đúng bảng `ORIGINAL` mới được so dung sai. Cần trùng tuyệt đối cấu trúc, kiểu, `u`, các số nguyên, lịch và chuỗi. Dung sai tuyệt đối là 5 × 10⁻¹³ cho xác suất và 10⁻⁵ đồng cho tiền thực. Một tệp sửa dù chỉ một chữ số cuối vẫn phải khớp chính xác với bản sinh lại tại chỗ hoặc bị bác.

### Biên bản kiểm chứng

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

- Mốc nguồn là RDL-96, dấu nguồn `c758fb244ba42ef99b2319b8606609807dc16c94dd7b2118950869e374e179e0` theo [bản ghi đã duyệt](../quality/uplift_review/release_rdl96.json). Chỉ kiểm trên tập phát triển.
- Số người của ba lô lần lượt 1.336, 1.348 và 1.343. Có 6 tệp giao diện, 135 lịch ở 9 mức quỹ cho 5 phương pháp và 405 tổng kỳ vọng theo môi trường. Ở 8801 với quỹ 3.072.000 đồng, lịch T chi đủ quỹ, dự báo nguyên 9.868.596 đồng, điểm future xấp xỉ 13.228.659,66 đồng.
- [Kiểm thử](test_examples.py) chặn trạng thái ẩn trong lúc dựng dữ liệu trước chốt. Đối chiếu 32 lô tại quỹ chuẩn với quyết định, chi, kỳ vọng và kết quả thực hiện của bản ghi P10. Tự tính lại 135 lịch từ các tệp bằng bảng Bellman và thứ tự tham lam riêng, so 405 điểm, vét cạn ví dụ nhỏ có hòa, thử thiếu tệp, sửa tệp, sai tham số và nhầm kiểu số.
- Windows Python 3.10.7 và 3.13.17 đều đạt 14/14, mã 0. `--check` trả mã 0 ở cả hai và `numeric_only` rỗng. Chưa chạy Linux. Kiểm giao diện trình duyệt thuộc bước tích hợp khác.
