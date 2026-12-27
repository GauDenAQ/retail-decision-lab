# P01 · Giá trị dự báo và khoảng cận của lịch liên hệ

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Mở [index.html](index.html) trực tiếp trong trình duyệt hoặc dùng [bản Pages](../docs/scale/index.html). Trang mở ở **10 triệu hồ sơ**, một ca đo tải đã kiểm. Mỗi hồ sơ nhận tối đa một đề xuất cho kỳ 30 ngày. Có 50 mã sản phẩm thuộc sáu nhóm, hạn mức cho ba kênh và trần quỹ từng khối. Điểm phản ánh giá trị dự báo đã trừ chi phí. Chưa đo phản hồi sau liên hệ hay lợi nhuận phát sinh.

## Hai tỷ lệ trả lời hai câu hỏi

| Chỉ tiêu | Lịch gốc v0 | Lịch hai lượt | Cách đọc |
|---|---:|---:|---|
| Giá trị lịch khả thi L | 17.162.716.787 đ | 17.163.621.813 đ | Tăng 905.026 đ, tức **+0,0052732%** so với L gốc |
| Cận trên U | 17.163.706.306 đ | 17.163.680.390 đ | Giảm 25.916 đ nhờ cận chặt hơn |
| Khoảng G = U − L | 989.519 đ | 58.577 đ | Hẹp đi 930.942 đ, tức **94,0803%** của G gốc |

Chênh lệch 930.942 = 905.026 + 25.916. Chỉ số hạng đầu đóng góp vào giá trị dự báo của lịch. Số thứ hai đến từ thay đổi cách chặn giá trị tối ưu. Khi còn khoảng 58.577 đồng, chưa có chứng minh tối ưu tuyệt đối.

Các cận dưới làm tròn xuống và cận trên làm tròn lên đến đồng. Để kiểm ảnh hưởng làm tròn, gọi T₀, Tₚ là tổng số đơn vị nhỏ nhất ghi được cho hai lịch, mỗi đơn vị bằng 10⁻⁶ đồng. Với c₀ và cₚ lượt được chọn, tỷ lệ tăng trước khi làm tròn từng lượt thuộc đoạn từ Tₚ/(T₀+c₀) − 1 đến (Tₚ+cₚ)/T₀ − 1. Ca trên cho **0,005273195% đến 0,005273228%**, đã làm tròn ra ngoài đến 10⁻⁹ điểm phần trăm. Đây chỉ là bất định do lượng tử hóa. Lỗi mô hình chưa được đo. Tỷ lệ tính từ L nguyên đồng có thể nằm ngoài đoạn này do còn một lần lấy phần nguyên sau khi cộng. Tổng T của ca lớn vượt giới hạn số nguyên chính xác của JavaScript `Number`. Trang truyền chuỗi chữ số và chia bằng `BigInt`.

## Tự kiểm trong vài phút

1. Ở bảng **So sánh các quy mô**, chọn **Ca 18**. Cận trên tăng 747 đồng. Giá trị lịch tăng 10.418 đồng nên khoảng vẫn giảm từ 10.771 xuống 1.100 đồng. Dùng cận hợp lệ tốt nhất sau dự phòng còn 353 đồng. Phép kiểm đã đăng ký dùng 1.100.
2. Chọn **Ca 24**. Lịch mới chỉ tăng 2.095 đồng, tương đương 0,0012188%, dù khoảng thu hẹp 90,4927%. Tỷ lệ có mẫu số nhỏ dễ gây hiểu nhầm khi đứng riêng.
3. Trở lại **10.000.000**, kéo thanh **Chọn khối** hoặc dùng phím mũi tên. Đồ thị cộng dồn chênh lệch hai khoảng cận. Đóng góp của khối b bằng thay đổi của G₀ − G₁ từ cuối khối b−1 đến cuối khối b. Có 378 bước âm trong 1.000 bước. **Bước nhỏ nhất** tới khối 990, **Bước lớn nhất** tới khối 757. Ở **Khối cuối**, tổng đóng góp khớp 930.942 đồng. Các số hạng có dấu phụ thuộc thứ tự và phân bổ liên khối, không dùng làm hiệu quả kinh tế từng khối.
4. So P, bài áp trần cuối mỗi khối, và F, bài chỉ áp trần cuối kỳ. Khi đã qua t hồ sơ, trần P gồm phần nguyên 6%, 15%, 22% của t cho gọi, SMS, ứng dụng và 2.500t đồng. Chỉ kiểm tại ranh giới khối. Lịch `free` ở 10 triệu vượt trần tại 392/1.000 mốc, nhiều nhất 6.624.350 đồng. Chỉ F được giữ lịch này. Bảng sau dự phòng chọn cận trên nhỏ nhất hợp lệ và cận dưới lớn nhất khả thi cho từng bài. Cận `nested` chỉ dùng cho P.
5. Dưới **Chi phí đo**, mở bảng toàn bộ ca và chọn vị trí để xem lịch. Thời gian 2.992,330 giây của ca 10 triệu gồm lần lập, kiểm, đo v0 riêng và soát cuối có phát lại. CPU cộng các lần ghi nhận, RAM là đỉnh tiến trình ghi được, đĩa tính byte logic của ca và tệp tạm v0. Một MiB bằng 1.048.576 byte. Hạn ca không gồm khởi tạo lệnh, duyệt thủ công hay lần kiểm bổ sung ngoài sổ.
6. Ở **Xác nhận**, thử chuyển thanh giả định từ 20 xuống 19. Xác suất đuôi một phía đổi từ khoảng 0,04936857 lên 0,10024421. Thanh chỉ minh họa quy tắc. Kết quả đo được giữ nguyên.

