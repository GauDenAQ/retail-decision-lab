# Kiểm nghiệm thu 16 bài mà không ghi lại báo cáo

**Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận**

Dùng lệnh này để kiểm [hồ sơ ban đầu](../../FINAL.md) từ bản tải về, trước khi trích số vào CV hay buổi bảo vệ. Chỉ cần Python 3.10 và thư viện chuẩn. Đứng ở gốc kho, không cần thư mục Git hay đăng nhập. Tùy chọn `-B` tránh tạo tệp bytecode, `-S` bỏ qua các gói đã cài thêm.

~~~powershell
python -B -S -X utf8 -m quality.acceptance
python -B -S -X utf8 -m quality.acceptance --json
~~~

Kết quả hiện trên màn hình. Đọc **mã thoát** trước khi dùng số liệu.

| Mã | Ý nghĩa |
|---|---|
| 0 | Đủ hai đợt và khớp những phép kiểm dưới đây. Xem `scope` để biết có đọc quyết định gốc hay không |
| 1 | Thiếu chứng cứ, khác phiên bản, không khớp số liệu, dấu tệp hoặc phạm vi. Dừng sử dụng hồ sơ để kết luận |
| 2 | Sai cú pháp. Xem `python -B -S -m quality.acceptance --help` |

`python lab.py report` trong [report.py](../../src/retail_lab/report.py) rà các lượt gần nhất trên máy cho 12 bài và tạo `runs/latest.csv`. Mã 0 của lệnh đó có thể đi kèm `MISSING` hoặc `STALE`. [tools/release.py](../../tools/release.py) và [tools/extended_release.py](../../tools/extended_release.py) là hai công cụ tạo lại báo cáo. Chúng thay nội dung tệp khi chạy. Nếu cần tái sinh, hãy dùng bản sao riêng và lưu bằng chứng trước. Công cụ tại đây không gọi các lệnh đó.

## Kiểm riêng phần đo tải

Ngoài 73 dấu của bản công bố, [bộ kiểm phụ lục](appendix.py) giữ riêng dấu của [12 lượt đo tải](../../reports/loads.json) và [2 lượt đổi thời gian ở P04](../../reports/time_limit.json). Bộ kiểm yêu cầu đúng mã phiên bản, trạng thái bộ giải hợp lệ, không vi phạm ràng buộc và đúng mã thoát ở các lượt P04. Hai lượt đổi thời gian phải cùng dấu dữ liệu với ca tải P04 và cho đúng chênh lệch điểm. Trường `supporting` báo phạm vi kiểm thêm.

Các phép đo có thời gian gắn với lần chạy gốc. Kiểm bằng dấu ở đây chỉ áp dụng cho hồ sơ đã công bố. Để đánh giá tốc độ trên máy khác cần chạy lại trong thư mục riêng và đo thời gian mới.

## Đọc đúng ba chênh lệch

So điểm **đã chấm**, cao hơn tốt hơn. Mỗi cặp dùng cùng hạt, cùng dữ liệu và ngân sách. Với mỗi định nghĩa, lấy điểm đề xuất trừ điểm đối chứng ngay trên từng lượt, rồi lấy trung bình các hiệu. Không cộng điểm giữa các bài có đơn vị khác nhau.

| Trường trong kết quả JSON | Chọn đối chứng | Nguồn |
|---|---|---|
| `delta_vs_baseline` | Quy tắc ban đầu của bài | `delta` trong [engine.execute](../../src/retail_lab/engine.py) và [runner.execute](../../extensions/runner.py), cột `delta_baseline` của [bảng 16 bài](../../runs/summary.csv) |
| `delta_vs_fixed` | Cùng một cách có trung bình cao nhất trong tất cả các đối chứng sau khi xem cả mẫu | Cột `delta` của [bảng 16 bài](../../runs/summary.csv) và [bảng mở rộng](../../reports/extended/summary.csv). Xem `summarize_project` và `extended_release.main` |
| `delta_vs_best_each` | Chọn lại cách có điểm cao nhất trong các đối chứng sau khi chấm **từng lượt** | Quy tắc `alternative` ở [app.js](../../docs/app.js). Bộ kiểm áp dụng công thức cho các lượt nghiệm thu rồi tính thêm trung bình, xem [contrasts](scores.py) |

Cả hai cách chọn sau chấm đều gồm `baseline` và loại `solve`. Trường hợp hòa trung bình, cột cố định chọn tên đầu theo thứ tự chữ cái ở P01–P12, theo thứ tự trong sổ ở P13–P16. Khi hòa trong một lượt, cách xuất hiện trước trong sổ được giữ lại. Trừ đối chứng tốt nhất riêng từng lượt cho kết quả không cao hơn trừ một đối chứng cố định, vì điểm trừ đi ở mỗi lượt ít nhất bằng điểm của đối chứng cố định. Cả hai phép so sau chấm đều dùng thông tin chỉ biết sau quyết định. Không diễn giải chúng như chính sách có thể chọn sẵn.

