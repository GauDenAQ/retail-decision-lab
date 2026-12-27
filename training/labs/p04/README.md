# P04 · Phân bổ hạn mức trong giới hạn vốn và tổn thất

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Bạn được giao 10 hồ sơ giả lập.** Hãy chọn một hành động cho từng hồ sơ để tổng thu ròng tăng thêm trong 12 tháng cao nhất. Có thể giữ nguyên cả danh mục. Phải kiểm tra vốn toàn danh mục, vốn từng vùng, tổn thất kỳ vọng và số lượt rà soát ngay khi lập kế hoạch. Đây là bài tập ngoại tuyến, không dùng cho quyết định tín dụng thật.

## Tạo đề và thử chấm

Từ gốc kho, chạy bằng Python 3.10. Bài này chỉ dùng thư viện chuẩn. Nếu chưa kích hoạt môi trường, thay `python` bằng `.\.venv\Scripts\python.exe` trên Windows.

```powershell
python -m training.labs.p04.cli new --seed 42 --out runs/class_p04
python -m training.labs.p04.cli grade --case runs/class_p04/case.json --submission runs/class_p04/submission.json
```

Lệnh đầu tạo đúng hai tệp. Giữ nguyên `case.json`. Trong `submission.json`, thay mọi `null` ở trường `action` bằng một trong các chuỗi hợp lệ. Giữ nguyên `case_sha256` và `disclaimer`. Mỗi dòng chỉ có `id` và `action`. Ví dụ một dòng sau khi điền là `{"id":"H01","action":"keep"}`. Có thể đổi thứ tự các dòng. Không nộp số tiền, điểm tự tính hay mã chương trình.

Lệnh chấm ngay sau khi tạo đề sẽ **trượt có chủ đích** vì chưa điền quyết định. Điền đủ rồi chạy lại lệnh thứ hai. Đọc `score`, `passed` và `feedback` trong JSON UTF-8. Mã thoát 0 khi đạt, 1 khi trượt hoặc gặp lỗi. Các lệnh tạo tệp từ chối ghi đè. Muốn làm đề khác, dùng thư mục mới và seed nguyên từ 0 đến 2.147.483.647.

## Đọc hồ sơ và chọn hành động

Đơn vị tiền có hậu tố `_k` là **nghìn đồng**. Tỷ lệ có hậu tố `_bp` tính bằng điểm cơ bản, chia cho 10.000 để được hệ số. Vùng A, B, C chỉ dùng để giới hạn tập trung. `eligible` và `room_k` là điều kiện đầu vào giả lập, không được suy ngược từ vùng hay từ kết quả chấm.

| Hành động | Điều kiện | Tác động |
|---|---|---|
| `keep` | Luôn hợp lệ | Giữ nguyên. Mọi đại lượng tăng thêm bằng 0. |
| `review` | `eligible = true` | Chiếm một lượt rà soát. Giá trị thông tin `info_k` trừ 12. Vốn và EL tăng thêm bằng 0. |
| `low` | Đủ điều kiện và mức tăng không vượt `room_k` | Tăng 20% hạn mức cũ. PD bằng `pd_bp` chia 10.000. |
| `high` | Như trên, kiểm riêng mức tăng cao | Tăng 50% hạn mức cũ. Cộng 100 điểm cơ bản vào `pd_bp` trước khi chia 10.000. |

Nếu `eligible = false`, bắt buộc chọn `keep`. Một người không thể vừa tăng vừa rà soát. Hồ sơ đủ điều kiện nhưng hết dư địa vẫn được rà soát. Việc rà soát chỉ mang lại thông tin.

## Tính tay trước khi tối ưu

Với hai hành động tăng, tính **theo đúng thứ tự** dưới đây. Đặt R(x) là làm tròn đến số nguyên gần nhất, đúng nửa thì làm tròn lên. Chẳng hạn R(12,5) = 13. Không dùng trực tiếp quy tắc làm tròn về số chẵn khi gặp nửa đơn vị. Các hệ số trong `terms` cố định cho phiên bản đề này.

1. Mức tăng Δ bằng phần nguyên của `old_k` nhân 0,20 hoặc 0,50. Loại hành động nếu Δ ≤ 0 hoặc Δ > `room_k`.
2. Đặt u = `use_bp` / 10.000 và q = `draw_bp` / 10.000. Dư nợ kỳ vọng D = R(Δ × u × q). Chỉ làm tròn sau khi nhân cả ba thừa số.
3. Dư nợ quy ước khi vỡ nợ EAD = D + R(0,31 × (Δ − D)). Khoản chưa rút vẫn có thể tạo rủi ro.
4. Vốn K = R(0,12 × EAD). Tổn thất kỳ vọng EL = R(EAD × PD × 0,48), với PD là xác suất vỡ nợ của bậc đang xét.
5. Thu ròng V = R(0,083 × D) − R(0,10 × K) − 9 − EL. Chỉ trừ EL một lần. Không làm tròn lại các tổng danh mục.

