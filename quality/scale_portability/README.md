# P01 · Tái lập lịch và kiểm chứng trên các máy khác nhau

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Một lịch hợp lệ chưa đủ để khẳng định tái lập từng byte.** Công cụ kiểm cả hai tính chất trên đúng chín hồ sơ [phát triển đã lưu](../../research/stream_bound/development.jsonl). Mỗi hồ sơ có hai lần lập lịch mới và ba lần kiểm chứng độc lập với bộ giải. Không mở mẫu mới, chấm kết quả ẩn hay cập nhật tệp chứng cứ.

## Chạy từ gốc kho

Dùng môi trường theo [requirements.lock](../../requirements.lock). Lệnh đầu dùng các thư viện số do máy đang nạp. Lệnh thứ hai kiểm mã chẩn đoán, gồm các phép thử làm sai chứng thư trong bộ nhớ.

~~~sh
python -B -m quality.scale_portability
python -B -m pytest -q -p no:cacheprovider quality/scale_portability
~~~

Muốn đối chiếu nghiêm ngặt, trên máy tương thích Haswell hãy chọn nhân OpenBLAS trước khi nạp Python. Biến được đặt trong một tiến trình con ở ví dụ PowerShell dưới đây, nên lệnh sau đó vẫn giữ môi trường cũ.

~~~powershell
python -B -c "import os,subprocess,sys; env=dict(os.environ,OPENBLAS_CORETYPE='Haswell'); sys.exit(subprocess.call([sys.executable,'-B','-m','quality.scale_portability','--reference'],env=env))"
~~~

Trên hệ dùng shell POSIX, chạy trong một lệnh.

~~~sh
OPENBLAS_CORETYPE=Haswell python -B -m quality.scale_portability --reference
~~~

Nếu môi trường đã chọn sẵn nhân tham chiếu thì chỉ cần `python -B -m quality.scale_portability --reference`. Tham số này kiểm tra các thư viện đã nạp qua `threadpoolctl`. Bản thân tham số không chọn nhân. Không ép bộ lệnh CPU mà máy không hỗ trợ.

| Trạng thái trong JSON | Mã thoát | Diễn giải |
|---|---:|---|
| `NATIVE_EXACT` | 0 | Qua kiểm tra bắt buộc, cả chín bản trùng từng byte. Có thể còn cảnh báo về nhân toán học. |
| `NATIVE_DRIFT` | 0 | Qua kiểm tra bắt buộc, ít nhất một bản khác. Xem cảnh báo và các trường đổi trước khi so số. |
| `REFERENCE_EXACT` | 0 | Cả chín bản trùng từng byte và mọi thư viện BLAS được phát hiện đều là OpenBLAS Haswell một luồng. |
| `REFERENCE_MISMATCH` | 1 | Trượt ít nhất một trong hai điều kiện tham chiếu, kể cả khi không phát hiện được thư viện BLAS nào. |
| `ERROR` | 1 | Trượt kiểm tra bắt buộc. Xem nguyên nhân, không lấy các hàng chạy dở làm kết luận. |

Lệnh in một JSON UTF-8 ra đầu ra chuẩn. Cảnh báo xuất hiện ở `warning` và luồng lỗi chuẩn. Khi xem CI, kiểm cả `status` và `exact_cases`. Mã 0 mặc định vẫn có thể đi kèm thay đổi giá, lịch hoặc khoảng cách với cận. Không dùng mã này để thay cho trạng thái `REFERENCE_EXACT`.

## Phép kiểm bắt buộc ở cả hai chế độ

1. [Chốt nguồn và chạy lại](replay.py) đối chiếu dấu SHA-256 của [danh sách 14 tệp](../../research/stream_bound/SHA256SUMS), từng tệp trong đó, cả JSONL và phiên bản nguồn P01 trước và sau lượt kiểm. Dấu tệp chuẩn hóa CRLF thành LF. So từng hồ sơ theo chính cách ghi JSON gốc, kể cả thứ tự khóa, kiểu và biểu diễn số, bỏ ký tự xuống dòng.
2. Dùng hạt 17, 42, 59 với ba cấu hình 1.000 khách chia khối 250, 5.000 chia 1.000 và 10.000 chia 1.000. Mỗi lần lập lịch phải đọc đúng hai lượt, đúng thứ tự. [Lớp chặn](guard.py) chỉ trả phần tử 0 của kết quả sinh khối và từ chối gọi `model.evaluate`. Ghi nhận cả lần vi phạm mà mã bên trong cố bắt ngoại lệ. Bộ sinh vẫn tạo phần ẩn theo thiết kế cũ. Phạm vi chặn là giao diện cấp dữ liệu và hàm chấm của nghiên cứu.
3. Gọi [audit.validate](../../research/stream_bound/audit.py) cho bản lưu và từng nghiệm mới. Chứng thư phải thỏa [quy tắc gốc](../../research/stream_bound/SCHEMA.md), gồm điều kiện liên hệ và sản phẩm, một lựa chọn mỗi khách, sổ chi, trần từng khối hoặc cuối kỳ, giá chung hoặc giá không tăng, phần dư từng khách, cận và khoảng cách. Lịch `free` có thể không thỏa tiền tố và khi đó không được dùng cho bài tiền tố.
4. Với mỗi ca, so dấu toàn bộ dữ liệu quan sát qua 7 lượt, gồm 3 lượt kiểm và 2 × 2 lượt giải. Hai lần giải trong cùng tiến trình, cùng phiên bản và cùng thư viện phải trùng từng byte. Tổng cộng 27 chứng thư và 399 lượt đọc khối trên 57 khối. Kiểm riêng từng số ở bản mới bằng bộ kiểm cũ, kể cả dung sai cũ cho hai đại lượng dấu phẩy động `objective` và `bound`. Không sử dụng dung sai đó để tuyên bố hai bản giống nhau.

