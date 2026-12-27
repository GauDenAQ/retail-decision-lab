# P08 · Khi nào nên điều chuyển ít vốn hơn?

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Trong 30 lượt phát triển ở kịch bản cơ sở, phương án nhân tố có phòng vệ đạt điểm cao hơn LP hiện hành 2,99 triệu đồng quy đổi mỗi năm, dù lợi nhuận sau phí thấp hơn 6,86 triệu đồng.** Điểm tăng vì khoản phạt rủi ro giảm 9,84 triệu đồng quy đổi. Với cú sốc chung mạnh, ứng viên vượt LP cả 30 lượt nhưng chỉ thắng chính sách chia đều 15 lượt. Không thể lấy mức tăng điểm làm mức tăng lợi nhuận.

[Quy ước trước khi chạy](PROTOCOL.md) · [Mô hình và chứng minh cận](MODEL.md) · [Bảng từng lượt](evidence/trials.csv) · [Tổng hợp](evidence/summary.json) · [Thay phí và mức phạt](evidence/sensitivity.csv)

## Quyết định và dữ liệu được phép dùng

Một quỹ giả lập 10.000 triệu đồng được phân vào 24 ô gồm ba dòng sản phẩm, hai kỳ hạn và bốn vùng. Ban đầu mỗi ô nhận 1/24 quỹ. Một lần quyết định dùng 800 hàng tỷ lệ lỗ lịch sử cùng biên trước lỗ, phí và giới hạn. Đuôi 5% chỉ có 40 hàng. [Nghiên cứu cỡ mẫu](../../research/p08_followup/README.md) chỉ ra tăng số hàng có thể cải thiện ước lượng nhưng chưa giúp LP vượt chia đều về điểm trung bình. Nghiên cứu này giữ 800 hàng và thay cách lập phương án.

Mỗi ô nhận nhiều nhất 10% vốn, mỗi dòng sản phẩm 47%, mỗi vùng 37%. Ít nhất 42% vốn phải ở kỳ hạn ngắn. Tỷ lệ lỗ của danh mục không được vượt 11,5% trên bất kỳ hàng lịch sử nào. Mỗi phương pháp cùng chịu phí 0,38% trên phần vốn di chuyển. Lợi nhuận đã trừ phí và lỗ bình quân. Điểm bằng lợi nhuận trừ 0,45 lần CVaR 95% của lỗ. Đó là lỗ trung bình trên phần 5% tệ nhất.

| Phương án | Cách quyết định |
|---|---|
| Chia đều có dự phòng · `baseline` | Giữ nguyên nếu khả thi. Khi buộc phải điều chỉnh, di chuyển ít vốn nhất để đạt mọi giới hạn. |
| LP lịch sử · `reference` | Tối đa hóa điểm trên 800 hàng bằng chính [mã P08 v1.1.0](../../projects/P08/model.py). |
| Nhân tố có phòng vệ · `candidate` | Ước lượng rủi ro chung, theo sản phẩm, theo vùng và theo ô. Tối đa hóa lợi thế nhỏ nhất so với chính sách chia đều có dự phòng trên hai mô hình khớp. |
| Chỉ gộp nhân tố · `pooled_only` | Giữ mô hình đã khớp nhưng bỏ tình huống tăng cú sốc chung. Chỉ đo trong thí nghiệm phát triển để tách hiệu ứng phòng vệ. |

Các quyết định được chốt trước khi sinh 1.200 hàng chấm. Mỗi hạt có một lịch sử, một bộ tỷ trọng cho mỗi phương pháp và hai kịch bản dùng cùng nhiễu. Hệ số phương sai cú sốc chung là 0,38 trong lịch sử, 0,60 khi chấm cơ sở và 0,90 trong phép thử thay đổi. Mức 0,90 là giả định thử nghiệm. Hệ số này không bằng tương quan giữa mọi cặp ô vì hai ô còn có thể chung sản phẩm hoặc vùng. [Bộ chọn](api.py) chỉ nhận dữ liệu tại thời điểm quyết định. Nó không nhận hạt, tên kịch bản, giá trị hệ số chấm hay nhiễu tương lai.

## Kết quả phát triển

Đơn vị tiền là triệu đồng mỗi năm. Điểm và phạt tính theo triệu đồng quy đổi mỗi năm. Mỗi hàng là trung bình theo 30 hạt 3201–3230, trừ cột cuối đếm số hàng vượt trần 11,5% trong 36.000 hàng chấm. Hai kịch bản dùng lại cùng 30 hạt. Không gộp thành 60 quan sát độc lập.

