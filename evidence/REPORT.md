# Kết quả xác nhận theo cặp

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Mỗi nghiên cứu dùng 100 hạt riêng. Mỗi hạt được chấm trong hai kịch bản. Phép so sánh chính là điểm phương án mới trừ điểm đối chứng chính ở điều kiện cơ sở. Điểm cao hơn tốt hơn. P13 lấy số đối của chi phí. Mỗi hàng dùng đơn vị riêng. Không cộng các hàng.

[Giao thức](../studies/CONTRACT.md) · [Hạt](confirmation-plan.json) · [Phiên bản mã](freeze.json) · [Từng lần chấm](paired.csv) · [Thống kê đầy đủ](summary.json)

Khoảng t 95% được tính theo hạt cho từng phép so sánh, chưa điều chỉnh đồng thời. Chỉ p hai phía của sáu phép chính được hiệu chỉnh Holm. Dấu gạch ngang chỉ trường hợp phương sai bằng 0. Dung sai đếm hòa là 10⁻⁸ theo giao thức cấp kho. Tất cả con số đều thuộc mô phỏng. Điểm phản ánh cả các giả định chi phí và hậu quả ngoài kế hoạch. Giá trị kinh doanh thực tế chưa xác minh.

## [P04 · Dự phòng vốn](../studies/capital/README.md)

Đơn vị nghìn đồng / 12 tháng. Quy mô đầu vào 3000. Mỗi hạt dùng chung dữ liệu cho các chính sách trong cùng điều kiện. Xem [quy tắc chấm](../studies/capital/PROTOCOL.md).

| Kịch bản | So với | Điểm mới | Điểm đối chứng | Chênh TB | Khoảng 95% | Độ lệch chuẩn | Trung vị | P10 | Min | Max | Thắng / hòa / thua |
|---|---|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|
| Cơ sở | reference | 35 469,976 | 35 414,049 | 55,927 | 5,112 – 106,742 | 256,095 | 127,058 | -471,225 | -807,471 | 579,637 | 82 / 0 / 18 |
| Cơ sở | baseline | 35 469,976 | 34 244,929 | 1 225,047 | 651,223 – 1 798,870 | 2 891,940 | -620,257 | -1 413,741 | -1 836,055 | 6 646,246 | 49 / 0 / 51 |
| Cơ sở | tier | 35 469,976 | 25 136,116 | 10 333,860 | 9 638,871 – 11 028,848 | 3 502,584 | 10 007,836 | 6 113,350 | 4 913,379 | 18 013,195 | 100 / 0 / 0 |
| Thay đổi | reference | 38 587,591 | 38 775,131 | -187,540 | -266,998 – -108,081 | 400,453 | 10,287 | -703,962 | -952,100 | 645,346 | 51 / 0 / 49 |
| Thay đổi | baseline | 38 587,591 | 35 139,544 | 3 448,046 | 2 808,882 – 4 087,211 | 3 221,242 | 5 028,255 | -1 254,670 | -1 888,523 | 6 718,143 | 75 / 0 / 25 |
| Thay đổi | tier | 38 587,591 | 25 808,235 | 12 779,356 | 12 028,132 – 13 530,580 | 3 785,998 | 14 222,392 | 7 178,277 | 5 137,384 | 18 406,011 | 100 / 0 / 0 |

p sau hiệu chỉnh Holm là 0.06267. Khi điều kiện thay đổi, chênh lệch so với đối chứng chính thay đổi trung bình -243,467. Trung vị thời gian tính là 0,156 giây, kiểm là 0,019 giây. Tất cả bản ghi qua kiểm tra ràng buộc khi lập kế hoạch. Rủi ro khi thực hiện vẫn có thể phát sinh.

## [P08 · Rủi ro danh mục](../studies/portfolio/README.md)

Đơn vị triệu đồng quy đổi / năm. Quy mô đầu vào 800. Mỗi hạt dùng chung dữ liệu cho các chính sách trong cùng điều kiện. Xem [quy tắc chấm](../studies/portfolio/PROTOCOL.md).

