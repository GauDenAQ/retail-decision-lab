# Điều phối lại trước khi thực hiện

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**+6.995,57 đồng** là chênh lệch trung bình giữa lịch tính phí thay đổi và đối chứng mạnh nhất theo dự báo. Khoảng tin cậy 95% từ **+3.274,73** đến **+10.716,41 đồng**, p hai phía 0,0003188. Đơn vị là đồng cho cả danh mục 1.000 khách trong 30 ngày.

Trong 100 danh mục độc lập, ứng viên thắng 70, hòa 0 và thua 30 danh mục sau khi lấy trung bình bốn tình huống. Trung vị +6.853,38 đồng, phân vị 10% −11.773,60 đồng. Điểm kế hoạch tăng nhưng kết quả giảm trong 138/400 tình huống.

Giữ nguyên một lịch đề xuất ban đầu cho từng danh mục. Sau thay đổi, so sánh sáu cách xếp lại trên cùng dữ liệu. Trước khi xem kết quả cuối kỳ, chọn một trong năm đối chứng theo điểm kế hoạch. Luôn chấm ứng viên gốc, kể cả khi một cách khác được khuyến nghị.

[Giao thức](../PROTOCOL.md) · [Bảng 2.400 dòng](observations.csv) · [100 hạt](seeds.json) · [Tóm tắt máy đọc](summary.json) · [Chạy lại](../README.md)

## Chênh lệch theo tình huống

Mỗi dòng gồm 100 cặp, tính bằng đồng. Cột cuối đếm số lần dự báo tốt hơn nhưng kết quả kém hơn. Các bảng theo nhóm chỉ nhằm mô tả.

| Tình huống | Dự báo | Cuối kỳ | Phân vị 10% | Trung vị | Thắng / hòa / thua | Đảo chiều |
|---|---:|---:|---:|---:|---:|---:|
| Vắng một người | +1.416,69 | +1.516,04 | −7.463,10 | +0,00 | 33/40/27 | 27 |
| Rút đồng ý | +1.480,81 | −762,40 | −10.577,10 | +264,50 | 53/0/47 | 47 |
| Quỹ còn 75% | +16.044,25 | +16.685,40 | −27.302,10 | +22.503,50 | 71/0/29 | 29 |
| Kết hợp | +10.160,69 | +10.543,23 | −30.683,90 | +8.790,50 | 65/0/35 | 35 |

## Hai kết quả cực trị

Chọn hai hàng sau khi đo để kiểm tra phép tính. Mỗi hàng cho biết chênh lệch của ứng viên so với đối chứng trong cùng tình huống. Kết quả cuối kỳ bằng lợi ích gộp trừ thực chi và phí thay đổi.

| Hạt và thay đổi | Đối chứng | Dự báo | Lợi ích gộp | Thực chi | Phí đổi | Cuối kỳ |
|---|---:|---:|---:|---:|---:|---:|
| 1076052039 · Quỹ còn 75% | Lập từ đầu | +30.518 | −63.797 | +200.989 | −53.900 | −210.886 |
| 1475142021 · Kết hợp | Lập từ đầu | +15.784 | +92.020 | −71.601 | −26.400 | +190.021 |

## Điều gì xảy ra nếu phí thay đổi bị định giá sai?

Giữ cố định cả lịch và đối chứng. Chỉ chấm lại phí hủy (600 đồng), đổi đề xuất (200 đồng) và chuyển người (50 đồng). Không tính phí khi bắt buộc hủy vì mất quyền liên hệ.

| Tình huống | Miễn phí | Theo giả định | Gấp đôi phí |
|---|---:|---:|---:|
| Vắng một người | −107,96 | +1.516,04 | +3.140,04 |
| Rút đồng ý | −2.562,40 | −762,40 | +1.037,60 |
| Quỹ còn 75% | −7.711,60 | +16.685,40 | +41.082,40 |
| Kết hợp | −3.863,27 | +10.543,23 | +24.949,73 |

Trên cả bốn nhóm, chênh lệch sau thực chi trước phí là **−3.561,31 đồng**. Lợi thế tiết kiệm phí là **+10.556,88 đồng**. Giữ nguyên lịch, hiệu trung bình bằng 0 tại 33,73% mức phí giả định. Đây là phép tính độ nhạy sau khi có kết quả. Cần đo chi phí thay đổi lịch trước khi cân nhắc thử nghiệm ngoài mô phỏng.

## Từng đối chứng riêng lẻ

Mỗi ô là hiệu cuối kỳ trung bình của ứng viên trừ một đối chứng cố định. Phép so sánh chính có thể đổi đối chứng giữa các danh mục.

| Tình huống | Giữ lịch | Theo giá trị | Theo phần tăng | Theo tỷ suất | Lập từ đầu |
|---|---:|---:|---:|---:|---:|
| Vắng một người | +9.769,22 | +401.625,93 | +375.724,69 | +382.589,67 | +1.016,81 |
| Rút đồng ý | +24.795,09 | +342.710,91 | +318.719,15 | +345.850,80 | −762,40 |
| Quỹ còn 75% | +238.305,35 | +538.621,82 | +527.433,17 | +172.824,46 | +16.685,40 |
| Kết hợp | +119.276,40 | +462.771,03 | +449.499,30 | +200.935,20 | +10.543,23 |

## Giới hạn của bộ lập lịch

Cận dùng số nguyên kiểm riêng, áp dụng cho điểm dự báo của ứng viên. Khoảng cách lớn hơn 0 vẫn có thể đi cùng một lịch tối ưu. Cột rút bắt buộc chỉ đếm người nằm trong lịch cũ. Số người là trung bình trên 100 lượt.

| Tình huống | Chạm cận | Cách cận TB (đ) | Cách cận lớn nhất (đ) | Giữ nguyên | Rút bắt buộc | Bỏ chủ động | Thêm mới |
|---|---:|---:|---:|---:|---:|---:|---:|
| Vắng một người | 4 | 373,78 | 2.874 | 326,05 | 0,00 | 0,82 | 1,12 |
| Rút đồng ý | 0 | 92,80 | 2.213 | 294,25 | 33,11 | 0,08 | 34,15 |
| Quỹ còn 75% | 0 | 265,02 | 14.659 | 295,65 | 0,00 | 16,39 | 5,04 |
| Kết hợp | 1 | 186,37 | 6.539 | 290,51 | 20,32 | 5,44 | 12,29 |

## Tái lập và phạm vi

Thời gian tạo mỗi danh mục, lập lịch gốc, xử lý bốn thay đổi và chấm điểm có trung vị 2,95 giây. Khoảng từ 1,63 đến 8,09 giây trên máy thử. Chưa gồm ghi đĩa, đọc lại và giải lại. Không dùng thời gian này làm cam kết dịch vụ.

Mỗi hạt là một đơn vị suy luận. Khoảng t chỉ phản ánh biến động của bộ sinh khi giữ nguyên các giả định. Chưa định giá phí bàn giao ngoài thực tế hoặc đo tác động nhân quả. P04 chỉ đưa vào hàng đợi rà soát.

- Mã khóa `9b06490aba6c45f95e2aa7f54c29c33f230b320caaab7855bc10c851ca7b695c`
- SHA-256 bảng `f365a626ca657dd97f73e74cc9595f5c85073f6903c8eb61604286c2a2baea99`
- SHA-256 gói `0faa9bce528b5538aa210001fe983dc113c7e3673629b73621b10ac2aacb572c`
