# Retail Decision Lab

[![Validation](https://github.com/GauDenAQ/retail-decision-lab/actions/workflows/validation.yml/badge.svg)](https://github.com/GauDenAQ/retail-decision-lab/actions/workflows/validation.yml)

**[Mở demo](https://gaudenaq.github.io/retail-decision-lab/) · [Kết quả và bằng chứng](FINAL.md) · [Tải Word](https://raw.githubusercontent.com/GauDenAQ/retail-decision-lab/main/reports/Retail_Decision_Lab.docx) · [Tải PowerPoint](https://raw.githubusercontent.com/GauDenAQ/retail-decision-lab/main/reports/Retail_Decision_Lab.pptx)**

**Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận**

[Đối chiếu cả 16 bài](https://gaudenaq.github.io/retail-decision-lab/#results) · [Bốn bài mở rộng](reports/extended/README.md) · [Các bản phát hành](https://github.com/GauDenAQ/retail-decision-lab/releases)

**16 bài toán, 100 lượt so sánh ghép cặp.** So với đối chứng có điểm trung bình cao nhất trong từng bài, 11 phương án có trung bình cao hơn, 2 bằng nhau và 3 thấp hơn (P08, P09, P13). [Lần chạy lại trong môi trường sạch](reports/reproduction.json) cho cùng dữ liệu, 335 tệp quyết định trùng khớp và cùng điểm số.

## Chạy nhanh

Tải kho hoặc clone bằng Git. Mở PowerShell tại gốc kho trên Windows với Python 3.10 x64. Các lệnh dùng trực tiếp Python trong môi trường ảo.

```powershell
py -3.10 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.lock
.\.venv\Scripts\python.exe lab.py doctor
.\.venv\Scripts\python.exe lab.py demo
```

Trên Linux, chạy `python3.10 -m venv .venv`, `source .venv/bin/activate`, `python -m pip install -r requirements.lock` rồi `python lab.py demo`. Mở [127.0.0.1](http://127.0.0.1:8765/) nếu trình duyệt chưa tự bật. Dừng bằng Ctrl+C. Trên Windows thay `python` dưới đây bằng `.\.venv\Scripts\python.exe` nếu chưa kích hoạt môi trường.

Trên Windows, sau khi cài đặt, có thể nhấp đúp [Open_Lab.cmd](Open_Lab.cmd) để mở ứng dụng trên một cổng còn trống. Trang công khai cho đổi giữa 44 kết quả đã tính và tự giải một ví dụ trong trình duyệt. Bản cục bộ chạy bộ giải mới khi bấm tính lại. Chọn P01, đổi ngân sách và tỷ lệ được gọi, xem lý do chọn một khách và mở bằng chứng JSON. Không nhập dữ liệu thật.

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

```sh
python lab.py doctor
python lab.py list
python lab.py run P01 --profile small --seed 42
python lab.py verify P01 --profile small
python lab.py verify all --profile smoke
python lab.py benchmark P01 --profile standard --seed 42
python lab.py integrated --profile small --seed 42
python lab.py report
python lab.py exercise P01 --new
python lab.py demo
```

Lần chạy mới sinh thư mục riêng dưới `runs/`. Mở `metrics.json`, `validator.json`, `solve.json` rồi xem phiên bản trong `run_manifest.json`. Lệnh report ghi `runs/latest.csv` theo những lượt chạy cục bộ của 12 bài chính. [Bảng nghiệm thu](runs/summary.csv) gồm 16 bài với 100 lượt đánh giá. Xem [cách tái tạo](docs/REPRODUCE.md) để kiểm tra thí nghiệm, tệp quyết định và tải 10 triệu.

**11/12 phương án** vượt quy tắc ban đầu về điểm trung bình. Chọn đối chứng có trung bình cao nhất trong từng bài thì còn **8 cao hơn, 2 hòa, 2 thấp hơn**. P08 và P09 thấp hơn. P04 đáp ứng giới hạn lúc lập phương án nhưng vượt vốn trong 6/10 kịch bản ẩn. Không suy diễn kết quả thành doanh thu, mức tiết kiệm hay quyết định tín dụng.

## Bốn bài mở rộng

Mở thẻ **Đối chiếu** để chọn từng bài và đổi quy tắc so sánh. Bốn biểu đồ đầu bổ sung thời gian giải và nguồn lực trên mẫu phát triển riêng. Bốn bài mới có 20 lượt đánh giá, tách khỏi 80 lượt gốc. Dùng `python extended.py list`, `python extended.py verify all --profile smoke` và `python extended.py report`. Chạy lại một trường hợp bằng `python extended.py run P16 --profile standard --seed 43 --set cut_pct=50`.

[P13 · Tồn quỹ](projects/P13/README.md) · [P14 · Điểm phục vụ](projects/P14/README.md) · [P15 · Cảnh báo sớm](projects/P15/README.md) · [P16 · Lịch đầu tư](projects/P16/README.md) · [Bảng kết quả](reports/extended/summary.csv) · [Kiểm định](research/EXTENDED_QA.md)

## Vì sao phương án đề xuất có thể thua?

Sau khi khóa điểm, nhóm dùng 20 seed mới cho mỗi câu hỏi dưới đây. Các thí nghiệm này tách khỏi 100 lượt công bố ban đầu.

- [P04](research/p04_buffer/README.md) · Dành bao nhiêu vốn dự phòng khi mức sử dụng thay đổi?
- [P08](research/p08_followup/README.md) · Tăng số kịch bản huấn luyện có giúp kiểm soát tổn thất ở phần đuôi phân phối?
- [P09](research/p09_followup/README.md) · Kết quả phụ thuộc vào lịch ca hay thứ tự nhận hồ sơ?
- [P13](research/p13_followup/README.md) · Khi nào thêm hai bó dự trữ làm tăng chi phí?

## Tài liệu cho từng người đọc

- **Người học** có [lộ trình bốn tuần](training/README.md), [bài tập tự chấm](training/starter/README.md) và [cách bảo vệ dự án trên CV](training/PORTFOLIO.md).
- **Kỹ sư** xem [từ điển 14 bảng](docs/DATA.md), [bộ sinh](src/retail_lab/world.py), [giao diện mô hình](CONTRACT.md), [luồng chạy](src/retail_lab/engine.py), [kiểm định độc lập](research/QA.md) và [các ca phản biện](research/CHALLENGE.md).
- **Người đánh giá thử nghiệm** xem [căn cứ và giới hạn](RESEARCH.md), [kịch bản 10 phút](commercial/DEMO.md), [ba đề xuất ngoại tuyến](commercial/README.md) và [ước tính giá](commercial/COSTS.md). Báo cáo Word ưu tiên P07 khi sẵn nhật ký ca làm. Slide minh họa cách thử P01 khi có dữ liệu quyền liên hệ và nhóm đối chứng.

Dự án cá nhân phát triển với trợ lý AI và các agent lập trình, kiểm định riêng. Chưa có bên kiểm toán hoặc khách hàng xác nhận. [Phạm vi sử dụng và thành phần bên ngoài](NOTICE.md).