| Bài, cỡ standard | Đơn vị | Δ gốc | Đối chứng cố định | Δ cố định | Δ từng lượt |
|---|---|---:|---|---:|---:|
| P09 | Hồ sơ đúng hạn/ngày | +164,2 | roster_edf | −15,4 | −15,4 |
| P12 | Nghìn đồng/90 ngày | +1.567,7122 | neyman | +601,6149 | +176,5628 |
| P13 | Nghìn đồng/kỳ | +4.383,4 | buffered | −1.822,8 | −1.822,8 |
| P14 | Khách/ngày | +0,8 | baseline | +0,8 | 0 |
| P16 | Triệu đồng/6 quý | +94,9061 | baseline | +94,9061 | +65,1165 |

**Tự kiểm P09.** Năm cặp có điểm đề xuất 670, 700, 698, 702, 671. So với quy tắc gốc, các hiệu là 149, 158, 156, 171, 187, trung bình +164,2. So với xếp ca rồi ưu tiên hạn gần, các hiệu là −19, −11, −15, −12, −20, trung bình −15,4. [Mẫu mặc định trên trang chủ](../../docs/evidence/P090.json) dùng **small, hạt 42**, chỉ một lượt khác, nên hai hiệu là +33 và −2. Các mẫu giao diện nằm riêng ở `projects.P09.demo`. P13–P16 không có mẫu mặc định trong trang 12 bài.

Tính theo dấu **trung bình từng bài**, dùng ngưỡng hòa 10⁻⁸ của báo cáo. So với gốc, 15 bài cao hơn và 1 thấp hơn. So với đối chứng cố định, 11 cao hơn, 2 hòa, 3 thấp hơn. So với tốt nhất từng lượt, 10 cao hơn, 3 hòa, 3 thấp hơn. Đây là đếm bài. Nhãn `BETTER` riêng trong CSV đòi hỏi thắng **mọi** đối chứng trên **mọi** lượt. `WORSE` và `NO_GAIN` yêu cầu thua hết hoặc hòa hết đối chứng cố định. Các bài khác mang nhãn `MIXED`. Tỷ lệ phần trăm chỉ có khi trung bình đối chứng dương. Với P13, điểm là số đối của chi phí nên tỷ lệ này để trống.

## Phạm vi chứng cứ

1. **Nguồn và phiên bản.** [records.py](records.py) đọc khai báo tên bài, KPI, đơn vị, số phần tử và danh mục phương pháp bằng cây cú pháp. Không nhập hoặc chạy mã bộ giải. Tính SHA-256 theo đúng thứ tự đường dẫn tương đối, byte 0 và nội dung chuẩn hóa LF theo hai bộ chạy. Đối chiếu dấu hiện thời với phiên bản lúc đo, các dòng CSV, biên bản và dấu từng nguồn trong [kiểm chính](../../tests/independent/review.py) cùng [kiểm mở rộng](../../tests/extended/review.py). Kiểm byte gốc 225 tệp đính kèm, đọc lại số lượt qua trong nhật ký, không chấp nhận bỏ qua. 144 lượt kiểm ghi trong 16 biên bản có thể lặp cùng ca kiểm hợp đồng. Chúng được chạy bởi nhóm dự án.
2. **Từng hạt.** [scores.py](scores.py) dùng [cấu hình](../../configs/evaluation.json), [12 bộ điểm](../../reports/evaluation.json) và [4 bộ điểm mở rộng](../../reports/extended/README.md). P01–P04 có 10 lượt mỗi bài. P05–P16 có 5 lượt đầu. Tổng 80 + 20 = 100 cặp chuẩn, 335 dấu tệp quyết định. Kiểm đúng thứ tự hạt, trạng thái, đơn vị, thời gian, vi phạm, phương pháp, dấu và điểm. Ở P01–P12, đối chiếu `scores` với từng `details.*.kpi`. Ở P13–P16, lấy `methods.*.kpi` cùng biên nhận đủ trường.
3. **Số học.** Tự cộng các hiệu, độ lệch chuẩn mẫu, biên xấu và tốt nhất, thắng, hòa, thua và khoảng t mô tả 95%. Dùng trung bình `fsum/n`. Tính phương sai bằng phân số, đổi về số thực rồi lấy căn để khớp cách làm tròn hai lần của Python 3.10.7. Hai giá trị tới hạn cho 4 và 9 bậc tự do được cố định trong mã theo SciPy 1.15.3 của [benchmark.py](../../src/retail_lab/benchmark.py). So từng giá trị máy lưu, phân biệt `false` với số 0. Ngưỡng 10⁻⁸ để phân loại hòa không được dùng làm dung sai cho giá trị bị sửa. Khoảng t chỉ mô tả tập cũ có ít hạt và nhiều so sánh sau quan sát.
4. **Công bố.** [publication.py](publication.py) đối chiếu từng cột CSV và các dòng chính trong hai báo cáo Markdown, cả 16 nhóm điểm web và 44 hồ sơ minh họa với chứng cứ riêng. Kiểm [báo cáo lặp lại](../../reports/reproduction.json) về số lượng, phiên bản và mã lượt, 15 mã thoát trong [bộ lệnh nghiệm thu](../../reports/acceptance.json) và 85 dòng [đối soát đã ghi](../../reports/reconciliation.json) của P01, P03, P07. Ở bước cuối, kiểm dấu [73 tệp bản công bố](snapshot.json) sau chuẩn hóa LF để chặn sai khác dù số liệu tổng hợp được sửa đồng thời. Dấu của danh mục này gắn trong mã. Một khác biệt văn bản hợp lệ cũng sẽ làm bản kiểm này dừng. Khi có bộ công bố mới, giữ bộ cũ và duyệt lại danh mục mới riêng.

