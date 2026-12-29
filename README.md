# Retail Decision Lab

[![Validation](https://github.com/GauDenAQ/retail-decision-lab/actions/workflows/validation.yml/badge.svg)](https://github.com/GauDenAQ/retail-decision-lab/actions/workflows/validation.yml)

**[Mở phòng thực hành](https://gaudenaq.github.io/retail-decision-lab/) · [Thử điểm hòa](https://gaudenaq.github.io/retail-decision-lab/replay/) · [Tập bảo vệ](https://gaudenaq.github.io/retail-decision-lab/practice/) · [Đổi giả định](https://gaudenaq.github.io/retail-decision-lab/stress/) · [Lập lại lịch P01](https://gaudenaq.github.io/retail-decision-lab/scheduling/) · [Tra cứu 16 dự án](https://gaudenaq.github.io/retail-decision-lab/#projects) · [Tải dữ liệu](https://github.com/GauDenAQ/retail-decision-lab/releases/download/v2.4.0/portfolio-100.zip) · [Đọc sổ tay](GUIDE.md) · [English](#english)**

**[Bảy nghiên cứu kiểm tra quyết định](improvements/README.md)** · [Thử đổi kịch bản](https://gaudenaq.github.io/retail-decision-lab/research/) · [Phân bổ vốn](improvements/allocation/README.md) · [Thử trước khi mở rộng](improvements/uplift/README.md) · [Kiểm quyền tra cứu](improvements/knowledge/README.md)

**Bốn bài vận hành** · [Báo cáo Word](improvements/brief/word/Decision_Review.docx) · [9 slide](improvements/brief/slides/Decision_Review.pptx) · **[Thử ghép đơn và khoản thu](https://gaudenaq.github.io/retail-decision-lab/settlement/)** · [Đọc kết quả 1.800 tuần](improvements/receipts/README.md) · [Kiểm lại từng tuần](improvements/receipts/evidence/weeks.csv)

**[94 câu hỏi nghiên cứu ngành ngân hàng](atlas/README.md)** · [Tra cứu ngoại tuyến](atlas-reader/README.md) · [Đối chiếu nguồn VietinBank](atlas/VIETINBANK.md) · [Ghép đơn với khoản thu](atlas/receipts/README.md) · [Tài trợ hóa đơn](atlas/invoices/README.md)

Danh mục nghiên cứu tách khỏi 16 bài đã kiểm thử. Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Mở [P13](https://gaudenaq.github.io/retail-decision-lab/#evidence/P13/9001/baseline) và đổi lịch định kỳ sang lịch nạp có dự phòng. Cùng 180 máy ATM, cùng nhu cầu, cùng phương án đề xuất. Vì sao đề xuất thắng cả 5 lượt mô phỏng khi so với lịch định kỳ, rồi thua cả 5 lượt khi đổi đối chứng?

[![So với lịch định kỳ, phương án tăng trung bình 4.383,4 nghìn đồng mỗi kỳ. So với lịch dự phòng, giảm 1.822,8 nghìn đồng.](publication/portal/atm.svg)](https://gaudenaq.github.io/retail-decision-lab/#evidence/P13/9001/buffered)

Điểm bằng số đối của tổng chi phí. Ở cỡ chuẩn 180 máy, hạt 9001, chi phí của ba lịch định kỳ, đề xuất và dự phòng lần lượt là 53.611, 48.557 và 47.668 nghìn đồng. So với lịch dự phòng, đề xuất tốn thêm **889 nghìn đồng**. Trong đó 888 nghìn đến từ phạt tồn cuối kỳ, 1 nghìn từ vận hành. [Thử tắt phần phạt ở P13, hạt 9001](https://gaudenaq.github.io/retail-decision-lab/replay/#P13/9001) hoặc [kiểm lại từ lựa chọn gốc](quality/decision_replay/README.md).

**Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận**

## Chọn cách bắt đầu

| Bạn muốn | Mở ở đâu | Cách kiểm |
|---|---|---|
| Trình diễn trong mười phút | [Tải bộ trình diễn · 6,83 MB](https://github.com/GauDenAQ/retail-decision-lab/releases/download/v3.0.0/Retail_Decision_Kit_v3.0.0.zip) | Giải nén toàn bộ, mở `index.html`. Thử P07, P01, P13 và mở 14 cặp Word–PowerPoint trong [một thư viện](tools/briefcase/README.md). |
| Luyện phỏng vấn | [Năm câu phản biện và bộ kiểm chéo](https://github.com/GauDenAQ/retail-decision-lab/releases/download/v3.0.0/Retail_Decision_Review_v3.0.0.zip) | Mở `index.html` để đổi giả định. Xem `COMMANDS.md` cho 44 ví dụ. Để đối chiếu 335 điểm và tính lại 60 điểm, làm theo `README.md` trong gói. |
| Xem trong ba phút | [Máy 65 và 180 máy ATM](https://gaudenaq.github.io/retail-decision-lab/refill/) | So 57/77 bó tại máy 65 với 11.453/11.683 bó toàn mạng. Tải CSV và cộng lại. |
| Sáu chuyên đề ngoại tuyến | [Tải gói học 4,58 MB](https://github.com/GauDenAQ/retail-decision-lab/releases/download/v2.11.0/Chuyen-de-01.zip) | Giải nén toàn bộ, mở `index.html` và chọn một trong [sáu chuyên đề](tools/portable_studies/README.md). Có cả bộ học 2.7 bên trong. [Công cụ điểm hòa](docs/replay/index.html) là một tệp riêng. |
| Tự học, có thể ngắt mạng | [Tải bộ học ngoại tuyến 2.7.0 · 1,92 MB](https://github.com/GauDenAQ/retail-decision-lab/releases/download/v2.7.0/Lab-offline-v2.7.0.zip) | Giải nén cả thư mục rồi mở `index.html`. Gói này dừng ở 12 bài bảo vệ, chưa có các trang về dự phòng vốn, máy ATM và đổi lịch tại quầy. [Phạm vi](tools/portable_course/README.md) |
| Giải bài mới | [Cài trên Windows](tools/windows/README.md) hoặc dùng Python như dưới đây | Vào phòng lập lại lịch. Thay ngân sách và kiểm số vi phạm. |
| Kiểm số đã báo cáo | [Sổ 100 cặp](publication/evidence/README.md) · [P13 · 5 lượt gốc](quality/decision_replay/README.md) · [Tiếp quỹ · 32 kỳ riêng](reports/refill/README.md) | Đọc đúng hạt, đơn vị, đối chứng và giới hạn của từng nghiên cứu. [Đính chính](research/ERRATA.md) |

## Câu hỏi đầu tiên khi đọc kết quả

Trong 16 bài, có bao nhiêu bài có điểm trung bình cao hơn đối chứng? Câu trả lời thay đổi ngay cả khi giữ nguyên 100 cặp trong [sổ nghiệm thu](runs/summary.csv).

| Cách so | Cao hơn | Hòa | Thấp hơn |
|---|---:|---:|---:|
| So với quy tắc ban đầu | 15 | 0 | 1 |
| So với một đối chứng có điểm trung bình tốt nhất trong cả bài | 11 | 2 | 3 |
| So với đối chứng tốt nhất chọn lại từng lượt | 10 | 3 | 3 |

Hai hàng dưới sử dụng kết quả sau chấm. Chúng cho thấy kết luận nhạy với lựa chọn đối chứng. Ví dụ ở P09, từ hơn 164,2 hồ sơ đúng hạn mỗi ngày so với quy tắc gốc thành kém 15,4 so với lịch dự báo. [Tự kiểm cách tính](quality/acceptance/README.md) rồi [thử ba lịch mới và cũ](https://gaudenaq.github.io/retail-decision-lab/roster/) trên [20 ngày phát triển](research/roster_balance/README.md). Mẫu thăm dò này được lưu riêng với sổ nghiệm thu.

**Nếu phải chọn đối chứng trước khi biết điểm của hạt đang chấm thì sao?** [Phân tích 100 lượt giữ lại một hạt và 1.248 cách chia gần nửa](quality/comparator_selection/README.md) vẫn cho 11 bài cao hơn, 2 hòa và 3 thấp hơn. Riêng P16 đổi đối chứng ở 3 trong 5 lượt giữ lại một hạt. Các phép chia dùng lại cùng dữ liệu nên chưa xác nhận hiệu quả trên mẫu mới.

Sau khi cài bằng [Setup_Lab.cmd](Setup_Lab.cmd) trên Windows, thay `python` ở đầu hai lệnh dưới và lệnh kiểm phiếu in ra cuối buổi bằng `.\.local\win313\python.exe`. Chạy tại thư mục chứa `Open_Lab.cmd`.

```sh
python -B -S -X utf8 -m quality.acceptance
python -B -X utf8 -m commercial.demo_run --seed 57 --budget 1.75
```

Lệnh đầu kiểm biên bản, số liệu và dấu trong bản phát hành. Lệnh sau thực hiện [năm phép thử tại máy](commercial/DEMO.md) trên đầu vào giả lập và lưu phiếu để soát lại. Có thể tự nộp [bài thực hành](training/README.md) để kiểm tra khả năng giải thích kết quả.

## Chạy trên máy

Trên Windows x64, tải [mã nguồn từ GitHub Releases](https://github.com/GauDenAQ/retail-decision-lab/releases), giải nén vào thư mục có quyền ghi, chạy [Setup_Lab.cmd](Setup_Lab.cmd) một lần với kết nối mạng rồi mở [Open_Lab.cmd](Open_Lab.cmd). [Hướng dẫn Windows](tools/windows/README.md) ghi rõ thành phần tải về.

Nếu đã có Python, tạo môi trường ở gốc kho bằng `python -m venv .venv`. Kích hoạt bằng `.\.venv\Scripts\Activate.ps1` trên PowerShell hoặc `source .venv/bin/activate` trên Linux.

```sh
python -m pip install -r requirements.lock
python lab.py doctor
python studio.py serve --port 0 --start home
```

Bản kiểm thử dùng Python 3.10. Nhấn Ctrl+C để dừng. [Sổ tay](GUIDE.md) có lệnh chạy không cần kích hoạt môi trường, cách dùng từng ứng dụng và các gói ngoại tuyến.

## Các quyết định có thể thử ngay

| Tình huống | Thao tác | Kết quả để kiểm |
|---|---|---|
| [Thử tải P01](https://gaudenaq.github.io/retail-decision-lab/scale/) | Chọn ca 10 triệu, đọc trần chi lũy kế cuối khối 990 trong 1.000 khối | Ca 10 triệu hồ sơ tăng 0,005273% giá trị dự báo, khoảng cận hẹp hơn 94,0803%. [Đọc đúng hai tỷ lệ](reports/scale_study/README.md) |
| [Đổi lịch P07](https://gaudenaq.github.io/retail-decision-lab/shift/) | Ca 19727 thiếu người. So theo thời lượng với theo hạn hẹn | Hồ sơ 26 làm mất 71.727 đồng trong mô phỏng. [Kiểm cả ca](reports/shift/README.md) |
| [Kiểm định P07](reports/appointment/README.md) | Đối chiếu chỉ số 824 của R30 trong [bảng kết quả](reports/appointment/trial/observations.csv) | Tăng 102.153 đồng trước quy đổi nhưng trễ thêm 4 hẹn. Sau khi trừ 14.000 đồng mỗi hẹn, vẫn tăng 46.153 đồng. [Đăng ký](https://github.com/GauDenAQ/retail-decision-lab/issues/32) |
| [Chi phí giữ hẹn](https://gaudenaq.github.io/retail-decision-lab/appointments/) | Ca 19710, thử 4.548 rồi 4.549 đồng. Chọn lịch trước khi xem kết quả | Quy tắc thận trọng đổi quyết định khi mức trừ tăng một đồng. [Cách tính](quality/appointment_cost/README.md) |
| [Tiếp quỹ ATM](https://gaudenaq.github.io/retail-decision-lab/refill/) | Kỳ 1, máy 65, chọn ngày 12 rồi ngày 13 | Mạng đạt 98,031% nhưng máy 65 chỉ giao 74,026%. [Đối chiếu 32 kỳ phát triển](reports/refill/README.md) |
| [Dự phòng theo vùng](https://gaudenaq.github.io/retail-decision-lab/reserve/) | Đặt phí giả định cho mỗi đồng thiếu ở đuôi bằng 0,30 | Trên 1.000 danh mục, chênh lệch điểm từ +106,14 còn −0,39 nghìn đồng. [Hai phép kiểm và giới hạn](reports/reserve/README.md) |
| [Bảo vệ quyết định](https://gaudenaq.github.io/retail-decision-lab/practice/#P10) | Chọn một liên hệ rồi mở xác suất dùng để kiểm | Sai số dự báo nhỏ hơn có thể dẫn tới lợi ích thấp hơn. [12 bài tự kiểm](training/defense/README.md) |
| [Đổi giả định](https://gaudenaq.github.io/retail-decision-lab/stress/#P03) | Đổi từ Cơ sở sang Cần vốn từ ngày 31 | Lợi thế của lịch tái tục theo ngày từ +2.416,15 thành −816,36 nghìn đồng mỗi danh mục. [Xem ba bài](quality/stress_release/README.md) |
| [Lập lại lịch](https://gaudenaq.github.io/retail-decision-lab/scheduling/) | Chọn Đổi một lấy hai và giảm quỹ xuống 99% | Hai đề xuất cần 101 triệu đồng, vượt quỹ mới 1,01 triệu. [Giải lại trên máy](scheduling_app/web/README.md) |
| [Giữ chân](https://gaudenaq.github.io/retail-decision-lab/impact/) | Chọn 8801, mô hình T, ghim rồi tăng quỹ 4.000 đồng | Dự báo tăng 1.621 đồng nhưng kỳ vọng theo mô phỏng giảm 11.417 đồng. [Cách chấm](quality/impact_frontier/README.md) |
| [Điều phối](https://gaudenaq.github.io/retail-decision-lab/desk/) | Chọn 3701 và Kết hợp | 60 mã vào danh sách chặn. 16 việc đã xếp phải hủy. [Ai thực sự còn quyền liên hệ?](desk/README.md) |
| [Xếp ca](https://gaudenaq.github.io/retail-decision-lab/studio/#queueing/shift/reference) | Chuyển đỉnh nhu cầu sớm hai giờ rồi đổi lịch đối chứng | Kết quả bình quân so với lịch tối ưu cũ là +310,48 hồ sơ đúng hạn/ngày. Với đối chứng cũng được đổi ca, mức chênh còn −1,13. [Thiết kế](studies/queueing/PROTOCOL.md) |
| [Dự phòng](https://gaudenaq.github.io/retail-decision-lab/adaptive/?study=reserves&scenario=shift) | Chọn hai cực tiểu | Bình quân tốt hơn đệm 5% nhưng thua 100/100 lần khi so hai mức thấp nhất. [Bảng kiểm](adaptive/REPORT.md) |

## 16 bài toán và mã nguồn

Bộ gốc gồm **100 cặp đề tài và hạt mô phỏng**, với 335 quyết định. Lấy đối chứng có điểm trung bình cao nhất trong mỗi bài sau khi xem mẫu, 11 đề xuất có điểm trung bình cao hơn, 2 hòa và 3 thấp hơn. Chỉ 6 đề xuất thắng mọi đối chứng trên từng hạt. Không cộng điểm giữa các bài khác đơn vị. [Bảng đầy đủ](publication/evidence/README.md) ghi cả mẫu nhỏ, sai số và giới hạn.

| Nghiệp vụ | Đề bài, thuật toán và kiểm thử |
|---|---|
| Phân bổ nguồn lực | [P01 Sản phẩm và kênh](projects/P01) · [P07 Phân công chuyên viên](projects/P07) · [P09 Hàng đợi và ca làm](projects/P09) · [P12 Ngân sách thử nghiệm](projects/P12) |
| Thiết kế dịch vụ | [P02 Gói phí](projects/P02) · [P06 Hoàn tiền](projects/P06) · [P11 Hộ kinh doanh](projects/P11) · [P16 Danh mục sáng kiến](projects/P16) |
| Dòng tiền và vốn | [P03 Tái tục tiền gửi](projects/P03) · [P04 Hạn mức mô phỏng](projects/P04) · [P08 Rủi ro đuôi](projects/P08) · [P15 Cảnh báo thiếu hụt](projects/P15) |
| Hành vi và mạng lưới | [P05 Hành trình số](projects/P05) · [P10 Giữ chân](projects/P10) · [P13 Tiếp quỹ](projects/P13) · [P14 Điểm phục vụ](projects/P14) |

### Tự kiểm số liệu

Giải lại một đề, kiểm kết quả và chạy luồng liên thông. Các lượt mới được ghi riêng dưới `runs/`.

```sh
python lab.py run P01 --profile small --seed 42
python lab.py verify all --profile smoke
python extended.py verify all --profile smoke
python lab.py integrated --profile small --seed 42
```

Tải [portfolio-100.zip](https://github.com/GauDenAQ/retail-decision-lab/releases/download/v2.4.0/portfolio-100.zip) cạnh `lab.py`, giữ nguyên ZIP. Đối chiếu [dấu băm từng đầu vào và quyết định](publication/evidence/index.json), chấm lại 335 phương án và kiểm các số nêu trong báo cáo.

```sh
python -m publication.evidence --check --archive portfolio-100.zip
python -m publication.claims --check --replay-examples
python -m publication.portal
```

[Quy trình tái lập](publication/evidence/README.md) tách việc chấm quyết định đã lưu khỏi sinh lại đầu vào. [Sổ đính chính](research/ERRATA.md) lưu các lỗi phát hiện sau công bố. [Kiểm báo cáo](publication/claims/README.md) chỉ rõ bảng và trường được đối chiếu. Các vòng nghiên cứu tiếp theo có mẫu, mục tiêu và đối chứng riêng.

## Báo cáo và tài liệu thực hành

| Bộ hồ sơ | Báo cáo | Trình bày | Bằng chứng |
|---|---|---|---|
| Tổng kết điều hành | [Word](reports/portfolio/word/Portfolio_Review.docx) | [PowerPoint](reports/portfolio/slides/Portfolio_Brief.pptx) | [Ba tình huống nên trình diễn](reports/portfolio/README.md) |
| Danh mục gốc | [Word](reports/Retail_Decision_Lab.docx) | [PowerPoint](reports/Retail_Decision_Lab.pptx) | [100 lượt](FINAL.md) |
| Decision Studio | [Word](reports/studio/Decision_Studio.docx) | [PowerPoint](reports/studio/Decision_Studio.pptx) | [1.200 lượt](evidence/REPORT.md) |
| Độ bền khi dự báo sai | [Word](reports/adaptive/word/Adaptive_Review.docx) | [PowerPoint](reports/adaptive/slides/Adaptive_Brief.pptx) | [1.500 lượt](adaptive/REPORT.md) |
| Điều phối lại | [Word](reports/dispatch/word/Dispatch_Review.docx) | [PowerPoint](reports/dispatch/slides/Dispatch_Brief.pptx) | [400 tình huống](dispatch/evidence/REPORT.md) |
| Kiểm định giữ hẹn | [Word](reports/appointment/word/Appointment_Review.docx) | [PowerPoint](reports/appointment/slides/Appointment_Brief.pptx) | [1.024 ca mới và 54 ca tăng điểm nhưng lỡ thêm hẹn](reports/appointment/README.md) |
| 10 triệu hồ sơ | [Word](reports/scale_study/word/Scale_Review.docx) | [PowerPoint](reports/scale_study/slides/Scale_Brief.pptx) | [30 ca kiểm định và 4 ca đo tải lồng](reports/scale_study/README.md) |
| Đổi lịch tại quầy | [Word](reports/shift/word/Shift_Review.docx) | [PowerPoint](reports/shift/slides/Shift_Brief.pptx) | [30 ca thiếu người và ba tình huống đối chiếu](reports/shift/README.md) |
| Đổi lịch tiếp quỹ ATM | [Word](reports/refill/word/Refill_Review.docx) | [PowerPoint](reports/refill/slides/Refill_Brief.pptx) | [23 lịch trên 32 kỳ](reports/refill/README.md) |
| Dự phòng vốn theo vùng | [Word](reports/reserve/word/Reserve_Review.docx) | [PowerPoint](reports/reserve/slides/Reserve_Brief.pptx) | [1.000 danh mục](reports/reserve/README.md) |
| Tập bảo vệ quyết định | [Word](reports/practice/word/Defense_Workbook.docx) | [PowerPoint](reports/practice/slides/Defense_Brief.pptx) | [12 đề, 4 phiếu mở, 62 kết quả số](training/defense/README.md) |
| Khi giả định thay đổi | [Word](reports/stress/word/Stress_Review.docx) | [PowerPoint](reports/stress/slides/Stress_Brief.pptx) | [Gói dịch vụ, tái tục và tiếp quỹ](quality/stress_claims/README.md) |
| Lập lại lịch P01 | [Word](reports/scheduling/word/Scheduling_Review.docx) | [PowerPoint](reports/scheduling/slides/Scheduling_Brief.pptx) | [30 đề chiến dịch và 33 đề dựng tay](research/scheduling/INDEX.md) |
| Giữ chân khách hàng | [Word](reports/impact/word/Impact_Review.docx) | [PowerPoint](reports/impact/slides/Impact_Brief.pptx) | [100 danh mục mới](research/uplift/README.md) |

- **Học và trình bày** theo [lộ trình bốn tuần](training/README.md), [bài tự chấm](training/starter/README.md) và [hướng dẫn ghi CV](training/PORTFOLIO.md).
- **Đọc mã** từ [bộ sinh dữ liệu](src/retail_lab/world.py), [từ điển dữ liệu](docs/DATA.md), [hợp đồng thuật toán](CONTRACT.md) tới [quy tắc liên thông](docs/INTEGRATION.md).
- **Đánh giá một thử nghiệm** bằng [căn cứ nghiên cứu](RESEARCH.md), [phạm vi và điều kiện dừng](commercial/README.md) và [giả định chi phí](commercial/COSTS.md).

## English

[Seven follow-up studies](improvements/README.md) test how decisions change with delayed information, stronger comparators and distribution shifts. In the [interactive review](https://gaudenaq.github.io/retail-decision-lab/research/), change the effect after a pilot and compare it with rolling out immediately. A separate [payment matching exercise](https://gaudenaq.github.io/retail-decision-lab/settlement/) allows ambiguous payments to remain unmatched. The exercises and briefings are in Vietnamese. No outcomes represent an operating bank.

Retail Decision Lab is an independent portfolio of 16 retail banking simulations. It combines constrained optimization, uplift models, discrete-event simulation and out-of-sample scoring. [Try a decision](https://gaudenaq.github.io/retail-decision-lab/impact/), [inspect the underlying cases](https://gaudenaq.github.io/retail-decision-lab/#projects) or [replay the original decisions](publication/evidence/README.md).

The initial evaluation covers 100 project–seed pairs and 335 decisions. Against the best baseline by sample mean within each study, 11 proposals scored higher on average, two tied and three scored lower. Baseline selection was retrospective. Only six proposals beat every comparator on every seed. All outcomes are synthetic.

This personal project was developed with AI assistance and separate coding and review agents. It has no bank endorsement, independent external audit or production deployment. No customer data or live banking connections are used. [Scope and third-party components](NOTICE.md).
