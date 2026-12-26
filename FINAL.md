# Báo cáo nghiệm thu · Retail Decision Lab

**Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận**

**16 bài đạt kiểm thử kỹ thuật trong hai đợt, gồm 12 bài chính và 4 bài mở rộng.** Trên 100 lượt đánh giá ghép cặp, 11 phương án có điểm trung bình cao hơn đối chứng mạnh nhất của từng bài, 2 hòa và 3 thấp hơn. [Bảng đối chiếu tương tác](https://gaudenaq.github.io/retail-decision-lab/#results) · [Phụ lục P13–P16](reports/extended/README.md)

## Đợt đầu · 12 bài chính

**12/12 bài đạt kỹ thuật và khớp kiểm định độc lập trong nhóm agent.** 80 cặp trên thế giới mô phỏng mới, 0 vi phạm ràng buộc lúc ra quyết định. Kết luận giới hạn ở các phiên bản và tình huống đã thử. Chưa có kiểm toán bên ngoài, dữ liệu ngân hàng hay nghiệm thu khách hàng.

**11 bài** có điểm trung bình cao hơn quy tắc ban đầu. Khi chọn đối chứng có trung bình cao nhất trong từng bài, còn **8 cao hơn, 2 hòa và 2 thấp hơn**. P02 và P06 cho thấy có thể giữ quy tắc đơn giản. P08 và P09 nên giữ phương án cạnh tranh khi thử tiếp. Với P04, thỏa trần trên ước tính chưa bảo vệ được vốn sau biến động.

[Mở giao diện](https://gaudenaq.github.io/retail-decision-lab/) · [Bảng tải về](runs/summary.csv) · [Dữ liệu theo seed](reports/evaluation.json) · [Kết quả kiểm tra](research/QA.md) · [16 câu phản biện](research/CHALLENGE.md)

## Một hàng là một bài toán riêng

KPI càng cao càng tốt. Mốc là baseline ban đầu. Cột so sánh lấy đối chứng cố định có trung bình cao nhất trong bài sau khi quan sát cả tập. Cột Δ trừ đối chứng này khỏi phương án mới. Không chọn lại đối chứng trên từng seed. Các hàng khác kỳ và có thể dùng trùng khách, không cộng các hàng thành doanh thu.

| Bài | n × lượt | Mốc | Đối chứng mạnh | Mới | Δ | Thắng / hòa / thua | Đơn vị |
|---|---:|---:|---:|---:|---:|---:|---|
| [P01](projects/P01/README.md) Phân bổ sản phẩm và kênh tiếp cận | 10.000 × 10 | 9.699,71 | greedy 14.534,38 | 17.116,97 | 2.582,59 | 10 / 0 / 0 | nghìn đồng / kỳ |
| [P02](projects/P02/README.md) Thiết kế gói dịch vụ và phí | 10.000 × 10 | 9.438,72 | coordinate 324.216,38 | 324.216,38 | 0,00 | 0 / 10 / 0 | nghìn đồng/12 tháng |
| [P03](projects/P03/README.md) Tái tục tiền gửi đáo hạn | 10.000 × 10 | 45.122,90 | marginal 65.775,71 | 88.909,17 | 23.133,46 | 10 / 0 / 0 | nghìn đồng / toàn kỳ hạn |
| [P04](projects/P04/README.md) Mô phỏng chính sách hạn mức | 10.000 × 10 | 93.013,46 | density 123.770,85 | 124.392,48 | 621,63 | 9 / 0 / 1 | nghìn đồng / 12 tháng |
| [P05](projects/P05/README.md) Hoàn tất hành trình số | 1.600 × 5 | 51,74 | per_minute 88,88 | 89,13 | 0,25 | 4 / 0 / 1 | lượt / 7 ngày |
| [P06](projects/P06/README.md) Thiết kế chương trình hoàn tiền thẻ | 7.500 × 5 | -110.687,76 | best_flat 49.976,93 | 49.976,93 | 0,00 | 0 / 5 / 0 | nghìn đồng / kỳ |
| [P07](projects/P07/README.md) Phân công chuyên viên | 1.800 × 5 | 92.023,81 | greedy 107.404,59 | 109.303,46 | 1.898,87 | 5 / 0 / 0 | nghìn đồng / ca |
| [P08](projects/P08/README.md) Phân bổ vốn theo rủi ro đuôi | 800 × 5 | 205,03 | baseline 205,03 | 204,26 | -0,77 | 1 / 0 / 4 | triệu đồng quy đổi / năm |
| [P09](projects/P09/README.md) Hàng đợi và bố trí ca thẩm định | 750 × 5 | 524,00 | roster_edf 703,60 | 688,20 | -15,40 | 0 / 0 / 5 | hồ sơ / ngày |
| [P10](projects/P10/README.md) Giữ chân khách giảm hoạt động | 10.000 × 5 | -8.359,31 | response 23.143,92 | 25.661,40 | 2.517,48 | 5 / 0 / 0 | nghìn đồng/90 ngày |
| [P11](projects/P11/README.md) Dịch vụ thanh toán cho hộ kinh doanh | 10.000 × 5 | 47.075,67 | greedy 127.487,40 | 161.205,94 | 33.718,54 | 5 / 0 / 0 | nghìn đồng/90 ngày |
| [P12](projects/P12/README.md) Phân bổ ngân sách thử nghiệm sản phẩm | 10.000 × 5 | 12.879,04 | neyman 13.845,14 | 14.446,75 | 601,61 | 4 / 0 / 1 | nghìn đồng/90 ngày |

## Bất định và mức kiểm chứng

Mười seed của P01–P04 theo thứ tự 3127, 9001, 62, 207, 954, 7401, 102, 811, 9037, 661. P05–P12 dùng năm seed đầu. Các cặp dùng chung thế giới và ngân sách. Độ lệch chuẩn mẫu và khoảng t ghép cặp 95% dưới đây chỉ mô tả biến động mô phỏng. Mẫu nhỏ, lựa chọn đối chứng sau quan sát và nhiều phép so làm hạn chế suy luận. Tỷ lệ thay đổi chỉ tính khi mẫu số dương.

| Bài | Độ lệch chuẩn Δ | Δ thấp nhất | Khoảng mô tả 95% | % thay đổi | Giây/lượt | Vi phạm | Kết quả |
|---|---:|---:|---|---:|---:|---:|---|
| P01 | 311,43 | 1.812,82 | 2.359,80 đến 2.805,38 | 17,77 | 0,449 | 0 | BETTER |
| P02 | 0,00 | 0,00 | 0,00 đến 0,00 | 0,00 | 0,786 | 0 | NO_GAIN |
| P03 | 6.628,17 | 11.445,59 | 18.391,96 đến 27.874,97 | 35,17 | 0,180 | 0 | BETTER |
| P04 | 414,33 | -289,19 | 325,24 đến 918,02 | 0,50 | 0,344 | 0 | MIXED |
| P05 | 0,24 | -0,01 | -0,05 đến 0,55 | 0,28 | 0,085 | 0 | MIXED |
| P06 | 0,00 | 0,00 | 0,00 đến 0,00 | 0,00 | 0,106 | 0 | NO_GAIN |
| P07 | 569,90 | 1.180,77 | 1.191,24 đến 2.606,50 | 1,77 | 0,332 | 0 | BETTER |
| P08 | 2,96 | -3,13 | -4,44 đến 2,90 | -0,38 | 0,053 | 0 | MIXED |
| P09 | 4,04 | -20,00 | -20,41 đến -10,39 | -2,19 | 0,134 | 0 | WORSE |
| P10 | 616,35 | 1.968,45 | 1.752,19 đến 3.282,78 | 10,88 | 0,393 | 0 | BETTER |
| P11 | 5.169,70 | 26.674,32 | 27.299,51 đến 40.137,57 | 26,45 | 0,187 | 0 | BETTER |
| P12 | 741,15 | -585,52 | -318,65 đến 1.521,88 | 4,35 | 0,028 | 0 | MIXED |

BETTER yêu cầu vượt mọi đối chứng trên mọi seed. WORSE là thua tất cả các lần so với đối chứng mạnh đã chọn. NO_GAIN là hòa toàn bộ với đối chứng đó. MIXED cho các trường hợp còn lại. Ngưỡng coi như hòa là 10⁻⁸ theo đơn vị gốc.

Bằng chứng A hoặc B chỉ áp dụng cho bối cảnh công khai được nêu trong [nghiên cứu](RESEARCH.md). Giải pháp và tham số cụ thể là giả định D. OPTIMAL áp dụng cho mô hình dự báo trong miền đã khai báo. FEASIBLE là nghiệm thỏa ràng buộc. Hai trạng thái đều có thể dẫn tới kết quả ngoài mẫu kém.

| Biên bản | Nguồn | Phương pháp ở tải chuẩn | Bộ giải | Kỹ thuật | Kiểm định |
|---|---|---|---|---|---|
| [P01](reports/reviews/P01/review.json) | A · AR25 AI26 | Định giá đối ngẫu và sửa nghiệm | FEASIBLE | PASS | INDEPENDENT_PASS |
| [P02](reports/reviews/P02/review.json) | A · PACK | Duyệt chung các gói trên lưới hữu hạn | OPTIMAL | PASS | INDEPENDENT_PASS |
| [P03](reports/reviews/P03/review.json) | B · DEP DEP22 | Quy hoạch nguyên theo nhóm kỳ hạn | OPTIMAL | PASS | INDEPENDENT_PASS |
| [P04](reports/reviews/P04/review.json) | B · CASH JOB25 | Nới lỏng tuyến tính, sửa theo trần và so dự phòng | FEASIBLE | PASS | INDEPENDENT_PASS |
| [P05](reports/reviews/P05/review.json) | A · AR25 NEWS25 | Quy hoạch động cho nhiều lựa chọn | OPTIMAL | PASS | INDEPENDENT_PASS |
| [P06](reports/reviews/P06/review.json) | A · CARD | Tìm chính sách trên lưới hoàn tiền | OPTIMAL | PASS | INDEPENDENT_PASS |
| [P07](reports/reviews/P07/review.json) | B · VIP AI26 | Nới lỏng tuyến tính và phân công lại | FEASIBLE | PASS | INDEPENDENT_PASS |
| [P08](reports/reviews/P08/review.json) | B · AR25 | Quy hoạch tuyến tính theo rủi ro đuôi CVaR | OPTIMAL | PASS | INDEPENDENT_PASS |
| [P09](reports/reviews/P09/review.json) | B · AR25 JOB25 | Xếp ca nguyên, ưu tiên thời gian dư ít | FEASIBLE | PASS | INDEPENDENT_PASS |
| [P10](reports/reviews/P10/review.json) | A · AR25 | Hồi quy logistic theo nhánh, xếp theo lợi ích ròng | OPTIMAL | PASS | INDEPENDENT_PASS |
| [P11](reports/reviews/P11/review.json) | A · AR25 | Quy hoạch động dưới trần hỗ trợ | OPTIMAL | PASS | INDEPENDENT_PASS |
| [P12](reports/reviews/P12/review.json) | B · NEWS26 AR25 | Quy hoạch động trên biên chi phí rời rạc | OPTIMAL | PASS | INDEPENDENT_PASS |

## Những kết quả làm thay đổi lựa chọn

- **P04** có 6/10 lượt vượt trần vốn khi chấm kịch bản ẩn. Mức vượt lớn nhất 20.908,09 nghìn đồng. Cần kiểm định xác suất vỡ nợ, đệm vốn và quyền phê duyệt của con người trước mọi thử nghiệm trên dữ liệu thật.
- **P09** bố trí ca và ưu tiên hạn gần nhất đạt 703,60 hồ sơ đúng hạn/ngày. Xếp theo thời gian còn dư đạt 688,20. Nên tách lợi ích đổi ca khỏi lợi ích đổi cách xếp việc.
- **P10** ở seed phát triển 42, tải chuẩn, Brier lần lượt 0,2199 và 0,2468 cho logistic và xác suất hằng. ECE là 0,0113 và 0,0127. Sai số dự báo và lợi ích can thiệp cần được đo riêng.
- **P12** kiểm định giả thuyết không trên 5000 kịch bản mỗi seed. Tỷ lệ ít nhất một báo động giả từ 4,32% đến 5,26%. Xem null_wilson95, power và wrong_selection của từng lượt. Kiểm soát báo động giả không bảo đảm chọn đúng sản phẩm.

## Điều phối chung trong 30 ngày

Kịch bản phát triển ghi số đề xuất và số khách trùng trước sửa. Chỉ so giá trị của hai phương án đã qua P07. Đơn vị tiền là nghìn đồng. Ròng dự báo dùng để chọn phương án dự phòng. Ròng chấm và chi thực là số mô phỏng sau quyết định.

| Trường hợp | Đề xuất / khách trùng | Liên hệ sửa / chung | Ròng dự báo sửa / chung | Ròng chấm sửa / chung | Chi thực sửa / chung | Tải đỉnh chung | Xung đột còn lại |
|---|---:|---:|---:|---:|---:|---:|---:|
| 42 chuẩn | 505 / 63 | 133 / 335 | 1.193,59 / 1.592,96 | 762,36 / 1.138,10 | 1.150,87 / 1.110,17 | 100,0% | 0 |
| 43 chuẩn | 451 / 39 | 131 / 333 | 1.064,47 / 1.337,77 | 1.095,03 / 1.321,88 | 1.039,87 / 1.057,30 | 100,0% | 0 |
| 43 giảm quỹ | 388 / 57 | 36 / 246 | 580,71 / 904,35 | 618,43 / 869,85 | 613,86 / 622,51 | 100,0% | 0 |
| 42 thiếu nhân sự | 505 / 63 | 78 / 320 | 529,12 / 1.499,08 | 381,20 / 1.034,98 | 368,28 / 1.018,02 | 0,0% | 0 |
| 42 dư nguồn lực, smoke | 69 / 11 | 58 / 58 | 242,47 / 242,47 | 209,16 / 209,16 | 159,43 / 159,43 | 53,3% | 0 |

Seed 42 chuẩn có 440 khách phân biệt, 14,32% bị trùng đề xuất. Cách phối hợp hòa khi dư nguồn lực và có thể thua nếu chặn số vòng quá sớm. [Ca giảm từ 11 xuống 10](reports/reviews/integrated/staff_bottleneck.json) · [Chi tiết thời gian, quỹ và tải](reports/acceptance.json) · [Công thức](docs/INTEGRATION.md).

## Tải và độ nhạy

Windows 11, i5-12400F, 6 nhân 12 luồng, RAM 31,84 GiB, Python 3.10.7. Yêu cầu thư viện toán và bộ giải dùng một luồng. Mỗi ô là một lượt seed 42, gồm sinh dữ liệu, các chính sách, ghi và kiểm định. Đỉnh RAM tiến trình nối tiếp có thể bao gồm các lượt trước. Thời gian chưa gồm khởi động Python. [Chi tiết từng công đoạn](reports/loads.json).

| Bài | Nhỏ · n / giây | Chuẩn · n / giây | Tải lớn · n / giây | Độ nhạy |
|---|---:|---:|---:|---|
| P01 | 1.000 / 0,249 | 10.000 / 0,349 | 100.000 / 4,605 | [CSV](projects/P01/study.csv) |
| P02 | 1.000 / 0,086 | 10.000 / 0,640 | 100.000 / 6,675 | [CSV](projects/P02/study.csv) |
| P03 | 1.000 / 0,031 | 10.000 / 0,134 | 45.000 / 0,554 | [CSV](projects/P03/study.csv) |
| P04 | 1.000 / 0,030 | 10.000 / 0,299 | 100.000 / 6,800 | [CSV](projects/P04/study.csv) |

### P04 khi tăng thời hạn giải

Phép thử bổ sung trên cùng dữ liệu 100.000 hồ sơ, seed 42. Hai lần dùng cùng đầu vào và quyết định đối chứng. Thời hạn chỉ đặt cho bộ giải, toàn công đoạn còn có chi phí dựng mô hình và sửa nghiệm.

| Hạn đặt | Giây giải | Tổng giây | Trạng thái | KPI chấm, nghìn đồng | Cận dự báo |
|---|---:|---:|---|---:|---:|
| 4.0 s | 5,152 | 6,800 | TIME_LIMIT_FEASIBLE | 996.363,86 | Chưa có |
| 30 s | 6,861 | 8,869 | FEASIBLE | 1.003.059,87 | 1.231.937,69 |

Chênh lệch khi tăng hạn là 6.696,01 nghìn đồng trong kịch bản này. Thời điểm dừng có thể thay đổi theo máy. [Hai bản ghi](reports/time_limit.json) · [Cách tái tạo](tools/time_limit.py).

### P01 với 50 mã của 6 nhóm sản phẩm

Một khách có tối đa một bậc của mỗi nhóm trước khi xét kênh và ngày. Từng chính sách có sổ hạn mức cộng dồn riêng. Cận trên dùng chung giá tài nguyên trên toàn bộ dân số, khoảng cách tính trên mục tiêu dự báo. Giá trị chấm dùng tham số ẩn. Tải triệu dùng tiến trình riêng và 10.000 khách mỗi khối. Các khối được kiểm khi chạy, sau đó tái tạo có chọn mẫu từ sổ. Không có chứng nhận tối ưu nguyên toàn cục ở tải triệu.

| Sổ | Khách | Khối | Cạnh hợp lệ | Biến dương | Dự báo | Điểm chấm | Gap % | Giây | MiB đỉnh |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| [single](reports/scale/single.json) | 1.000 | 1 | 17.712 | 9.933 | 1.763,20 | 1.703,19 | 0,00000 | 0,332 | 87,20 |
| [split](reports/scale/split.json) | 1.000 | 4 | 17.712 | 9.933 | 1.756,44 | 1.677,85 | 70,72842 | 0,327 | 73,76 |
| [million](reports/scale/million.json) | 1.000.000 | 100 | 17.863.986 | 9.941.840 | 1.715.579,23 | 1.724.204,68 | 0,01009 | 32,282 | 185,57 |
| [ten-million](reports/scale/ten-million.json) | 10.000.000 | 1000 | 178.689.244 | 99.453.222 | 17.160.752,40 | 17.267.557,71 | 0,01026 | 333,776 | 197,08 |

Trên cùng 1.000 khách, chia bốn khối và giải từng khối chính xác làm giảm 0,383% mục tiêu dự báo so với giải chung. Mức giảm này không ước lượng tổn thất ở 10 triệu khách.

## Đối soát và giới hạn

[Tính lại độc lập bằng vòng lặp vô hướng](tools/reconcile.py) từ các tệp quyết định của P01, P03 và P07 khớp 85 điểm. Sai lệch tuyệt đối lớn nhất 2.76e-10. [Chi tiết đối soát](reports/reconciliation.json).

- **P01**, seed 3127, 2899 dòng đóng góp. Tính lại 17.076,1799, số công bố 17.076,1799 nghìn đồng.

- **P03**, seed 3127, 930 dòng đóng góp. Tính lại 98.104,3551, số công bố 98.104,3551 nghìn đồng.

- **P07**, seed 3127, 1434 dòng đóng góp. Tính lại 101.820,4998, số công bố 101.820,4998 nghìn đồng.

Lỗi đã sửa gồm cấu hình luồng HiGHS, dữ liệu quan sát không hợp lệ và hồ sơ chạy có thể bị thay đổi mà chưa bị phát hiện. [Nhật ký lỗi và kiểm thử hồi quy](research/QA.md). Dấu vân tay tệp hỗ trợ phát hiện sai khác khi tái tạo. Chúng không chứng thực tác giả.

Ba bài nên trình diễn là P01, P03, P07. Thử ngoại tuyến trước bằng lịch sử quyền liên hệ, kỳ hạn, dòng tiền và lịch nhân lực đã đối soát. Cần kiểm tra dịch chuyển nội bộ, chi phí thực, chất lượng theo phân khúc và quy trình dừng trước khi đánh giá hiệu quả thực. [Phạm vi thử nghiệm và ước tính](commercial/README.md).

## Đợt hai · Bốn bài mở rộng

Mỗi bài dùng 5 seed đầu trong cùng danh sách khóa. Bối cảnh và tham số mức D. Cả bốn đạt PASS và INDEPENDENT_PASS trong phạm vi kiểm tra của các agent. [Chi tiết phương pháp và khoảng bất định](reports/extended/README.md) · [Kiểm tra độc lập](research/EXTENDED_QA.md)

| Bài | n | Đối chứng mạnh | Đề xuất | Δ | Đơn vị | Giây | Vi phạm | Kết quả |
|---|---:|---:|---:|---:|---|---:|---:|---|
| [P13](reports/extended/P13.json) Tồn quỹ và tiếp quỹ trên mạng ATM hư cấu | 180 | buffered -49.062,40 | -50.885,20 | -1.822,80 | nghìn đồng / kỳ | 0,135 | 0 | WORSE |
| [P14](reports/extended/P14.json) Quy hoạch điểm phục vụ trên bản đồ giả lập | 180 | baseline 93,40 | 94,20 | 0,80 | khách / ngày | 0,028 | 0 | MIXED |
| [P15](reports/extended/P15.json) Cảnh báo sớm thiếu hụt số dư tuần tới | 600 | planned 133,16 | 155,12 | 21,96 | điểm cảnh báo / 7 ngày | 0,360 | 0 | MIXED |
| [P16](reports/extended/P16.json) Lập lịch đầu tư sáng kiến số | 36 | baseline 1.457,64 | 1.552,55 | 94,91 | triệu đồng / 6 quý | 0,181 | 0 | BETTER |

P13 có điểm bằng số đối của chi phí. Giải theo dự báo tốt hơn lịch định kỳ nhưng kém phương án có dự phòng cả năm lượt. P14 có hai lượt hòa và một lượt kém hơn ưu tiên mật độ. P15 cần theo dõi đồng thời bỏ sót và báo nhầm. P16 ghi nhận cả chi phí cơ hội khi chậm khởi động.

## Kiểm tra sau đợt đánh giá

[Đối chiếu từ bản sao sạch](reports/reproduction.json) · [Quy trình tái lập](docs/REPRODUCE.md).

Bốn phép thử dưới đây dùng 20 seed mới cho mỗi bài sau khi nhóm đã xem kết quả gốc. Chúng giúp tìm điều kiện làm thay đổi lựa chọn và được báo riêng, không cộng vào 100 lượt đánh giá ban đầu.

- [P04 · Đánh đổi giữa vốn dự phòng và giá trị ròng](research/p04_buffer/README.md) · [Tính lại từ hồ sơ](research/p04_audit/README.md)
- [P08 · Kích thước mẫu và rủi ro đuôi](research/p08_followup/README.md)
- [P09 · Tách tác động của lịch và quy tắc xếp hàng](research/p09_followup/README.md)
- [P13 · Chi phí dự trữ theo mức cầu](research/p13_followup/README.md)