## Đọc phần chênh lệch

[Phép so](diff.py) luôn dùng **bản mới trừ bản lưu**. Mỗi hàng `rows` ghi dấu dữ liệu quan sát trong lần kiểm hiện tại, dấu ba hồ sơ, số lượt đọc, hai bài `prefix` và `final`. Bản cũ không lưu dấu của từng khối quan sát. Vì vậy không thể so dấu đầu vào lịch sử với hiện tại nếu chỉ có JSONL.

- `differences` nhóm theo `v0_float_k`, `prices`, `terms`, `targets`, `picks`, `schedules`, `bounds`, `prefix`, `final`. Mỗi nhóm ghi số trường đổi, ví dụ đầu tiên, chênh âm nhỏ nhất và dương lớn nhất nếu có. Nếu chỉ khác cách ghi, xem `serialization`.
- Với `picks`, đếm số **cặp khối và lịch** thay đổi. Ở cùng khối và lịch, đối chiếu tập chỉ số đề xuất để một lần xóa không tạo hàng loạt sai khác vị trí. `removed` và `added` đếm từng dòng bỏ hoặc thêm. Ví dụ định vị bằng `start` và `offer` cục bộ. Cùng chỉ số chỉ có cùng ý nghĩa kinh tế khi bộ đề xuất gốc tương ứng.
- Có thể đổi giá trước làm tròn mà chưa đổi giá nguyên. `v0_float_k.prices[3]` là tỷ lệ định giá ngân sách. `prices` ghi ba giá kênh theo tick trên lượt và một giá tiền theo tick trên đồng. Một tick bằng 10⁻⁶ đồng. `bounds_delta_vnd` và các hiệu `lower_vnd`, `upper_vnd`, `gap_vnd` là đồng. Chênh khoảng cách âm nghĩa là khoảng chứng nhận hẹp hơn, chưa đủ suy ra lịch sinh lời hơn.
- `changed_picks`, `changed_winners` và `changed_gaps` đếm số **ca** thay đổi, tối đa 9 mỗi loại. Một ca có thể xuất hiện ở nhiều nhóm.

## Quan sát có thể thử lại

Trên một máy Windows, Python 3.10.7, NumPy 2.2.6, SciPy 1.15.3 và hai thư viện OpenBLAS 0.3.29, 0.3.28, chạy từng lệnh trong tiến trình mới, một luồng. Thay nhân ở cùng máy để khảo sát độ nhạy. Đây không phải phép đo trực tiếp trên máy Linux hay máy chạy CI khác.

| Nhân thực nạp | Chế độ | Trùng bản lưu | Mã thoát |
|---|---|---:|---:|
| Haswell mặc định | Chẩn đoán | 9/9 | 0 |
| Haswell | Tham chiếu | 9/9 | 0 |
| Nehalem | Chẩn đoán | 7/9 | 0 |
| Nehalem | Tham chiếu | 7/9 | 1 |

Với Nehalem, hai ca hạt 59, khối 1.000 cùng đổi `v0_float_k.prices[3]` từ **0,4651207082028066** thành **0,46512070820280516**. Hiệu bằng **−1,4432899320127035 × 10⁻¹⁵**. Cả hai cùng quy lên 465.121 tick trên đồng. Không đổi dòng chọn, người thắng, các cận nguyên hoặc khoảng cách. Đây là hai trường hợp cụ thể, không áp kết luận ấy cho mọi nhân khác.

| Khách | Bài | Lịch | Cận dưới (đồng) | Cận trên (đồng) | Khoảng (đồng) |
|---:|---|---|---:|---:|---:|
| 5.000 | Tiền tố | pooled | 8.267.836 | 8.268.002 | 166 |
| 5.000 | Cuối kỳ | free | 8.268.987 | 8.269.086 | 99 |
| 10.000 | Tiền tố | pooled | 16.840.927 | 16.841.191 | 264 |
| 10.000 | Cuối kỳ | free | 16.840.953 | 16.841.202 | 249 |

