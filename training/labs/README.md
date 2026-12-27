# Bốn bài thực hành tự chấm bằng quyết định

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Bạn có thể nộp lịch hoặc danh sách quyết định do mình tính bằng tay, bảng tính hay chương trình. Bộ chấm đọc JSON, chỉ yêu cầu thư viện chuẩn của Python. Không nhập tên hoặc hồ sơ thật.

| Bài | Nhiệm vụ | Điều cần bảo vệ | Kiểm chéo |
|---|---|---|---|
| [P02](p02/README.md) | Chọn gói dịch vụ trong hai kịch bản | Một gói thu phí cao có thể làm mất nguồn thu nào? | [Đối chiếu sổ tiền](../../quality/p02_education/README.md) |
| [P03](p03/README.md) | Chọn kỳ hạn và ưu đãi trong ngân sách | Vì sao phải tính chi cho cả người vốn đã ở lại? | [Tính lại lợi ích](../../quality/classroom/p03/README.md) |
| [P04](p04/README.md) | Chọn hành động theo trần vốn, vùng, rủi ro và lượt xem xét | Tại sao trần toàn danh mục chưa đủ? | [Đối chiếu theo hồ sơ](../../quality/classroom/p04/README.md) |
| [P07](p07/README.md) | Ghép chuyên viên với công việc trong ca | Khi nào còn dư tổng phút nhưng không xếp được? | [Kiểm lịch](../../quality/classroom/p07/README.md) |

## Bắt đầu từ một đề trắng

Chạy tại gốc dự án. Thay `python` bằng `.local\win313\python.exe` khi dùng bộ cài Windows, hoặc đường dẫn Python trong môi trường ảo.

```sh
python -m training.labs.p07.cli new --seed 42 --out runs/class_p07
python -m training.labs.p07.cli grade --case runs/class_p07/case.json --submission runs/class_p07/submission.json
```

Lệnh đầu tạo hai tệp mới. Giữ nguyên đề, điền các quyết định của mình trong `submission.json` rồi chấm lại. Mã thoát 1 khi bài chưa đạt hoặc tham số sai. Đọc `feedback` và điều chỉnh. Đạt khi có ít nhất 80/100 và không vi phạm điều kiện loại. Đổi cả mã mô-đun và thư mục để luyện P02, P03 hoặc P04. Nếu tạo đề mới hãy dùng một thư mục mới.

<details><summary>Sau khi tự làm, đối chiếu lời giải</summary>

```sh
python -m training.labs.p07.cli solve --case runs/class_p07/case.json --out runs/class_p07/answer.json
python -m training.labs.p07.cli grade --case runs/class_p07/case.json --submission runs/class_p07/answer.json
```

Hai lịch có thể cùng điểm. So sánh thời lượng, hồ sơ chờ, giá trị và các ràng buộc thay vì yêu cầu thứ tự dòng giống hệt nhau. Xem chứng minh trong thư mục answers của từng bài.
</details>

## Tổ chức buổi kiểm tra

Người giao đề tạo một thư mục mới cho mỗi nhóm, ghi mã đề và phiên bản nguồn. Người làm nộp duy nhất tệp quyết định và giải thích một trường hợp phương án trực giác thất bại. Người rà soát giữ đề gốc, chạy lại bộ chấm và thử một nhiễu đầu vào. Chỉ dùng kết quả để luyện tập. Không có xác thực danh tính hoặc cơ chế thi kín khi học viên có quyền đọc toàn kho.

Bốn bộ chấm từ chối cờ đối số lặp, kể cả khi trộn dấu bằng và dấu cách. Trong quá trình phát triển, truyền hai đường dẫn bài nộp từng làm P04 và P07 lấy tệp cuối. [Sự cố #5](https://github.com/GauDenAQ/retail-decision-lab/issues/5) giải thích lý do có kiểm thử riêng cho lỗi này.

```sh
python -m pytest -q training/labs quality/classroom
```
