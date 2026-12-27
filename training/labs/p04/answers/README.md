# P04 · Lời giải mẫu sau khi tự thử

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

[Lệnh chạy và công thức](../README.md) · [Mã giải mẫu](solution.py) · [Bộ chấm](../cli.py)

## Một nghiệm tối ưu cho seed 42

Đơn vị tiền là nghìn đồng trong 12 tháng. Bảng chỉ liệt kê hành động khác giữ nguyên. Tệp nộp thật phải có đủ 10 dòng.

| Hồ sơ | Vùng | Hành động | Vốn | EL | Thu ròng |
|---|---|---|---:|---:|---:|
| H01 | A | low | 301 | 36 | 85 |
| H02 | B | low | 285 | 39 | 60 |
| H03 | C | low | 301 | 17 | 75 |
| H04 | A | review | 0 | 0 | 15 |
| H06 | C | high | 455 | 60 | 118 |
| H07 | A | review | 0 | 0 | 20 |
| **Tổng** | | | **1.342** | **152** | **373** |

H05, H08, H09 và H10 chọn `keep`. Vốn theo vùng là 301, 285 và 756. Cả hai lượt rà soát đã dùng. Còn 458 vốn tổng nhưng chỉ còn 13 EL. Tăng thấp cho H05 cần 144 vốn và 16 EL nên phương án ấy không thể thêm vào. Đây là lý do phải theo dõi đồng thời cả vốn và tổn thất.

H01 bậc cao thu riêng 196, lớn hơn 85 ở bậc thấp. Đổi riêng H01 lên cao làm EL tăng từ 36 lên 120, đẩy EL danh mục lên 236. Kiểm tra lợi ích riêng lẻ không đủ để ra quyết định.

## Tìm nghiệm bằng nhánh cận

Xét lần lượt từng hồ sơ. Mỗi nhánh chọn đúng một hành động hợp lệ, gồm cả giữ nguyên. Cập nhật tổng vốn, vốn vùng, EL và lượt rà soát. Nếu một trần bị vượt thì dừng nhánh vì mọi tài nguyên tiêu thụ đều không âm. Khi quay lui, hoàn lại vốn vùng cho nhánh kế tiếp.

Trước khi duyệt, tính tổng giá trị cao nhất của từng hồ sơ còn lại khi tạm bỏ các trần chung. Cộng số này với thu đã chọn cho cận trên của mọi cách đi tiếp. Nếu cận không lớn hơn nghiệm tốt nhất đã có, bỏ nhánh mà không làm mất giá trị tối ưu. Duyệt phương án thu cao trước để sớm có cận dưới tốt. Khi hòa giữ nghiệm tốt nhất gặp đầu tiên. Thời gian xấu nhất tăng theo tích số lựa chọn. Bộ nhớ ngoài dữ liệu tăng tuyến tính theo số hồ sơ nếu coi số vùng và số hành động mỗi người cố định.

## Vì sao thước chấm độc lập với lời giải?

Bộ chấm liệt kê các nhóm lựa chọn trong từng vùng. Loại nhóm vượt trần, sau đó với cùng ba tổng (vốn, EL, lượt rà soát) chỉ giữ giá trị lớn nhất. Thay một nhóm bằng nhóm tốt hơn dùng cùng tài nguyên không làm thay đổi tính khả thi khi ghép vùng. Duyệt mọi cách ghép ba vùng còn lại và lấy tổng thu lớn nhất thỏa cả ba trần chung. Lập luận này chứng minh giá trị tối ưu và không đòi hỏi học viên chọn đúng danh sách của lời giải mẫu.

Hai thuật toán dùng chung bảng dòng tiền đã tính từ đề. Để tránh bỏ sót lỗi chung ở công thức, kiểm thử lập lại các giá trị bằng số thập phân với quy tắc làm tròn nửa lên, rồi duyệt trực tiếp 4⁷ × 3 × 2 × 1 = 98.304 tổ hợp trước khi xét trần. Mỗi lần chấm tự tính lại giá trị chuẩn, không dựa vào bảng ví dụ này.
