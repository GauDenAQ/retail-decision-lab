# Kiểm điểm số điều phối bằng R

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Chạy tại thư mục gốc bằng R và gói `jsonlite`. Chỉ cần [dữ liệu công khai](../../dispatch/evidence/REPORT.md).

```powershell
Rscript --vanilla quality/dispatch_stats/verify.R
```

[Mã R](verify.R) tự sắp xếp 2.400 dòng theo hạt, tình huống và phương pháp. Chọn lại đối chứng theo thứ tự phá hòa trước khi đọc hiệu kết quả. Kiểm tra sổ tiền, mức phí, chỉ số thay đổi, cận, các hiệu từng nhóm, phân vị, trung bình 100 cụm và khoảng t. Phép kiểm này không thay thế [kiểm từng quyết định](../replan/README.md). Cùng người điều phối viết hai chương trình tính thống kê bằng hai ngôn ngữ khác nhau.

Kết quả trên R 4.6.2 là 6.995,57 đồng, khoảng tin cậy 95% từ 3.274,73 đến 10.716,41 đồng, p hai phía 0,0003188. Cả hai đầu khoảng đều dương theo cơ chế mô phỏng đã quy định.

**Hai phép kiểm độ nhạy sau khi có dữ liệu.** Lấy mẫu lại 20.000 lần theo danh mục, giữ nguyên cả bốn lần thay đổi, cho khoảng phân vị từ 3.360,61 đến 10.666,45 đồng. Bỏ lần lượt từng danh mục cho 100 ước lượng trung bình nằm trong khoảng 6.141,67 đến 7.641,02 đồng. Hai phép kiểm này dùng lại dữ liệu, không phải hai lần xác nhận độc lập. Chưa biết mức phí và phân phối nhu cầu ở đơn vị vận hành.
