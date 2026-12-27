# P13 · Bàn xem tiếp quỹ ATM

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Mở [trang tiếp quỹ](../docs/refill/index.html) bằng trình duyệt có JavaScript. Giữ nguyên cấu trúc thư mục. Tệp hoạt động theo cùng cách với trang tĩnh. Nút thương hiệu trỏ về `docs/index.html`. Không dùng máy chủ dữ liệu, tài khoản hoặc thư viện trực tuyến.

## Ba lượt diễn tập

1. **Mạng đạt, máy hụt.** Bấm **Ví dụ máy 65**. Kỳ 1 có cầu giảm rồi bật tăng. Lịch A phục vụ 11.453 / 11.683 bó, đạt 98,031% toàn mạng. Khách tại máy 65 rút được 57 / 77 bó, chỉ đạt 74,026%. Chọn ngày 9 để thấy mức đích 33 nhưng chỉ nạp thêm 29 do còn 4 bó. Ngày 12 thiếu 13 bó, ngày 13 thiếu 7 bó. Lọc các máy dưới 90%. Đổi sang B và xem cùng ngày. Riêng kỳ này A trả cho khách ít hơn B 5 bó và tốn thêm 2.959 nghìn đồng chi phí chính, dù A đạt 98% ở nhiều kỳ bật tăng hơn B trên cả mẫu.
2. **Chưa biết tuần tới.** Giữ kỳ 1, lịch A. So **Giảm kéo dài** với **Giảm rồi bật tăng**. Kiểm bảng mốc chốt ngày 7. Cả hai đều chốt 170 chuyến trong ba ngày. Sang ngày 10, số chuyến lần lượt là 6 và 284. Lịch có thể thích ứng sau khi quan sát. Không đưa lượng thiếu ẩn, đường cầu hay cận hậu nghiệm vào lúc quyết định.
3. **Phân biệt hai kiểu thất bại.** Giữ **Giảm rồi bật tăng**, lịch A và cặp gợi ý đầu. Ở kỳ 23, sau khi cố định bốn ngày đầu, cần ít nhất 617 chuyến cả kỳ dù biết trước tương lai, vượt trần 604. Sang kỳ 5, đầu ngày 10 vẫn còn cách đạt nếu biết hết cầu. Thực tế thiếu 348 bó so với tối đa 234 bó được phép hụt. Hai trường hợp đòi hỏi đánh giá khác nhau về phần lịch đã khóa.

Đổi **So sánh** sang **Tự chọn** để ghép hai trong 23 lịch. Ba cặp gợi ý lần lượt xét cả hai điều chỉnh, định giá tồn khi bước sang ngày 4 và lập một lịch ngày 7 cân cả hai hướng cầu sau tuần thấp. Lọc máy không làm thay đổi tổng mạng hay phạm vi CSV. Phím mũi tên trên lưới di chuyển giữa các ô, Enter chọn máy. Trên biểu đồ, dùng trái, phải, Home, End, danh sách ngày hoặc nút chuyển sang ngày hụt kế tiếp. Vạch dọc đứt đoạn là các mốc chốt ngày 4, 7 và 10.

Bảng 32 kỳ dùng chung một mẫu theo ba đường cầu, với bốn kỳ đầu để hiệu chỉnh. Không lịch nào đạt ngưỡng diễn tập 29/32 đồng thời ở cả ba đường. Xem [bài nghiên cứu](../research/contingent_refill/README.md), [đối chiếu độc lập](../quality/contingent_review/README.md) và [giao ước dữ liệu](CONTRACT.md).

## Tái tạo và kiểm

Dùng Python trong môi trường dự án tại gốc kho cùng Node hiện đại. Trên Windows có thể thay `python` bằng `.venv/Scripts/python.exe`.

```powershell
python -B -X utf8 -m atm_view.build --write
python -B -X utf8 -m atm_view.build --check
python -B -X utf8 -m atm_view.build --paths
python -B -X utf8 -m pytest -p no:cacheprovider -q atm_view
$env:ATM_VIEW_DIR = "docs/refill/data"
node --test --test-concurrency=1 atm_view/test_data.cjs atm_view/test_model.cjs atm_view/test_client.cjs
```

- `--write` chỉ tạo 33 tệp dữ liệu nếu `docs/refill/data` chưa có hoặc rỗng. Nếu đã có, lệnh chuyển sang đối chiếu và dừng khi sai. `--check` tính lại từ nguồn, đối chiếu từng tệp (cho phép CRLF), thứ tự tài nguyên, liên kết trong trang, mã phiên bản và số tệp. Không ghi đè dữ liệu hỏng. Muốn thử một bản mới riêng dùng `python -B -X utf8 -m atm_view.data --out <thư-mục-mới>`.
- `--paths` xuất bảng đường dẫn phục vụ đến tệp dưới `docs`. Máy chủ cục bộ có thể nhập `atm_view.build.asset(path)` trả về `Path` hoặc `None`. Dùng đường dẫn URL bắt đầu bằng dấu gạch chéo, không gồm truy vấn. Danh sách gồm 37 tệp và bí danh `/refill/`. Nếu cần hỗ trợ `/refill` hãy chuyển hướng đến `/refill/` để các liên kết tương đối trỏ đúng. Danh sách không mở cả thư mục. Không cần nạp NumPy hay hồ sơ thí nghiệm khi nhập hàm này.
- Bộ đọc nạp một kỳ mỗi lần. Chỉ nhận phản hồi từ thẻ script đang chờ, xóa kết quả cũ trong lúc đổi kỳ, dựng lại các sổ và so tổng trước khi hiển thị. Không có cơ chế chống người có thể thay cả bộ tệp. Chỉ mở bản sao có nguồn gốc tin cậy.
- CSV dùng UTF-8 có BOM và dấu phẩy. Sổ ngày gồm 14 × 2 dòng của máy đang chọn. Sổ mạng gồm 180 × 2 dòng. Mỗi dòng ghi kỳ, đường cầu, lịch A/B, mã phương pháp, máy, đơn vị và thông báo mô phỏng.
- Trên Python 3.10.7 và Node 24.11.1, bộ kiểm gồm 17 ca Python và 13 ca Node. Đã kiểm tương tác bằng DOM mô phỏng, tải dữ liệu thật trong Node, các tệp trễ hoặc sai, CSV, bàn phím, 173.880 dòng ngày máy kỳ đầu và 2.208 sổ toàn mạng. Cần kiểm trực tiếp bố cục, bàn phím, tải xuống và chế độ mở tệp trong trình duyệt đích trước khi bàn giao giao diện.
