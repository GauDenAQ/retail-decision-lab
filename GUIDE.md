# Sổ tay thực hành Retail Decision Lab

[![Validation](https://github.com/GauDenAQ/retail-decision-lab/actions/workflows/validation.yml/badge.svg)](https://github.com/GauDenAQ/retail-decision-lab/actions/workflows/validation.yml)

**[Bảo vệ quyết định](https://gaudenaq.github.io/retail-decision-lab/practice/) · [Khi giả định thay đổi](https://gaudenaq.github.io/retail-decision-lab/stress/) · [Lập lại lịch P01](https://gaudenaq.github.io/retail-decision-lab/scheduling/) · [Giữ chân khách hàng](https://gaudenaq.github.io/retail-decision-lab/impact/) · [Điều phối lại](https://gaudenaq.github.io/retail-decision-lab/desk/) · [Mở Decision Studio](https://gaudenaq.github.io/retail-decision-lab/studio/) · [Thử độ bền](https://gaudenaq.github.io/retail-decision-lab/adaptive/) · [Tự xếp lịch](https://gaudenaq.github.io/retail-decision-lab/studio/sandbox/) · [16 bài toán](https://gaudenaq.github.io/retail-decision-lab/#results) · [Tải bản phát hành](https://github.com/GauDenAQ/retail-decision-lab/releases)**

**Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận**

## Đánh đổi giữa điểm kinh tế và thiếu vốn

[Mở P04](https://gaudenaq.github.io/retail-decision-lab/reserve/) và giữ **1.000 danh mục đã duyệt**. Hai số lớn ở đầu trang dùng đơn vị nghìn đồng cho 3.000 hồ sơ trong 12 tháng. Điểm cao hơn 106,14 đi cùng mức thiếu ở đuôi cao hơn 355,08. Chọn **Thử 0,30 đồng** để áp thêm một giá giả định cho mỗi đồng thiếu trong 5% lượt xấu nhất. Hiệu đổi dấu thành −0,39. Đây là câu hỏi sau khi xem kết quả, không phải phí đã dùng để chọn phương án.

Kéo xuống **Hai cổng** rồi bấm **Một bên lên 39**. Với 39 thay cho 38 trường hợp vượt trần, phép kiểm điểm trong ví dụ không còn được mở. Các số công bố vẫn là 33 và 28. Đổi nguồn sang **10 danh mục diễn tập** để xem việc chọn mức đệm trong từng ca. Các lịch diễn tập chỉ dùng để giải thích. Mốc xác nhận có bằng chứng riêng trong [bộ báo cáo và hướng dẫn tái lập](reports/reserve/README.md).

Đừng cộng kết quả trên với điểm [P04 cỡ nhỏ](https://gaudenaq.github.io/retail-decision-lab/#P04) hoặc lượt đánh giá trước trong phần thử độ bền. Chúng dùng những danh mục, cách so sánh và câu hỏi khác nhau.

## Bảo vệ một quyết định trong 10 phút

Mở [P10 trong phòng tự học](https://gaudenaq.github.io/retail-decision-lab/practice/#P10). Hãy chọn một danh sách cho từng mô hình khi tiền hỗ trợ chỉ đủ cho một người. Ghi tên phương án, ngày và phép tính lãi tăng thêm. Chốt rồi mới xem xác suất sinh nhãn.

- Nếu A và B có xác suất ở lại khác nhau, vì sao người có xác suất cao hơn chưa chắc nên được liên hệ?
- Tách sai số dự báo khỏi giá trị của lựa chọn. Sau khi mở phiếu, ô số chấm theo **danh sách chuẩn**. Nếu bạn chọn khác, tính thêm hiệu quả của danh sách của bạn vào ghi chú cuối bài.
- Đối chiếu lý do từ bốn góc nhìn, ghi điều kiện khiến bạn đổi ý và tải tệp văn bản trước khi đóng trang. Có thể dùng phân số như `1/1875` khi một số thập phân vô hạn không thể ghi đúng. Không dùng dấu tách hàng nghìn.

[Tập phiếu 30 trang](reports/practice/word/Defense_Workbook.docx) tách đề, dữ kiện mở sau và lời giải để hai người đổi vai. [Bộ trình chiếu](reports/practice/slides/Defense_Brief.pptx) có bốn tình huống minh họa. Toàn bộ [12 bài P05–P16](training/defense/README.md) có 62 ô tự đối chiếu. Mã trang chứa sẵn đáp án. Đánh giá lập luận và khả năng phản biện vẫn cần người đọc.

Muốn thử tình huống khác, dùng [bài P02](training/labs/p02/README.md). Chọn gói trong hai kịch bản, giữ quyết định hợp lệ dưới các mức quỹ, lần theo phí và quyền lợi trên từng nhóm. [Bộ tính độc lập](quality/p02_education/README.md) đối chiếu 6.120 sổ trên 102 đề. Kết quả kiểm chương trình không phải kết quả học tập của người dùng.

## Khi giả định thay đổi

Mở [ba phép thử độ nhạy](https://gaudenaq.github.io/retail-decision-lab/stress/). Ghi lựa chọn của bạn trước khi đổi tình huống.

1. **Gói dịch vụ P02**. Cùng 70% khách cân nhắc gói và giữ xác suất trả phí trong từng phân khúc, liệu lãi có luôn dương? Ở hạt 4620, chỉ đổi thành phần của nhóm vắng mặt đã chuyển lãi mô phỏng từ +4.793,99 xuống −322,09 nghìn đồng trên 1.000 hồ sơ trong 12 tháng.
2. **Tái tục P03**. Với mức thưởng 20 điểm cơ bản, lịch theo ngày có lợi thế +2.416,15 nghìn đồng mỗi danh mục so với lịch gộp ở kịch bản cơ sở. Chuyển sang **Cần vốn từ ngày 31** để thấy hiệu đổi thành −816,36 nghìn đồng. Hãy kiểm xem hai lịch có còn hơn giữ nguyên hay không.
3. **Tiếp quỹ P13**. Chọn **Cầu còn 40%** và ngưỡng 98%. Trong 150 kỳ đánh giá, lịch đơn giản hụt ngưỡng ở 39 kỳ. Premium đạt cả 150 nhưng chi thêm bình quân 1.320,67 nghìn đồng mỗi kỳ cho cả mạng, chưa tính phạt cuối kỳ. Đổi về cầu gốc để tìm lịch đủ bằng chứng. Còn bao nhiêu lịch?

P02 và P03 dùng dữ liệu phát triển. P13 có 150 kỳ đánh giá riêng cho từng tình huống. Các kịch bản dùng chung hạt trong mỗi nghiên cứu. Đọc [giả định và khoảng ước lượng](quality/stress_release/README.md), [kiểm tra các con số](quality/stress_claims/README.md) hoặc tải [Word](reports/stress/word/Stress_Review.docx) và [PowerPoint](reports/stress/slides/Stress_Brief.pptx).

## Lập lại lịch khi ngân sách bị cắt

Mở [phòng lập lịch P01](https://gaudenaq.github.io/retail-decision-lab/scheduling/) và chọn **Đổi một lấy hai**. Lịch v0 giữ chỗ 52 triệu cho một đề xuất. Lịch v3 dùng trọn quỹ 101 triệu cho hai đề xuất khác, nâng điểm dự báo 30 ngày từ 5.200.001 lên 10.075.000 đồng. Hãy đổi quỹ xuống 99%. Hai đề xuất đó có còn đi cùng nhau được không?

Mở **Khi cận còn mở**. Điểm của lịch là 1.400.954 đồng. Cận trên cao hơn 141 đồng. Phần chênh này đo điều chưa chứng minh được. Chạy thêm quy hoạch động loại được mọi lịch tốt hơn, giữ nguyên điểm. Trên máy cá nhân, chạy `python -m schedule_web` để tạo lại đề và giải theo giới hạn thời gian tự chọn. Trang công khai cho phép thử ràng buộc trên các lịch đã lưu.

[Thực hành trong 5 phút](scheduling_app/web/README.md) · [Tự sinh đề](scheduling_app/README.md) · [Chứng minh và điều kiện dừng](research/certificate_engine/THEORY.md) · [Các vòng thí nghiệm](research/scheduling/INDEX.md) · [Word](reports/scheduling/word/Scheduling_Review.docx) · [PowerPoint](reports/scheduling/slides/Scheduling_Brief.pptx)

## Xếp ca khi đỉnh nhu cầu dịch chuyển

Khi nào một thuật toán phức tạp thua một quy tắc đơn giản? Thử đổi ca khi hồ sơ đến sớm hai giờ. Trên 100 ngày giả lập, phương án mới xử lý đúng hạn thêm **310,48 hồ sơ/ngày** so với lịch tối ưu cũ. Thay đối chứng bằng lịch cố định, lợi thế còn **5,42**. Cho phép đối chứng đổi ca và ưu tiên hạn gần nhất, phương án mới **kém 1,13**. Đổi lại, nó giảm số hồ sơ chờ quá 120 phút. [Xem từng ngày](https://gaudenaq.github.io/retail-decision-lab/studio/#queueing/shift/reference) và [kiểm lại cách chấm](studies/queueing/PROTOCOL.md).

## Phòng thực hành giữ chân khách hàng

[Chạy ngay trong trình duyệt](https://gaudenaq.github.io/retail-decision-lab/impact/) · [Tự viết bộ ước lượng và chấm bài](training/impact/README.md) · [Kiểm kết quả 100 danh mục](research/uplift/README.md)

Một khách dễ rời đi chưa chắc sẽ đổi ý khi được hỗ trợ. Với ngân sách 3.072.000 đồng, hãy chọn giữa hướng dẫn số, hẹn hỗ trợ và không tiếp cận. Hai mô hình ước lượng tác động theo từng hồ sơ. Phần mềm xếp lại toàn bộ danh sách bằng quy hoạch động khi bạn điều chỉnh quỹ. Sau khi chốt, thử giảm hiệu quả của cả hai cách tiếp cận để xem khoản phí ảnh hưởng thế nào.

Trên 100 danh mục mới, ưu tiên nguy cơ cao làm mất trung bình 1,23 triệu đồng so với không hỗ trợ. Ba hồi quy riêng cho kết quả dương 10,55 triệu đồng mỗi danh mục trong 90 ngày. Mô hình phần dư phức tạp hơn lại kém khoảng 66.854 đồng. Các số này dùng xác suất ẩn của mô phỏng. [Nếu chỉ có nhật ký quan sát](quality/uplift_confirmation/README.md), độ bất định còn lớn đến mức chưa phân biệt được hai mô hình.

**Thử tăng quỹ đúng 4.000 đồng.** Trong danh mục 8801, chọn T, ghim mốc ở quỹ gốc rồi nhấn **+4.000**. Dự báo tăng 1.621 đồng. Lọc hồ sơ thay đổi và chốt để biết vì sao kỳ vọng lại giảm 11.417 đồng. [Đối chiếu 1.537 mức quỹ](quality/impact_frontier/README.md) trên 32 danh mục phát triển cho thấy hiệu ứng này lặp lại. Đây là phân tích sau thí nghiệm.

[Tải báo cáo Word](reports/impact/word/Impact_Review.docx) · [Tải slide](reports/impact/slides/Impact_Brief.pptx) · [Từ số liệu tới mã và lệnh kiểm](reports/impact/README.md)

Chạy `python -m impact.web` để huấn luyện lại và thử đủ 32 danh mục phát triển trên máy. Bản web công khai và gói [ngoại tuyến](tools/portable_catalog/README.md) có ba danh mục với dự báo tính sẵn. [Cách thử trong 5 phút](impact/README.md) · [Mã giao diện](docs/impact) · [Kiểm tra trên hai phiên bản Python](quality/impact/REPLAY.md).

## Mở và chạy

- **Xem ngay** trên web hoặc tải [Lab-offline-v2.4.1.zip](https://github.com/GauDenAQ/retail-decision-lab/releases/download/v2.4.1/Lab-offline-v2.4.1.zip). Giải nén rồi mở `index.html`. Bạn có thể chọn và đối chiếu sáu lịch trên 12 tình huống. Các thí nghiệm lớn dùng số liệu đã lưu.
- **Tự giải lại trên Windows x64** bằng bản mã nguồn. Giải nén vào thư mục có quyền ghi. Khi chưa có môi trường Python, chạy [Setup_Lab.cmd](Setup_Lab.cmd) một lần với kết nối mạng. Sau đó mở [Open_Lab.cmd](Open_Lab.cmd). Xem [thành phần được tải và giới hạn](tools/windows/README.md).
- **Học và bảo vệ kết quả** với [Word 10 trang](reports/studio/Decision_Studio.docx), [15 slide có ghi chú](reports/studio/Decision_Studio.pptx), [bốn bài tự chấm](training/labs/README.md) và [hướng dẫn thuyết trình](reports/studio/slides/README.md).

Dùng Python có sẵn cũng được. Từ gốc kho, tạo môi trường ảo theo phiên bản dùng để xác nhận.

```powershell
py -3.10 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.lock
.\.venv\Scripts\python.exe lab.py doctor
.\.venv\Scripts\python.exe studio.py serve --start home --port 0
```

Trên Linux chạy `python3.10 -m venv .venv`, `source .venv/bin/activate`, `python -m pip install -r requirements.lock` rồi `python studio.py serve --start home --port 0`. Nếu trình duyệt chưa mở, xem địa chỉ 127.0.0.1 được in ra. Dừng bằng Ctrl+C. Trên Windows thay `python` dưới đây bằng `.\.venv\Scripts\python.exe` hoặc `.\.local\win313\python.exe` tương ứng. Chỉ dùng dữ liệu giả lập.

Trong mục **Thử nghiệm**, mở một bài rồi chọn **Lệnh tái tạo và phiên bản**. Với 44 mẫu lưu sẵn, dòng lệnh giữ đúng các tham số và cách viết số trong `manifest.command` của tệp **Mở bằng chứng JSON**. Khi sao chép, giữ cả đuôi `.0` nếu có. Hai cách ghi `1` và `1.0` có cùng giá trị nhưng có thể tạo dấu tệp khác nhau. Sau khi bấm **Chạy lại** trên máy, lệnh hiển thị dùng hạt và các tham số của lượt mới. [Kiểm tra 44 lệnh](publication/portal/QA.md).

## Điều phối lại một lịch 30 ngày

[Word 10 trang](reports/dispatch/word/Dispatch_Review.docx) · [PowerPoint 16 trang có ghi chú](reports/dispatch/slides/Dispatch_Brief.pptx) · [So kết quả giữa hai phiên bản Python](quality/dispatch_portability/README.md)

[Thử chốt hoặc dừng lịch](https://gaudenaq.github.io/retail-decision-lab/desk/) · [Hướng dẫn ba phút](desk/README.md) · [Kiểm lại 2.400 kết quả](dispatch/README.md)

Mở danh mục **3701**, chọn **Kết hợp**. Một người vắng, quỹ giảm 20% và kịch bản đưa 60 mã vào danh sách chặn. Có 16 mã đang có lịch phải hủy. So sánh sáu lịch trước khi mở kết quả cuối kỳ. Lịch tính phí thay đổi hơn lịch xây lại **8.422 đồng** theo dự báo, rồi kém **7.277 đồng** sau chấm. Bản cài trên máy cho phép tự đặt tình huống và mở lại những lượt đã lưu.

Ở [thí nghiệm riêng trên 100 danh mục](dispatch/evidence/REPORT.md), chênh lệch trung bình so với đối chứng mạnh nhất chọn trước khi chấm là **+6.995,57 đồng cho cả 1.000 khách trong 30 ngày**. Khoảng tin cậy 95% từ +3.274,73 đến +10.716,41 đồng. Trong 138/400 tình huống, điểm kế hoạch tăng nhưng kết quả cuối kỳ giảm. Giá trị trung bình đổi dấu khi thay giả định phí. Đây là lý do cần kiểm chứng chi phí trước khi thử ngoài mô phỏng.

```sh
python -m desk
python -m desk.receipt rdl-3701-combined-candidate.json
python -m dispatch.publication verify
```

Dừng máy chủ bằng Ctrl+C trước lệnh tiếp theo. Thay tên biên nhận bằng đường dẫn tới tệp JSON đã tải. Lệnh kiểm công bố ở trên đọc bảng tổng hợp. [Hướng dẫn phát lại](dispatch/README.md) mô tả cách dùng kho quyết định gốc.

## Đọc lại các kết quả đã được sửa

[Sổ đính chính](research/ERRATA.md) tách lỗi đo lường khỏi kết quả thua đối chứng. Xem [phiếu dừng lô P09](commercial/operations/REPORT.md), tìm lý do [thay đổi cách ghép dòng tiền P11](research/customer_revision/README.md) hoặc chạy `python -m tools.trial --seed 42` để kiểm tra cả tính khả thi lẫn tuyên bố tối ưu của P12.

## Khi dự báo đổi chiều

[Báo cáo Word 10 trang](reports/adaptive/word/Adaptive_Review.docx) · [15 slide có ghi chú thuyết trình](reports/adaptive/slides/Adaptive_Brief.pptx) · [Thực nghiệm bổ sung về thời điểm mở gói](research/menu_option/README.md)

[Thử thay đổi tỷ trọng của ba tình huống](https://gaudenaq.github.io/retail-decision-lab/adaptive/?study=reserves&scenario=shift) và xem phương án nào dễ vượt vốn. Trong 100 nhóm hồ sơ tín dụng mô phỏng, phương án dự phòng theo vùng đạt điểm bình quân cao hơn đệm 5% nhưng **thua cả 100 lần** khi so điểm thấp nhất của mỗi bên. Chọn **Hai cực tiểu** để thấy chênh lệch. Khi dịch chuyển nhu cầu, có 43 lần vượt vốn sau quyết định, so với 76 lần ở đệm 5% và 13 lần ở đệm 10%.

Đợt này có 1.500 lượt thuộc năm bài P02, P03, P04, P09 và P13. Bốn hiệu chính dương, riêng P02 âm. Mọi ước lượng đều phụ thuộc kịch bản mô phỏng. Đọc [báo cáo](adaptive/REPORT.md), [thử ba phản ví dụ](adaptive/README.md), [kiểm lại 8.700 điểm](quality/crosscheck/README.md) hoặc xem [vì sao loại cả đợt P03 đầu tiên](pilots/round1/README.md). Các kết quả này dùng chính sách, mẫu và đơn vị riêng, tách khỏi sáu nghiên cứu dưới đây.

```sh
python -m workbench.revision verify
python -m workbench.revision run deposits --seed 135912259 --scenario base --out runs/diagnose-deposits
```

## Sáu nghiên cứu của Studio

[1.200 lượt đánh giá](evidence/REPORT.md) dùng 600 hạt độc lập giữa các nhóm. Mỗi nhóm chấm hai tình huống trên cùng 100 hạt. So sánh chính là điểm mới trừ đối chứng đã chốt ở điều kiện cơ sở. Bảng dưới làm tròn số, không cộng các đơn vị khác nhau.

| Bài | Chênh trung bình cơ sở | Kết quả cần chú ý |
|---|---:|---|
| [P04 · Dự phòng](studies/capital/README.md) | +55,93 nghìn đồng/năm | Thắng 82 lần nhưng p sau hiệu chỉnh bằng 0,0627. Khi sử dụng tăng, chênh lệch âm. |
| [P08 · Danh mục](studies/portfolio/README.md) | +2,665 triệu đồng quy đổi/năm | Phạt rủi ro giảm nhiều hơn phần lợi nhuận mất đi. |
| [P09 · Xếp ca](studies/queueing/README.md) | −1,80 hồ sơ đúng hạn/ngày | Tác động phụ thuộc giờ cao điểm và quyền đổi ca. |
| [P10 · Hỗ trợ](studies/retention/README.md) | +120,67 nghìn đồng/90 ngày | Nếu hỗ trợ kém hiệu quả thì 99 trong 100 lượt có điểm âm. |
| [P13 · Tiếp quỹ](studies/inventory/README.md) | +1.128,62 nghìn đồng/14 ngày | Chi phí giảm ở mức cầu gốc, tăng khi cầu giảm còn 60%. |
| [P01 + P07 · Liên thông](studies/coordination/README.md) | +0,032 nghìn đồng/30 ngày | Chênh chưa rõ khi đủ người. Tăng 7,20 nghìn đồng khi chỉ còn bốn người. |

Sau hiệu chỉnh Holm ở mức 5%, ba phương án P08, P10 và P13 vượt đối chứng chính, P09 kém hơn. P04 và liên thông chưa có bằng chứng đủ rõ. Xem [quy tắc chốt trước](studies/CONTRACT.md), [lỗi cận buộc phải chạy lại một nhóm](evidence/round1/README.md), [bộ kiểm thống kê](quality/paired/README.md) và [đối chiếu 5.200 điểm](quality/decisions/README.md). [Thí điểm giữ chân](pilots/retention/README.md) là nghiên cứu riêng về khi nào thử trước vẫn có thể dẫn tới mở rộng nhầm.

```sh
python studio.py list
python studio.py run queueing --seed 1532191479 --scenario shift
python -m workbench.publication verify
python -m quality.paired.verify --folder evidence
```

Lượt mẫu cho ba điểm 741, 434 và 736 theo thứ tự phương án mới, lịch tối ưu cũ và lịch cố định. Hai lệnh kiểm bảng không cần ZIP. Để tính lại từ quyết định, tải `decisions-1200.zip` đúng phiên bản và chạy `python -m workbench.publication verify --archive decisions-1200.zip`. Xem [sổ tay kiểm định](evidence/README.md).

## Danh mục ban đầu

**16 bài toán, 100 lượt so sánh ghép cặp.** Trước khi phát triển Studio, so với đối chứng có điểm trung bình cao nhất trong từng bài, 11 phương án có trung bình cao hơn, 2 bằng nhau và 3 thấp hơn (P08, P09, P13). [Bản nghiệm thu](FINAL.md) và [335 tệp quyết định được tái lập](reports/reproduction.json) giữ riêng số cũ. [Word](reports/Retail_Decision_Lab.docx) và [slide](reports/Retail_Decision_Lab.pptx) của vòng đầu trình bày hướng thử P07 và P01.

## What is being measured?

An independent engineering portfolio for retail banking. The original twelve simulations compare feasible decisions on synthetic populations. Eight proposed methods beat their strongest comparator on average, two tied and two underperformed. Four additional studies cover inventory, facility location, cash-flow alerts and portfolio scheduling. The repository includes a local Python application, an interactive static preview, holdout results, decision validators and separate reviewer tests. No customer data or live banking integrations are used.

## Từ một cuộc gọi tới phân bổ nhiều kênh

Ba khách có giá trị ròng khi gọi hoặc nhắn lần lượt (100, 95), (90, 10), (65, 40) nghìn đồng. Chỉ được gọi một người và nhắn hai người. Gọi người có giá trị cao nhất thu về 150. Chuyển cuộc gọi sang người thứ hai, nhắn hai người còn lại thu về 225. Trong dữ liệu có nhiễu, tối ưu trên dự báo vẫn có thể thua khi chấm ngoài mẫu.

**Bắt đầu với [P01](projects/P01/README.md)** để thử bài phân bổ. **Mở [P07](projects/P07/README.md)** để xem kỹ năng, thời gian và hàng chờ quyết định ai có thể tiếp nhận hồ sơ. **Đọc [P03](projects/P03/README.md)** để kiểm tra vì sao tiền dịch chuyển từ tài khoản khác trong cùng ngân hàng không tạo thêm nguồn vốn.

| Câu hỏi | Nơi xem |
|---|---|
| Phí dịch vụ, hoàn tiền và ưu đãi nào có ích? | [P02](projects/P02/README.md) · [P06](projects/P06/README.md) · [P11](projects/P11/README.md) |
| Hỗ trợ ai để thay đổi hành vi? | [P05](projects/P05/README.md) · [P10](projects/P10/README.md) |
| Rủi ro nào tăng khi phán đoán sai? | [P04](projects/P04/README.md) · [P08](projects/P08/README.md) |
| Khi nào đổi ca hoặc đổi cách thử nghiệm? | [P09](projects/P09/README.md) · [P12](projects/P12/README.md) |
| Các phòng cùng đề xuất một khách thì xử lý ra sao? | [Quy tắc liên thông](docs/INTEGRATION.md) · [Tệp bằng chứng](reports/acceptance.json) |

## Kiểm tra kết quả

Chữ `delta` ở bảng của máy và bảng tổng hợp dùng hai mốc khác nhau. Bảng của máy so với quy tắc gốc. Bảng tổng hợp so với một đối chứng cố định cho cả bài, chọn theo trung bình trên chính tập đánh giá. Cột `delta_baseline` trong bảng tổng hợp mới so cùng mốc gốc. Trang thử có thể chuyển đối chứng và xem cách tốt nhất riêng từng hạt, có sử dụng kết quả đã biết. [Thực hành P09](training/README.md) minh họa vì sao dấu có thể đổi.

```sh
python lab.py doctor
python lab.py list
python lab.py run P01 --profile small --seed 42
python lab.py verify P01 --profile small
python lab.py verify all --profile smoke
python lab.py benchmark P01 --profile standard --seed 42
python lab.py integrated --profile small --seed 42
python lab.py report
python -B -X utf8 -m tools.verify_reports --local P01
python lab.py exercise P01 --new
python studio.py serve --start home --port 0
```

Lần chạy mới sinh thư mục riêng dưới `runs/`. Mở `metrics.json`, `validator.json`, `solve.json` rồi xem phiên bản trong `run_manifest.json`. Lệnh cuối mở trang chủ đầy đủ như `Open_Lab.cmd`. Lệnh cũ `python lab.py demo` vẫn mở được 12 bài chính nhưng một số liên kết chuyên đề cần mạng.

- **Kết quả trên máy.** `python lab.py verify all --profile smoke` kiểm nhanh 12 bài chính. `python lab.py report` ghi `runs/latest.csv` từ các lượt cục bộ gần nhất của 12 bài này. Một dòng `FAILED` làm lệnh trả mã 1. Mã 0 vẫn có thể kèm `MISSING` hoặc `STALE` nếu thiếu lượt hoặc phiên bản đã thay đổi. Kiểm trạng thái từng dòng rồi dùng `python -B -X utf8 -m tools.verify_reports --local P01`, thay P01 bằng mã bài cần kiểm. Bốn bài mở rộng có lệnh riêng bên dưới.
- **Hồ sơ công bố.** [Bảng nghiệm thu](runs/summary.csv) gồm 16 bài với 100 cặp. Chạy `python -B -S -X utf8 -m quality.acceptance` để kiểm biên bản, bảng và dấu đã lưu. Mặc định lệnh này không đọc tệp quyết định gốc. Muốn kiểm cả 335 quyết định, dùng gói dữ liệu riêng theo [hướng dẫn kiểm chỉ đọc](quality/acceptance/README.md). Xem [cách tái tạo](docs/REPRODUCE.md) để kiểm tra thí nghiệm và tải 10 triệu.

**11/12 phương án** vượt quy tắc ban đầu về điểm trung bình. Chọn đối chứng có trung bình cao nhất trong từng bài thì còn **8 cao hơn, 2 hòa, 2 thấp hơn**. P08 và P09 thấp hơn. P04 đáp ứng giới hạn lúc lập phương án nhưng vượt vốn trong 6/10 kịch bản ẩn. Không suy diễn kết quả thành doanh thu, mức tiết kiệm hay quyết định tín dụng.

## Bốn bài mở rộng

Mở [bảng đối chiếu](https://gaudenaq.github.io/retail-decision-lab/#results) để chọn từng bài và đổi quy tắc so sánh. Bốn biểu đồ đầu bổ sung thời gian giải và nguồn lực trên mẫu phát triển riêng. Bốn bài mới có 20 lượt đánh giá, tách khỏi 80 lượt gốc. Dùng `python extended.py list`, `python extended.py verify all --profile smoke` và `python -B -X utf8 -m tools.verify_reports --extensions`. Lệnh xem nhanh `python extended.py report` của bộ mô hình đã khóa có thể trả mã 0 khi trạng thái bộ giải trong một dòng bị thay đổi. Lệnh kiểm mới từ chối trường hợp đó. Xem [quy trình kiểm trước khi xuất](docs/REPRODUCE.md#kiểm-trước-khi-xuất). Chạy lại một trường hợp bằng `python extended.py run P16 --profile standard --seed 43 --set cut_pct=50`.

[P13 · Tồn quỹ](projects/P13/README.md) · [P14 · Điểm phục vụ](projects/P14/README.md) · [P15 · Cảnh báo sớm](projects/P15/README.md) · [P16 · Lịch đầu tư](projects/P16/README.md) · [Bảng kết quả](reports/extended/summary.csv) · [Kiểm định](research/EXTENDED_QA.md)

## Vì sao phương án đề xuất có thể thua?

Sau khi khóa điểm, nhóm dùng 20 hạt cho mỗi câu hỏi dưới đây. Hạt 2301 của P04 cũng có trong phép rà riêng, chỉ tính một lần. Các thí nghiệm này tách khỏi 100 lượt công bố ban đầu.

- [P04](research/p04_buffer/README.md) · Dành bao nhiêu vốn dự phòng khi mức sử dụng thay đổi?
- [P08](research/p08_followup/README.md) · Tăng số kịch bản huấn luyện có giúp kiểm soát tổn thất ở phần đuôi phân phối?
- [P09](research/p09_followup/README.md) · Kết quả phụ thuộc vào lịch ca hay thứ tự nhận hồ sơ?
- [P13](research/p13_followup/README.md) · Khi nào thêm hai bó dự trữ làm tăng chi phí?

## Tài liệu cho từng người đọc

- **Người học** có [lộ trình bốn tuần](training/README.md), [bài tập tự chấm](training/starter/README.md) và [cách bảo vệ dự án trên CV](training/PORTFOLIO.md).
- **Kỹ sư** xem [từ điển 14 bảng](docs/DATA.md), [bộ sinh](src/retail_lab/world.py), [giao diện mô hình](CONTRACT.md), [luồng chạy](src/retail_lab/engine.py), [kiểm định độc lập](research/QA.md) và [các ca phản biện](research/CHALLENGE.md).
- **Người đánh giá thử nghiệm** xem [căn cứ và giới hạn](RESEARCH.md), [kịch bản 10 phút](commercial/DEMO.md), [ba đề xuất ngoại tuyến](commercial/README.md) và [ước tính giá](commercial/COSTS.md). Báo cáo Word vòng đầu ưu tiên P07 khi sẵn nhật ký ca làm. Slide minh họa cách thử P01 khi có dữ liệu quyền liên hệ và nhóm đối chứng.

Dự án cá nhân phát triển với trợ lý AI và các agent lập trình, kiểm định riêng. Chưa có bên kiểm toán hoặc khách hàng xác nhận. [Phạm vi sử dụng và thành phần bên ngoài](NOTICE.md).
