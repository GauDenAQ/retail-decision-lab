# Kiểm tra bộ điều phối năm thử nghiệm

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

[Trình điều phối](../../workbench/pilots.py) được thử với năm chính sách thay thế tất định. Mỗi chính sách dùng 100 hạt tự dựng, mỗi hạt có ba kịch bản. Kết quả hợp lệ gồm 8.700 dòng điểm, 1.500 bản ghi và 3.000 thành viên ZIP. Mọi tệp kế hoạch, khóa mã, kết quả và kho ZIP dùng trong phép thử được dựng trong thư mục tạm. Hai kế hoạch cũ cũng là dữ liệu giả. Không truy cập hạt xác nhận, không sửa khóa hay bộ kết quả của dự án.

Từ thư mục gốc chạy lệnh sau.

```powershell
.venv/Scripts/python.exe -B -m pytest quality/conductor -q -p no:cacheprovider
```

## Đã kiểm gì

- [Khôi phục và khóa mã](test_resume.py) kiểm hạt trùng, hạt trùng từng vòng trước, thiếu hạt, đổi thứ tự, đổi phiên bản, thay mã giữa chừng và tranh chấp ghi. Thử ngắt giữa ba tình huống, lỗi ngay trước khi ghi tệp mô tả, chấm lại và dùng lại bản ghi đã kiểm. Thay điểm hoặc quyết định rồi tính lại hai mã băm vẫn phải bị phát hiện khi giải lại.
- [Từng bản ghi và cụm](test_capsule.py) kiểm khóa, kiểu số, sai số vi phạm, hết giờ, thời gian UTC, tệp nén quá giới hạn, khóa JSON trùng và việc trình kiểm tự sửa quyết định. Nhóm dời ca dùng chung ngày mô phỏng. Nhóm tiếp quỹ dùng chung lịch ban đầu, cho phép phản ứng khác nhau về sau. Ba nhóm còn lại chốt trước quyết định.
- [Đóng gói và tái kiểm](test_release.py) kiểm chỉ mục, phiên bản, mã nguồn, tình trạng dừng, sai hạt, đổi kịch bản, thành viên ZIP bị thiếu, thêm, trùng, thay dạng nén hay sửa nội dung sau khi cập nhật mã băm tổng. Ca đối chứng tốt được kiểm cả ở chế độ chỉ xem bảng và chế độ chấm lại từ ZIP.

## Các lỗi đã tái hiện

Vòng đầu, ca hợp lệ qua và 9 phép thử ngăn sai lệch thất bại. Có thể đóng gói bộ nguồn ghi phiên bản khác nhau, bỏ qua chỉ mục bị đảo, sửa thời gian kiểm hoặc công bố một tệp kế hoạch đã thay đổi sau khi nạp. Chế độ chỉ xem bảng bỏ qua một số trường nhận dạng bị xóa. Thay mã nguồn trong khi chấm lại chưa bị phát hiện khi kết thúc.

Sau vòng sửa đầu, cả 10 phép thử đều qua. Khi mở rộng, kiểm tra còn bỏ lọt phiên bản SciPy khai trên báo cáo khác hồ sơ ZIP, quy mô âm và đơn vị trống. Sau khi bổ sung kiểm phiên bản trong mỗi bản ghi và rà mô tả theo nhóm, 85 phép thử qua. Hai phép thử tiếp theo phát hiện việc khởi động lại từ đợt đã xác minh có thể ghi đè chỉ mục cũ bằng số đo hoặc phiên bản đã sửa.

## Kết quả trên bản đã sửa

**92/92 phép thử đạt**, mã thoát 0. Chạy một luồng trong môi trường dự án, thời gian quan sát 16,38 giây. Mã SHA-256 của `workbench/pilots.py` sau khi chuẩn hóa kết dòng LF là `b5a328a38583e7ef1e7aae9c3112ca5e5786340822ad9c6d6a09edd0879a224c`, trùng nhau trước và sau khi chạy. Ruff không báo lỗi trong `quality/conductor`.

Đã kiểm lại việc giữ nguyên chỉ mục hoàn tất và từ chối thay thời gian, phiên bản khi chạy lại. Nếu đổi tệp kế hoạch trước khi nạp, kiểm cam kết phải chặn. Nếu đổi tệp sau khi đã nạp, gói xuất vẫn phải dùng đúng nội dung đã xác minh hoặc dừng trước khi hoàn tất.

## Giới hạn

Đây là kiểm thử nội bộ bộ điều phối. [Dữ liệu thử](conftest.py) cố ý dùng bộ kiểm đơn giản chỉ xét miền giá trị để xác định bước giải lại có phát hiện quyết định khả thi bị tráo hay không. Khi dựng kho mẫu số lượng lớn, phép ghi giả bỏ đồng bộ đĩa ở các mốc tiến độ và dùng giá trị bộ nhớ giả. Các ca phục hồi nhỏ chạy đường ghi thật. Đã mô phỏng lỗi đọc ghi và ngắt bằng ngoại lệ, chưa thử mất điện hoặc hết dung lượng trên máy thật.

Chế độ chỉ xem bảng kiểm cấu trúc, ghép hạt và thống kê. Kèm ZIP mới có thể đối chiếu bản ghi. Thêm `--resolve` để chạy lại từng chính sách. Không chế độ nào chứng minh thời gian thực nếu cả số đo và toàn bộ nguồn đối chiếu cùng bị thay đổi. Kết quả này không thay thế việc nghiệm thu năm mô hình hoặc bộ kết quả xác nhận thật.