| Kịch bản | So với | Điểm mới | Điểm đối chứng | Chênh TB | Khoảng 95% | Độ lệch chuẩn | Trung vị | P10 | Min | Max | Thắng / hòa / thua |
|---|---|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|
| Cơ sở | reference | 205,971 | 203,306 | 2,665 | 2,242 – 3,088 | 2,131 | 2,549 | 0,156 | -2,736 | 8,427 | 91 / 0 / 9 |
| Cơ sở | baseline | 205,971 | 204,646 | 1,325 | 0,985 – 1,664 | 1,711 | 1,205 | -0,647 | -3,957 | 6,089 | 80 / 0 / 20 |
| Thay đổi | reference | 174,332 | 171,161 | 3,171 | 2,800 – 3,542 | 1,871 | 2,916 | 0,952 | -0,885 | 8,441 | 98 / 0 / 2 |
| Thay đổi | baseline | 174,332 | 173,949 | 0,384 | 0,132 – 0,635 | 1,267 | 0,321 | -1,125 | -3,038 | 4,141 | 62 / 0 / 38 |

p sau hiệu chỉnh Holm là 2.125e-21. Khi điều kiện thay đổi, chênh lệch so với đối chứng chính thay đổi trung bình 0,506. Trung vị thời gian tính là 0,124 giây, kiểm là 0,094 giây. Tất cả bản ghi qua kiểm tra ràng buộc khi lập kế hoạch. Rủi ro khi thực hiện vẫn có thể phát sinh.

## [P09 · Điều phối hồ sơ](../studies/queueing/README.md)

Đơn vị hồ sơ đúng hạn/ngày. Quy mô đầu vào 750. Mỗi hạt dùng chung dữ liệu cho các chính sách trong cùng điều kiện. Xem [quy tắc chấm](../studies/queueing/PROTOCOL.md).

| Kịch bản | So với | Điểm mới | Điểm đối chứng | Chênh TB | Khoảng 95% | Độ lệch chuẩn | Trung vị | P10 | Min | Max | Thắng / hòa / thua |
|---|---|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|
| Cơ sở | reference | 695,600 | 697,400 | -1,800 | -2,541 – -1,059 | 3,734 | -2,000 | -6,100 | -10,000 | 8,000 | 29 / 8 / 63 |
| Cơ sở | baseline | 695,600 | 554,740 | 140,860 | 136,667 – 145,053 | 21,133 | 139,000 | 116,000 | 100,000 | 196,000 | 100 / 0 / 0 |
| Cơ sở | adaptive_edf | 695,600 | 697,400 | -1,800 | -2,541 – -1,059 | 3,734 | -2,000 | -6,100 | -10,000 | 8,000 | 29 / 8 / 63 |
| Cơ sở | fifo | 695,600 | 523,840 | 171,760 | 168,961 – 174,559 | 14,106 | 171,000 | 154,800 | 144,000 | 213,000 | 100 / 0 / 0 |
| Cơ sở | p09 | 695,600 | 679,460 | 16,140 | 14,488 – 17,792 | 8,328 | 16,000 | 5,900 | -7,000 | 41,000 | 97 / 0 / 3 |
| Cơ sở | static_guard | 695,600 | 695,600 | 0,000 | — | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 | 0 / 100 / 0 |
| Cơ sở | trigger | 695,600 | 697,400 | -1,800 | -2,541 – -1,059 | 3,734 | -2,000 | -6,100 | -10,000 | 8,000 | 29 / 8 / 63 |
| Cơ sở | unguarded | 695,600 | 696,060 | -0,460 | -1,006 – 0,086 | 2,754 | -1,000 | -4,000 | -9,000 | 6,000 | 40 / 8 / 52 |
| Thay đổi | reference | 740,710 | 430,230 | 310,480 | 296,319 – 324,641 | 71,368 | 299,500 | 228,900 | 163,000 | 556,000 | 100 / 0 / 0 |
| Thay đổi | baseline | 740,710 | 735,290 | 5,420 | 4,273 – 6,567 | 5,779 | 5,000 | -2,000 | -9,000 | 29,000 | 84 / 1 / 15 |
| Thay đổi | adaptive_edf | 740,710 | 741,840 | -1,130 | -1,617 – -0,643 | 2,452 | -1,000 | -4,000 | -13,000 | 3,000 | 21 / 27 / 52 |
| Thay đổi | fifo | 740,710 | 660,270 | 80,440 | 76,469 – 84,411 | 20,014 | 78,000 | 57,900 | 34,000 | 154,000 | 100 / 0 / 0 |
| Thay đổi | p09 | 740,710 | 392,670 | 348,040 | 330,444 – 365,636 | 88,677 | 327,500 | 260,000 | 188,000 | 626,000 | 100 / 0 / 0 |
| Thay đổi | static_guard | 740,710 | 442,250 | 298,460 | 287,561 – 309,359 | 54,928 | 296,000 | 233,600 | 171,000 | 471,000 | 100 / 0 / 0 |
| Thay đổi | trigger | 740,710 | 737,420 | 3,290 | 2,274 – 4,306 | 5,121 | 3,000 | -2,000 | -17,000 | 18,000 | 70 / 11 / 19 |
| Thay đổi | unguarded | 740,710 | 742,080 | -1,370 | -1,799 – -0,941 | 2,163 | -1,000 | -4,000 | -10,000 | 3,000 | 17 / 22 / 61 |

