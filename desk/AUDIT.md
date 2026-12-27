# Kiểm tra dữ liệu trên Bàn điều phối

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

[DeskAudit](../docs/desk/audit.js) chạy đồng bộ bằng JavaScript thuần. Khi đọc một bài tập, gọi bộ kiểm trước khi hiển thị. Sau khi người dùng chốt và nhận kết quả, kiểm lại cả hai phần. Lỗi dữ liệu phát sinh `Error` có thông báo ngắn bằng tiếng Việt. Bộ kiểm không đọc tệp kết quả, không gọi Python và không gửi dữ liệu.

## Giao diện

Biến `exercise` là kết quả của `view(data)` trong [dịch vụ](service.py). `outcomes` là phần tổng kết riêng của sáu phương án. Khi gọi API cục bộ, lấy các trường cùng tên trong phản hồi của một ca.

```js
const D = window.DeskAudit;
D.check(exercise);                        // true khi dữ liệu trước khi chốt hợp lệ
const details = D.compare(exercise, "candidate");
// Chỉ sau khi chốt và nhận kết quả của cùng ca
D.check(exercise, outcomes);
```

`compare(exercise, method)` kiểm bản hiển thị rồi trả một mảng theo mã khách tăng dần. Mỗi phần tử có `client`, `before`, `after`, `event` và `fee` tính bằng đồng. Hai dòng trước và sau là bản sao tách biệt, phía không có lịch nhận `null`. Mỗi dòng theo thứ tự `[khách, sản phẩm, vùng, kênh, nhân viên, phút, giá trị dự báo, tiền giữ chỗ]`. Chỉ số bắt đầu từ 0. Hai kênh tự động để trống nhân viên bằng `null`.

| Sự kiện | Ý nghĩa | Phí (đồng) |
|---|---|---:|
| `withdrawn` | Lịch cũ phải hủy do khách bị chặn | 0 |
| `added` | Khách mới được đưa vào lịch | 0 |
| `dropped` | Bỏ một khách vẫn còn quyền liên hệ | 600 |
| `changed` | Đổi sản phẩm hoặc kênh, kể cả khi đổi cả người | 200 |
| `moved` | Giữ đề xuất nhưng đổi người gọi | 50 |
| `kept` | Giữ cả đề xuất lẫn người | 0 |

## Các phép đối soát

- Chỉ nhận sơ đồ `rdl.rehearsal.1` cho 1.000 khách và tám nhân viên. Kiểm trường dữ liệu trước chốt, quỹ gốc 1.650.000 đồng, tỷ lệ quỹ sau thay đổi, ba hạn mức kênh, vùng và kỹ năng từng người.
- Dựng lại thứ tự vắng và rút đồng ý bằng SHA-256 trên chuỗi ASCII ngắn theo đúng hạt và nhóm biến động. Trường hợp tùy chỉnh lấy hợp các khách rút và khách bị loại thêm, giữ mỗi người một lần. Tỷ lệ rút tính trên toàn bộ dân số. Chỉ người có lịch cũ mới có thể tạo sự kiện `withdrawn`.
- Kiểm lịch cũ theo quỹ ban đầu và 60 phút mỗi người, kể cả nhân viên vừa nghỉ. Kiểm sáu lịch mới theo phút còn lại và tập khách được phép. Kiểm mỗi khách xuất hiện tối đa một lần, đúng vùng, kênh, kỹ năng, thời lượng, phù hợp khoản giữ chỗ và giá của cùng đề xuất ở các lịch. P04 chỉ được gọi để rà soát. Cộng lại phút, lượt, tiền giữ chỗ, giá trị ròng và phí thay đổi.
- Kiểm cận nguyên không thấp hơn điểm dự báo của bất kỳ lịch mới nào. Chọn đối chứng theo điểm dự báo, ưu tiên khi hòa lần lượt `protect`, `value`, `incremental`, `density`, `rebuild`. Chỉ khuyến nghị `candidate` khi điểm dự báo cao hơn hẳn. Cận này không áp lên lịch ban đầu hay điểm sau quyết toán.
- Nếu có kết quả, tính lại `realized = gross - spend - friction`. Thực chi nằm giữa tổng phí tối thiểu và tổng tiền giữ chỗ. Kiểm khoảng lợi ích gộp theo hệ số nhu cầu giả lập từ 0,3 đến 2, tỷ lệ chi trả và phần dư do làm tròn từng dòng. Khi so từng cặp lịch, các đề xuất chung nhận cùng kết quả dù người gọi khác nhau. Loại các dòng chung rồi kiểm chênh lệch hai tổng theo phần còn lại.

## Giới hạn

Bản hiển thị không có toàn bộ đề xuất, chỉ số đề xuất gốc, giá đối ngẫu, giá trị trước làm tròn và nhãn từng khách. Vì vậy bộ kiểm không chứng nhận cận tối ưu, không tái tính được chính xác từng khoản quyết toán và không phát hiện mọi sửa đổi giữ các tổng hợp lệ. Nó kiểm định dạng dấu dữ liệu, sự nhất quán dấu của những lịch trùng nhau và dấu của lịch rỗng. Muốn kiểm nguồn, dấu đầy đủ, công thức từng dòng và chứng nhận cận, dùng [kiểm tra Python từ sổ gốc](../quality/replan/README.md). Tệp mẫu tĩnh có kết quả tách riêng để tập ra quyết định. Người có quyền đọc thư mục vẫn có thể tự mở tệp đó.

## Chạy kiểm thử

Từ thư mục gốc với Node.js, chạy `node --test desk/test_audit.cjs`. Không cần cài gói npm.

[75 kiểm thử](test_audit.cjs) đã qua trên Node.js 24.11.1. Đã kiểm [12 cặp mẫu](../docs/desk/examples/) cho ba hạt, gồm 12 lịch ban đầu và 72 phương án sau thay đổi, trường hợp tùy chỉnh với quỹ bằng 0, hạt biên và bốn tỷ lệ rút đồng ý. Có thử sửa tổng tiền, thay nhân viên, chọn phương án theo kết quả đã mở và tráo danh sách chặn. Kiểm nhánh `window.DeskAudit` bằng ngữ cảnh JavaScript của Node tách khỏi CommonJS. Kết quả này chưa đánh giá phần bố cục và tương tác trong trình duyệt thật.
