# Khi nhu cầu đổi chiều

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Mở [bài thuyết trình](Adaptive_Brief.pptx) ở chế độ trình chiếu PowerPoint. Bản 2.1 có 15 trang, 8 bảng và 5 biểu đồ chỉnh sửa được. Trong chế độ dành cho diễn giả, mỗi trang có gợi ý thời lượng, lời dẫn và nguồn đối chiếu. Có thể trình bày cả bài khi không có mạng.

## Kịch bản 10 phút

| Mốc | Trang | Nội dung cần bảo vệ |
|---|---|---|
| 0:00–1:40 | 1–3 | Mở bằng câu hỏi chọn điểm trung bình hay điểm thấp nhất. Phân biệt độ lớn của chênh lệch với số lần thắng. |
| 1:40–3:35 | 4–5 | Giải thích tại sao một danh mục đúng hạn mức lúc chốt vẫn có thể vượt trần khi nhu cầu tăng. Dành 75 giây thao tác với P04. |
| 3:35–5:50 | 6–8 | Dùng một danh mục khả thi tốt hơn để bác bỏ kết luận tối ưu của đối chứng P03. Nêu lý do chấm lại toàn bộ nhóm với hạt mới. |
| 5:50–7:05 | 9–10 | Nêu kết quả âm ở P02. Với P09, so sánh số hồ sơ đúng hạn với điểm sau chi phí. |
| 7:05–8:15 | 11–12 | So cả chi phí và mức phục vụ của P13, rồi so với lịch đơn giản có cùng quyền sửa lịch. |
| 8:15–10:00 | 13–15 | Xác định trọng số làm đổi thứ hạng, giới hạn của bộ kiểm và một thí nghiệm tiếp theo có tiêu chí phục vụ. |

Thời lượng trên là gợi ý tập nói. Có thể giữ phần kỹ thuật sâu trong ghi chú để trả lời câu hỏi. Khi dùng cho phỏng vấn, hãy nói rõ phần việc cá nhân trực tiếp làm và phần sử dụng công cụ hỗ trợ.

### Thao tác P04 ở trang 5

