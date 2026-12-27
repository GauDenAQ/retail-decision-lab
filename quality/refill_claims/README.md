# Đọc ngược báo cáo và slide P13

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Từ gốc kho, chạy với Python 3.10 trở lên, không cần Office, NumPy hay các chương trình dựng tài liệu.

```sh
python -B -S -X utf8 -m quality.refill_claims --check
python -B -S -X utf8 -m unittest quality.refill_claims.test_readback
```

Lệnh đầu trả JSON và mã 0 khi khớp, 1 khi phát hiện sai lệch. Kiểm nội dung trước khi so dấu SHA-256 hai bản bàn giao. Khi biên tập lại tài liệu, cần rà câu chữ, số và phiên bản thay đổi trước khi cập nhật dấu.

## Kết quả và những chỗ dễ đọc sai

Đã kiểm [12 mục Word](../../reports/refill/word/Refill_Review.docx), [14 slide và 14 trang ghi chú](../../reports/refill/slides/Refill_Brief.pptx). Chưa thấy mâu thuẫn số ở các mục kiểm.

- Kỳ 1 bật tăng, máy 65 giao 57/77 bó, bằng 74,026%. Mạng giao 11.453/11.683 bó, bằng 98,031%. Tỷ lệ dùng lượng yêu cầu, không đếm giao dịch thành công. Một bó giả định bằng 5 triệu đồng.
- Slide 4 và bảng Word trang 4 dùng cặp cũ, lấy `menu-72-150` trừ `locked-72-150`. Bật tăng giảm từ 7 xuống 4 kỳ đạt. Biểu đồ Word trang 4 đã chuyển sang cặp mới.
- Slide 7–9 dùng giá tìm 180 và trọng số 75%. Bật cả hai thay đổi thay vì bỏ cả hai làm số kỳ bật tăng đạt từ 20 lên 23, chi thêm 2.647 nghìn đồng mỗi kỳ cho toàn mạng. Riêng slide 8, khi đã định giá tồn, ghép hai hướng tiết kiệm 86,625 nghìn đồng nhưng thiếu thêm 0,46875 bó. So với đối chứng lịch sử `joint-180-150` ở slide 10, lịch chính lại đạt thêm 11 kỳ và rẻ hơn 271,46875 nghìn đồng. Tính trước khi làm tròn.
- Đầu ngày 10 còn 31 kỳ có thể đạt khi biết trước. Đối chiếu từng kỳ cho thấy 8/9 kỳ trượt thuộc nhóm này. Đây là cận sau khi chấm. Không suy ra lịch vận hành cứu được tám kỳ. Cả 32 kỳ thuộc mẫu phát triển, gồm bốn kỳ chọn tham số.

## Cách kiểm

[data.py](data.py) tính lại số kỳ đạt bằng điều kiện nguyên, ghép [sổ 2.208 lượt](../../research/contingent_refill/observations.csv) với [kho quyết định](../../research/contingent_refill/development.json.gz), kiểm các lịch kế thừa với [sổ cũ](../../research/early_service/observations.csv). Kiểm tồn, phí, [42 dòng theo ngày](../../quality/contingent_review/days.csv), 3.456 dấu đoạn mới và [cận theo kỳ](../../research/contingent_refill/diagnostics.json).

[case1.json](case1.json) là bản trích đầu vào của kỳ 1, chỉ gồm tồn đầu, sàn cuối, ma trận cầu bật tăng và nhãn phạm vi. Mã kiểm đối chiếu dấu ma trận với kho gốc, phát lại 180 máy từ ngày ghé và mức tồn đích, tự tìm máy có tỷ lệ thấp nhất. Có thể xác minh bản trích bằng môi trường dự án có NumPy, không ghi tệp và không lấy thêm kỳ.

```sh
python -B -X utf8 -c "from quality.contingent_review import audit,NOTICE; import json,pathlib; r=audit.load()[0]; d,p=audit.prior.requests(r['seed'],r['data']); x=json.loads(pathlib.Path('quality/refill_claims/case1.json').read_bytes()); assert x==dict(notice=NOTICE,position=1,scene='reversal',initial=d['initial'],terminal=d['terminal'],demand=p['reversal'].tolist())"
```

[office.py](office.py) lần theo quan hệ OOXML tới từng biểu đồ và trang tính. [claims.py](claims.py) đối chiếu 451 ô gồm cả nhãn của 21 bảng, kiểm riêng nhãn và các ý chính của bảng đề xuất thứ 22. Kiểm đủ 42 cột trong năm biểu đồ với tên chuỗi, nhóm, vùng ô, giá trị lưu và năm sổ Excel. [25 kiểm thử](test_readback.py) gồm bản gốc, 23 biến thể tệp lỗi và một ca đổi chi phí đầu vào khi tài liệu giữ nguyên. Thử biến thể trong bộ nhớ, bỏ qua chốt dấu tệp Office để bắt lỗi bằng chính nội dung.

## Giới hạn

Bộ kiểm chọn những câu quan trọng trong lời dẫn và ghi chú. Nó không đánh giá từng câu, bố cục in, vị trí hiển thị, độ tin cậy ngoài mẫu hoặc mức khả thi tuyến xe. Dấu tệp còn chặn các thay đổi chưa được phân tích ngữ nghĩa. Ngoài kỳ minh họa, các chỉ tiêu theo máy và khoản hụt sàn lấy từ sổ đã kiểm. Mức 1.984 bài phân biệt lấy từ [biên bản kiểm chéo](../contingent_review/README.md). Để tái giải các đoạn hoặc tính lại quy hoạch động của cận, chạy riêng trong môi trường dự án.

```sh
python -B -X utf8 -m quality.contingent_review --solve --verbose
python -B -X utf8 -m research.contingent_refill.limits
```