p sau hiệu chỉnh Holm là 1.549e-05. Khi điều kiện thay đổi, chênh lệch so với đối chứng chính thay đổi trung bình 312,280. Trung vị thời gian tính là 0,159 giây, kiểm là 0,153 giây. Tất cả bản ghi qua kiểm tra ràng buộc khi lập kế hoạch. Rủi ro khi thực hiện vẫn có thể phát sinh.

## [P10 · Tác động của hỗ trợ](../studies/retention/README.md)

Đơn vị nghìn đồng/90 ngày. Quy mô đầu vào 5000. Mỗi hạt dùng chung dữ liệu cho các chính sách trong cùng điều kiện. Xem [quy tắc chấm](../studies/retention/PROTOCOL.md).

| Kịch bản | So với | Điểm mới | Điểm đối chứng | Chênh TB | Khoảng 95% | Độ lệch chuẩn | Trung vị | P10 | Min | Max | Thắng / hòa / thua |
|---|---|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|
| Cơ sở | reference | 12 883,931 | 12 763,256 | 120,675 | 78,040 – 163,310 | 214,871 | 124,098 | -94,445 | -412,504 | 849,375 | 73 / 0 / 27 |
| Cơ sở | baseline | 12 883,931 | -3 782,846 | 16 666,777 | 16 388,031 – 16 945,523 | 1 404,815 | 16 780,456 | 14 934,263 | 12 998,076 | 20 559,833 | 100 / 0 / 0 |
| Thay đổi | reference | -4 350,973 | -4 382,727 | 31,753 | -38,225 – 101,732 | 352,674 | 11,486 | -379,242 | -951,540 | 924,170 | 52 / 0 / 48 |
| Thay đổi | baseline | -4 350,973 | -13 389,356 | 9 038,383 | 8 728,535 – 9 348,231 | 1 561,561 | 9 064,584 | 6 823,051 | 6 134,087 | 13 541,870 | 100 / 0 / 0 |

p sau hiệu chỉnh Holm là 7.167e-07. Khi điều kiện thay đổi, chênh lệch so với đối chứng chính thay đổi trung bình -88,921. Trung vị thời gian tính là 0,060 giây, kiểm là 0,029 giây. Tất cả bản ghi qua kiểm tra ràng buộc khi lập kế hoạch. Rủi ro khi thực hiện vẫn có thể phát sinh.

## [P13 · Dự trữ và tiếp quỹ](../studies/inventory/README.md)

Đơn vị nghìn đồng / 14 ngày. Quy mô đầu vào 180. Mỗi hạt dùng chung dữ liệu cho các chính sách trong cùng điều kiện. Xem [quy tắc chấm](../studies/inventory/PROTOCOL.md).

