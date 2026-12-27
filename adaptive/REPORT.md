# Kiểm định năm chính sách qua ba tình huống

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Mỗi hàng chính có 100 hạt độc lập trong mô phỏng. Mỗi hạt đóng góp trung bình ba chênh lệch điểm của phương án mới so với đối chứng đã chọn trước. Đây là quy ước đánh giá. Chưa có dữ liệu về tỷ trọng các tình huống trong thực tế. Điểm càng cao càng tốt. Không cộng các hàng khác đơn vị hoặc kỳ hạn.

[Thiết kế](../pilots/CONTRACT.md) · [Sự cố P03](../pilots/round1/README.md) · [Lịch hạt](pilot-plan.json) · [Bảng điểm](observations.csv) · [Thống kê đầy đủ](summary.json)

| Bài | Đơn vị | Hiệu chính | Khoảng 95% | p Holm | Thắng/hòa/thua | Hiệu hai điểm xấu nhất |
|---|---|---:|---:|---:|---:|---:|
| P02 · Gói dịch vụ | nghìn đồng / 12 tháng | -594,38 | [-1 110,63 đến -78,14] | 0,0245 | 34/1/65 | 1 857,37 |
| P03 · Ưu đãi tái tục | nghìn đồng / toàn kỳ hạn | 6 625,06 | [5 942,44 đến 7 307,67] | <0,0001 | 98/0/2 | 15 040,29 |
| P04 · Vốn dự phòng | nghìn đồng / 12 tháng | 257,35 | [140,60 đến 374,09] | <0,0001 | 65/0/35 | -376,72 |
| P09 · Bố trí ca làm | hồ sơ đúng hạn tương đương/ngày | 27,50 | [23,73 đến 31,27] | <0,0001 | 98/0/2 | 107,35 |
| P13 · Tiếp quỹ | nghìn đồng / 14 ngày | 9 075,77 | [8 862,04 đến 9 289,50] | <0,0001 | 100/0/0 | 7 744,77 |

Khoảng t 95% tính riêng từng hàng. Chỉ các giá trị p hai phía của năm hiệu chính được điều chỉnh Holm ở mức 5%. Với phương sai bằng 0, dấu gạch ngang thay cho khoảng và kiểm định. Dung sai hòa là 10⁻⁸. Cột cuối lấy điểm thấp nhất của mỗi cách trong ba tình huống, trừ hai số đó rồi mới lấy trung bình theo hạt. Mọi so sánh phụ bên dưới là mô tả.

## P02 · Gói dịch vụ

**Giảm mức bỏ lỡ lớn nhất** so với **tối đa hóa kỳ vọng danh nghĩa**. Mỗi lần mô phỏng có 1 000 đơn vị đầu vào. Điểm tính bằng nghìn đồng / 12 tháng. Xem [thiết kế của nhóm](../pilots/pricing/PROTOCOL.md).

| Tình huống | Mới | Đối chứng | Hiệu | Khoảng 95% | P10 | Trung vị | Thắng/hòa/thua |
|---|---:|---:|---:|---:|---:|---:|---:|
| Cơ sở | 25 008,95 | 25 463,29 | -454,34 | [-879,70 đến -28,99] | -2 450,47 | -859,34 | 34/1/65 |
| Dịch chuyển | -16 327,16 | -18 184,53 | 1 857,37 | [1 169,81 đến 2 544,93] | -2 256,27 | 3 191,39 | 79/1/20 |
| Đảo chiều | 74 042,44 | 77 228,62 | -3 186,18 | [-4 913,87 đến -1 458,49] | -10 274,89 | -6 120,20 | 28/1/71 |

### Khi thay đối chứng

Hiệu bằng điểm mới trừ điểm của từng phương pháp. Chỉ cột trung bình so với `reference` là phép chính. Không chọn đối chứng sau khi xem kết quả để gọi một thử nghiệm là đạt.

| So với | Cơ sở | Dịch chuyển | Đảo chiều | Trung bình |
|---|---:|---:|---:|---:|
| `reference` | -454,34 | 1 857,37 | -3 186,18 | -594,38 |
| `baseline` | 25 997,52 | 8 580,81 | 44 984,83 | 26 521,05 |
| `guard` | 18 838,92 | 13 926,00 | 20 640,74 | 17 801,89 |
| `worst` | 4 685,08 | -7 472,22 | 24 043,83 | 7 085,56 |

