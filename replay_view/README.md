# Nếu chỉ thay chi phí thì kết luận có đổi không?

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**[Mở công cụ](https://gaudenaq.github.io/retail-decision-lab/replay/)** hoặc mở [tệp HTML](../docs/replay/index.html) sau khi tải kho về. Nếu đang chạy `Open_Lab.cmd`, chọn **Điểm hòa chi phí** ở trang chủ. Không cần kết nối để chấm các lịch đã có. Muốn kiểm từng quyết định, xem [hướng dẫn và sổ gốc](../quality/decision_replay/README.md).

Có thể mở thẳng [P13, hạt 9001](https://gaudenaq.github.io/retail-decision-lab/replay/#P13/9001). Phần cuối đường dẫn chỉ chọn bài và hạt ban đầu. Mức phí luôn bắt đầu từ giá trị đã công bố. Với địa chỉ không thuộc 20 cặp, trang trở về trung bình P07. Khi gửi cho người khác, đính kèm CSV nếu muốn lưu các giả định đã đổi.

## Ba phép thử

| Cách thử | Điều quan sát được | Câu hỏi nên hỏi |
|---|---|---|
| P07, trung bình 5 hạt, so với tham lam. Bấm **Gần hòa** ở mức 2.281 đồng rồi dùng phím mũi tên trái để hạ đúng một đồng. | Kết luận đảo chiều. Ở giá gốc 18.000 đồng, phí đổi người giảm 2.174,4 nghìn trong khi giá trị phục vụ gộp giảm 275,528 nghìn mỗi ca. | Chi phí cho một lần đổi người có căn cứ nào? |
| P01, trung bình 10 hạt, so với tham lam. Tăng chi phí cơ hội từ 0 lên 3.000 đồng mỗi lượt. | Đề xuất liên hệ nhiều hơn trung bình 1.042,3 lượt. Mức hơn khoảng 2.582,59 nghìn chuyển thành kém khoảng 544,31 nghìn mỗi kỳ. | Một liên hệ có làm mất cơ hội khác không? |
| P13, hạt 9001, so với lịch có dự phòng. Bỏ chọn phạt tồn cuối kỳ, giữ 12.000 đồng mỗi bó thiếu khi rút. | Chi phí chênh 889 nghìn còn 1 nghìn. Trên cả năm hạt, bỏ khoản phạt này vẫn chưa giúp đề xuất thắng. | Có được phép bỏ qua mục tiêu tồn cuối kỳ khi so chi phí? |

## Cách tính

Mỗi hạt có một lịch đề xuất và hai lịch tham chiếu. Với từng lịch, gọi F là tổng các khoản cố định có dấu, tính bằng nghìn đồng. Gọi n là số lần đổi người, số lượt liên hệ hoặc số bó bị thiếu khi rút tiền. Khi đặt phí p đồng cho cả hai lịch, điểm là F − np/1.000. Lấy điểm đề xuất trừ điểm đối chứng. Nếu chênh số lượng khác 0, mức phí hòa bằng 1.000 lần chênh F chia cho chênh n. Ở chế độ trung bình, lấy trung bình từng chênh trước khi chia. Nút **Gần hòa** chọn số đồng nguyên gần nhất trong dải. Điểm tại nút có thể khác 0.

Giữ nguyên lịch và nhiễu mô phỏng. Thay phí không giải lại bài toán. Riêng P01, chi phí thêm được dùng để định giá sau khi chốt. Thêm nó vào trần chi chiến dịch sẽ thay tập lịch khả thi và cần một bài toán khác. Các lượt này thuộc sổ chuẩn đầu tiên. Không gộp chúng vào mẫu 1.024 ca, 10 triệu khách hoặc 32 kỳ.

## Kiểm từ gốc kho

```sh
python -B -S -X utf8 -m replay_view.build --check
python -B -m pytest -q replay_view schedule_web/test_standalone.py
node --test replay_view/test_replay.cjs replay_view/test_dom.cjs
```

Kiểm SHA-256 nguồn, hạt, đầu vào, tệp lựa chọn và điểm với báo cáo phát hành. Bỏ `--check` để dựng lại. Máy chủ nội bộ chỉ chấp nhận đúng các dấu mã nhúng đã duyệt. Sau khi sửa JavaScript, rà phần đã đổi và cập nhật các dấu tương ứng trong [máy chủ](../schedule_web/server.py).
