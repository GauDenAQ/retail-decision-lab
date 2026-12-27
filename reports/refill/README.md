# Mạng đủ tiền, một máy vẫn cạn

**[Mở ví dụ máy 65](https://gaudenaq.github.io/retail-decision-lab/refill/) · [Báo cáo 12 trang](word/Refill_Review.docx) · [14 slide thuyết trình](slides/Refill_Brief.pptx) · [Hướng dẫn thao tác](../../atm_view/README.md)**

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

## Đọc một quyết định

Kỳ 1 có 180 máy và 14 ngày, đánh số từ 0. Sau một tuần nhu cầu thấp, lượt rút tăng mạnh. [Lịch chính](../../research/contingent_refill/PILOT.md) phục vụ **11.453/11.683 bó** trên toàn mạng, đạt 98,031%. Tại máy 65, con số là **57/77 bó**, chỉ 74,026%. Có thể kiểm lại bằng cách chọn ngày 12 rồi nhấn **Ngày hụt kế**.

| Ngày | Tồn trước khi xe đến | Nạp | Nhu cầu | Đã giao | Tồn cuối |
|---:|---:|---:|---:|---:|---:|
| 9 | 4 | 29 | 4 | 4 | 29 |
| 10 | 29 | 0 | 14 | 14 | 15 |
| 11 | 15 | 0 | 13 | 13 | 2 |
| 12 | 2 | 0 | 15 | 2 | 0 |
| 13 | 0 | 0 | 7 | 0 | 0 |

Thiếu 13 bó ngày 12 và 7 bó ngày 13. Trong mô phỏng, người kiểm biết lượng yêu cầu. Người lập lịch chỉ quan sát lượng đã giao ở các ngày đã qua. Khi máy cạn tiền, quan sát này chỉ cho biết cận dưới của nhu cầu. Sổ theo ngày không cho biết máy cạn lúc mấy giờ.

[Phép dựng lại từng ngày](../../quality/contingent_review/case.py) · [Kiểm tra sổ của máy](../../atm_view/sample.json)

## Tách rõ đối chứng

Lịch chính ước tính giá trị tiền giữ tới ngày 4 và xét cả hai hướng cầu khi chốt ngày 7 nếu tuần đầu thấp. So với việc tắt cả hai thay đổi, cùng trần chuyến và cùng tham số phạt, mạng có thêm kỳ đạt. Đơn vị chi phí là nghìn đồng giả lập mỗi kỳ cho cả mạng. Cột cuối chưa tính phạt thiếu sàn cuối kỳ.

| Đường cầu | Tắt cả hai | Bật cả hai | Chi thêm bình quân |
|---|---:|---:|---:|
| Gốc | 20/32 | 26/32 | 119,59 |
| Giảm xuống 40% rồi lên 160% | 20/32 | 23/32 | 2.647,00 |
| Giảm còn 40% suốt kỳ | 32/32 | 32/32 | 1.680,75 |

Nếu chọn [lịch `joint-180-150`](../../research/early_service/README.md) làm đối chứng, kết luận thay đổi. Lịch này lập từ đầu cho 14 ngày và cho phép sửa vào đầu các ngày 4, 7 và 10. Với nhu cầu gốc, lịch đạt **29/32** kỳ và tốn ít hơn lịch chính. Khi cầu bật tăng, lịch chỉ đạt **12/32**. Lịch cố định `reference` đạt **0/32** ở cả hai tình huống. Có thể [đối chiếu từng kỳ](../../research/contingent_refill/observations.csv) bằng cách lọc theo `method` và `scene`, rồi đếm các dòng có `met` bằng `True`.

**Quyết định nghiên cứu.** Chưa dùng lịch này làm cam kết vận hành. Không lịch nào trong 23 lịch đạt ít nhất 29/32 kỳ ở cả ba đường cầu. Trong 23 kỳ đạt của lịch chính khi cầu bật tăng, cả 23 vẫn có máy phục vụ dưới 90%. Nếu biết trước tương lai, xếp lại từ ngày 10 có thể cứu 8 trong 9 kỳ trượt. Con số đó chỉ là cận có lợi cho người biết trước.

## Tái lập và phản biện

Đây là 32 kỳ phát triển đã dùng để chọn quy tắc, gồm bốn kỳ để chỉnh tham số. Không cộng với 5 hạt của [P13 ban đầu](../../projects/P13) hoặc 150 kỳ của [nghiên cứu mức phục vụ](../../research/service_level). 23 lịch × 32 kỳ × 3 đường cầu cho 2.208 lượt trên cùng mẫu. 9 lịch mới có 3.456 đoạn ở bốn lần chốt. Các đoạn trùng nhau được gộp thành 1.984 bài toán phân biệt khi giải đối chiếu.

Từ gốc kho sau khi cài `requirements.lock`, có thể chạy từng lệnh riêng. Hai lệnh cuối giải lại mô hình và có thể mất nhiều phút.

```sh
python -B -X utf8 -m quality.contingent_review.case
python -B -X utf8 -m quality.contingent_review --check
python -B -X utf8 -m atm_view.build --check
python -B -S -X utf8 -m quality.refill_claims --check
python -B -X utf8 -m research.contingent_refill --replay
python -B -X utf8 -m quality.contingent_review --solve
```

[Cách tính và giới hạn](../../research/contingent_refill/METHODS.md) · [Lịch thử ban đầu](../../research/early_service) · [Lịch theo từng ngày](../../quality/contingent_review/days.csv) · [Kiểm số trên Word và PowerPoint](../../quality/refill_claims)