## Kiểm thêm sổ ban đầu nếu có

~~~powershell
python -B -S -X utf8 -m quality.acceptance --root "ban sao can kiem"
python -B -S -X utf8 -m quality.acceptance --runs "thu muc cua lan do/runs" --json
~~~

`--root` chỉ đến bản sao đủ nguồn, báo cáo và `runs/summary.csv`. Mặc định kiểm chính kho chứa mã này. `--runs` chỉ nhận thư mục cha của đúng 16 mã lượt trong bảng gốc. [raw_runs.py](raw_runs.py) không dò tìm phiên mới hơn. Kiểm nội dung `series.json`, lệnh, biên nhận, dấu đầu vào, cấu hình, sổ điểm, biên bản khả thi và từng tệp quyết định. Đọc lại các trường mục tiêu dự báo, trạng thái, cận và khoảng hở từ quyết định. Thiếu bất cứ tệp bắt buộc nào khi đã dùng `--runs` đều trả 1. Kho mã kèm bảng tổng hợp. Toàn bộ 1.151 tệp của 16 mã lượt nằm trong [gói dữ liệu riêng ở v2.4.0](https://github.com/GauDenAQ/retail-decision-lab/releases/download/v2.4.0/portfolio-100.zip).

### Kiểm cả 335 quyết định từ bản tải công khai

1. Tải `portfolio-100.zip` vào thư mục gốc của bản mã nguồn. SHA-256 của tệp ZIP phải là `54aa119dfcf9afbc87f5fcee0b666d1553720a3c06de2c1ed200b3eecf8daf6c`. Trên Windows kiểm bằng `Get-FileHash -Algorithm SHA256 -LiteralPath .\portfolio-100.zip`.
2. Giải nén vào thư mục trống `portfolio-100`. Giữ nguyên thư mục con `runs`. Không trộn với các lượt bạn đã tự chạy.
3. Từ gốc kho, chạy `python -B -S -X utf8 -m quality.acceptance --runs portfolio-100/runs --json`. Bộ kiểm đối chiếu tệp gốc và quyết định. Để tính lại từng khoản của ba tình huống điển hình, dùng [bộ chấm riêng](../decision_replay/README.md) trên chính tệp ZIP chưa giải nén.

| Chế độ | Trường `scope` | `decision_files_checked` |
|---|---|---:|
| Bản công khai | public-only | 0 |
| Thêm sổ gốc | public-and-local | 335 |

Đã chạy cả hai chế độ trên Windows Python 3.10.7 một luồng, trả 0. Sổ gốc nằm riêng trên máy của đợt đo. Không cần chép sổ riêng vào bộ công bố. Tên mã lượt trong sổ không thay cho chứng cứ đã mở được tệp.

## Giới hạn và thử lỗi

Kiểm tính nhất quán và độ đầy đủ của số liệu 16 bài đã lưu. Không khởi động lại bộ giải, không tạo thế giới, không tự tính lại lãi từ từng khách, không thực hiện lại các lệnh hoặc các bài kiểm trong nhật ký. Ngay cả khi có sổ gốc, kết luận khả thi của bài toán dựa trên biên bản và liên kết tệp. Không xác thực tác giả hoặc thời điểm chạy. Các dấu không thể bảo vệ khi cả mã kiểm lẫn bản đối chiếu cùng bị thay. Chưa kiểm toán nội dung liên thông, tải lớn, thời gian thực, công thức trong tài liệu Word hay PowerPoint, hành vi trình duyệt và những nghiên cứu sau 16 bài này.

~~~powershell
python -B -S -X utf8 -m unittest quality.acceptance.test_acceptance
python -B -X utf8 -m pytest quality/acceptance -q -p no:cacheprovider
~~~

Cùng 13 phép kiểm chạy qua hai lệnh. Lệnh thứ hai cần môi trường dự án. [Bộ thử](test_acceptance.py) sao riêng bộ tệp công khai tối thiểu, chạy từ thư mục có khoảng trắng không chứa Git, kiểm cả nội dung và thời điểm sửa không đổi, rồi chủ động thử xóa báo cáo, lặp dòng, đổi mã, tráo đối chứng, sửa điểm hoặc cận khoảng mô tả, giả đồng nhất kiểu số, thay dấu quyết định, sửa biên nhận và đối chiếu lại mã thoát. Các sửa đổi chỉ ở bản sao tạm.