1. Mở [bảng P04](https://gaudenaq.github.io/retail-decision-lab/adaptive/?study=reserves). Khi cần dùng bản cục bộ, từ gốc dự án chạy `python -m http.server 8090 --bind 127.0.0.1 --directory docs` rồi vào [trang P04 cục bộ](http://127.0.0.1:8090/adaptive/?study=reserves). Trang cần hai tệp công bố trong thư mục `docs/adaptive/`.
2. Giữ đối chứng **Dự phòng cố định 5%**. Ở **Theo trọng số** mặc định, chênh lệch bình quân 100 hạt là +257,35 nghìn đồng trong 12 tháng. Bấm **Hai cực tiểu** để thấy −376,72. Phép tính này lấy điểm nhỏ nhất của mỗi bên trong cùng hạt, trừ hai số rồi mới tính trung bình.
3. Chọn **100%** ở tình huống tăng tại một vùng. Trung bình toàn mẫu là +1.705,04. Tìm hạt `810547523`, chọn **Dịch chuyển**. Riêng hạt này, chênh lệch là −1.167,51 nghìn đồng.
4. Nếu không có mạng, dùng bảng trang 5. Ở hạt này, hiệu hai cực tiểu là −470,59. Hiệu nhỏ nhất trong ba chênh lệch lại là −1.167,51. Hạt minh họa có chênh lệch chính thấp nhất trong 100 hạt, nên không dùng làm trường hợp điển hình.

Có thể tái lập riêng lượt dịch chuyển trong môi trường dự án. Thư mục đầu ra phải chưa tồn tại.

```powershell
.venv/Scripts/python.exe -B -m workbench.revision run reserves --seed 810547523 --scenario shift --out runs/reserves-demo
```

## Cách đọc số liệu

- Theo [giao thức xác nhận](../../../pilots/CONTRACT.md), mỗi bài có 100 hạt. Mỗi hạt đóng góp một chênh lệch trung bình trên ba tình huống có liên hệ. Năm so sánh chính dùng kiểm định t hai phía và hiệu chỉnh Holm. Khoảng 95% tính riêng từng bài. Không cộng điểm giữa các đơn vị hoặc kỳ hạn.
- Trang 6–7 lấy [hạt gặp sự cố](../../../repair/deposits/incident.json) để giải thích việc dừng, chỉ dùng mục tiêu khi lập kế hoạch. Ở cùng mục tiêu danh nghĩa, danh mục khả thi khác trong [kiểm tra chéo](../../../quality/crosscheck/README.md) tốt hơn 4.058,18 nghìn đồng. Nghiệm cuối của [bộ giải thay thế](../../../repair/deposits/README.md) tốt hơn 5.666,70 nghìn đồng. [Đợt đầu của P03](../../../pilots/round1/README.md) không góp điểm vào kết luận.
- Trang 11–12 hiển thị chi phí dương bằng số đối của điểm. Mỗi chuyến, kể cả chuyến rỗng, có chi phí 25 nghìn đồng. Mỗi bó thiếu phát sinh 12 nghìn đồng. Mô hình chưa tính chi phí tổ chức lại lịch. Xem [quy ước P13](../../../pilots/refill/PROTOCOL.md).
- Trang 13 là phân tích độ nhạy sau thử nghiệm. Gọi A là trung bình chênh lệch của cơ sở và đảo chiều, B là chênh lệch khi dịch chuyển. Với tỷ trọng dịch chuyển w và phần còn lại chia đều, hiệu trung bình bằng (1 − w)A + wB. Điểm hòa w = A/(A − B) chỉ nằm trong khoảng mở từ 0 tới 1 khi A và B trái dấu. Giao diện làm tròn theo bước 1/300 nên có thể chỉ quan sát được hai giá trị sát hai phía của điểm hòa. Không diễn giải các mốc là tần suất thị trường.

Để tự kiểm tra điểm hòa của P04, so [trọng số 118/64/118](https://gaudenaq.github.io/retail-decision-lab/adaptive/?study=reserves&w=118,64,118) với [trọng số 117/66/117](https://gaudenaq.github.io/retail-decision-lab/adaptive/?study=reserves&w=117,66,117). Mỗi bộ có tổng bằng 300. Tỷ trọng **Dịch chuyển** lần lượt là 21,33% và 22%. Hiệu điểm trên toàn mẫu sẽ từ −3,24 lên +11,24 nghìn đồng. Hãy giải thích vì sao kết quả có thể đổi dấu dù từng quyết định không thay đổi. Nếu dùng thanh trượt, hãy kiểm tra lại hai phần còn lại có bằng nhau hay không.

## Nguồn và cách kiểm tra

Dùng [bảng điểm](../../../adaptive/observations.csv), [thống kê xác nhận](../../../adaptive/summary.json), [đối soát độc lập](../../../quality/crosscheck/verified.json), [báo cáo](../../../adaptive/REPORT.md) và [giao thức từng bài](../../../pilots/CONTRACT.md). Dùng đúng phiên bản kho chứa các nguồn này. Bộ kiểm tra bản trình chiếu dùng thư viện chuẩn Python và mã trong [quality/adaptive](../../../quality/adaptive/README.md). Từ thư mục gốc, chạy lệnh sau với Python 3.10 trở lên.

```powershell
python -B reports/adaptive/slides/verify.py
```

Bộ kiểm đối chiếu 8.700 điểm, kiểm định theo cặp và Holm, so sánh với kết quả kiểm tra chéo rồi đọc trực tiếp PowerPoint, ghi chú, trang nguồn trong từng bảng tính, nhãn và công thức chuỗi dữ liệu. Phần này không cần tải nhật ký quyết định. Để chấm lại từ nhật ký, dùng môi trường dự án, gói `adaptive-1500.zip` của bản tương ứng và [hướng dẫn đối soát](../../../quality/crosscheck/README.md).

```powershell
.venv/Scripts/python.exe -B -m quality.crosscheck --source adaptive-1500.zip --plan adaptive/pilot-plan.json --check-latest
```

## Dựng lại PowerPoint

Thiết kế kế thừa [Decision Studio](../../studio/Decision_Studio.pptx) và dùng [biểu trưng dự án](../../../docs/mark.svg). Môi trường dựng dùng Node.js 24, `@oai/artifact-tool` 2.8.268, `sharp` 0.35.6, `jszip` 3.10.1, Segoe UI và bộ công cụ Presentations. Các thư viện biên tập và công cụ kiểm bố cục không có trong kho. Người xem chỉ cần PowerPoint để đọc bản dựng sẵn.

Đặt `SKILL_DIR` trỏ tới thư mục Presentations chứa `container_tools` và `RUNTIME_PYTHON` trỏ tới Python của bộ dựng. Chọn thư mục tạm mà Node tìm được ba thư viện trên. Ví dụ dưới đây dùng tên lượt dựng chưa tồn tại là `review01`.

```powershell
$env:PYTHONUTF8 = "1"
$env:PYTHONDONTWRITEBYTECODE = "1"
$env:TMP_DIR = Join-Path $PWD ".cache/slides3"
New-Item -ItemType Directory -Force -Path $env:TMP_DIR | Out-Null
Copy-Item -LiteralPath reports/adaptive/slides/build.mjs -Destination $env:TMP_DIR
node --check .cache/slides3/build.mjs
node .cache/slides3/build.mjs review01
python -B reports/adaptive/slides/verify.py .cache/slides3/review01/output/Adaptive_Brief.pptx
```

Mỗi lượt tạo một thư mục riêng gồm bản dựng và `validation.json`. Không tự ghi đè bản bàn giao. Mã định danh nội bộ và dấu băm của gói có thể khác giữa các lần dựng.

## Kết quả kiểm tra trước bàn giao

Đã mở trong PowerPoint trên Windows, xuất và xem từng trang ở 1.280 × 720. Hai lần dựng cho ảnh và ghi chú trùng nhau trên cả 15 trang. Đã thử sửa trên bản sao, lưu và mở lại để kiểm vị trí tiêu đề chung, ô đầu và cuối của cả 8 bảng, kích thước biểu đồ trang 11 và một giá trị trong bảng Excel nhúng. Đã chạy lại hạt P04 dùng trong phần thực hành và đối chiếu mã SHA-256 với bảng điểm.

Khi sửa biểu đồ, dùng **Edit Data**, tính lại bảng và đợi cột cập nhật trước khi đóng Excel. Đóng ngay sau thao tác ghi có thể để lại số cũ trên biểu đồ dù bảng Excel đã thay đổi. Phần diễn giải không tự đổi theo số liệu. Chưa kiểm tra bằng phần mềm trình chiếu khác. Bộ kiểm xác nhận đích liên kết trong tệp, còn khả năng mở trang trực tuyến phụ thuộc phiên bản web và kết nối.
