# Hai cách dự phòng vốn khi chưa biết mức sử dụng

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Chia dự phòng theo vùng cho điểm cao hơn, đồng thời mức thiếu vốn ở đuôi tăng.** Trong 1.000 danh mục, cả hai phương pháp vượt qua phép thử tần suất đã định trước. Kết quả chưa cho biết phương pháp nào tốt hơn nếu buộc chúng chịu cùng mức thiệt hại ở đuôi.

[Mở bảng so sánh](https://gaudenaq.github.io/retail-decision-lab/reserve/) · [Báo cáo Word](word/Reserve_Review.docx) · [13 slide](slides/Reserve_Brief.pptx) · [Bảng điểm từng danh mục](evidence/scores.csv) · [Mẫu và giao thức](../../research/reserve_trial/PROTOCOL.md)

## Đọc như một quyết định

Mỗi danh mục gồm 3.000 hồ sơ tổng hợp, thời hạn 12 tháng. Đơn vị tiền là **nghìn đồng mỗi danh mục**. Người lập lịch xem dự báo và phải chốt phương án trước khi biết mức sử dụng. Cách **đệm đều** giảm trần vốn theo cùng tỷ lệ. Cách **theo vùng** tính phần vốn dự kiến khi các vùng lần lượt chịu sức ép. Cả hai đều có 21 mức và cùng phương án an toàn khi mức đầu trượt. Ở mỗi danh mục, hiệu chỉnh dùng 1.024 lượt, giữ đến trước lần đầu vượt ngưỡng 37. Cả phép chọn và phương án lùi đều thuộc chính sách được chấm.

| Chỉ tiêu | Đệm đều | Theo vùng | Hiệu theo vùng trừ đều |
|---|---:|---:|---:|
| Lần vượt trong 1.000 lượt kiểm chính | 28 | 33 | +5 |
| Cận trên xác suất một phía 95% | 3,82% | 4,39% | Không kiểm chênh lệch |
| Điểm bình quân | 31.249,87 | 31.356,01 | +106,14 |
| Mức thiếu bình quân ở đuôi 5% trong thử phụ | 853,07 | 1.208,15 | +355,08 |
| Phải dùng phương án lùi | 0 | 41 | +41 |

**Kiểm rủi ro trước.** Mỗi phương pháp có một lượt kiểm mới cho mỗi danh mục. Tính một biến cố nếu vượt trần tổng hoặc trần vùng. Mỗi bên cần nhiều nhất 38 biến cố trên 1.000. Cả hai cùng đạt. Đổi thành 39 ở bất kỳ một bên nào sẽ đóng phép thử điểm. Xem [kiểm nhị thức và đối chiếu với lấy mẫu không hoàn lại](../../quality/reserve_finite/README.md).

**Sau đó mới so điểm.** Điểm bằng thu ròng sau tổn thất kỳ vọng, trừ phí bằng 2% vốn chừa theo dự báo và trừ mức thiếu khi chấm. Lấy hiệu ghép cặp, chia đều ba kịch bản rồi lấy trung bình trên các danh mục. Cận dưới theo kiểm định t một phía 95% là +88,58. Phép kiểm này dùng xấp xỉ. Phương án theo vùng thắng 679, thua 321, trung vị +77,75 và phân vị 10% là −207,99. Kết quả chỉ áp dụng với bộ sinh và cách gán điểm đã nêu.

**Khi nào đổi ý?** 619 trong 679 cặp thắng có mức thiếu ở đuôi lớn hơn trên phép thử phụ. Trong từng danh mục, lấy trung bình mức thiếu ở 5% lượt nặng nhất trong 2.048 lượt phụ, chia trọng số tại phân vị rồi lấy trung bình giữa các danh mục. Đây là thước đo riêng. Khi cộng phí giả định 0,30 đồng cho mỗi đồng thiếu ở đuôi, hiệu điểm bình quân còn −0,39 với sai số chuẩn 8,25. Mức hòa điểm của mẫu khoảng 0,298914. Đây là [bài phân tích sau khi xem kết quả](../../quality/reserve_results/README.md). Không dùng nó như một mức phí khuyến nghị hoặc đổi kết luận của hai phép thử đã chốt.

## Có thể kiểm lại những gì?

1. [Cam kết 1.000 hạt](https://github.com/GauDenAQ/retail-decision-lab/issues/16) được tạo tại 07:17:17 UTC ngày 27/12/2026. Dấu trùng với [danh sách theo đúng thứ tự](evidence/reserve-plan.json). [Mã thực thi](https://github.com/GauDenAQ/retail-decision-lab/commit/6e0067b50523412bed5cbbb2924edfaaaddf325c) và [khóa](../../research/reserve_trial/FREEZE.json) có trước lần chạy. Dấu thời gian và cam kết không chứng minh độc lập tính ngẫu nhiên hay người thực hiện chưa từng nhìn danh sách.
2. [40 lô](evidence/reserve-execution.jsonl), mỗi lô 25 danh mục, ghi đủ theo thứ tự, hết 5.000,51 giây cộng theo đồng hồ lệnh. Đỉnh bộ nhớ tiến trình ghi nhận 425,42 MiB. Lô cuối ghi lúc 09:03:42 UTC. [Ba lượt kiểm](word/checks.json) sau đó có cùng đuôi sổ và cùng dấu tệp tổng hợp. Kiểm số học 43.000 lịch, 90.000 sổ và 15.000 dòng điểm hết 16,3 phút. Dựng lại nguồn của 43.000 phương án cùng 5.000 đối chứng cũ hết 82,5 phút. Tái giải và so đủ cả 1.000 bản ghi hết 83,1 phút. Các lệnh chạy song song. Thời gian phụ thuộc máy.
3. Cùng một phiên bản thư viện trên hai hệ điều hành có thể cho lựa chọn khác. [Đối chiếu 10 danh mục diễn tập](../../quality/reserve_portability/README.md) và [phân tích nguyên nhân](../../quality/reserve_diagnosis/README.md) nêu cả trường hợp đổi quyết định. Lô 1.000 được kiểm đầy đủ trên Windows x64, CPython 3.10.7. Các lượt kiểm do tác nhân khác và chương trình khác trong cùng dự án thực hiện. Chưa có đánh giá độc lập bên ngoài.

Tại gốc kho, kiểm bản công bố bằng thư viện chuẩn Python 3.10 trở lên. Tệp CSV gồm 15 phương pháp cho mỗi vị trí. Không nhân số phương pháp, số lượt hiệu chỉnh hoặc số tình huống vào cỡ mẫu.

```sh
python -B -S -X utf8 -m quality.reserve_results --check
python -B -S -X utf8 -m quality.reserve_claims --check
python -B -S -X utf8 -m reserve_view.publish
```

## Kiểm toàn bộ gói quyết định

Tải `reserve-1000.zip` từ [tài sản của bản v2.8.0](https://github.com/GauDenAQ/retail-decision-lab/releases/tag/v2.8.0) về gốc kho. Gói giữ cả lịch và các phương án không được chọn. Cài môi trường theo [hướng dẫn chính](../../README.md). Lệnh dưới đây đọc và kiểm kho nén mà không giải lại bộ tối ưu.

```sh
python -B -X utf8 -m quality.reserve_delivery check --archive reserve-1000.zip --archive-sha256 f5886d331bd2d213d212465b85c891356e472255c6462a2743eb23765a9b9d75 --plan-sha256 723743b8962da20419514f1e281cb603f287913a7f879a7e3d82b9ed64dddaf7 --lock-sha256 4db7ec217fe7aad23ad28ab77e67255cd31806116f86037b64b144b78f35ee8e --tail-sha256 acf167ddfe06e5e4a2da2087445be865a68ae9f3f509d056df36c21b35db0430 --summary-sha256 8388e8c60439ee0d6ee81ac4119fd5a3a0b4410f1d79c49e68cb956df33ba04f
```

Gói gồm 1.004 tệp. [Mô tả kiểm và danh mục tệp](../../quality/reserve_delivery/README.md). [Cách tái giải](../../research/reserve_trial/README.md) cần môi trường đã khóa, bản ghi, danh sách và các dấu gốc. Cần phân biệt kiểm trọn gói với tái dựng nguồn gốc của từng đề xuất. Trước khi dùng với nghiệp vụ thực còn cần định nghĩa trần theo hợp đồng dữ liệu, hiệu chỉnh trên nhóm độc lập, chi phí và giới hạn thiếu ở đuôi do bên vận hành duyệt.
