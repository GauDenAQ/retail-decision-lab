# Đính chính P02 · kiểm miền trước khi đối soát

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Lệnh dùng khi nghiệm thu bộ bằng chứng cũ là `python -m research.menu_stress.strict_audit`.** Đường kiểm [RDL-125](strict_audit.py) chỉ đọc các tệp đã khóa. Lệnh `experiment --check` và hàm `audit.verify()` vẫn là bản lịch sử có lỗi. Không dùng riêng hai đường cũ làm điều kiện đạt. [Biên bản phản biện](../../quality/menu_review/README.md) khóa cả [bộ kiểm cũ](audit.py), [README](README.md) và [tài liệu toán](METHODS.md), nên bản đính chính bổ sung này giữ nguyên mọi tệp gốc.

## Lỗi và ảnh hưởng

Ở dòng đầu [bảng điểm](scores.csv), hạt 4619, tình huống base, q = 0,25, phương pháp `none`, giá trị đúng là 0 cho xác suất mở và chi phí thử. Bộ kiểm cũ dùng dung sai đối soát ngay khi đọc số. Nó nhận cả `opened=-0.0000000005` lẫn `fee=-0.0000005`. Phép thử nguyên bản trong thư mục reviewer vẫn tái hiện lỗi này. [Bộ kiểm hồi quy mới](test_strict_audit.py) thay cùng hai ô trong bộ nhớ và nhận mã 1 với lỗi `Out of domain opened` trước bước so dấu. Khi chỉ đổi ô phí, lỗi là `Out of domain fee`.

Đã đọc lại 3.456 dòng. Cả 288 dòng `none` đều có lãi, xác suất mở, xác suất lỗ và phí bằng 0. Có 1.440 dòng phí 0 và 2.016 dòng phí đúng trần 1.120 nghìn đồng. Xác suất trả phí sau miễn đã lưu nằm trong khoảng từ 0,01416321298 đến 0,14936183201. Ca sát 1 là phép thử nhân tạo riêng. Không thay số, quyết định, thứ tự phương pháp hoặc giao thức. Mức giảm bỏ lỡ chính vẫn là 971,49 nghìn đồng cho 1.000 hồ sơ trong 12 tháng, trên 12 hạt phát triển. Không có lần xác nhận mới.

## Quy tắc của bản kiểm bổ sung

1. Đọc một lần mỗi tệp bằng chứng, chuẩn hóa xuống dòng CRLF về LF. Đọc số thập phân trước khi đổi sang số máy. Từ chối số không hữu hạn, số không thể ghi lại cùng giá trị thập phân theo định dạng nguồn, khóa JSON trùng và trường sai kiểu. Ví dụ `-1e-400` sẽ bằng 0 khi so sánh sau khi đổi sang số máy, còn `1.000000000000000000001` có thể bị làm tròn thành 1. Cả hai bị loại trước khi dùng dung sai. Đây là yêu cầu định dạng của bộ bằng chứng cụ thể.
2. Trên từng dòng và từng bảng tổng, các xác suất phải thuộc [0, 1]. Phí, cận biết trước và phần bỏ lỡ phải không âm. Lãi có thể âm. Phí được tính riêng từ thiết kế. Nếu không thử thì phí bằng 0. Nếu thử thì tính 400 + 5(m + j), đơn vị nghìn đồng, với m + j không quá 144. Kiểm đúng cả phí ở 16, 48, 144 phản hồi, thử 120 + 24 và hỗn hợp hai cỡ. Bác cả số máy liền trên 1.120 lẫn số liền dưới khi thiết kế phải trả đủ. `none` bắt buộc có khoảng cách đúng bằng cận biết trước. Các trung bình được tính lại từ CSV theo đúng thứ tự tình huống rồi hạt.
3. Khi chấm, xác suất nhị thức có thể bằng 0 hoặc 1. Khi học, [dữ liệu trước làm tròn](../menu_option/market.py) cần 0 < p < 1 để tính tỷ số odds. Kiểm đầu vào lịch sử, mẫu danh nghĩa và kết quả ẩn. Số máy liền dưới 1 hợp lệ trước khi làm tròn và có thể ghi thành 1 ở CSV 11 chữ số. Nếu phép chuyển odds làm xác suất dùng cho hậu nghiệm tròn lên 1, bộ kiểm dừng và nêu lỗi, không tự ép về giá trị khác. Ca biên kiểm độc lập hai khối lượng cuối của luật nhị thức bằng p¹⁴⁴ và 144(1−p)p¹⁴³.
4. Tỷ lệ `share` của phương án một thành phần phải bằng đúng 1. Khi có hai thành phần, tỷ lệ thứ hai phải bằng chính phép trừ `1.0 - share_1` ở độ chính xác binary64 của bộ ghi. Ví dụ tại 4619, hai số thập phân đã in cộng thành 1,00000000000000004. Đòi tổng thập phân đúng 1 ở đây sẽ loại nhầm nghiệm cũ. Kiểm thêm tỷ lệ thứ nhất từ giao điểm hai đường rủi ro. Hai `proof.weights` biểu diễn khoảng tìm kiếm, mỗi giá trị nằm trong [0, 1]. Với nghiệm trong khoảng, chúng phải kề nhau trên lưới 2⁻⁴⁸ sau 48 lần chia đôi. Không đặt điều kiện tổng 1 cho hai đầu khoảng. Các tỷ lệ loại trong nghiệm tuyến tính cũng được kiểm trước đối soát.
5. Tính lại phép lập cận từ chứng chỉ đã lưu. Cả hai cận rủi ro phải không âm. Ở 11 trong 12 hạt, cận dưới số học cao hơn cận trên nhiều nhất 3,55 × 10⁻¹¹ nghìn đồng. Đó là phần dư của phép trừ hai số xấp xỉ, khác với việc báo một xác suất hay chi phí âm. Giữ nguyên cả hai giá trị, yêu cầu khớp phép tính và khoảng cách tuyệt đối trong 10⁻⁶ nghìn theo giao thức. Không diễn giải thành khoảng số học chính xác. Khi xuất bảng mới nên giữ số thô và báo riêng trị tuyệt đối của sai lệch, chỉ làm tròn một lần sau phép trừ.
6. Sau kiểm miền mới so dấu phiên bản rồi gọi các hàm đối soát sổ tháng, chứng chỉ và đối ngẫu gốc trên chính dữ liệu đã đọc. Đối soát xác suất CSV dùng sai số tuyệt đối 10⁻¹⁰, tiền 10⁻⁶ nghìn. Kiểm lại 144 điểm cũ và 24 bài tuyến tính. Không gọi lại bộ giải trong lệnh này. Các hàm sổ tháng dùng chung mã với bản gốc. Lệnh kiểm riêng của reviewer dưới đây cung cấp thêm một đường tính khác.