| Kịch bản | Phương án | Lợi nhuận sau phí | CVaR | Phạt | Điểm | Vượt trần |
|---|---|---:|---:|---:|---:|---:|
| Cơ sở | Chia đều có dự phòng | 428,43 | 499,54 | 224,79 | 203,64 | 1 |
| Cơ sở | LP lịch sử | 450,68 | 552,92 | 248,81 | 201,87 | 4 |
| Cơ sở | Nhân tố có phòng vệ | 443,82 | 531,05 | 238,97 | 204,85 | 3 |
| Cơ sở | Chỉ gộp nhân tố | 447,70 | 539,22 | 242,65 | 205,05 | 2 |
| Cú sốc mạnh | Chia đều có dự phòng | 428,14 | 572,54 | 257,64 | 170,50 | 18 |
| Cú sốc mạnh | LP lịch sử | 450,39 | 628,81 | 282,97 | 167,43 | 29 |
| Cú sốc mạnh | Nhân tố có phòng vệ | 443,52 | 606,28 | 272,83 | 170,70 | 21 |
| Cú sốc mạnh | Chỉ gộp nhân tố | 447,40 | 615,44 | 276,95 | 170,45 | 23 |

**Đối chiếu từng hạt.** Lấy điểm ứng viên trừ điểm đối chứng, sau đó tính khoảng t hai phía 95% trên 30 hiệu. Dung sai hòa là 10⁻⁸. Các cột làm tròn độc lập. Kết quả này chỉ dùng để phát triển. Tập xác nhận của [đợt nghiên cứu chung](../CONTRACT.md) được giữ riêng.

| Kịch bản và đối chứng | Hiệu trung bình | Khoảng 95% | Thắng / hòa / thua |
|---|---:|---:|---:|
| Cơ sở · LP lịch sử, so sánh chính | +2,985 | [2,133 đến 3,837] | 28 / 0 / 2 |
| Cơ sở · chia đều có dự phòng | +1,217 | [0,686 đến 1,747] | 23 / 0 / 7 |
| Cơ sở · chỉ gộp nhân tố | −0,201 | [−0,475 đến 0,072] | 11 / 1 / 18 |
| Cú sốc mạnh · LP lịch sử | +3,268 | [2,439 đến 4,098] | 30 / 0 / 0 |
| Cú sốc mạnh · chia đều có dự phòng | +0,200 | [−0,193 đến 0,594] | 15 / 0 / 15 |
| Cú sốc mạnh · chỉ gộp nhân tố | +0,248 | [0,001 đến 0,495] | 22 / 1 / 7 |

Ở phép so sánh chính, độ lệch chuẩn là 2,281, trung vị 2,938, phân vị 10% là 0,494, nhỏ nhất −0,619 và lớn nhất 8,117. [Tổng hợp](evidence/summary.json) lưu các thống kê này cho cả sáu dòng. Các khoảng phụ mang tính mô tả, chưa điều chỉnh cho nhiều phép so sánh.

### Điểm thay đổi vì đâu?

- **Lịch sử và ngoài mẫu.** LP dẫn ứng viên trong mẫu với 235,47 so với 232,58 điểm. Khi chấm cơ sở, thứ tự đảo chiều. Ứng viên chuyển trung bình 9,09% vốn, LP chuyển 18,24%. Phí tương ứng là 3,46 và 6,93. Ứng viên có CVaR thấp hơn LP nhưng vẫn cao hơn chia đều.
- **Đóng góp của phòng vệ.** Bỏ tình huống thứ hai làm điểm trung bình cơ sở tăng 0,201 nhưng khi cú sốc mạnh lại giảm 0,248. Không thể quy toàn bộ cải thiện so với LP cho bước phòng vệ. Tình huống thứ hai cũng không bao phủ mọi khả năng thay đổi tương quan.
- **Một lần phải sửa chia đều.** Hạt 3206 có một hàng lịch sử làm 1/24 mỗi ô bất khả thi. Cần chuyển ít nhất 29,963% quỹ, chịu phí 11,39. Cả ba phương pháp đều giữ nguyên lịch sử này. Sau sửa, không có vi phạm cứng khi lập phương án trong toàn bộ 30 hạt. Nếu chỉ xét 29 hạt không cần sửa như một phép kiểm bổ sung, mức hơn chia đều còn 1,147 điểm ở cơ sở và 0,138 khi cú sốc mạnh.
- **Phản ví dụ.** Ở hạt 3201 cơ sở, điểm ứng viên là 208,197 so với 208,816 của LP và 211,131 của phương án chỉ gộp nhân tố. Ở hạt 3228 khi cú sốc mạnh, ứng viên đạt 152,493, thấp hơn chia đều 153,968. Lợi thế trên hai mô hình khớp không bảo đảm lợi thế trên kịch bản chưa thấy.

### Phí và lựa chọn mức rủi ro

