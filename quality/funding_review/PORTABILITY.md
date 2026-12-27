# P03 trên hai nền tảng

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Các bước dưới đây chỉ dùng bảng phát triển 4501–4530 đã công bố. Giữ nguyên toàn bộ mã, tệp kết quả và bộ kiểm [nghiên cứu](../../research/funding_stress/verified/README.md). Đây là kiểm hậu nghiệm tính tương đương khi chấm lại các lịch đã công bố. Không lấy thêm hạt, chọn lại mô hình hay thay giá theo số liệu mới.

## Nguồn gốc khác biệt

Khi gọi `verified.api.check_all()`, đường chuẩn dừng ở `menu.batch.measure` với `Different profile`. [Phép dò](portability.py) tại phiên bản `83fb769` so hai bộ dựng hồ sơ trên cùng máy trước, sau đó so từng khối với [dấu Windows](windows_blocks.json). Đầu ra của job Ubuntu x64 161084150694, Python 3.10.22, NumPy 2.2.6 được đối chiếu với Windows Python 3.10.7. 29 bộ khớp chính xác. Bộ 4525 có đúng một phần tử khác trong các mảng tạo chữ ký, tại vị trí 632 tính từ 0, mã giả lập 3225.

| Đại lượng | Windows | Ubuntu |
|---|---|---|
| Hoạt động đầu vào | `0x1.7f4b198e9efebp-1` | `0x1.7f4b198e9efeap-1` |
| Xác suất gốc p₀ | `0x1.325c173424fbep-1` | `0x1.325c173424fbdp-1` |
| Dấu đầu vào | `30564753dd79e0e619668d909d957b8af900a0a8110cdea184ef44b7b0d15bd4` | `13e460eeae946dcc4c37344fe9e8c6630f59317d6faec27af29920f102191254` |

Độ lệch của cả hai số là 2⁻⁵³ ≈ 1,110223 × 10⁻¹⁶, đúng một bước số thực nhị phân 64 bit tại đây. Công thức p₀ = 0,26 + 0,4 × hoạt động + 0,13 × mức sử dụng số áp dụng cho hồ sơ này. Đại lượng hoạt động ở cả hai phía đều lớn hơn 0,5 và chưa vượt 0,82. Nhóm, phân nhánh xác suất, độ co giãn, mã, kỳ hạn và mọi số tiền nguyên đều giữ nguyên. Đã xác định sai khác tại đầu ra biến hoạt động sinh trong `make_world`. Chưa quy sai khác cho một hàm thư viện, bộ lệnh hay hệ điều hành cụ thể.

## Điều kiện để báo tương đương

1. Xác minh SHA-256 của mã và các sổ gốc bằng cả `files()` và `pinned()`. Kiểm đồng nhất kiểu trước khi đối chiếu. Hai bộ dựng tại chỗ phải tạo cùng dấu.
2. Nếu mọi dấu khớp, bắt buộc chạy nguyên `verified.api.check_all()`. Nếu gặp dấu khác, chỉ Linux với đúng cặp dấu trên, đúng hồ sơ và đúng hai số thực đã biết mới được xét. Dựng lại dấu Windows bằng thay duy nhất p₀ trên bản sao. Dựng lại lần hai từ biến hoạt động. Hai kết quả phải trùng dấu gốc từng bit. Không có quy tắc chung bỏ qua một bước số thực.
3. Khi có khác biệt, API gốc phải từ chối cả bảng và hồ sơ tương ứng với đúng lý do `Different profile`. Không biến lỗi khác thành thành công. Với 29 bộ còn lại, gọi lại cùng đường kiểm nội bộ trên bản đã khóa. Với bộ khác, dùng bản sao nhất thời gắn đúng dấu tại chỗ, giữ nguyên số liệu thô, đích, đơn giá, quyết định, giá đối ngẫu và số liệu đã lưu. Đo lại bằng `measure`, yêu cầu mọi trường menu khớp chính xác. Tính lại sổ dày theo ngày bằng `_rebuild`, giữ các ngưỡng của RDL141. Tính lại toàn bộ bảng ghép cặp.

4. Trên cả hai đường, [bộ kiểm độc lập](replay.py) tính lại 750 dòng theo năm tình huống, chứng nhận 36.091.140 lịch khả thi trên lưới 20, kiểm cận lưới mở rộng, kiểm 120 dòng bù vốn, ngưỡng hòa vốn, các ngày thiếu và đối chiếu báo cáo. Mọi dung sai giữ nguyên [như kiểm ban đầu](README.md). Mỗi bộ còn phải khớp [dấu quyết định](windows_actions.json) từng bit với Windows. Dấu bao gồm thứ tự các mã hợp lệ, đề nghị theo nhóm và kỳ hạn, mặt nạ tái tục tự nhiên và tái tục sau ưu đãi của từng khách trong 256 đường. Dùng hai mức tương quan cho lưới cố định, chỉ mức cơ sở cho lưới mở rộng đúng phạm vi gốc.

`native_check_all` cho biết API gốc có chạy trọn bảng được hay không. Khi giá trị này là `false`, kết quả đối chiếu chéo không thay đổi trạng thái từ chối của API gốc. Không cấp lại dấu cho sổ lịch sử. Mọi trường hợp ngoài danh sách phải dừng để điều tra.

## Kiểm lại

```text
python -B -X utf8 -m quality.funding_review.portability probe
python -B -X utf8 -m quality.funding_review.equivalence
python -B -X utf8 -m pytest -q -p no:cacheprovider quality/funding_review research/funding_stress
```

Lệnh đầu chỉ chẩn đoán. Mỗi dòng bắt đầu bằng `RDL186:` và ghi dấu, đoạn có khác biệt hoặc kết quả đo lại menu. Phần so khối dùng 16 ký tự hex đầu để định vị nhanh trong hai cột số thực, mỗi khối 32 hàng. Kiểm chính dùng đủ SHA-256 của toàn bộ hồ sơ. Lệnh thứ hai phải thoát 0, có `drifts` liệt kê mọi hồ sơ khác và kết quả đọc lại. Nếu thiếu chứng cứ, lệnh dừng. Lệnh thứ ba có kiểm âm cho sai môi trường, sai hạt, đổi số thực khác, sửa nhóm, lệch một đơn vị tiền, sửa điểm, đổi quyết định và nhận lý do từ chối khác.

Trên Windows, kiểm gốc chạy hết, cả 113 kiểm thử qua. Đây là hậu kiểm trên mẫu phát triển đã biết. Việc đối chiếu hai hệ không biến mẫu này thành phép thử xác nhận hoặc bằng chứng tác động thực tế.
