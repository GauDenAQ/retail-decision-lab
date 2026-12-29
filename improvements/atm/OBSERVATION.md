# Nếu được sửa lịch một lần nữa sau ngày 10

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Ưu tiên thử tiếp lịch chỉ cập nhật tồn và giữ dự phòng 10%.** Trong lần kiểm tra cuối, lịch này đạt 31–32 kỳ trên 32 ở từng hướng cầu muộn và rẻ hơn lịch khóa bốn ngày. Hạ dự phòng xuống 7,5% rẻ hơn nữa nhưng mất hai kỳ đạt khi cầu tăng từ ngày 10 và làm nhóm máy yếu nhất kém đi ở đường tăng theo nấc. Kết quả chỉ áp dụng cho các tình huống đã thử. Bài toán cầu thường và tăng từ ngày 7 vẫn chưa qua cổng P13.

Trong quy trình cũ, khi hết ngày 9 phải chốt cả ngày 10–13. Trong quy trình mới chỉ chốt ngày 10, rồi dùng giao dịch đã khép lại để chốt ngày 11–13. Mỗi phương án dùng tối đa 604 lượt, kể cả lượt trống. Lần sửa thứ tư tạm tính thêm 100 nghìn đồng mỗi kỳ. Không có số liệu về chi phí thay đổi quy trình ngoài mô phỏng.

[Thử thay mốc khóa](OBSERVATION_PROTOCOL.md) · [Kiểm tín hiệu mơ hồ](AMBIGUITY_PROTOCOL.md) · [Giảm dự phòng](RESERVE_PROTOCOL.md) · [Trở về P13](README.md)

## 1. Một ngày quan sát giúp giảm chuyến thừa

Trước khi mở mẫu mới, dùng [32 kỳ phát triển](observation_development.json) so hai cách chốt ngày 10. Cách thứ nhất giữ nguyên ngày đầu của lịch dự phòng. Cách thứ hai định giá phần tồn chuyển sang ngày 11 với hai hướng nhu cầu riêng biệt. Hai cách đều đạt 32/32 ở cả hai hướng sau khi cập nhật tín hiệu, nhưng phản ứng mạnh với cú sốc đẩy chi phí lên. Với cách thứ hai, giảm giá tìm từ 360 xuống 180, 72 và 36 đều giữ 32 kỳ đạt ở hướng tăng muộn. Giá 36 được chọn vì hạ chi phí trước phụ phí từ 58.992,13 xuống 57.823,06 nghìn đồng, đổi lại thêm trung bình 8,03 bó thiếu.

**Kiểm trên [32 kỳ chưa dùng trước đó](observation_challenge.json).** Các cột phí là nghìn đồng trên 14 ngày, đã cộng lần sửa thêm nếu có. Tiêu chuẩn là giao tối thiểu 98% nhu cầu cả mạng trong ít nhất 29/32 kỳ của mỗi hướng.

| Lịch | Đạt khi tiếp tục thấp | Lượt trống khi thấp | Phí khi thấp | Đạt khi tăng muộn | Phí khi tăng muộn |
|---|---:|---:|---:|---:|---:|
| p360, khóa bốn ngày | 32 | 2,69 | 54.034,66 | 0 | 69.943,00 |
| Lịch chính khóa bốn ngày | 32 | 3,22 | 54.732,84 | 0 | 69.832,91 |
| Dự phòng khóa bốn ngày | 32 | 75,78 | 62.868,59 | 30 | 57.440,28 |
| Chỉ cập nhật tồn, giữ trọng số 10% | 32 | 48,66 | 61.188,97 | 30 | 57.041,25 |
| Cập nhật tín hiệu, giá tìm 360 | 32 | 2,94 | 54.890,44 | 30 | 58.850,66 |
| Cập nhật tín hiệu, giá tìm 36 | 32 | 2,94 | 54.890,44 | 30 | 57.804,31 |

Từ lịch dự phòng sang bản chỉ cập nhật tồn, số kỳ đạt giữ nguyên, phí kể cả lần sửa giảm 1.679,63 khi cầu thấp và 399,03 khi tăng. Bản này không dùng số giao ngày 10 để dự báo lại mức cầu. Tồn cuối ngày đã chứa thông tin có ích. Bản dùng tín hiệu giá 36 tiết kiệm thêm khi tiếp tục thấp nhưng đắt hơn khi tăng muộn và có rủi ro ra quyết định sai do một ngày bất thường.

