# RDL-113 · Phát lại P10 trên hai bản Python Windows

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Kết quả đã kiểm.** Trên cả hai bản Python, 100 bản ghi JSONL và 1.500 dòng dữ liệu CSV trùng từng byte sau chuẩn hóa CRLF thành LF. Bản tổng hợp của Python 3.10.7 cũng trùng từng byte. Bản tổng hợp dựng lại bằng Python 3.13.17 khác đúng hai số phụ tại `environments.future.moment_check`. Cả hai số đều nằm trong giới hạn đã chỉ định. Không thay tệp gốc hoặc thay quy tắc của [nghiên cứu](../../research/uplift/PROTOCOL.md).

| Trường | Bản gốc và 3.10.7 | 3.13.17 | Sai khác tuyệt đối |
|---|---:|---:|---:|
| `conditional_sd_of_mean_k` | 132.71779738958264 | 132.7177973895826 | 2.842170943040401e-14 |
| `standardized_error` | −0.4793915904166671 | −0.47939159041666723 | 1.1102230246251565e-16 |

Số thứ nhất là độ lệch chuẩn có điều kiện của sai số đo trung bình bằng AIPW, tính bằng nghìn đồng. Số thứ hai là sai số chuẩn hóa, không có đơn vị. Không có sai khác ở chính sách, điểm từng lô, các trường khác của tệp tổng hợp, tiêu chí chính hay quyết định theo giao thức. Phép kiểm không xác định nguyên nhân sâu hơn của sai khác giữa hai môi trường.

## Chạy tại gốc kho

```powershell
$env:PYTHONDONTWRITEBYTECODE = $env:PYTHONUTF8 = "1"
$env:OMP_NUM_THREADS = $env:OPENBLAS_NUM_THREADS = $env:MKL_NUM_THREADS = $env:NUMEXPR_NUM_THREADS = "1"
python -B -m quality.impact.replay --check
python -B -m pytest -q -p no:cacheprovider quality/impact/test_replay.py
```

Dùng môi trường Python có các gói trong [requirements.lock](../../requirements.lock). Với bản Windows nhúng, gọi `.local/win313/python.exe` tại gốc bản sao có đúng mã nghiên cứu. [Lệnh](replay.py) chỉ nhận `--check`. Mã 0 là qua kiểm tra, mã 1 là lỗi hoặc sai phạm vi. Đọc cả trường `byte_identical` và `differences`. Khi `status = two_fields_policy`, ít nhất một trong hai số được phép đã lệch, đầu ra ghi tên, số gốc, số vừa tính và chênh tuyệt đối từng trường. `status = exact` có nghĩa cả ba tệp trùng từng byte LF.

| Windows | Phát lại | Kiểm thử | Trạng thái | Số khác |
|---|---:|---:|---|---:|
| Python 3.10.7 | Mã 0 | 33/33, mã 0 | exact | 0 |
| Python 3.13.17, thư mục bản sao riêng | Mã 0 | 33/33, mã 0 | two_fields_policy | 2 |

## Các điều kiện kiểm tra

1. Trước khi nhập mã ước lượng và sau khi chạy, kiểm SHA-256 của [bản khóa](../../research/uplift/FREEZE.json), bảng 25 tệp, từng tệp nguồn, bộ bằng chứng phát triển, danh sách hạt đã công bố và ba tệp xác nhận gốc. Không nhận danh sách hạt từ dòng lệnh. Danh sách được băm **nguyên byte**. Tệp nguồn và tài liệu kết quả chỉ đổi CRLF sang LF. Khác dấu thì dừng, kể cả nếu thay đổi nằm ngay trong hai số phụ của tệp gốc.
2. Kiểm vị trí mô-đun được nhập thuộc đúng cây mã. Dùng một luồng tính số, gọi [api._experiment](../../research/uplift/api.py) cho đủ 100 hạt theo thứ tự đã công bố. Không đọc điểm chuẩn để chọn hành động. Dựng lại ba tệp trong bộ nhớ theo định dạng của [study.py](../../research/uplift/study.py). Không gọi lệnh ghi hoặc tạo lại khóa.
3. Bắt buộc JSONL và CSV trùng nguyên văn. Đối với JSON, kiểm cả hai biểu diễn đúng định dạng chuẩn. Chỉ hai đường dẫn đầy đủ ghi trong bảng trên được phép sai khác số thực hữu hạn, mỗi sai khác tuyệt đối ≤ 10⁻¹², không có sai số tương đối. Thay đúng hai giá trị bị lệch trong bản sao bộ nhớ bằng số gốc và tuần tự hóa lại. Toàn bộ chuỗi còn lại phải bằng tệp chuẩn từng byte, kể cả kiểu số, dấu số 0, khóa, thứ tự, khoảng trắng và xuống dòng.
4. [Kiểm thử](test_replay.py) thử sai dấu nguồn, thay tệp giữa hai lần đọc, sửa số gốc trong miền dung sai, sai chữ số cuối ngoài hai đường dẫn, cùng tên trường ở shock hoặc null, đổi kiểu, khóa thừa hoặc trùng, NaN, vô cực và hai phía biên 10⁻¹². Các ca tạo lỗi trong bộ nhớ. Không ghi lên bằng chứng.

## SHA-256 đối chiếu

Dấu chuẩn lấy từ [bằng chứng kiểm chéo RDL-103](../uplift_confirmation/results.json) và đã đối chiếu trực tiếp với tệp tại hai nơi chạy.

| Đối tượng | SHA-256 |
|---|---|
| FREEZE.json | `d608beab19b83e08b88e69623ea0195319b732d078a969bc9e340d411e7f3eb2` |
| Bảng nguồn | `c758fb244ba42ef99b2319b8606609807dc16c94dd7b2118950869e374e179e0` |
| Danh sách hạt nguyên byte | `772a099fe3dcf7ea5b550488a7dc7a293d34aeaeb132af2b3668cd0d9b6bcbb2` |
| confirmation.jsonl | `e328162284bfee082376c631a3daa356889f4599923eafa91877bd7686191eca` |
| confirmation.csv | `2e7352e50a7cf7d373f4991f29440161d1414953ddd67aa630bee5c8be833742` |
| confirmation.json gốc | `a38fd3796dfb4814b06708a467700c5d7f6aeb12acf1c270b4a1e46195e5195c` |
| Tóm tắt dựng lại trong bộ nhớ 3.13.17 | `e9c28ff7c3c85179ff83b0298b955056cbf840b5b13787dd844cbca7c3c7be19` |

Dòng cuối chỉ ghi nhận kết quả chạy. Không dùng dấu đó thay dấu gốc. Đây là phép kiểm khả năng tái lập bằng chính thuật toán đã đóng băng. [RDL-103](../uplift_confirmation/README.md) kiểm riêng tính đúng đắn của thuật toán bằng cách tính độc lập. Chưa kiểm Linux trong biên bản này.
