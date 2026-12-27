# P04 · Chi phí của phần vốn dự phòng

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Trong [mẫu gốc](../p04_audit/README.md), cả ba phương pháp cùng vượt trần vốn sau biến động ở 6/10 lượt. Nhóm kiểm tra thêm việc **chỉ phân bổ một phần trần vốn**. Giữ lại 5% giảm từ 11 lượt vượt còn 1 trong 20 lượt mới khi cầu theo mô phỏng gốc. Khi nhân xác suất sử dụng với 1,10, cùng tỷ lệ dự phòng này còn 7 lượt vượt. Tăng lên 10% đưa số lần vượt về 0 trong cả hai tình huống đã thử và đánh đổi một phần thu ròng.

## Lập kế hoạch và chấm trên hai trần khác nhau

Mỗi lượt có 10.000 hồ sơ, trần dùng để chấm luôn là 550.000 nghìn đồng. Nếu dành 5%, giới hạn khi lập kế hoạch là 522.500 nghìn. Một kết quả 540.000 sau biến động vượt dự toán lập kế hoạch nhưng chưa vượt 550.000. Các vùng đều chịu giới hạn bằng 31% số vốn cho phép phân bổ, nên cùng bị thu hẹp theo tỷ lệ. Các ràng buộc khác được giữ nguyên.

Chọn 20 seed từ 2301 đến 2320 sau khi thấy lỗi dự toán ở mẫu cũ. Cả 20 nằm ngoài mười seed đánh giá gốc. Riêng 2301 cũng xuất hiện trong [phép kiểm riêng](../p04_audit/README.md) nên không tính lần kiểm đó như một mẫu bổ sung độc lập. Mỗi seed có bốn mức dự phòng và hai kịch bản chấm, tổng cộng 160 lượt. Với mỗi seed, hồ sơ và đề xuất phải trùng nhau ở cả tám lượt. Chỉ đổi hệ số sử dụng khi chấm không được làm đổi quyết định. [Bộ kiểm độc lập](../p04_audit/audit.py) tính lại 480 bộ chỉ tiêu cho ba phương pháp từ quyết định và biến ngẫu nhiên gốc. Các thí nghiệm bổ sung không thay số liệu ở bảng nghiệm thu.

## Kết quả cho phương án đề xuất

Đơn vị tiền là nghìn đồng trong 12 tháng. Cột Δ so thu ròng với không dự phòng trên cùng seed, cùng mức sử dụng. Độ lệch chuẩn tính trên 20 chênh lệch ghép cặp. Cột vượt lớn nhất chỉ lấy phần dương.

| Hệ số sử dụng | Dự phòng | Vượt trần gốc | Vượt lớn nhất | Thu ròng TB | Δ trung bình | Độ lệch chuẩn Δ |
|---:|---:|---:|---:|---:|---:|---:|
| 1,00 | 0% | 11/20 | 32.928,02 | 123.656,20 | 0 | 0 |
| 1,00 | 1% | 9/20 | 26.963,21 | 122.868,23 | −787,96 | 246,35 |
| 1,00 | 5% | 1/20 | 3.667,85 | 119.296,83 | −4.359,36 | 610,29 |
| 1,00 | 10% | 0/20 | 0 | 114.710,67 | −8.945,53 | 1.009,48 |
| 1,10 | 0% | 20/20 | 51.687,01 | 139.726,98 | 0 | 0 |
| 1,10 | 1% | 17/20 | 45.572,59 | 138.790,38 | −936,60 | 256,91 |
| 1,10 | 5% | 7/20 | 21.457,14 | 134.613,39 | −5.113,59 | 641,45 |
| 1,10 | 10% | 0/20 | 0 | 129.283,13 | −10.443,85 | 1.039,78 |

Hệ số 1,10 áp vào xác suất sử dụng khi chấm và chặn kết quả ở 1. Dư nợ, thu nhập và vốn cùng thay đổi. Không có bảo đảm mức dự phòng 10% là đủ trong tình huống khác. Kết quả phụ thuộc vào phân phối biến động, chi phí và tỷ lệ vốn giả lập. Không lấy tỷ lệ này làm chính sách cấp tín dụng.

[480 dòng chi tiết](pairs.csv) · [Kết quả cả ba phương pháp](summary.json) · [Mã chạy](study.py)

Từ gốc chạy `python research/p04_buffer/study.py` trong bản sao đã cài phụ thuộc. Mỗi lần ghi một thư mục mới dưới `runs` và cập nhật hai tệp tổng hợp trong thư mục nghiên cứu. Có thể dùng `--generate-only` rồi `--existing runs/TEN_LUOT` để tách hai công đoạn. Dự trù khoảng 1 GiB đĩa cho các tệp chi tiết.