### Hệ quả sau khi thực hiện

Trong mỗi ô, số đầu là phương án mới, số sau là đối chứng chính. Các chỉ tiêu là trung bình 100 hạt, trừ số lượt vượt vốn đếm trên 100 hạt. P95 chờ là trung bình các phân vị từng ngày. Với P13, điểm là số đối của chi phí.

| Chỉ tiêu | Cơ sở | Dịch chuyển | Đảo chiều |
|---|---:|---:|---:|
| Số lượt chọn gói kỳ vọng | 236,08 / 264,40 | 131,24 / 150,41 | 297,87 / 325,76 |
| Phí cao trong nhóm theo dõi (%) | 6,14 / 8,55 | 1,44 / 1,96 | 11,80 / 15,58 |
| Phí cao ở nhóm còn lại (%) | 0,83 / 0,88 | 0,22 / 0,24 | 1,41 / 1,45 |
| Chi phí cố định | 28 866,00 / 28 458,00 | 28 866,00 / 28 458,00 | 28 866,00 / 28 458,00 |
| Lượt có điểm âm trên 100 | 0 / 0 | 100 / 99 | 0 / 0 |

Hiệu hai điểm xấu nhất trung bình **1 857,37**. Thắng/hòa/thua **79/1/20**. Cụm có hiệu chính thấp nhất là `383948725` (-12 058,87), cao nhất là `44057227` (11 598,69).

Trong 300 lượt, tổng thời gian lập và chấm phương án là 11,84 giây, kiểm bản ghi 19,95 giây, đỉnh bộ nhớ tiến trình 86,55 MiB. Không dùng thời gian máy này để cam kết tốc độ ở hệ thống khác.

Để xem cụm có hiệu thấp nhất, chạy lệnh sau rồi thử tiếp với `shift` và `reversal` cùng đường dẫn đầu ra mới.

```sh
python -m workbench.revision run pricing --seed 383948725 --scenario base --out runs/pricing-383948725-base
```

## P03 · Ưu đãi tái tục

**Bảo vệ trước nhiều đường cong** so với **tối ưu danh nghĩa**. Mỗi lần mô phỏng có 8 000 đơn vị đầu vào. Điểm tính bằng nghìn đồng / toàn kỳ hạn. Xem [thiết kế của nhóm](../pilots/deposits/PROTOCOL.md).

| Tình huống | Mới | Đối chứng | Hiệu | Khoảng 95% | P10 | Trung vị | Thắng/hòa/thua |
|---|---:|---:|---:|---:|---:|---:|---:|
| Cơ sở | 56 202,48 | 52 954,60 | 3 247,88 | [2 469,43 đến 4 026,33] | -1 015,81 | 2 533,71 | 77/0/23 |
| Dịch chuyển | 13 741,96 | 12 154,97 | 1 587,00 | [1 053,33 đến 2 120,66] | -1 709,14 | 1 276,21 | 68/0/32 |
| Đảo chiều | 2 351,89 | -12 688,40 | 15 040,29 | [14 010,21 đến 16 070,37] | 6 605,98 | 16 531,82 | 100/0/0 |

### Khi thay đối chứng

Hiệu bằng điểm mới trừ điểm của từng phương pháp. Chỉ cột trung bình so với `reference` là phép chính. Không chọn đối chứng sau khi xem kết quả để gọi một thử nghiệm là đạt.

| So với | Cơ sở | Dịch chuyển | Đảo chiều | Trung bình |
|---|---:|---:|---:|---:|
| `reference` | 3 247,88 | 1 587,00 | 15 040,29 | 6 625,06 |
| `baseline` | 56 202,48 | 13 741,96 | 2 351,89 | 24 098,78 |
| `balance` | 33 883,89 | 25 707,79 | 34 598,81 | 31 396,83 |
| `uniform` | 42 083,02 | 20 925,31 | -1 225,08 | 20 594,42 |
| `marginal` | 13 769,00 | 9 515,93 | 4 289,83 | 9 191,59 |

### Hệ quả sau khi thực hiện

Trong mỗi ô, số đầu là phương án mới, số sau là đối chứng chính. Các chỉ tiêu là trung bình 100 hạt, trừ số lượt vượt vốn đếm trên 100 hạt. P95 chờ là trung bình các phân vị từng ngày. Với P13, điểm là số đối của chi phí.

