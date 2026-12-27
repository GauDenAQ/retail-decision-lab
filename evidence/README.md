# Đọc và kiểm lại bằng chứng Studio

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Đọc [kết quả](REPORT.md) trước. [Tệp CSV](paired.csv) lưu chỉ tiêu của ba chính sách chính. [Tệp JSON](summary.json) chứa cả phương pháp phụ, chỉ tiêu phụ và số đo tài nguyên. [Mã nguồn](../workbench/publication.py) tính lại các tệp, báo cáo và dữ liệu trang web từ bản ghi gốc.

## Kiểm một kết luận

Chọn P09, kịch bản đến sớm hai giờ, hạt 1532191479. So sánh phương án mới 741 với hai lịch còn lại 434 và 736. Hiệu cho ngày đó là 307 hoặc 5 tùy câu hỏi. Mức 310,48 và 5,42 trên giao diện là trung bình 100 ngày. Chọn sai đối chứng làm thay đổi thông điệp dù điểm của phương án mới giữ nguyên.

```sh
python studio.py run queueing --seed 1532191479 --scenario shift
```

Chép đường dẫn thư mục được in sau khi chạy, ghép vào lệnh `python studio.py audit đường-dẫn-thư-mục`. Tệp `record.json.gz` chứa JSON nén. Trường `record.decisions` có lịch từng phương pháp, `record.methods` có điểm và các đại lượng trung gian. `run_manifest.json` ghi mã nguồn, thời gian đo và hai dấu băm của bản ghi. Nếu dữ liệu hỏng, lệnh trả mã khác 0. Tệp của lượt thất bại không phải bằng chứng đạt.

## Kiểm theo ba mức

1. **Không cần ZIP.** Chạy `python -m workbench.publication verify` để đối chiếu nguồn, các bảng điểm, bản trình bày trên web và bài báo cáo. Sau đó chạy `python -m quality.paired.verify --folder evidence`. Trình kiểm thứ hai tự tính lại thống kê và hiệu chỉnh Holm. Không thể xác minh chính quyết định chỉ từ bảng điểm.
2. **Kiểm từng quyết định.** Tải đúng `decisions-1200.zip` từ [bản phát hành 2.0.0](https://github.com/GauDenAQ/retail-decision-lab/releases/tag/v2.0.0) về gốc kho của cùng phiên bản. Không cần giải nén. Chạy hai lệnh sau. Trình thứ nhất gọi hàm kiểm từng mô hình. Trình thứ hai có cách tính độc lập và [ghi rõ phần tái sử dụng](../quality/decisions/README.md).

```sh
python -m workbench.publication verify --archive decisions-1200.zip
python -m quality.decisions.replay --archive decisions-1200.zip
```

3. **Giải lại từ đầu.** Chọn thư mục chưa dùng. Mã đã chốt nằm ở [freeze.json](freeze.json). Dùng Python 3.10 và [các phiên bản đã khóa](../requirements.lock) để gần nhất với lần chạy gốc. Các con số thời gian và bộ nhớ thay đổi theo máy. Thứ tự nghiệm đồng hạng và sai số số thực có thể thay đổi theo nền tảng. Kiểm mục tiêu và tính khả thi trước khi suy luận từ khác biệt byte.

```sh
python studio.py confirm all --out runs/my_reproduction
```

Khi có gián đoạn, lặp nguyên lệnh trên đúng phiên bản và thư mục. Chỉ dùng lại bản ghi còn nguyên và vượt kiểm lại. Nếu có lỗi, đọc `progress.json` và `failures.jsonl` của nhóm liên quan. Tránh ghi đè dữ liệu công bố. Lệnh `python -m workbench.publication build runs/my_reproduction` dành cho người bảo trì trên một bản sao riêng, vì thay các bảng, tệp ZIP và dữ liệu web bằng số liệu của lần chạy mới.

## Hồ sơ thay đổi

- [Cam kết đầu](../studies/plan.sha256) khớp [danh sách đầu](round1/confirmation-plan.json). [Mốc nguồn 918d0f4](https://github.com/GauDenAQ/retail-decision-lab/commit/918d0f4400f48bc2ebd9482b887276e45ca2fa9a) được ghi trước khi chạy.
- [Ca 87](round1/README.md) bị dừng vì độ lệch cận. Dùng `python -m quality.review87.verify` để so với bản ghi cũ và phép giải số nguyên tách biệt. Bản ghi này chỉ dùng để kiểm lỗi.
- [Mốc thay thế 0da0da3](https://github.com/GauDenAQ/retail-decision-lab/commit/0da0da3b7c1673fb084eed612e56576fbbc3b42b) ghi [cam kết mới](../studies/plan-v2.sha256). [Kế hoạch cuối](confirmation-plan.json) giữ nguyên năm nhóm và thay toàn bộ nhóm liên thông. Không dùng 173 lượt của nhóm dở dang cho tổng hợp.
- Dấu băm phát hiện khác biệt khi đối chiếu với bản đáng tin cậy. Các dấu này không xác nhận danh tính tác giả, tính phù hợp nghiệp vụ hay tính tối ưu của mọi quyết định.

## Tái lập sau khi khóa số

Có 1.199/1.200 bản ghi trùng khi giải lại từ đầu. Một ca chạm giới hạn thời gian làm đổi dấu chênh lệch trung bình của bài liên thông nhưng chưa làm thay đổi kết luận thống kê. Xem [phép so sánh và lệnh tự kiểm](../quality/reproduction/README.md).