So trực tiếp bản giá 36 với dự phòng, chi phí **trước** phí sửa giảm 8.078,16 khi thấp và tăng 264,03 khi tăng muộn. Nếu p là tỷ trọng tăng muộn trong hai hướng, mức sẵn lòng trả cho lần sửa bằng 8.078,16 − 8.342,19 × p nghìn đồng. Với phí giả định 100, ngưỡng hòa vốn của p khoảng 95,64%. Hệ số này chỉ phản ánh hai hướng và các đơn giá mô phỏng. Tần suất thực tế chưa biết.

## 2. Tín hiệu sát ngưỡng làm hỏng quyết định

Kỳ thứ 10 trong [sổ lần thử mới](observation_challenge.json) có tín hiệu 0,99089. Quy tắc yêu cầu tín hiệu ít nhất 1 mới chuyển sang nhánh cao. Máy không hụt bó nào trong ngày 10, nhưng lịch ba ngày sau thiếu tới 1.482 trên 8.499 bó yêu cầu toàn kỳ. Trong chính kỳ này, bản dự phòng thiếu 63 bó và bản chỉ cập nhật tồn thiếu 70. Nhìn tổng 30/32 che khuất việc lịch giá 36 cứu một kỳ và đánh mất một kỳ so với dự phòng.

Giữ hai ngưỡng có sẵn của mô hình. Dưới 0,75 theo hướng giảm. Từ 1 trở lên theo hướng tăng. Ở khoảng giữa, giữ cả hai hướng với trọng số bật tăng 10% và chỉ cập nhật tồn. [Thử trên 32 hạt khác](ambiguity.json) và giữ một lịch giống hệt đến hết ngày 10 cho mọi bản được sửa thêm.

| Số kỳ đạt trong 32 | Dự phòng khóa bốn ngày | Một ngưỡng | Hai ngưỡng | Chỉ cập nhật tồn |
|---|---:|---:|---:|---:|
| Giảm kéo dài | 32 | 32 | 32 | 32 |
| Tăng từ đầu ngày 10 | 31 | 30 | 31 | 30 |
| Ngày 10 trở lại mức gốc, ngày 11 tăng | 32 | 13 | 30 | 31 |
| Chỉ tăng sau lần quan sát cuối | 32 | 0 | 0 | 31 |

Ở đường tăng theo nấc, 18 kỳ rơi vào khoảng mơ hồ. Giữ dự phòng trong khoảng đó giúp tăng từ 13 lên 30 kỳ đạt. Khi cú sốc đến sau lần quan sát cuối, các phương pháp không thể biết trước. Phương án giảm dự phòng theo tín hiệu đã cam kết chính lịch dùng cho đường cầu thấp. **Loại cả hai lịch dựa vào ngưỡng khỏi đề xuất cho trường hợp chưa biết ngày đổi chế độ.** Dùng lịch chỉ cập nhật tồn làm đối chứng mạnh cho vòng tiếp theo.

Kết quả từng vòng dùng các nhóm hạt tách rời nhau. Không trộn các hướng vốn cùng hạt, không cộng các vòng vào một tỷ lệ thành công. Giá tìm cao thấp chỉ điều khiển tối ưu. Mọi khoản thiếu khi chấm đều tính 12 nghìn mỗi bó.

## 3. Có nên giảm tiếp dự phòng ở ngày 11?

Với phương án chỉ cập nhật tồn, giữ nguyên giả thuyết tăng ở ngày 10 với trọng số 10%. Tại mốc sửa ngày 11, thay trọng số cho ba ngày cuối bằng 2,5%, 5%, 7,5% hoặc 10%. Trọng số dùng để cân hai chi phí dự báo, không quy định tỷ lệ chuyến phải để dành. Khi tổng hợp, xếp các máy có cầu dương theo mức giao của từng máy rồi lấy trung bình 10% thấp nhất trong từng kỳ.

Trên [32 kỳ phát triển](reserve_development.json), mức 2,5% có hướng chỉ đạt 15/32. Mức 5% có hướng đạt đúng 29/32 nhưng làm nhóm yếu mất hơn 3 điểm phần trăm. Mức 7,5% làm nhóm yếu mất 1,071 điểm khi tăng theo nấc và 1,041 điểm khi tăng sau lần quan sát cuối, vượt giới hạn tự đặt 1 điểm. Giữ 10% và đo thêm mức sát biên 7,5% như [quy tắc đã khóa](RESERVE_PROTOCOL.md).