| Chỉ tiêu | Cơ sở | Dịch chuyển | Đảo chiều |
|---|---:|---:|---:|
| Lượt liên hệ | 1 192,70 / 1 028,02 | 1 192,70 / 1 028,02 | 1 192,70 / 1 028,02 |
| Đường có lãi âm trên 256 | 10,20 / 9,68 | 68,78 / 73,89 | 98,83 / 152,78 |
| Chi phí | 78 267,38 / 77 179,30 | 78 598,17 / 77 587,77 | 78 598,17 / 77 587,77 |
| Tiền chuyển nội bộ | 2 932 705,60 / 2 282 411,93 | 2 934 069,92 / 2 283 557,69 | 2 934 069,92 / 2 283 557,69 |
| Lượt có điểm âm trên 100 | 0 / 0 | 13 / 12 | 35 / 96 |

Hiệu hai điểm xấu nhất trung bình **15 040,29**. Thắng/hòa/thua **100/0/0**. Cụm có hiệu chính thấp nhất là `776786867` (-1 219,37), cao nhất là `940839466` (14 647,09).

Trong 300 lượt, tổng thời gian lập và chấm phương án là 23,86 giây, kiểm bản ghi 23,96 giây, đỉnh bộ nhớ tiến trình 103,46 MiB. Không dùng thời gian máy này để cam kết tốc độ ở hệ thống khác.

Để xem cụm có hiệu thấp nhất, chạy lệnh sau rồi thử tiếp với `shift` và `reversal` cùng đường dẫn đầu ra mới.

```sh
python -m workbench.revision run deposits --seed 776786867 --scenario base --out runs/deposits-776786867-base
```

## P04 · Vốn dự phòng

**Dự phòng theo vùng** so với **đệm cố định 5%**. Mỗi lần mô phỏng có 3 000 đơn vị đầu vào. Điểm tính bằng nghìn đồng / 12 tháng. Xem [thiết kế của nhóm](../pilots/reserves/PROTOCOL.md).

| Tình huống | Mới | Đối chứng | Hiệu | Khoảng 95% | P10 | Trung vị | Thắng/hòa/thua |
|---|---:|---:|---:|---:|---:|---:|---:|
| Cơ sở | 33 791,19 | 34 347,47 | -556,28 | [-672,98 đến -439,57] | -878,13 | -635,46 | 3/0/97 |
| Dịch chuyển | 42 656,82 | 40 951,77 | 1 705,04 | [1 368,91 đến 2 041,18] | -780,80 | 2 242,91 | 72/0/28 |
| Đảo chiều | 21 153,25 | 21 529,97 | -376,72 | [-411,46 đến -341,98] | -605,42 | -372,34 | 0/0/100 |

### Khi thay đối chứng

Hiệu bằng điểm mới trừ điểm của từng phương pháp. Chỉ cột trung bình so với `reference` là phép chính. Không chọn đối chứng sau khi xem kết quả để gọi một thử nghiệm là đạt.

| So với | Cơ sở | Dịch chuyển | Đảo chiều | Trung bình |
|---|---:|---:|---:|---:|
| `reference` | -556,28 | 1 705,04 | -376,72 | 257,35 |
| `baseline` | -327,95 | 7 767,13 | -1 164,36 | 2 091,61 |
| `scenario_v2` | -644,25 | 2 141,41 | -455,08 | 347,36 |
| `fixed_10` | 776,91 | -350,14 | 459,17 | 295,31 |

### Hệ quả sau khi thực hiện

Trong mỗi ô, số đầu là phương án mới, số sau là đối chứng chính. Các chỉ tiêu là trung bình 100 hạt, trừ số lượt vượt vốn đếm trên 100 hạt. P95 chờ là trung bình các phân vị từng ngày. Với P13, điểm là số đối của chi phí.

| Chỉ tiêu | Cơ sở | Dịch chuyển | Đảo chiều |
|---|---:|---:|---:|
| Lượt vượt tổng vốn trên 100 | 1,00 / 5,00 | 43,00 / 76,00 | 0,00 / 0,00 |
| Số vùng vượt mỗi lượt | 0,00 / 0,01 | 0,02 / 0,24 | 0,00 / 0,00 |
| Dự phòng (%) | 7,33 / 5,01 | 7,33 / 5,01 | 7,33 / 5,01 |
| Vượt vốn | 15,21 / 126,37 | 1 807,67 / 4 367,55 | 0,00 / 0,00 |

