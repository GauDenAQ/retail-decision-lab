# RDL-110 · Biên bản kiểm bài đánh giá tác động

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Phạm vi là bài thực hành độc lập trong `training/impact`. [Hướng dẫn](README.md), [đề](DE_BAI.md), [gợi ý](GOI_Y.md), [mẫu khởi đầu](starter.py), [bộ sinh](data.py), [bộ chấm](grader.py), [lời giải và lỗi dựng sẵn](answers.py), [giao diện lệnh](cli.py) và [kiểm thử](test_impact_lesson.py) dùng trực tiếp từ gốc kho.

## Tái hiện

Dùng thư mục chưa tồn tại. Bản khởi đầu chưa làm sẽ tạo bài trống. Chỉ tự chạy bản do chính lệnh tạo và do bạn kiểm soát.

```sh
python -B -m training.impact new --seed 42 --out runs/impact-demo
python -B runs/impact-demo/starter.py try1
python -B -m training.impact grade --case runs/impact-demo/case.json --submission runs/impact-demo/try1.json
python -B -m training.impact solve --case runs/impact-demo/case.json --out runs/impact-demo/answer.json
python -B -m training.impact grade --case runs/impact-demo/case.json --submission runs/impact-demo/answer.json
python -B -m training.impact demo --case runs/impact-demo/case.json
python -B -m pytest -p no:cacheprovider -q training/impact
```

Lượt kiểm cục bộ dùng thư mục tạm riêng. Chuỗi mã thoát lần lượt 0, 0, 1, 0, 0, 0, 0. Mã 1 là từ chối bài chưa làm đúng dự kiến. Hạt 42 có mã đề `e6ae9c3cdcd93aaae153015ace49639ad83a2d55f1664b38811117fb1bbbcdc6` trên cả hai bản Python Windows. Bộ kiểm cho lời giải đúng 100, năm lời giải sai lần lượt 46, 50, 50, 84 và 96 điểm. Cả năm trượt. Không dùng bài tham chiếu khi gọi grade.

## Mức đã kiểm

- Python 3.10.7 và 3.13.17 trên Windows đều đạt 24/24. Dùng cùng thư mục mã. Python nhúng cần ưu tiên đường dẫn thư mục làm việc. Không cài thêm phụ thuộc.
- Kiểm đáp án và năm bài sai trên 15 hạt riêng của bài học, gồm 0, 42 và 2³¹−1. Đảo luồng phân công và đáp ứng giữ nguyên hồ sơ, lịch và dự báo phụ. Vét 9 cặp hành động × 6 trạng thái bằng phân số. Kiểm tình huống AIPW có phương sai lớn hơn IPW và trường hợp cả tám lô đồng nhất.
- Hai ca đồng nhất ban đầu phát hiện phần dư khoảng 1,42 × 10⁻¹⁴ trong sai số chuẩn của lời giải mẫu khi cùng trừ một mốc nhiễu cho cả hai lịch. Đã đổi sang tính hai tổng tuyệt đối rồi lấy hiệu, giữ nguyên yêu cầu sai số chuẩn bằng đúng 0 trong các ca đó.
- Chặn tệp sai kiểu, lặp khóa, số không hữu hạn, đề đã tính lại dấu sau khi sửa, bài khác mã, lặp cờ trộn cú pháp, ghi đè, đảo lô, mã Python đội tên JSON. Bộ chấm chỉ đọc tệp JSON thường, tối đa 512.000 byte cho đề và 32.768 byte cho bài. Đây là công cụ học tại máy, không phải môi trường tiếp nhận tệp hay chạy mã của người lạ.
- Chưa thử Linux. Chấm số không chứng minh người học tự viết lời giải. Xem thêm [phần bảo vệ](README.md) trước khi dùng kết quả trong hồ sơ. Không dùng bài này để kết luận hiệu quả triển khai.