**Mẫu kiểm tra cuối gồm [32 kỳ khác](reserve_stock.json).** Mỗi ô của ba cột giữa lần lượt ghi số kỳ đạt và chi phí bình quân, nghìn đồng sau phí giả định. Cột cuối so mức giao của nhóm 10% máy yếu giữa hai lịch chỉ cập nhật tồn, đơn vị điểm phần trăm.

| Hướng | Dự phòng khóa bốn ngày | Sửa ngày 11 với 10% | Sửa ngày 11 với 7,5% | 7,5% trừ 10% ở nhóm yếu |
|---|---:|---:|---:|---:|
| Tiếp tục thấp | 32 · 62.637,53 | 32 · 60.943,72 | 32 · 60.379,97 | 0,000 |
| Tăng từ ngày 10 | 30 · 57.499,53 | 31 · 57.152,97 | 29 · 56.747,53 | −0,818 |
| Tăng theo nấc | 31 · 58.009,25 | 31 · 57.200,47 | 30 · 56.716,13 | −1,058 |
| Tăng sau quan sát cuối | 31 · 58.851,94 | 31 · 57.311,78 | 30 · 56.841,28 | −0,978 |

**Quyết định.** Giảm còn 7,5% tiết kiệm bình quân từ 405,44 tới 563,75 nghìn mỗi kỳ tùy hướng. Cận dưới của khoảng t ghép cặp 95% cho phần tiết kiệm dương ở cả bốn hướng. Tuy nhiên số kỳ đạt giảm hai ở hướng tăng ngày 10, vượt mức cho phép một kỳ. Nhóm máy yếu giảm quá 1 điểm phần trăm ở hướng tăng theo nấc. Không hạ trọng số theo kết quả này.

So với dự phòng khóa bốn ngày, lịch 10% tiết kiệm từ 346,56 tới 1.693,81 nghìn sau phí sửa. Với cùng lịch và dữ liệu, **446,56 nghìn đồng mỗi kỳ** là mức phí bổ sung hòa vốn thấp nhất trong bốn hướng, dựa vào chi phí bình quân. Mức này chưa tính thời gian điều xe, việc chốt tuyến chậm hoặc các hạn chế nhân lực. Chỉ chấp nhận mức phí thực tế sau khi xác minh những khoản đó.

**Giới hạn.** Khi cú sốc đến sau lần quan sát cuối, lịch 10% rẻ hơn nhưng nhóm máy yếu mất 1,163 điểm phần trăm so với dự phòng khóa bốn ngày. Trong 31 kỳ đạt hướng này vẫn có 23 kỳ có máy giao dưới 90%. Khi nhu cầu thấp, lịch 10% còn 49,06 lượt trống mỗi kỳ. Quy tắc giảm tối đa một điểm được đặt để so trọng số nhẹ hơn với 10%. Nếu dùng thêm quy tắc này để bảo vệ mức phục vụ của lịch dự phòng cũ, chính lịch 10% cũng trượt. Vì vậy chỉ giữ làm mốc nghiên cứu. Chưa có phương án thắng cả chi phí, số kỳ đạt và bảo vệ từng máy.

## Chạy và kiểm tra

Từ gốc kho, lệnh đầu trả lịch năm lần chốt của một kỳ cùng sổ quyết toán. Chọn các hướng `shift`, `late`, `ramp`, `unseen`. Các lệnh tiếp theo tái tạo từng phép thử. Tùy chọn `--prices` chỉ dùng ở giai đoạn phát triển.

```shell
python -B -X utf8 -m improvements.atm.dispatch 1 --scene unseen
python -B -X utf8 -m improvements.atm.observation development
python -B -X utf8 -m improvements.atm.observation development --prices
python -B -X utf8 -m improvements.atm.observation challenge
python -B -X utf8 -m improvements.atm.ambiguity
python -B -X utf8 -m improvements.atm.reserve development
python -B -X utf8 -m improvements.atm.reserve stock
python -B -X utf8 -m pytest -q improvements/atm/check.py
```