Hiệu hai điểm xấu nhất trung bình **-376,72**. Thắng/hòa/thua **0/0/100**. Cụm có hiệu chính thấp nhất là `810547523` (-827,60), cao nhất là `707307778` (1 927,24).

Trong 300 lượt, tổng thời gian lập và chấm phương án là 82,81 giây, kiểm bản ghi 13,37 giây, đỉnh bộ nhớ tiến trình 107,55 MiB. Không dùng thời gian máy này để cam kết tốc độ ở hệ thống khác.

Để xem cụm có hiệu thấp nhất, chạy lệnh sau rồi thử tiếp với `shift` và `reversal` cùng đường dẫn đầu ra mới.

```sh
python -m workbench.revision run reserves --seed 810547523 --scenario base --out runs/reserves-810547523-base
```

## P09 · Bố trí ca làm

**Quyết định qua hai mốc quan sát** so với **đổi ca theo tải và ưu tiên hạn gần nhất**. Mỗi lần mô phỏng có 750 đơn vị đầu vào. Điểm tính bằng hồ sơ đúng hạn tương đương/ngày. Xem [thiết kế của nhóm](../pilots/shifts/PROTOCOL.md).

| Tình huống | Mới | Đối chứng | Hiệu | Khoảng 95% | P10 | Trung vị | Thắng/hòa/thua |
|---|---:|---:|---:|---:|---:|---:|---:|
| Cơ sở | 619,77 | 618,60 | 1,17 | [-0,58 đến 2,92] | 0,00 | 0,00 | 2/98/0 |
| Dịch chuyển | 636,53 | 662,60 | -26,07 | [-31,22 đến -20,92] | -50,91 | -29,56 | 11/0/89 |
| Đảo chiều | 425,55 | 318,15 | 107,40 | [98,33 đến 116,48] | 68,59 | 91,34 | 99/0/1 |

### Khi thay đối chứng

Hiệu bằng điểm mới trừ điểm của từng phương pháp. Chỉ cột trung bình so với `reference` là phép chính. Không chọn đối chứng sau khi xem kết quả để gọi một thử nghiệm là đạt.

| So với | Cơ sở | Dịch chuyển | Đảo chiều | Trung bình |
|---|---:|---:|---:|---:|
| `reference` | 1,17 | -26,07 | 107,40 | 27,50 |
| `baseline` | -2,40 | 516,89 | -89,08 | 141,80 |
| `threshold` | 0,00 | -28,34 | 109,29 | 26,99 |
| `old_candidate` | -1,97 | -35,26 | 87,03 | 16,60 |
| `staged` | 0,00 | -13,70 | 15,64 | 0,65 |
| `delayed` | 0,00 | 35,91 | -48,38 | -4,16 |

### Hệ quả sau khi thực hiện

Trong mỗi ô, số đầu là phương án mới, số sau là đối chứng chính. Các chỉ tiêu là trung bình 100 hạt, trừ số lượt vượt vốn đếm trên 100 hạt. P95 chờ là trung bình các phân vị từng ngày. Với P13, điểm là số đối của chi phí.

| Chỉ tiêu | Cơ sở | Dịch chuyển | Đảo chiều |
|---|---:|---:|---:|
| Đúng hạn | 661,81 / 661,04 | 695,44 / 712,85 | 525,18 / 446,00 |
| P95 chờ mỗi ngày (phút) | 94,19 / 94,54 | 129,15 / 117,65 | 130,78 / 143,15 |
| Còn tồn | 75,14 / 75,90 | 2,20 / 3,16 | 189,30 / 236,25 |
| Người đổi ca | 0,00 / 0,16 | 24,00 / 23,84 | 20,16 / 23,84 |

Hiệu hai điểm xấu nhất trung bình **107,35**. Thắng/hòa/thua **99/0/1**. Cụm có hiệu chính thấp nhất là `365627449` (-12,56), cao nhất là `1520309982` (89,05).

