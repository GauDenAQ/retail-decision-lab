# P01 · Lập lịch liên hệ cho tới 10 triệu hồ sơ

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

[Thử ba quy mô](https://gaudenaq.github.io/retail-decision-lab/scale/) · [Báo cáo Word](word/Scale_Review.docx) · [PowerPoint](slides/Scale_Brief.pptx) · [34 ca dạng CSV](../../quality/scale_claims/extended_cases.csv) · [Biên bản đăng ký](https://github.com/GauDenAQ/retail-decision-lab/issues/21)

**Lịch hai lượt tăng 905.026 đồng giá trị dự báo trong ca 10 triệu hồ sơ.** Tính trên lịch gốc 17.162.716.787 đồng, mức tăng là 0,0052732%. Cận trên giảm thêm 25.916 đồng. Vì vậy khoảng giữa cận trên và cận dưới thu hẹp 930.942 đồng trên 989.519 đồng ban đầu, tương đương 94,0803%. Hai tỷ lệ trả lời hai câu hỏi khác nhau.

| Hồ sơ mỗi ca | Ca | Đề xuất đã xét | Mức tăng giá trị trung bình | Mức thu hẹp khoảng cận trung bình |
|---:|---:|---:|---:|---:|
| 100.000 | 30 | 53.640.350 | 0,0036371% | 93,5088% |
| 1.000.000 | 3 | 53.612.144 | 0,0049978% | 95,1126% |
| 10.000.000 | 1 | 178.662.840 | 0,0052732% | 94,0803% |

Trung bình của tỷ lệ từng ca trước khi dùng phương án dự phòng. Hai mốc lớn dùng lại vị trí đầu của mẫu. Tổng cộng có 285.915.334 lượt xét, tương ứng 262.690.436 đề xuất phân biệt. [Bảng tính](../../quality/scale_claims/extended_claims.json) ghi cả tỷ lệ tính từ tổng và từng cực trị.

## Khi nào lịch có thể dùng?

Giả định 50 sản phẩm, mỗi hồ sơ nhận tối đa một đề xuất. Sau mỗi khối 10.000 hồ sơ, tổng chi đến thời điểm đó phải nằm trong quỹ đã cấp. Ở ca lớn nhất, phương án chỉ cần đủ quỹ cuối kỳ cho giá trị dự báo cao hơn 9.346 đồng, nhưng vượt trần ở **392/1.000 khối**, mức vượt lớn nhất 6.624.350 đồng. Lịch được chọn theo trần lũy kế không vi phạm ở khối nào. Khoảng cận còn 58.577 đồng nên chưa chứng minh tối ưu toàn cục. Chưa đo tác động lên hành vi sau liên hệ.

Chỉ **30 ca đầu** được dùng cho phép thử chính. Một ca đạt khi khoảng gốc dương, khoảng mới giảm ít nhất 20% và cận dưới không giảm. Cả 30 ca đạt, so với mốc cần ít nhất 20. Xác suất đuôi siêu bội một phía xấp xỉ 9,31 × 10⁻¹⁰ dưới giả thuyết tối đa nửa miền hạt đạt và phép rút đồng đều không hoàn lại. Con số này chỉ kiểm điều kiện toán học đã chốt, không đo khả năng sinh lợi.

Ca 10 triệu chiếm 2.992,33 giây tính vào hạn, gồm kiểm cuối, đỉnh bộ nhớ quá trình ghi nhận 167,891 MiB. Đây là **một lần đo** trên máy tham chiếu. [Thử khác nền](../../quality/scale_portability/README.md) trên 15 ca phát triển cho cùng lựa chọn và cận nguyên, chỉ 5/15 hồ sơ Linux khớp từng byte. Chưa lặp phép đo 10 triệu trên Linux. Giá trị tuyệt đối và thời gian đều phụ thuộc cấu hình.

## Dấu vết thử nghiệm

[Mã đã khóa](https://github.com/GauDenAQ/retail-decision-lab/tree/838fee25b028da2401bdb67d2d3e9080fae37543) và [giao thức](../../research/scale_trial/PROTOCOL.md) mô tả trạng thái **trước** khi mở mẫu. Các tài liệu diễn tập ở giai đoạn đó được giữ nguyên.

- Đối chiếu [danh sách đúng thứ tự](ordered-seeds.json) với `seeds_sha256` trong [đăng ký](../../research/scale_trial/registration.json). Hạt là số nguyên 64 bit, khi kiểm nên dùng Python để giữ chính xác từng chữ số.
- [Duyệt 100 nghìn](approval-100k.md), [duyệt một triệu](approval-1m.md) và [duyệt mười triệu](approval-10m.md) có dấu khớp bình luận ở #21. Đây là các lượt duyệt nội bộ.
- [77 sự kiện](10m-status.json) · [Báo cáo bàn giao](scale-10m.json) · [Kiểm độc lập](10m-independent.json). Trường `published_review_run=false` thuộc bước đóng gói. Bộ kiểm độc lập đã chạy riêng, tái dựng các đề xuất và kiểm từng lựa chọn.

## Chạy lại phép kiểm

Tại gốc kho, lệnh đầu đối chiếu các bảng, biên bản, hạt, kết quả kiểm độc lập và tệp Office. Lệnh thứ hai kiểm dữ liệu của trang tương tác.

```sh
python -B -S -X utf8 -m reports.scale_study.check
python -B -S -X utf8 -m scale_view.publish --check
```

Để kiểm từ sổ, tải `scale-10m.zip` ở [bản phát hành](https://github.com/GauDenAQ/retail-decision-lab/releases) về thư mục gốc. SHA-256 phải là `e563d8471ba9454c662ef2681b544021d218913e47f7249ff4388b77919c57fb`. Kiểm số học trước. Chỉ giải nén gói đã xác minh vào thư mục trống `scale-10m` nếu cần kiểm từng lựa chọn bằng lệnh cuối. Lệnh cuối cần [phụ thuộc đã khóa](../../requirements.lock).

```sh
python -B -S -X utf8 -m quality.scale_claims --archive scale-10m.zip --compare reports/scale_study/scale-10m.json --extended-sha256 e563d8471ba9454c662ef2681b544021d218913e47f7249ff4388b77919c57fb --check
python -B -X utf8 -m quality.scale_trial_review published --export scale-10m --registration 6550cb38d5cc9834dfb4cb7fb7bfcce5ce3191145d666f03a96dbfede608b3f1 --head 676d9d3551a3ba2b66c8cf45077b47c4f3aad19e07d6126f6204089de40cad9b --commit 838fee25b028da2401bdb67d2d3e9080fae37543 --reviews "484a85346459359e462c78da56fcba3f9776ede98b61b23adb28f72934297d37,57ddb848f1e3127650a0b509e5e199d2603f571fede1e7a8739d90f88b360ee0,62e26b865fb14008a243feb23284336df8c28f0d3266afe06084cea2f89031b6" --stage 10m
```