Chỉ thay một hệ số mỗi lần trên hạt 3201 cơ sở. Dùng lợi nhuận và CVaR để so sánh khi đổi mức phạt, vì bản thân thước đo điểm cũng thay đổi.

| Hệ số phạt | Phí chuyển | Vốn di chuyển | Lợi nhuận sau phí | CVaR |
|---:|---:|---:|---:|---:|
| 0 | 0,38% | 27,33% | 469,24 | 595,80 |
| 0,45 | 0,38% | 8,00% | 433,79 | 501,33 |
| 0,90 | 0,38% | 19,50% | 381,75 | 424,26 |
| 0,45 | 0% | 33,79% | 444,30 | 509,44 |
| 0,45 | 0,76% | 0% | 431,64 | 496,67 |

## Chạy và kiểm lại

Tại thư mục gốc, dùng môi trường đã cài theo hướng dẫn của kho. Mỗi lần chạy chọn một thư mục đầu ra mới.

```powershell
.venv/Scripts/python.exe -m pytest studies/portfolio -q
.venv/Scripts/python.exe -c "import lab, json; from studies.portfolio import api; r = api.run(3201, 'base'); print(r['explanation']); print(r['methods']); print(api.audit(json.loads(json.dumps(r))))"
$out = Join-Path ".cache/portfolio" ("run-" + [Guid]::NewGuid().ToString("N"))
.venv/Scripts/python.exe -m studies.portfolio.develop --out $out
```

Lượt lưu trong kho mất 19,63 giây trên một luồng, đỉnh tiến trình 121,21 MiB. Trung vị của một lần gọi `run` kèm đọc lại JSON và `audit` là 0,224 giây. Thời gian phụ thuộc máy. Lệnh cuối tạo ba tệp cùng tên như trong [thư mục bằng chứng](evidence/). Nếu gặp lỗi, chương trình ghi `failed.json` và trả mã khác 0.

Trong bản ghi, `historical_score` là điểm trên lịch sử, `fitted_min_gain` là lợi thế thấp nhất trên cặp mô hình ước lượng, `score` là điểm ngoài mẫu. `profit` là lợi nhuận sau phí, `fee` là phí, `turnover` là tỷ lệ vốn di chuyển. `mean_loss`, `max_loss`, `cvar` và `penalty` là lỗ trung bình, lỗ cao nhất, lỗ đuôi và điểm phạt. `violations` đếm lỗi cứng trước khi chấm, `breaches` đếm hàng vượt trần khi chấm. `raw_equal_breaches` và `repaired` mô tả chia đều trước sửa và việc sửa. Trong CSV, `gap` là độ chênh cận tuyệt đối, tính theo điểm cho các LP phân bổ và theo khoảng cách L1 cho phương án sửa. Chênh âm cỡ 10⁻¹³ do làm tròn số thực.

[Bộ kiểm](validator.py) đọc quyết định đã lưu và dựng lại dữ liệu, không gọi bộ giải. Ba bài nhỏ còn được đối chiếu với LP đầy đủ. [Kiểm thử mô hình](test_portfolio.py) và [kiểm tra bảng số liệu](test_evidence.py) có cả ca đổi sang nghiệm khả thi kém hơn rồi cập nhật điểm và mã băm. Chênh cận lớn nhất trên 30 ứng viên là 0,02314 triệu đồng quy đổi, trong ngưỡng 0,025 của bài toán hữu hạn.

## Bài tập tự kiểm · 10 điểm

1. **2 điểm.** Với lỗ 1, 2, 4, 10 đồng xác suất và mức 62,5%, tính CVaR, giải thích trọng số lẻ và kiểm bằng một ca mới trong `pytest`.
2. **3 điểm.** Tạo một hàng lỗ 16% cho 12 ô đầu và 8% cho 12 ô sau. Tính lượng vốn phải chuyển tối thiểu để đạt trần 11,5%, dựng tỷ trọng thỏa cả các điều kiện còn lại và kiểm bằng `verify_proof`.
3. **3 điểm.** Dựng lại so sánh chính từ `trials.csv`. Báo hiệu trung bình, khoảng t và số lần thua. Tách hiệu lợi nhuận khỏi hiệu phạt và tìm một hạt phản ví dụ.
4. **2 điểm.** Chứng minh vì sao cận trên ở [mục kiểm chứng](MODEL.md) đúng khi trộn các mặt phẳng. Thử sửa một trọng số trộn rồi kiểm lại sau khi cập nhật mã băm.

Mốc đối chiếu cho hai câu đầu là CVaR bằng 8 và tỷ lệ chuyển ít nhất 6,25%. Chỉ cho đủ điểm nếu có lập luận và mã kiểm tra. Không dùng dữ liệu tài khoản hay suy ra quy tắc điều chuyển thực tế từ bài tập.