Trong 300 lượt, tổng thời gian lập và chấm phương án là 36,90 giây, kiểm bản ghi 42,44 giây, đỉnh bộ nhớ tiến trình 89,94 MiB. Không dùng thời gian máy này để cam kết tốc độ ở hệ thống khác.

Để xem cụm có hiệu thấp nhất, chạy lệnh sau rồi thử tiếp với `shift` và `reversal` cùng đường dẫn đầu ra mới.

```sh
python -m workbench.revision run shifts --seed 365627449 --scenario base --out runs/shifts-365627449-base
```

## P13 · Tiếp quỹ

**Cập nhật theo nhu cầu bị che khi hết quỹ** so với **lịch cố định từ dự báo nhiều đường**. Mỗi lần mô phỏng có 180 đơn vị đầu vào. Điểm tính bằng nghìn đồng / 14 ngày. Xem [thiết kế của nhóm](../pilots/refill/PROTOCOL.md).

| Tình huống | Mới | Đối chứng | Hiệu | Khoảng 95% | P10 | Trung vị | Thắng/hòa/thua |
|---|---:|---:|---:|---:|---:|---:|---:|
| Cơ sở | -46 637,68 | -49 085,83 | 2 448,15 | [2 300,83 đến 2 595,47] | 1 711,90 | 2 528,50 | 100/0/0 |
| Dịch chuyển | -38 197,00 | -55 231,39 | 17 034,39 | [16 883,19 đến 17 185,59] | 16 150,30 | 16 986,50 | 100/0/0 |
| Đảo chiều | -62 628,70 | -70 373,47 | 7 744,77 | [7 065,30 đến 8 424,24] | 3 810,60 | 7 527,50 | 98/0/2 |

### Khi thay đối chứng

Hiệu bằng điểm mới trừ điểm của từng phương pháp. Chỉ cột trung bình so với `reference` là phép chính. Không chọn đối chứng sau khi xem kết quả để gọi một thử nghiệm là đạt.

| So với | Cơ sở | Dịch chuyển | Đảo chiều | Trung bình |
|---|---:|---:|---:|---:|
| `reference` | 2 448,15 | 17 034,39 | 7 744,77 | 9 075,77 |
| `baseline` | 5 333,56 | 12 679,73 | 13 627,41 | 10 546,90 |
| `simple` | 958,76 | -212,12 | 11 062,95 | 3 936,53 |
| `state` | -341,56 | 8 838,04 | 1 355,85 | 3 284,11 |
| `naive` | 44,96 | -66,89 | 7 070,67 | 2 349,58 |

### Hệ quả sau khi thực hiện

Trong mỗi ô, số đầu là phương án mới, số sau là đối chứng chính. Các chỉ tiêu là trung bình 100 hạt, trừ số lượt vượt vốn đếm trên 100 hạt. P95 chờ là trung bình các phân vị từng ngày. Với P13, điểm là số đối của chi phí.

| Chỉ tiêu | Cơ sở | Dịch chuyển | Đảo chiều |
|---|---:|---:|---:|
| Đáp ứng nhu cầu (%) | 94,86 / 93,98 | 98,70 / 99,96 | 84,94 / 85,08 |
| Bó thiếu | 618,79 / 730,18 | 62,75 / 1,75 | 1 766,99 / 1 762,19 |
| Chuyến | 601,20 / 604,00 | 329,12 / 604,00 | 552,52 / 604,00 |
| Phạt cuối kỳ | 1 314,36 / 1 318,20 | 342,00 / 2,16 | 1 931,64 / 6 239,40 |

Hiệu hai điểm xấu nhất trung bình **7 744,77**. Thắng/hòa/thua **98/0/2**. Cụm có hiệu chính thấp nhất là `1237201044` (5 178,33), cao nhất là `1359248726` (12 210,67).

Trong 300 lượt, tổng thời gian lập và chấm phương án là 146,33 giây, kiểm bản ghi 8,78 giây, đỉnh bộ nhớ tiến trình 102,27 MiB. Không dùng thời gian máy này để cam kết tốc độ ở hệ thống khác.

Để xem cụm có hiệu thấp nhất, chạy lệnh sau rồi thử tiếp với `shift` và `reversal` cùng đường dẫn đầu ra mới.

```sh
python -m workbench.revision run refill --seed 1237201044 --scenario base --out runs/refill-1237201044-base
```
