# Bàn giao kỹ thuật · P07 chi phí giữ hẹn

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

[Đọc kết quả](README.md) · [Giả định chốt trước phép tính mới](PROTOCOL.md) · [Dữ liệu từng ca](cases.json) · [Tổng hợp](summary.csv)

## Ranh giới bằng chứng

- Chỉ dùng 30 hạt phát triển 19701–19730 cỡ `small` thuộc [gói đã kiểm](../../research/shift_assignment/development/manifest.json). RDL205 bắt đầu sau khi đã xem kết quả P07 và phụ lục RDL201. Cấm gọi đây là mẫu xác nhận. Không đưa các lịch giải lại khi đo độ lặp vào tập này.
- Dùng đúng bốn lịch từ mỗi lần chốt đã lưu. Thời gian giới hạn và cách phá hòa trong lần giải khác có thể cho lịch khác. Khi đổi phiên bản hoặc đầu vào cần lập nhóm bằng chứng mới.
- Các trường thời lượng tương lai và điểm thực hiện không có trong chữ ký hàm quyết định. Kho ZIP có cả lịch và kết quả. `study.select_fields` chỉ chuyển thông tin công khai, trước khi chấm có bước lưu mọi lựa chọn trong bộ nhớ. Trình kiểm đối chiếu dấu, toàn bộ lịch và điểm với [bộ kiểm trước](../shift_review/README.md).
- Hệ số 14.000 trừ thêm cho hẹn hủy hoặc chậm quá ngưỡng. So riêng tổn thất do khách **đã phục vụ** nhưng bắt đầu trễ là câu hỏi khác. Không thay đổi điều kiện trễ giữa bước dự báo và bước chấm.

## Nạp dữ liệu cho giao diện

Đọc JSON UTF-8, phiên bản `appointment-cost/1`, số tiền đồng mô phỏng trên ca. Giao diện phải hiện trường `notice`, tên kịch bản và đơn vị. Nên để người dùng chọn lịch trước khi mở bảng sau ca, dù cả hai phần được lưu trong một tệp để dùng ngoại tuyến. Tệp này không bảo mật đáp án.

Tệp `cases.json` có 120 phần tử `cases`, ứng với 90 bộ đầu vào và lịch khác nhau. Mỗi phần tử có `seed`, `scenario`, `visible_hash` (băm JSON chuẩn của `problem` và bốn `routes`), `cohort` (số hẹn cũ chưa bắt đầu), `expected_locked` (điểm kỳ vọng các việc đã khóa), `plans`, `rules`, `realized`. Luật giả định `I` hoặc `C` khác với quy tắc chọn `R`. Các chuỗi phân số dạng `a/b` hoặc `a` nguyên giữ nguyên độ chính xác. Không dùng `parseFloat("1/5")` để đọc phân số.

| Đường dẫn trong một ca | Nội dung |
|---|---|
| `plans[k][m].score` | Kỳ vọng cả ca theo luật m của lịch k, đã gồm phần khóa |
| `plans[k][m].cancelled` | Kỳ vọng số hủy trên nhóm hẹn cố định |
| `plans[k][m].delayed[i]` | Kỳ vọng số đã phục vụ nhưng bắt đầu trễ hơn ngưỡng phút `delays[i]` |
| `plans[k][m].bad[i]` | Hủy cộng trễ, mỗi hẹn đếm một lần |
| `rules[r].selected[i][j]` | Lịch đã chọn cho `delays[i]` và `fees[j]` |
| `rules[r].segments[i]` | Các mốc thay đổi đường bao theo phí không âm ở ngưỡng `delays[i]` |
| `realized[k]` | Các trường điểm, hủy, trễ và bất lợi thực hiện trên đường lưu, đều là số nguyên |

Lịch mặc định tra theo `i = delays.indexOf(30)`, `j = fees.indexOf(14000)`, `r = "R"`. Đọc nguồn lịch trong `methods`. Trường `realized` chỉ dùng để chấm sau khi đã chọn. Để minh họa, các ca `19710 absence`, `19725 absence`, `19719 absence` lần lượt thể hiện đổi quyết định theo phí, chọn P07 gốc và một ca thua.

Với phí nguyên bất kỳ, tìm mốc `at` lớn nhất không vượt phí. Tại đúng mốc dùng `point`, ngoài mốc dùng `after` đến sát mốc kế tiếp. Các khóa `tied` và `after_tied` liệt kê mọi lịch hòa. Với R, `active` và `after_active` là luật cho lợi thế thấp nhất tại mốc và ngay sau mốc. Nếu hai luật bằng nhau, ghi I. Với I hoặc C, hai trường chỉ ghi chính luật đó. Một mốc tại 0 luôn có mặt. Mã JavaScript tối thiểu để tránh làm tròn trước khi so sánh như sau.

