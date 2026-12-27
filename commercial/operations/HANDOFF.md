# RDL-48 · Trưởng vận hành · bàn giao kiểm nhận ngoại tuyến

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

- Mốc thiết kế. Mục đích là kiểm độ sẵn sàng và đưa ra câu hỏi nghiệp vụ trước một thử nghiệm. Chỉ dùng dữ liệu do P09 sinh trong tiến trình, không tiếp nhận đường dẫn, tệp, URL hay luồng dữ liệu ngoài. Đối chiếu một chế độ không nghỉ theo Studio và một ca xuyên ngày có nghỉ. Chưa có khách hàng hoặc nghiệm thu độc lập.
- Mốc kiểm lô. Đã dựng lô sạch, lô lỗi chồng lấn, lô thiếu công suất. Hai lỗi trong mã diễn tập mới đã được xử lý. Lô thiếu công suất nay giữ nguyên 34 vị trí đầu từ lịch chuẩn của 68 người, vì bộ lập lịch cũ chỉ nhận cấu hình chuẩn. Kiểm toán nay ghi đủ trường cả khi không có tồn. Không thay đổi mã Studio.
- Mốc kiểm thuật toán. 360 tổ hợp đã được chạy tuần tự. Mỗi tổ hợp gồm một hạt phát triển, một luồng, một chế độ lịch và một loại lô. Có 120 lô qua cổng và 240 lô bị chặn như thiết kế. Trong 60 lô sạch chế độ studio, cả 4 phương pháp khớp hành động và chỉ tiêu đối chiếu. Chưa phát hiện lỗi P09 trong phạm vi đã thử.
- Mốc kiểm nguồn. Cổng tự sinh lại lô chuẩn từ cấu hình cho phép. Đã thử đưa hai bản sao của cùng một bảng làm dữ liệu và chuẩn đối chiếu, đổi sang lô đúng định dạng nhưng khác hạt, đổi cách ghi mốc thời gian, thêm trường lạ, lặp tham số và cung cấp dữ liệu qua đầu vào chuẩn. Không có đường nạp lô ngoài từ CLI, không in lại chuỗi lạ.

## Kiểm từ gốc kho

~~~powershell
.\.venv\Scripts\python.exe -B -m pytest commercial/operations -q -p no:cacheprovider
.\.venv\Scripts\python.exe -B -m commercial.operations.cli check --fixture clean
.\.venv\Scripts\python.exe -B -m commercial.operations.cli compare --fixture dirty
.\.venv\Scripts\python.exe -B -m commercial.operations.cli compare --fixture overload
.\.venv\Scripts\python.exe -B -m commercial.operations.cli compare --calendar night --scenario shift --seed 3401
.\.venv\Scripts\python.exe -B -m commercial.operations.cli compare --calendar studio --scenario shift --seed 3401
.\.venv\Scripts\python.exe -B -m commercial.operations.cli report
.\.venv\Scripts\python.exe -B -m commercial.operations.cli verify
.\.venv\Scripts\python.exe -B -m commercial.operations.cli suite
~~~

Bản đầu có 38 ca tự kiểm đạt, mã 0. Các lệnh CLI theo thứ tự trên có mã 0, 1, 1, 0, 0, 0, 0, 0. Mã 1 chủ ý chặn lô. Mã 2 khi yêu cầu sai và 3 khi sai đối soát cũng đã được kiểm trong bộ thử. Không có mã tự bỏ qua lỗi. Chạy bằng môi trường có sẵn trên Windows, mỗi nhóm tính toán một luồng. Lượt đo toàn ma trận ban đầu mất khoảng 45 giây và cực đại 73.551.872 byte bộ nhớ thường trú của tiến trình. Số đo này có trước khi bổ sung kiểm từng hành động, không dùng làm cam kết hiệu năng.

Đối chiếu [báo cáo](REPORT.md) bằng `verify` và [ma trận](CHECKS.json) bằng `suite`. SHA-256 báo cáo chuẩn hóa LF là `53fce8c5da8dc37450fc98c02a084ec3ab38d0594684364d6fc437f80d30f81d`. Dấu của 360 phản hồi gộp là `b3a58ec96b7314e2e7b034f878088e0f2a9f198e16151487174930fc11c3a374`.

## RDL-48b · Sửa sau kiểm chéo

Đã tái hiện 6 lỗi trong 9 ca chèn sai lệch lịch đêm, mã thoát 1 trước sửa. Bản mới cô lập đầu vào trước mỗi chính sách, so nội dung sau điều phối và chấm, kiểm chặt kiểu và cấu trúc sổ, kiểm lại các cơ hội nhận việc, thứ tự ưu tiên và từng hành động. Cả 6 biến thể sửa hạn, xóa hành động, dời phút, đổi hết thành tồn, dùng chính sách khác và đổi số lượt thành boolean đều trả STOP, mã 3, không có điểm. Bổ sung 26 [ca tự kiểm](test_operations_integrity.py) gồm cả xóa đồng thời hai nguồn chứng cứ và sửa dữ liệu khi chấm.

