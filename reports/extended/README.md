# Bốn bài mở rộng về mạng lưới, dự báo và đầu tư

**Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận**

Bốn bài bổ sung đạt kỹ thuật, 34 phép kiểm độc lập trong nhóm agent, 20 lượt đánh giá, 0 vi phạm khi lập phương án. Các bài mức D dùng giả định tự xây. [Báo cáo chung](../../FINAL.md) phân biệt hai đợt thử nghiệm. [Word](../Retail_Decision_Lab.docx) và [PowerPoint](../Retail_Decision_Lab.pptx) có phụ lục về bốn bài này.

Năm seed 3127, 9001, 62, 207, 954 cho mỗi bài. Mỗi hàng có đơn vị riêng. Cột Δ lấy điểm đề xuất trừ điểm đối chứng có trung bình cao nhất. Việc chọn đối chứng sau khi xem kết quả chỉ nhằm mô tả. Không cộng điểm giữa các bài.

| Bài và mô hình | n | Mốc | Đối chứng | Đề xuất | Δ | Thắng / hòa / thua | Đơn vị |
|---|---:|---:|---:|---:|---:|---:|---|
| [P13](../../projects/P13/README.md) Quy hoạch động theo tồn quỹ và lượt nạp | 180 | -55.268,60 | buffered -49.062,40 | -50.885,20 | -1.822,80 | 0 / 0 / 5 | nghìn đồng / kỳ |
| [P14](../../projects/P14/README.md) Phủ tối đa có công suất và hạn mức vùng xa | 180 | 93,40 | baseline 93,40 | 94,20 | 0,80 | 2 / 2 / 1 | khách / ngày |
| [P15](../../projects/P15/README.md) Chọn phân vị theo thời gian | 600 | -5,52 | planned 133,16 | 155,12 | 21,96 | 4 / 0 / 1 | điểm cảnh báo / 7 ngày |
| [P16](../../projects/P16/README.md) Quy hoạch nguyên theo quý và quan hệ phụ thuộc | 36 | 1.457,64 | baseline 1.457,64 | 1.552,55 | 94,91 | 5 / 0 / 0 | triệu đồng / 6 quý |

**P13.** Điểm là số đối của chi phí, nên số ít âm hơn tốt hơn. Bình quân mỗi kỳ chi vận chuyển 15.100,00 nghìn đồng và thiếu 1.114,40 bó. Tổng tồn cuối ngày của 180 máy, lấy trung bình trong 14 ngày, là 7.027.285,71 nghìn đồng. Nạp dự phòng giảm tổng chi trung bình 1.822,80 nghìn đồng so với tối ưu trên dự báo. Không dùng bất kỳ vị trí hay lịch thật nào.

**P14.** Bình quân 41,20 khách có nhu cầu chưa được phục vụ và 0,60 khách vùng xa chưa được phục vụ. Quãng đường trung bình của người được phục vụ 1,52 km. Hạn mức giữ chỗ không đảm bảo khách sẽ tới.

**P15.** Bình quân 22,00 cảnh báo nhầm và 55,80 ca bỏ sót, gồm 30,20 ca không đủ điều kiện. Thời gian báo trước của ca trúng trung bình 5,66 ngày. Kịch bản chỉ chấm điểm, không có thao tác thông báo hay chuyển tiền.

**P16.** Số sáng kiến được khởi động bình quân 18,80. Lợi ích chậm nhận 454,63 triệu đồng đã phản ánh trong số quý còn được hưởng lợi. Không khấu trừ lần hai. [Cắt ngân sách và áp lực nhân sự](../../projects/P16/README.md).

## Phạm vi nghiệm thu

Khoảng t ghép cặp 95% mô tả biến động giữa năm lượt giả lập. Số liệu tính trung bình theo lượt, không gộp khách từ các seed. Thời gian gồm sinh dữ liệu, ra quyết định, ghi và kiểm tra trong tiến trình Python.

| Bài | Khoảng Δ | Giây | Vi phạm | Kỹ thuật | Kiểm định | Mô phỏng |
|---|---:|---:|---:|---|---|---|
| [P13](P13.json) | -2.736,92 đến -908,68 | 0,135 | 0 | PASS | [INDEPENDENT_PASS](reviews/P13/review.json) | WORSE |
| [P14](P14.json) | -1,24 đến 2,84 | 0,028 | 0 | PASS | [INDEPENDENT_PASS](reviews/P14/review.json) | MIXED |
| [P15](P15.json) | 2,68 đến 41,24 | 0,360 | 0 | PASS | [INDEPENDENT_PASS](reviews/P15/review.json) | MIXED |
| [P16](P16.json) | -23,96 đến 213,77 | 0,181 | 0 | PASS | [INDEPENDENT_PASS](reviews/P16/review.json) | BETTER |

[Bảng CSV](summary.csv) · [Các phản ví dụ](../../research/EXTENDED_QA.md) · [Giao diện](https://gaudenaq.github.io/retail-decision-lab/#results).

Chạy từ thư mục gốc sau khi cài phụ thuộc. Lệnh evaluate ghi lại bốn JSON trong bản sao đang dùng. Chạy kiểm định độc lập sau mỗi thay đổi rồi đối chiếu bằng chứng trước khi xuất báo cáo.

~~~sh
python extended.py list
python extended.py run P16 --profile small --seed 42
python extended.py verify all --profile smoke
python extended.py evaluate
python extended.py report
python tests/extended/review.py all
python tests/extended/review.py --check-latest all
python tools/extended_release.py --export
python tools/explorer.py
~~~
