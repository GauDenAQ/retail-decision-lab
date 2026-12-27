# Bài thực hành P10 · Tại sao một khách có điểm dương vẫn bị loại?

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Dùng đúng bản mã ở thư mục gốc. Mọi con số dưới đây là ví dụ trên hạt phát triển 8801. Các phép thử thay quỹ chỉ phục vụ học tập. Hãy thử tự trả lời trước khi đọc phần đối chiếu.

```powershell
.venv/Scripts/python.exe -B -m research.uplift explain --seed 8801
.venv/Scripts/python.exe -B -m research.uplift frontier --seed 8801
.venv/Scripts/python.exe -B -m research.uplift run --seed 8801
```

## 1. Từ xác suất đến quyết định

Khách 41321 có lãi đóng góp 158,56864 nghìn đồng nếu duy trì hoạt động. Ba xác suất R dự báo lần lượt là 0,3104647343, 0,3379798570, 0,4257215743.

1. Tính lãi tăng thêm của hướng dẫn số và hẹn hỗ trợ sau phí 4 và 12 nghìn.
2. Dự đoán phương án tối ưu cho riêng khách này.
3. Đọc `portfolio_loss_if_forced_vnd`. Vì sao cả danh sách lại chọn không hỗ trợ người này?

**Đối chiếu.** Trừ xác suất đối chứng trước khi nhân lãi đóng góp, rồi trừ đúng một lần phí. Hai gói lần lượt cho **363 và 6.276 đồng** sau làm tròn. Nếu chỉ xét riêng người này và còn đủ tiền, hẹn hỗ trợ là tốt nhất. Khi tối ưu cả danh sách, buộc chọn hướng dẫn số làm mất 1.774 đồng so với phương án tối ưu. Buộc chọn hẹn hỗ trợ làm mất 143 đồng. Các con số đã gồm lợi ích của chính khách 41321 và chi phí cơ hội ở các khách còn lại. So sánh với khách 42232 được chọn hẹn hỗ trợ. Buộc bỏ khách 42232 làm mất 1.008 đồng.

## 2. Mở rộng quỹ có luôn hữu ích?

Đọc từng mức quỹ của T. Giải thích tính đơn điệu của điểm dự báo tối ưu và tìm phản ví dụ cho chính điểm khi chấm sau biến động.

| Quỹ nghìn đồng | Chi nghìn đồng | Lãi dự báo làm tròn từng lượt | Chấm cơ sở | Chấm cú sốc |
|---:|---:|---:|---:|---:|
| 0 | 0 | 0,000 | 0,00 | 0,00 |
| 768 | 768 | 4.953,053 | 6.125,82 | 911,36 |
| 1.536 | 1.536 | 7.693,519 | 9.872,90 | 158,78 |
| 3.072 | 3.072 | 9.868,596 | 13.228,66 | −4.399,43 |
| 6.144 | 3.604 | 9.981,707 | 13.646,78 | −6.111,97 |

**Đối chiếu.** Mọi nghiệm ở quỹ thấp vẫn khả thi khi nới quỹ, với cùng mô hình, hệ số phạt và hồ sơ. Vì vậy điểm dự báo tối ưu không giảm. Cú sốc làm đổi hàm chấm sau quyết định, nên điểm khi chấm có thể giảm. Quỹ là trần chi, không phải chỉ tiêu bắt buộc. Ở mức quỹ 6.144, T chỉ chi 3.604. Không dùng bảng này để chọn hồi cứu mức quỹ rồi gọi là chiến thắng trên dữ liệu chưa thấy.

## 3. Phân công không đều và phép đo

Một người quen kênh số có lãi đóng góp 160 nghìn đồng. Xác suất được phân công là (0,35, 0,50, 0,15). Trong ví dụ giả lập, ba kết quả tiềm năng cố định là (0, 1, 1), trong khi hồi quy trung gian cho (0,8, 0,2, 0,3). Chính sách chọn hẹn hỗ trợ. Tính AIPW cho ba khả năng phân công, rồi lấy kỳ vọng đúng xác suất.

**Đối chiếu.** Chênh dự báo trực tiếp sau phí là $160(0{,}3-0{,}8)-12=-92$ nghìn. Nếu nhánh được phân là đối chứng, cần trừ phần dư của đối chứng, cộng $160\times0{,}8/0{,}35$. Nếu phân hướng dẫn số, phần dư cả hai nhánh đang so đều bằng 0. Nếu phân hẹn hỗ trợ, cộng $160\times0{,}7/0{,}15$. Kỳ vọng bằng $-92+128+112=148$ nghìn, khớp $160(1-0)-12$. Sai số lớn trên từng người không mâu thuẫn với tính đúng trung bình. [Bài kiểm tra đại số](test_evaluation.py) còn thử các ca gây hại và không có tác động.

## 4. Tự ghép chênh theo cặp

Đọc [development.csv](development.csv) từ thư mục gốc. Đoạn Python này chỉ dùng thư viện chuẩn.

```python
import csv
from statistics import mean

print("Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận")
pairs = {}
with open("research/uplift/development.csv", encoding="utf-8", newline="") as f:
    for row in csv.DictReader(f):
        if row["environment"] == "future" and row["method"] in ("R", "T"):
            group = pairs.setdefault(int(row["seed"]), {})
            assert row["method"] not in group
            group[row["method"]] = row

assert sorted(pairs) == list(range(8801, 8833))
deltas = []
for group in pairs.values():
    r, t = group["R"], group["T"]
    assert r["frozen_sha256"] == t["frozen_sha256"]
    deltas.append(tuple(float(r[k]) - float(t[k]) for k in ("score_k", "aipw_k")))

print("Trung bình R trừ T", mean(x for x, _ in deltas))
print("Số lần hai phép đo khác dấu", sum(x * y < 0 for x, y in deltas))
```

Kết quả lần lượt là −104,079108 nghìn và 12 lần. Thử thay `future` bằng `null`. Hai chính sách có chênh bằng 0 theo bộ chấm ở toàn bộ 32 hạt vì hai phương án cùng chi trọn quỹ. AIPW vẫn dao động. Tại sao đếm dấu không còn hữu ích trong trường hợp này?

## Gợi ý thảo luận

- Nhật ký cho thấy mỗi người nhận một nhánh. Có thể chỉ ra chính xác người nào sẽ mất hoạt động vì liên hệ hay không?
- Vì sao cần chia theo người và mốc nhãn, dù số dòng lịch sử lớn?
- Người không đồng ý tiếp cận không thuộc nhóm nghiên cứu. Gặp phân khúc hoàn toàn thiếu nhánh đối chứng thì phải làm gì trước khi so sánh?
- Khi bối cảnh đổi, cân nhắc thử nghiệm có đối chứng quy mô nhỏ với quy tắc dừng chốt trước. Xem [thí điểm RDL-29](../../pilots/retention/README.md) để phân tích chi phí đo và rủi ro kết quả không chuyển sang kỳ tiếp theo.
