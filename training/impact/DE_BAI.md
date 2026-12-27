# Bài thực hành · Lịch R có tạo thêm giá trị so với T?

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Bạn nhận hai lịch đã chốt trước khi có kết quả và một nhật ký thử nghiệm ngẫu nhiên. Mỗi người chỉ có một nhãn. Hãy dùng Python để ước lượng chênh lệch giá trị tăng thêm sau phí của **R trừ T**, cho biết độ bất định và giải thích vì sao chưa thể nhìn vào tỷ lệ thành công của riêng người nhận gói để kết luận.

## Cách làm

1. Mở `case.json`, giữ nguyên đề và tệp trống `submission.json`. Tự hoàn thiện ba hàm trong bản `starter.py` vừa tạo. Có thể tự viết chương trình khác để tạo JSON cùng cấu trúc. Chỉ tự chạy mã do bạn kiểm soát.
2. Đứng tại thư mục gốc của kho. Ví dụ nếu tạo đề trong `runs/log42`, chạy các lệnh dưới. Thay đường dẫn theo nơi bạn tạo đề. Đổi tên lần thử thành `try2`, `try3` khi cần, vì chương trình không ghi đè.
3. Tự chấm bằng tệp JSON, đọc `feedback`, xem `blocking` và sửa lý do mất điểm. Với trường lô hoặc mẫu lỗi, chỉ số trong ngoặc vuông bắt đầu từ 1. Khi bí, mở `GOI_Y.md`. Bộ chấm không chạy tệp Python của người nộp.

```sh
python runs/log42/starter.py try1
python -m training.impact grade --case runs/log42/case.json --submission runs/log42/try1.json
```

## Dữ liệu đã biết

Có 8 lô độc lập, mỗi lô 60 người. Mỗi người đủ điều kiện và chỉ nhận một nhánh. Đơn vị tiền **nghìn đồng** cho 90 ngày. Mã 0 không liên hệ, mã 1 hướng dẫn số ngày 1, mã 2 hẹn hỗ trợ ngày 7. Chi phí tương ứng 0, 4, 12. Trừ phí lịch một lần dù thành công hay thất bại. Nhật ký thử nghiệm dùng quỹ khác. Hai lịch dùng chung nhật ký. Không lựa chọn lại hành động sau khi có nhãn.

| Trường trong một hàng | Ý nghĩa |
|---|---|
| `lot`, `id` | Mã lô nằm ở phần tử của `lots`. Mã người chỉ duy nhất trong lô. Ghép bằng cả hai mã. |
| `R`, `T` | Hành động của hai lịch giả định, cố định trước phân công. |
| `margin_k` | Giá trị đóng góp nếu còn hoạt động ở cả ngày 60 và ngày 90 tính từ ngày chốt. |
| `group` | Mức quen số thấp, cao hoặc thiếu. |
| `e_pct` | Ba xác suất phân công đã biết cho mã 0, 1, 2 theo phần trăm. |
| `q_pct` | Ba dự báo phụ cố định trước khi mở nhật ký, cũng theo phần trăm. Không phải nhãn. |
| `arm`, `y` | Nhánh thực nhận A và nhãn quan sát Y thuộc {0, 1}. |
| `observed` | Ngày nhãn được ghi nhận, phải nằm trong 90–95 kể cả hai đầu. |

Trong từng tầng 20 người, thứ tự phân công được xáo đều với số lượng cố định. Xác suất biên theo người là `low` [35,15,50], `high` [35,50,15], `missing` [40,30,30] phần trăm. Các nhánh trong một tầng phụ thuộc nhau. Ví dụ nhóm thấp có đúng 7 người ở nhánh 0, 3 ở nhánh 1 và 10 ở nhánh 2. Đây là thiết kế bài học, không được thay bằng chia đều một phần ba. Dùng xác suất biên cho kỳ vọng và dùng **lô** làm đơn vị suy luận.

## Nhiệm vụ và hợp đồng trả lời

1. `checks` gồm 8 mã theo thứ tự của `probes`. Từng mẫu độc lập có tối đa một lỗi. Đúng hoàn toàn ghi `ok`. Ngày ngoài hạn ghi `date`. Mã phân công sai ghi `arm`. Nhãn sai ghi `label`. Sai xác suất theo tầng hoặc mất tính dương ghi `design`. Dự báo ngoài [0,100] ghi `forecast`. Các mẫu này **không** thuộc tám lô. Nếu gặp lỗi thật ở lô chấm phải dừng, không loại hàng rồi tính tiếp.
2. Với từng lô, giữ nguyên `lot`. Tính `changed` là số người có R khác T. Tính `cost_R_k` và `cost_T_k` là tổng phí từng lịch. Cả ba trường là số nguyên. Tính `ipw_k` và `aipw_k` là hai ước lượng **tổng** chênh ròng R trừ T trên lô. Tất cả người có R giống T đều đóng góp 0 vào hiệu, nhưng vẫn phải tính phí riêng từng lịch.
3. `summary` gồm `mean_ipw_k` và `mean_aipw_k` là trung bình của tám tổng tương ứng. Với d là tám tổng AIPW, tính `se_k` bằng độ lệch chuẩn **mẫu** của d chia căn 8. `low_k` và `high_k` là hai đầu khoảng t hai phía 95% dùng `t975` trong đề, 7 bậc tự do. Ghi `verdict` bằng `R` khi cận dưới dương, `T` khi cận trên âm, còn lại `unclear`. Khoảng chứa 0 không chứng minh hai lịch tương đương.
4. Giữ nguyên `case_id`, `disclaimer`, tên trường, số lô và thứ tự. Không thêm trường hoặc khóa trùng. JSON UTF-8, tối đa 32.768 byte. Không làm tròn trung gian. Dung sai tuyệt đối 0,000001 nghìn đồng cho số thực. Có thể để `null` ở ô chưa làm để nhận góp ý.

## Thang tự chấm

| Bằng chứng | Điểm |
|---|---:|
| 8 mẫu kiểm dữ liệu × 2 | 16 |
| Số hành động khác và hai tổng phí, mỗi trường 1 điểm mỗi lô | 24 |
| 8 tổng IPW × 2 | 16 |
| 8 tổng AIPW × 3 | 24 |
| Hai trung bình × 2, sai số chuẩn 4, hai cận × 3, kết luận 6 | 20 |

Đạt khi từ 80/100 và đúng toàn bộ mẫu kiểm, hai dãy ước lượng cùng phần tổng hợp. Lỗi cấu trúc hoặc sửa đề được 0. Hãy hướng tới 100 trước khi dùng sản phẩm trong hồ sơ. Chấm tự động chỉ xác minh các con số, không chứng nhận tác giả hoặc chất lượng mã của bạn.

## Phần bảo vệ tự chấm ngoài thang số

Đính kèm mã do bạn viết, lệnh tái lập, một kết quả ban đầu sai và giải thích bản sửa. Ghi một trang trả lời ba câu. Vì sao phải có cơ hội nhận cả hai hành động đang so? Vì sao không được nhân số đơn vị suy luận lên 480? Điều gì khiến một kết quả dương vẫn chưa đủ để chọn R? Nêu rõ đóng góp cá nhân và phần được hỗ trợ.
