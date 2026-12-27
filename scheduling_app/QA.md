# Kiểm thử ứng dụng lập lịch

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Môi trường kiểm tại thời điểm bàn giao là Windows, Python 3.10.7 trong môi trường dự án. Không chạy quá 1.000 khách. Lệnh CLI ghim tiến trình sinh đề vào một CPU logic và cấu hình một luồng tính toán. Không dùng dữ liệu sau thực hiện hoặc hạt xác nhận.

## Kết quả chạy

```powershell
$py = ".venv/Scripts/python.exe"
& $py -B -m pytest scheduling_app -q -p no:cacheprovider
& $py -B -S -m scheduling_app verify --input scheduling_app/examples/combined/result.json --bundle
& $py -B -S -m scheduling_app verify --input scheduling_app/examples/exchange/result.json --bundle
& $py -B -S -m scheduling_app verify --input scheduling_app/examples/open/result.json --bundle
```

37 kiểm thử qua, mã 0. Ba lần kiểm mẫu trả lần lượt 0, 0, 3. Mã 3 ở mẫu cuối là trạng thái dự kiến vì khoảng cận 141 đồng còn mở. Chạy từng mẫu với `--rebuild` trong môi trường dự án cũng cho cùng trạng thái. Dựng lại theo đúng thông số đã cho kết quả trùng cả hồ sơ JSON ở cả ba mẫu.

| Trường hợp | Hạt | Khách | Điểm | Khoảng hở | Mã | Giây thực | MiB quan sát |
|---|---:|---:|---:|---:|---:|---:|---:|
| Nhiều biến động | 13601 | 80 | 133.179 | 0 | 0 | 1,440 | 87,50 |
| Đổi một lấy hai | 13601 | 1.000 | 10.075.000 | 0 | 0 | 1,002 | 90,69 |
| Chỉ kiểm giá sau khi có v0 và v3 | 13603 | 1.000 | 1.400.954 | 141 | 3 | 4,904 | 110,50 |
| Cùng đề, cho phép tìm 5 giây | 13603 | 1.000 | 1.400.954 | 0 | 0 | 5,702 | 111,38 |
| Đổi một lấy hai, quỹ còn 99% | 13601 | 1.000 | 5.200.001 | 0 | 0 | 1,068 | 90,30 |
| Nhiều biến động, quỹ bằng 0 | 13601 | 80 | −9.000 | 0 | 0 | 0,687 | 84,57 |

Số đo minh họa một lượt mỗi cấu hình, từ lúc khởi động CLI đến khi hoàn tất ghi và đối chiếu tệp. Mỗi lượt khởi tạo tiến trình mới. Lấy giá trị đỉnh bộ nhớ làm việc lớn nhất của một tiến trình trong nhóm trình khởi chạy và Python con, thăm dò khoảng 50 mili giây. Không dùng riêng số của trình khởi chạy Windows vì bỏ sót Python con. Không cộng bộ nhớ của các tiến trình. Tải máy và môi trường phần mềm có thể thay đổi kết quả thời gian.

## Hồi quy cho mốc tìm dự phòng bằng 0

Trước khi sửa, cả bốn biến thể trong `test_zero_seconds_rejects_extra_search` đều lọt. Trên mẫu mở, thay bằng một chứng thư cây hợp lệ hoặc đổi giá người vắng mà không làm thay đổi cận, rồi tính lại dấu. Cả nhãn tắt tìm kiếm và hết thời gian đều không cho phép những thay đổi này khi mốc bằng 0. Bộ kiểm nay chỉ nhận kiểm giá nhanh thành công hoặc giữ đúng chứng thư giá v0 và không có đề xuất mới ở mốc đó.

Đã chạy lại `python -B -m pytest scheduling_app/test_app.py -q -p no:cacheprovider` với 41 phép thử, mã 0. Ba tệp kết quả gốc giữ nguyên. Tín hiệu v3 `complete` có thể bao gồm trường hợp đã chuyển sang sửa lịch sau khi chạm trần tài nguyên của một bước. Không suy ra thời lượng hoặc tối ưu từ nhãn này.

## Hồi quy cho v3 chạy chế độ bắt buộc

Trên mẫu nhiều biến động, thay hồ sơ của v3 bằng phương án rỗng bị phạt 9.000 đồng và ghi nhận hai bộ giải tiền nhiệm cùng gặp lỗi. Trước bản vá, bộ kiểm chấp nhận phương án dự phòng đó dù bước lập lịch yêu cầu đối chiếu v0 hoặc chứng minh đã khớp cận. Đã chặn trường hợp này, đối chiếu chế độ `guard`, căn cứ `compared` hoặc `optimal` của bước tiền nhiệm và yêu cầu điểm v3 từ mức v0 trở lên. Chạy lại toàn bộ `scheduling_app/test_app.py` có 42 phép thử qua, mã 0.

## Đối chiếu lịch và trang thực hành

Mẫu nhiều biến động có 4 mã bị chặn trên 80 mã, trong đó 3 mã phải loại khỏi lịch cũ. Mẫu còn cách cận có 60 mã bị chặn, trong đó 24 mã phải loại khỏi lịch cũ. Hai trường này mô tả phạm vi khác nhau. Đã dựng lại ba `report.md` bằng cùng hồ sơ số nguyên, giữ nguyên mọi tệp `result.json` và `summary.json`.

- `python -B -m pytest scheduling_app -q -p no:cacheprovider` qua 46 phép thử, gồm 4 phép thử dữ liệu trình duyệt.
- `python -B -S -m scheduling_app.web.build --check` đối chiếu cả ba mẫu với tệp phát hành và báo cáo đã sửa.
- `node --test scheduling_app/web/test_model.cjs scheduling_app/web/test_dom.cjs` qua 13 phép thử, trong đó kiểm riêng số mã bị chặn và số mã phải loại khỏi lịch cũ.
- `python -B -m scheduling_app.web.check_live` đối chiếu 11 lần chạy mới ở hai quy mô. Phạm vi và giới hạn của kiểm tra phía trình duyệt ghi trong [trang thực hành](web/README.md).

## Phạm vi đánh giá

- [Bộ kiểm thử](test_app.py) bao gồm cả bảy kịch bản, miền hạt, giới hạn quỹ và kênh, điểm âm, đối chiếu công thức có đáp án, bất biến dữ liệu, sửa chứng thư rồi tính lại dấu, trường sai kiểu, thiếu dữ liệu và lỗi tệp. Lần chạy bị ngắt ở bước phụ dùng lỗi mô phỏng để thử đường dự phòng, đã xác minh mã 7 và tính hợp lệ của hồ sơ sau ngắt.
- Thử trong thư mục trống chỉ chứa mô-đun kiểm cần thiết cùng các mẫu, chuyển tệp văn bản sang CRLF, xóa PYTHONPATH kế thừa, chạy Python với `-S`. Không có bộ sinh hay thư viện số trong đường nhập của phép kiểm này. Ba hồ sơ vẫn được xác minh. Sửa riêng trường `context.staff` trong từng bản sao tóm tắt đều bị `--bundle` từ chối, mã 4.
- Các trạng thái tính toán và tín hiệu thời gian có phạm vi khác nhau. Lịch và cận được kiểm bằng phép tính số nguyên. Dấu dữ liệu, nhãn bộ giải và đồng hồ không phải xác nhận độc lập về lịch sử chạy. Dùng `--rebuild` nếu cần đối chiếu với nguồn sinh. Chưa thử triển khai dịch vụ nhiều yêu cầu đồng thời hoặc vận hành với dữ liệu thật.