## Tái lập từ gốc kho

```powershell
$env:PYTHONUTF8 = $env:PYTHONDONTWRITEBYTECODE = '1'
$env:OPENBLAS_NUM_THREADS = $env:OMP_NUM_THREADS = $env:MKL_NUM_THREADS = '1'
$py = '.venv/Scripts/python.exe'
& $py -B -X utf8 -m research.menu_stress.strict_audit
& $py -B -X utf8 -m pytest research/menu_stress -q -p no:cacheprovider
& $py -B -X utf8 -m quality.menu_review --check
& $py -B -X utf8 -m pytest quality/menu_review -q -p no:cacheprovider
```

Lệnh đầu trả JSON với `verified` và mã 0 khi đạt, mã 1 khi lỗi. Lệnh chỉ dành cho bộ đã khóa, không nhận đường dẫn tùy chọn. Thử sửa dữ liệu chỉ trong bộ nhớ. Khi chạy Python nhúng cô lập, thêm thư mục gốc vào đầu đường tìm mô-đun của riêng tiến trình bằng `-c 'import os,sys,runpy; sys.path.insert(0,os.getcwd()); runpy.run_module("research.menu_stress.strict_audit", run_name="__main__")'`. Không sửa cấu hình máy.

### Biên bản chạy

Windows, một luồng, NumPy 2.2.6, SciPy 1.15.3, pytest 8.4.2. Kiểm lại đường dẫn mô-đun của bản nhúng để tránh lấy mã nguồn ở thư mục khác.

| Phép kiểm | Python 3.10.7 | Python 3.13.17 |
|---|---|---|
| Lệnh mới | Đạt, mã 0 | Đạt, mã 0 |
| Toàn thư mục nghiên cứu | 88 qua trong 35,86 giây | 88 qua trong 37,83 giây |
| Kiểm riêng của reviewer | Đạt, mã 0, 12,48 giây | Chưa chạy |
| Kiểm thử của reviewer | 20 qua trong 18,89 giây | Chưa chạy |

Hai lần chạy lệnh mới trả cùng số dòng, cận và dấu. Phần dư lớn nhất khi đối soát chứng chỉ 3,27 × 10⁻¹⁰ nghìn. Khoảng cách đối ngẫu lớn nhất 9,99 × 10⁻¹⁶ theo tỷ lệ và 7,28 × 10⁻¹² nghìn theo tiền. Bộ 88 phép gồm 33 phép gốc và 55 phép mới. Bộ 20 phép của reviewer vẫn có một phép chủ ý xác nhận bản kiểm lịch sử nhận sai. Không dùng riêng kết quả 20 phép này để kết luận lỗi đã được xử lý. Chưa kiểm trên hệ điều hành khác.

### Dấu trước và sau

Đã đối chiếu đủ 26/26 dòng SHA-256 chuẩn hóa CRLF thành LF trong [bằng chứng phản biện](../../quality/menu_review/evidence.json). Các dấu gốc dưới đây giống nhau trước và sau. Tệp mới không nằm trong phạm vi khóa cũ.

| Tệp gốc | SHA-256 LF trước = sau |
|---|---|
| `audit.py` | `00a7e0bede9bfc86a565407d1cf855518907af426063f18da67b9544068e1e42` |
| `sources.json` | `709b11e958b8d05a0e2a4c594d578412850653c8e68fb7d918191d725a24f2cd` |
| `decisions.json` | `4b2b304ead5c4dc10f3394edcab2a68a045207230117748124ababbc4106278c` |
| `scores.csv` | `9469c796a32ee085f19958d970c4379d9581de63b6d4a94c231ee312d69bd2ad` |
| `summary.json` | `ef123669afc57f9c2c020b32a108cd3166e330fc474a7342a2306245383e6c32` |
| `witnesses.json` | `d007c23be9e17551ac528db25a4c55bbda62fb1165d8494c8bd9c432e2a333c6` |

| Tệp bổ sung | SHA-256 LF sau |
|---|---|
| `strict_audit.py` | `ab103008f899ff44ce2ae9666d0e4b3680d2920f8770beaafccda5ce891b67a6` |
| `test_strict_audit.py` | `003615f9fc0588ab1fd96bcf974f27ba2b084449d5c70cacffcf037a2d7781c2` |

**Khuyến nghị tích hợp.** Dùng lệnh mới làm bước bắt buộc bên cạnh đường kiểm độc lập. Khi phát hành phiên bản sau, ghim riêng bộ kiểm bổ sung và dẫn tới đính chính này từ tài liệu cấp trên. Việc khớp SHA-256 chỉ giúp xác định phiên bản nội dung. Các phép kiểm giữ nguyên giới hạn nhận diện của mô hình phát triển.