| Kịch bản | So với | Điểm mới | Điểm đối chứng | Chênh TB | Khoảng 95% | Độ lệch chuẩn | Trung vị | P10 | Min | Max | Thắng / hòa / thua |
|---|---|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|
| Cơ sở | reference | -49 094,150 | -50 222,770 | 1 128,620 | 1 009,667 – 1 247,573 | 599,496 | 1 067,000 | 462,400 | -288,000 | 2 474,000 | 97 / 0 / 3 |
| Cơ sở | baseline | -49 094,150 | -52 057,830 | 2 963,680 | 2 691,634 – 3 235,726 | 1 371,048 | 2 914,500 | 1 315,400 | -645,000 | 5 867,000 | 98 / 0 / 2 |
| Thay đổi | reference | -49 666,260 | -48 766,490 | -899,770 | -957,536 – -842,004 | 291,128 | -922,500 | -1 189,700 | -1 576,000 | 26,000 | 1 / 0 / 99 |
| Thay đổi | baseline | -49 666,260 | -45 799,140 | -3 867,120 | -3 948,097 – -3 786,143 | 408,105 | -3 911,500 | -4 358,800 | -4 927,000 | -2 768,000 | 0 / 0 / 100 |

p sau hiệu chỉnh Holm là 1.048e-33. Khi điều kiện thay đổi, chênh lệch so với đối chứng chính thay đổi trung bình -2 028,390. Trung vị thời gian tính là 0,149 giây, kiểm là 0,018 giây. Tất cả bản ghi qua kiểm tra ràng buộc khi lập kế hoạch. Rủi ro khi thực hiện vẫn có thể phát sinh.

## [P01 + P07 · Phân bổ liên thông](../studies/coordination/README.md)

Đơn vị nghìn đồng / 30 ngày. Quy mô đầu vào 1000. Mỗi hạt dùng chung dữ liệu cho các chính sách trong cùng điều kiện. Xem [quy tắc chấm](../studies/coordination/PROTOCOL.md).

| Kịch bản | So với | Điểm mới | Điểm đối chứng | Chênh TB | Khoảng 95% | Độ lệch chuẩn | Trung vị | P10 | Min | Max | Thắng / hòa / thua |
|---|---|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|
| Cơ sở | reference | 1 595,442 | 1 595,410 | 0,032 | -2,709 – 2,773 | 13,814 | 0,273 | -7,293 | -94,450 | 58,045 | 60 / 1 / 39 |
| Cơ sở | baseline | 1 595,442 | 1 181,685 | 413,757 | 393,011 – 434,503 | 104,557 | 405,463 | 298,265 | 39,283 | 777,194 | 100 / 0 / 0 |
| Cơ sở | feedback | 1 595,442 | 1 595,410 | 0,032 | -2,709 – 2,773 | 13,814 | 0,273 | -7,293 | -94,450 | 58,045 | 60 / 1 / 39 |
| Thay đổi | reference | 1 585,099 | 1 577,897 | 7,202 | 4,058 – 10,347 | 15,848 | 4,534 | -11,172 | -30,208 | 58,755 | 68 / 0 / 32 |
| Thay đổi | baseline | 1 585,099 | 857,803 | 727,296 | 696,409 – 758,183 | 155,661 | 716,807 | 545,902 | 329,933 | 1 332,452 | 100 / 0 / 0 |
| Thay đổi | feedback | 1 585,099 | 1 577,897 | 7,202 | 4,058 – 10,347 | 15,848 | 4,534 | -11,172 | -30,208 | 58,755 | 68 / 0 / 32 |

p sau hiệu chỉnh Holm là 0.9817. Khi điều kiện thay đổi, chênh lệch so với đối chứng chính thay đổi trung bình 7,171. Trung vị thời gian tính là 0,588 giây, kiểm là 0,019 giây. Tất cả bản ghi qua kiểm tra ràng buộc khi lập kế hoạch. Rủi ro khi thực hiện vẫn có thể phát sinh.

## Tái kiểm

Từ thư mục gốc, chạy `python -m workbench.publication verify` để đối chiếu bảng và trang web. Tải `decisions-1200.zip` trong bản phát hành rồi thêm `--archive decisions-1200.zip` để kiểm tra từng quyết định. Không cần giải nén. Dùng cùng phiên bản mã với bản phát hành và môi trường trong [tệp khóa](../requirements.lock).