**Ví dụ H01 của seed 42 nếu thử bậc thấp.** Hạn mức cũ 19.000, dư địa 9.500 nên Δ = 3.800 hợp lệ. Với u = 0,78 và q = 0,65, ta có D = R(1.926,6) = 1.927. EAD = 1.927 + R(0,31 × 1.873) = 2.508. Vốn bằng 301. Với PD = 3%, EL bằng 36. Thu ròng bằng 160 − 30 − 9 − 36 = **85**. Đây là phép tính một lựa chọn, chưa cho biết có nên lấy lựa chọn ấy trong danh mục.

## Ràng buộc và cách chấm

Mỗi mã xuất hiện **đúng một lần**, kể cả hồ sơ giữ nguyên. Mọi mức bằng trần đều hợp lệ. Chỉ cần vượt 1 đơn vị ở bất kỳ trần nào là trượt.

| Đại lượng cộng từ các quyết định | Trần |
|---|---:|
| Tổng K | 1.800 |
| Tổng K riêng từng vùng A, B, C | 780 mỗi vùng |
| Tổng EL | 165 |
| Tổng lượt `review` | 2 |

Bộ chấm tự dựng lại đề từ seed, tính lại K, EL và V, rồi tìm giá trị tối ưu V* của tổng thu bằng liệt kê theo vùng. Không đọc tệp đáp án. Nhiều danh mục có thể cùng đạt tối ưu.

| Trường hợp | Điểm và kết quả |
|---|---|
| Đề bị sửa, sai cấu trúc, sai mã, thiếu hoặc trùng hồ sơ, hành động không hợp lệ, vi phạm ràng buộc cứng | 0 điểm, trượt |
| Hợp lệ và V* > 0 | Phần nguyên của 100 × max(0, tổng V) / V* |
| Hợp lệ và V* = 0 | 100 nếu tổng V = 0, ngược lại 0 |
| Đạt yêu cầu | Ít nhất 80 điểm và không vi phạm cứng |
| Tối ưu | 100 điểm |

Khi đủ dữ liệu, `totals` cho biết vốn tổng, vốn theo vùng, EL, số lượt rà soát và thu ròng. Với nghiệm khả thi, `optimum_k` cho giá trị mục tiêu chuẩn. Nếu điểm thấp, thử thay một phương án cao bằng hai phương án thấp hoặc đổi người được rà soát. Hãy so cả phần thu tăng và từng hạn mức còn lại.

Tệp nộp phải là JSON UTF-8 tối đa 128 KiB. Bộ đọc từ chối khóa trùng, số thực, NaN và vô cực. Bộ chấm chỉ đọc dữ liệu, không thực thi mã học viên. SHA-256 giúp ghép đề với bài nộp. Bộ chấm còn so toàn bộ đề với bản tái tạo nên tính lại mã băm sau khi sửa trần cũng bị phát hiện. Mã băm không xác thực danh tính. Nếu cần giao đúng một seed, giảng viên phải giữ đề gốc để chấm vì một cặp đề và bài hợp lệ khác seed vẫn là một bài tập hợp lệ khác.

## Sau khi tự thử

```powershell
python -m training.labs.p04.cli solve --case runs/class_p04/case.json --out runs/class_p04/answer.json
python -m training.labs.p04.cli grade --case runs/class_p04/case.json --submission runs/class_p04/answer.json
python -m unittest training.labs.p04.test_p04_classroom -v
```

Lệnh `solve` tạo một bài nộp mẫu riêng. [Lời giải và chứng minh](answers/README.md) giải thích cách tìm nghiệm. [Kiểm thử](test_p04_classroom.py) có bộ tính độc lập bằng Decimal và vét cạn.

## Câu hỏi bảo vệ và mở rộng

- Vì sao tổng vốn dưới 1.800 vẫn có thể trượt? Tạo trường hợp chỉ vi phạm vùng, rồi sửa đúng một hành động để hợp lệ.
- Tại sao không thể xếp hạng theo thu ròng từng hồ sơ rồi chọn hết từ cao xuống? Chỉ ra một tổ hợp thay thế tốt hơn và giải thích tài nguyên nào khan hiếm.
- Nếu chỉ xét EL như một giới hạn, bỏ EL khỏi công thức thu sẽ thay đổi mục tiêu thế nào? Nếu trừ EL thêm ở cuối danh mục thì sao?
- Trên bản thực hành mở rộng riêng, tăng số hồ sơ mỗi vùng từ 3 lên 6 rồi 12. Nén trạng thái có cùng vốn, EL và số lượt rà soát. Loại trạng thái bị một trạng thái khác dùng ít hoặc bằng mọi nguồn lực và thu không thấp hơn. Chứng minh quy tắc loại an toàn, so khớp vét cạn ở cỡ nhỏ rồi đo thời gian, bộ nhớ, số trạng thái giữ lại và sai lệch mục tiêu. Không thay cấu trúc đề dùng để chấm.

Bài học rút gọn từ [P04 của Retail Decision Lab](../../../projects/P04/README.md). Bài gốc có bộ sinh hồ sơ, dự báo và chấm sau biến động. Bài này cố định điều kiện đủ, dùng tỷ lệ tăng, giới hạn và quy tắc làm tròn riêng để kiểm tra quyết định tại thời điểm lập kế hoạch. Tất cả là giả định đào tạo, không phải quy định hay tham số ngân hàng.
