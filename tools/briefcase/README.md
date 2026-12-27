# Bộ trình diễn Retail Decision Lab

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Giải nén toàn bộ, mở `index.html` ở cấp ngoài cùng.** Gói tập hợp 14 báo cáo Word, 14 bộ slide PowerPoint, bảng điểm 16 dự án và 21 trang HTML. Có thể đọc các bài thực hành bằng trình duyệt có JavaScript. Muốn sửa biểu đồ trong báo cáo hoặc ghi chú thuyết trình, dùng bản sao tài liệu trong `tai-lieu`. Khi bấm liên kết đến trang web bên ngoài hoặc tải thêm dữ liệu, cần có mạng. Hướng dẫn trong thư mục `hoc` mô tả riêng bộ học 93 tệp. Báo cáo Word và PowerPoint được lưu riêng trong `tai-lieu`.

## Buổi trình diễn đầu tiên

| Thời gian gợi ý | Mở | Câu hỏi dành cho người xem |
|---|---|---|
| 0–3 phút | Trang đầu và hồ sơ 06 | Ở ca 824, vì sao điểm tăng dù thêm bốn cuộc hẹn trễ? Có cho phép đổi lịch này nếu phụ trách từng ca? |
| 3–6 phút | P01, xem 10 triệu hồ sơ | 94,0803% và 0,0052732% dùng hai mẫu số nào? Tỷ lệ nào nói về giá trị dự báo? |
| 6–9 phút | P13, hạt 9001 | Trước khi tắt phạt cuối kỳ, dự đoán dấu chênh lệch. Tải CSV, cộng bốn cột thành phần cho từng lịch. |
| 9–10 phút | Hồ sơ 01 | Chọn một quyết định nên giữ lại và nêu điều kiện cần có để thử trên dữ liệu mới. |

[Báo cáo tổng kết](../../reports/portfolio/README.md) và [toàn bộ thư viện](../../README.md#báo-cáo-và-tài-liệu-thực-hành) có bản gốc chỉnh sửa được. Mẫu 30 hạt trong công cụ giữ hẹn và 1.024 ca của phép kiểm riêng trả lời hai câu hỏi khác nhau. Điểm trong [bàn tính](../../replay_view/README.md) được tính lại trên lịch cũ khi đổi chi phí, không giải lại lịch tối ưu.

## Dựng lại từ mã nguồn

Tại gốc bản phát hành còn nguyên vẹn, dùng Python 3.10 và thư viện chuẩn.

```sh
python -B -S -X utf8 -m tools.briefcase --out .cache/Retail_Decision_Kit_v3.0.0.zip
python -B -S -X utf8 -m tools.briefcase --out .cache/Retail_Decision_Kit_v3.0.0.zip --check
python -B -S -X utf8 -m unittest tools.briefcase.test_briefcase
```

Bộ kiểm dựng lại 125 tệp, đối chiếu thứ tự 14 cặp tài liệu với README và [danh sách SHA-256](materials.json). Hai thanh biểu đồ được tính lại từ [4.096 dòng quan sát](../../reports/appointment/trial/observations.csv). Phần `hoc/` giữ nguyên 93 tệp của [sáu chuyên đề](../portable_studies/README.md). `SHA256SUMS.txt` ở cấp ngoài cùng ghi dấu của 124 tệp còn lại.

Để dựng lại đúng gói 3.0.0, dùng [mã ở thẻ v3.0.0](https://github.com/GauDenAQ/retail-decision-lab/tree/v3.0.0). Các thay đổi sau thẻ này, kể cả cách hiển thị số ở biên hòa, sẽ đổi dấu của gói. Bộ kiểm so sánh cả byte của ZIP. Phiên bản thư viện nén khác có thể làm ZIP khác ngay cả khi các tệp bên trong giống nhau. Nếu chỉ muốn xác minh bản tải, so SHA-256 của ZIP với danh sách đi kèm trên GitHub. Trên Windows dùng `Get-FileHash -Algorithm SHA256 -LiteralPath .\Retail_Decision_Kit_v3.0.0.zip`. Bản thử trên Windows 11 với Python 3.10.7 và zlib 1.2.12 có 6.829.254 byte. Nếu tệp đích đã có nội dung khác, chương trình dừng. Giữ bản đó và chọn tên mới.