Cả 15 ca pytest qua, bao gồm kiểm tráo cận, lấy nhãn, gọi hàm chấm, nhân hỗn hợp và hai lần giải lệch một bước số thực. Các số tự sửa trong [kiểm thử](test_scale_portability.py) chỉ dùng kiểm bộ so sánh. Không gộp chúng vào bảng quan sát. Chín cấu hình dùng mẫu lồng nhau, không suy rộng thành bảo đảm trên dữ liệu hoặc quy mô khác.

## Đọc CI trên hai nền tảng

Các bản lưu cũ được tạo trên Windows. Nhánh Windows chạy toàn bộ pytest với đối chiếu chính xác. Linux cũng chạy toàn bộ pytest. Năm phép so sánh dấu hoặc giá thực cũ đã từng thất bại trên Linux. Xem [lần chạy đầu](https://github.com/GauDenAQ/retail-decision-lab/actions/runs/52088986114) và [kiểm lại với nhân tham chiếu](https://github.com/GauDenAQ/retail-decision-lab/actions/runs/52090422337). Chỉ đổi nhân đại số tuyến tính chưa đủ để bảo đảm đồng nhất.

Bước Linux đánh giá **tính tương đương của quyết định** riêng với **tái lập từng byte**. Nhật ký pytest, mã thoát thật và tên các phép so sánh trượt vẫn hiển thị. Nếu lệch, [bộ đối chiếu](linux.py) yêu cầu đồng thời đúng vị trí, đúng chẩn đoán, đúng mẫu sai lệch trong hồ sơ và [kiểm lại độc lập 15 ca, 78 khối](../scale_equivalence/README.md) ngay trên máy đó. Đối với phép thử thay đổi dữ liệu, còn phải tính lại toàn bộ kết quả thăm dò. Riêng ba cờ đồng nhất với bản lưu Windows phản ánh dấu của giá thực ban đầu. Lỗi ngoài các trường hợp này làm hỏng kiểm tra. Cờ xanh của bước Linux có thể đi kèm cảnh báo về dấu lịch sử. Đọc số bản trùng trong tóm tắt trước khi dẫn kết luận.

Đây là đánh giá bổ sung sau khi phát hiện sai khác. Không sửa giao thức hoặc mã đã đăng ký, không dùng Linux thay Windows để xác nhận mẫu mới.

## Hồ sơ tham chiếu Linux sau khi đã đo

[Bản ghi đầu tiên trên Ubuntu](https://github.com/GauDenAQ/retail-decision-lab/actions/runs/52091978995/job/161072643644) gồm 15 ca, tổng cộng 4.591.576 dòng đề xuất, có lặp các đoạn dữ liệu giữa các cỡ. Trùng với Windows ở **5/15 hồ sơ** và **64/78 khối**. Mười bốn khối có khác mảng rủi ro, trong đó hai khối còn khác mảng giá trị. Cả 15 dấu báo cáo kiểm số nguyên độc lập khớp. Không có lựa chọn hay cận nguyên thay đổi. Kết quả so số thực vẫn là **DIFFERENT**. Bốn hệ số giá tiền vượt ngưỡng 64 ULP.

| Hồ sơ | Hạt | Độ lệch ULP | Giá quy tròn sang tick ở cả hai máy |
|---:|---:|---:|---:|
| 50.000 | 17 | 8.730 | 483.827 |
| 50.000 | 42 | 8.803 | 483.847 |
| 5.000 | 17 | 226 | 485.990 |
| 10.000 | 17 | 226 | 485.990 |

Nhân giá với 10⁶ rồi quy tròn lên bằng phân số chính xác. Chênh lớn nhất sau phép nhân nhỏ hơn 0,000000489 tick. Cả bốn cặp đều cách biên gần nhất trên 0,135 tick. Kết quả này chỉ áp dụng cho các ca đã đo. Xem [hồ sơ máy thứ hai](linux-cases.json) và [bản Windows](../scale_equivalence/windows-report.json).

Tệp Linux được tạo từ các dòng `P01-equivalence` của lần chạy dẫn ở trên, lấy phần JSON, xếp khóa tăng dần, mã UTF-8 tối giản và LF cuối mảng. Không sửa ngưỡng 64 ULP hoặc mã thử cũ. Mỗi lần gặp trạng thái DIFFERENT, yêu cầu khớp **từng byte** với tệp Linux, kiểm lại ba giá nguyên khác nhau, đối chiếu dấu chứng thư, từng cận và điểm với Windows. Sai khác mới dù rất nhỏ vẫn phải điều tra. Đối chiếu này được thiết kế sau khi xem số. Nó đo độ ổn định của hai môi trường trên dữ liệu phát triển. Không dùng nó để hợp thức hóa lần chạy xác nhận khác môi trường.

[Máy Ubuntu thứ hai](https://github.com/GauDenAQ/retail-decision-lab/actions/runs/52091978995/job/161072643650) tái lập đúng 15 dòng bằng chứng của máy Ubuntu đầu, bao gồm bốn sai khác với ngưỡng Windows. Không dùng kết quả này làm căn cứ kết luận bộ tối ưu chạy giống nhau trên mọi nền tảng.