## Phạm vi kết luận

| Hồ sơ mỗi ca | Ca đạt | Trung bình tăng L | Trung bình thu hẹp G | Vai trò |
|---:|---:|---:|---:|---|
| 100.000 | 30/30 | +0,0036371% | 93,5088% | Mẫu kiểm định |
| 1.000.000 | 3/3 | +0,0049978% | 95,1126% | Kiểm tải dùng lại ba vị trí đầu |
| 10.000.000 | 1/1 | +0,0052732% | 94,0803% | Kiểm tải dùng lại vị trí đầu |

Trung bình trên đây là trung bình số học của tỷ lệ từng ca, trọng số bằng nhau. Bốn lượt đo tải dùng lại vị trí đã rút, không bổ sung quan sát độc lập. Trong hộp **Nguồn bằng chứng**, **Diễn tập phát triển** giữ chín ví dụ riêng ở cỡ 1.000, 20.000 và 50.000, cùng ba hạt 17, 42, 59. Chúng không tham gia kiểm định.

[Giao thức đăng ký](../research/scale_trial/PROTOCOL.md) dùng G₀ = U_v0 − L_v0 và G₁ = U_nested − L_pooled **trước dự phòng**. Đạt nếu đồng thời G₀ > 0, 5G₁ ≤ 4G₀ và L_pooled ≥ L_v0. Các phép so sánh dùng đồng nguyên. G₀ = 0 tính trượt. Cần đủ 30 ca 100.000 hợp lệ, ít nhất 20 ca đạt và xác suất đuôi siêu bội không quá 5%. Tính đuôi bằng số nguyên lớn tại biên một nửa số hạt đạt, giả định rút đều 30 hạt phân biệt, không hoàn lại, từ 2⁶² hạt. Kết quả 30/30 vượt ngưỡng. Các tỷ lệ tăng giá trị và thu hẹp khoảng chỉ dùng mô tả.

## Nguồn công khai và đồng bộ

[build.py](build.py) kiểm lại chuỗi sự kiện và chốt số đo trong [10m-status.json](../reports/scale_study/10m-status.json), cùng [rehearsal.json](../research/scale_trial/rehearsal.json) cho chế độ diễn tập. [approved.py](approved.py) đối chiếu lần lượt với [kiểm độc lập](../reports/scale_study/10m-independent.json), [báo cáo đóng gói](../reports/scale_study/scale-10m.json), [34 ca chi tiết](../quality/scale_claims/extended_cases.csv) và [bảng tổng hợp](../quality/scale_claims/extended_claims.json). Các đầu vào đều có dấu SHA-256 theo UTF-8, chuẩn hóa CRLF thành LF. Dấu kiểm đúng bản nguồn đã duyệt, không chứng minh thẩm quyền phê duyệt.

Từ thư mục gốc, dùng Python 3.10 trở lên và Node.js 20 trở lên. Không cần gói bên ngoài, mạng, bộ giải hay sổ riêng.

```powershell
python -B -S -X utf8 -m scale_view.build --check
python -B -S -X utf8 -m scale_view.publish --check
python -B -S -X utf8 -m unittest scale_view.test_build scale_view.test_publish -v
node --test scale_view/test_view.cjs
```

Hai lệnh đầu chỉ đọc khi có `--check`, trả 0 nếu khớp và 1 khi phát hiện dữ liệu thiếu, cũ hoặc sai. Bỏ `--check` ở lệnh đầu để dựng lại [cases.js](cases.js) từ đúng các dấu công khai. Bỏ `--check` ở lệnh thứ hai để đồng bộ sang [docs/scale](../docs/scale/). Tên lệnh `publish` chỉ việc sao chép **cục bộ**. Nếu `cases.js` nguồn cũ, phải dựng lại trước. Tệp lạ trong đích chặn đồng bộ. Không sửa tay bản sao. Bộ lệnh không tự tải hoặc đẩy nội dung.

Giữ cùng thư mục năm tệp `index.html`, `app.css`, `app.js`, `model.js` và `cases.js` để xem ngoại tuyến. Bản Pages thêm liên kết `../` về cổng dự án. Bản nguồn không cần thư mục cha. Cả hai đều dùng tài nguyên tương đối và không lưu câu trả lời.

## Giới hạn kiểm

Trình dựng đọc các báo cáo đã kiểm và chỉ chuyển trường cần thiết sang trình duyệt. Dữ liệu chính dùng vị trí từ 1, không chuyển hạt xác nhận. Trình duyệt kiểm cấu trúc và tính lại số học trên bản rút gọn. Dấu tệp được kiểm bằng lệnh Python và kiểm thử Node. Không có cơ chế xác thực độc lập nếu người khác cùng thay mã và dữ liệu khi phân phối. Muốn kiểm đến từng lựa chọn cần sổ và bộ kiểm nguyên gốc. Bộ thử Node dùng DOM mô phỏng để kiểm luồng điều khiển và tài nguyên ngoại tuyến. Bố cục trên trình duyệt cần được kiểm riêng.