```js
function selectSchedule(caseRow, rule, delayIndex, fee) {
  if (!Number.isSafeInteger(fee) || fee < 0) throw RangeError("fee")
  const parts = caseRow.rules[rule].segments[delayIndex]
  for (let i = parts.length - 1; i >= 0; --i) {
    const entry = parts[i]
    const [a, b = 1n] = entry.at.split("/").map(x => BigInt(x))
    const diff = BigInt(fee) * b - a
    if (diff >= 0n) return diff === 0n ? entry.point : entry.after
  }
  throw RangeError("missing zero")
}
```

## Đọc bảng tổng hợp

`summary.csv` có 420 dòng dữ liệu từ 4 tình huống × 5 ngưỡng × 3 mức phí × 7 chính sách. Một dòng là trung bình hoặc số đếm của đúng 30 ca. Bảy chính sách gồm ba quy tắc chọn và bốn lịch cố định. Đơn vị của các trường số hẹn là hẹn/ca. Chênh lệch luôn so với `reference`. Bảng làm tròn tối đa sáu chữ số thập phân.

- `expected_score`, `expected_bad`, `expected_utility` tính kỳ vọng theo luật của kịch bản, I trừ `cluster` sử dụng C. `expected_gain` là chênh lệch kỳ vọng sau trừ phí bổ sung. `expected_worst_gain` lấy lợi thế nhỏ hơn dưới hai luật **từng ca rồi mới tính trung bình**.
- `score`, `bad`, `utility` là số thực hiện. `score_change`, `bad_change`, `gain` là chênh lệch tương ứng. Thắng, hòa, thua, ca xấu nhất, thấp nhất và cao nhất đều xét `gain`. `money_wins_more_bad` đếm ca tăng điểm tiền nhưng tăng số hẹn bất lợi.
- `model_upper` là kỳ vọng tốt nhất nếu biết luật, `model_gap` là khoảng cách từ kỳ vọng của lịch chọn. `path_upper` và `path_gap` làm tương tự với kết quả đã mở của cả bốn lịch.
- `expected_negative` đếm ca có lợi thế kỳ vọng âm dưới luật của kịch bản. `negative_in_some_model` đếm ca có ít nhất một trong hai luật cho lợi thế kỳ vọng âm. Các cột `pick_*` đếm lựa chọn sau phá hòa.

## Biên bản kiểm

- [Kiểm thử](test_choice.py) gồm 75 lịch nhỏ, mọi đường tương thích trong hai luật, độ trễ đúng ngưỡng, bài tự tính, trường dữ liệu ẩn, đổi luật bất lợi và hòa chỉ tại một điểm. [Kiểm tích hợp](test_study.py) đổi giả điểm và nhãn, thử xóa mốc, kiểm hai phía của ngưỡng không nguyên và khớp cặp tín hiệu.
- `python -B -X utf8 -m pytest -p no:cacheprovider -q quality/appointment_cost` trả mã 0, 30 kiểm thử qua.
- `python -B -S -X utf8 -m quality.appointment_cost.readback` trả mã 0. Trình đọc độc lập đối chiếu 4.151 mốc bao gồm gốc, 23.494 điểm kiểm trên các đường và 420 dòng tổng hợp. Lệnh này chỉ kiểm tính nhất quán của bản xuất.
- `python -B -X utf8 -m quality.appointment_cost --check` trả mã 0, khớp tệp sau chuẩn hóa LF. Phiên một lõi, một luồng số. Cộng 120 lượt tính kỳ vọng và đường bao mất 3,450 giây, trung bình 28,75 ms/lượt. Đọc đầu vào và chốt lựa chọn mất 3,936 giây. Toàn bộ dựng lại có chấm, kiểm và tạo nội dung tệp trong bộ nhớ mất 20,092 giây thực, 19,297 giây CPU. Không bao gồm khởi động trình thông dịch, so byte cuối hoặc tạo mới bốn lịch. Máy khác có thể khác.
- Đã chạy đoạn JavaScript tra cứu bên trên bằng Node, khớp đủ 5.400 lựa chọn từ 120 ca × 3 quy tắc × 5 ngưỡng × 3 mức phí. Không cần Node để kiểm Python.
- `--write` chỉ tạo hai tệp dữ liệu tại đúng thư mục mô-đun khi cả hai chưa tồn tại. Không ghi đè. Các lệnh đọc không cần tạo lại tệp.

| Tệp | SHA-256 sau chuẩn hóa LF |
|---|---|
| PROTOCOL.md | `05235345e3eb0866554d561e2656ea4ac0795fd90bddc73abe26b48e1d1f729a` |
| cases.json | `54a4494747112c2460e8536038b4db881abdcb61acda53defc52f92de8aa15e7` |
| summary.csv | `8f524fbe5c0e4b9e208f091955bf916f78104367272720241d83a9ea7f3c49b7` |