~~~powershell
.\.venv\Scripts\python.exe -B -m pytest quality/operations/test_operations_faults.py -p no:cacheprovider -q -k corrupted_night --tb=no
.\.venv\Scripts\python.exe -B -m pytest commercial/operations -q -p no:cacheprovider --tb=short
.\.venv\Scripts\python.exe -B -m pytest commercial/operations quality/operations -q -p no:cacheprovider --tb=short
.\.venv\Scripts\python.exe -B -m commercial.operations.cli verify
.\.venv\Scripts\python.exe -B -m commercial.operations.cli suite
~~~

Sau sửa cả năm lệnh đều trả mã 0. Lần lượt đạt 9 ca chèn lỗi, 64 ca nội bộ và 119 ca gộp gồm 55 ca của bộ kiểm chéo. REPORT_MATCH và SUITE_MATCH xác nhận báo cáo cùng 360 phản hồi tổng hợp không thay đổi. Không cập nhật bảng kết quả kỳ vọng để làm phép kiểm đạt.

| Tệp sau sửa | SHA-256 chuẩn hóa LF |
|---|---|
| api.py | `5436b12d870ee06dd686d8897239c43955eee53d6bcc10aa07de458c16603cd6` |
| verify.py | `3d28f92087897bbd7bbbe1d6d57362a572a778692783c2c6c39f188dd9e0fa27` |
| test_operations_integrity.py | `2dfe1fd45ca03b17ec8f1bdffca8e6d3d922e794441b7ae59dcac5a8f741f172` |

Đây là tái kiểm tại nhóm sở hữu mã. Chưa có kết luận của vòng kiểm độc lập sau sửa. Bộ kiểm chứng nhận hành vi quan sát được trên sổ. Nếu hai quy tắc tạo cùng toàn bộ quyết định thì không thể phân biệt chúng chỉ từ sổ đó.

## RDL-62 · Tách trạng thái sau xác thực và kiểm lại trước trả kết quả

Đã tái hiện 13 thất bại trên 25 ca biên của đợt kiểm chéo tiếp theo. Sau sửa so cả ma trận lịch sử và cờ sửa giữa hai lần sinh. Chốt trạng thái sau kiểm nhận, truyền bản sao tách biệt cho phép tính tải, tính điểm và từng bộ kiểm. Rà lại mọi đối số có thể thay đổi khi hàm trả về. Tính lại công suất theo giao khoảng, cô lập kết quả khỏi tham chiếu còn giữ ở bộ chấm. [Hợp đồng](CONTRACT.md#phạm-vi-tin-cậy-nội-bộ) nêu giới hạn cụ thể. [Bộ thử bổ sung](test_operations_snapshots.py) gồm 23 ca.

Chạy tại gốc với cùng môi trường. Lệnh thứ nhất ban đầu trả 1, sau sửa trả 0. Ba lệnh sau đều trả 0 trên bản cuối.

~~~powershell
.\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider -q quality/operations/test_operations_boundaries.py --tb=no
.\.venv\Scripts\python.exe -B -m pytest commercial/operations quality/operations -q -p no:cacheprovider --tb=short
.\.venv\Scripts\python.exe -B -m commercial.operations.cli verify
.\.venv\Scripts\python.exe -B -m commercial.operations.cli suite
~~~

Đạt 167 ca gộp, gồm 87 ca nội bộ và 80 ca của bộ kiểm chéo. REPORT_MATCH và SUITE_MATCH trên 360 tổ hợp. Không sửa báo cáo, bảng kỳ vọng, mã đã khóa hay bộ kiểm của reviewer. Các dấu vân tay sau thay thế mốc tương ứng của RDL-48b.

Chạy thêm ` .\.venv\Scripts\python.exe -B -m quality.operations.review` trả mã 0. Trình đối chiếu riêng xác nhận 120 READY, 120 BLOCK_DATA và 120 BLOCK_LOAD. Trên 480 lịch được so, 392.195 hành động và 11.520 trường chỉ tiêu khớp. Có 10.768 lượt đi qua nửa đêm. Đây là lượt tự chạy công cụ của nhóm kiểm chéo, chưa thay thế quyết định nghiệm thu độc lập.

| Tệp | SHA-256 chuẩn hóa LF |
|---|---|
| api.py | `5d36356b35c01b5478d25d40a75a625712a68ba617f67e04a1750f26d2c91c72` |
| gate.py | `f0152ba2ef10bfe91d11bbb6de9fa40751a31e266bcadbcf6638e261125e687a` |
| snapshot.py | `aa409405933f473f927eab68c5d899abd8f279e46e75ce9fbff545b8897344c5` |
| test_operations_snapshots.py | `d8028750c539a13591283eae170339af53d13a53dd3ceb1e13102d12f92d0e7d` |

## Hạn chế và quyết định còn mở

- Trạng thái tự kiểm. Bên duyệt độc lập cần xác định đối chứng đủ mạnh và mức đánh đổi SLA, chờ, tồn trước một khảo sát riêng. Chưa có khách hàng hoặc kiểm chứng hiệu quả thực.
- Cơ chế so sinh lại chỉ bảo vệ giao diện mô phỏng đóng. Không phải cổng nhập dữ liệu đã được phê chuẩn. Không đưa dữ liệu thật vào mã. Không lưu dòng công việc vào nhật ký.
- Đối chiếu Studio dùng cùng bộ sinh và một số quy tắc chính sách. Phép quy đổi theo ca đêm có nghỉ là giả định bổ sung. Không lấy mẫu Studio thay cho ngày đang đo. Không kết luận tối ưu hay cam kết cải thiện.
