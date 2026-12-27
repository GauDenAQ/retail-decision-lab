# Một đầu vào khác dấu có làm thay đổi kế hoạch?

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Có ba câu hỏi riêng.** Hạt `98001`, cấu hình `smoke`, 80 hồ sơ và 172 phương án liên hệ là phạm vi duy nhất của phép đo này. Xem [hồ sơ và công thức sổ](README.md). Đơn vị tiền là nghìn đồng. Dự báo và quyết toán của lịch liên hệ dành cho 30 ngày. Mục tiêu danh mục P02 tính theo năm và mục tiêu tái tục P03 theo kỳ hạn, không cộng trực tiếp hai mục tiêu đó vào sổ.

| Câu hỏi | Lệnh từ gốc kho | Điều kiện |
|---|---|---|
| Dựng lại đúng hồ sơ công khai được lưu? | `python -B -X utf8 -m quality.settlement_review --public` | Chấp nhận khi mọi dấu và giá trị bắt buộc trong hồ sơ khớp. Mã 1 ngay ở lỗi đầu tiên. |
| Với hai lịch giữ nguyên, có nhận diện và giải thích được toàn bộ sai khác đã đo? | `python -B -X utf8 -m quality.settlement_review --diagnose` | Mã 0 cho `exact` hoặc `known_numeric_variant`. Mã 1 nếu chưa đủ bằng chứng. Đọc `public_match` và `public_error` kể cả khi mã thoát là 0. |
| Giải mới có tìm lại đúng lựa chọn ấy? | `python -B -X utf8 -m quality.settlement_review.trial` | Chạy bộ giải trong bộ nhớ sau chẩn đoán. So từng lựa chọn nguồn, thứ tự liên hệ, kênh, nhân viên, hàng chờ, ưu tiên và số tiền mới. Không tạo hồ sơ lần chạy. |

Cả ba lệnh dùng cùng môi trường theo `requirements.lock`. Khi CI cần bảo toàn bản cũ, chạy `--public` ở môi trường tham chiếu. Ở ma trận khác, chạy `--diagnose` và `python -B -X utf8 -m pytest -p no:cacheprovider -q quality/settlement_review`. Kiểm thử đòi hỏi `--public` vẫn từ chối đúng dấu đầu vào P03 ở từng biến thể đã nhận diện. Không dùng `|| true` hoặc tự hạ xuống một chế độ khác. Muốn kiểm quyết toán thực sự đã ghi trên đĩa phải dùng chế độ [RUN](README.md), vì bản công khai chỉ lưu đầu vào và hai lịch.

## Điều đo được

[Đợt kiểm trên bốn máy](https://github.com/GauDenAQ/retail-decision-lab/actions/runs/52108942407) ghi dấu của môi trường và từng đầu vào trong [matrix.json](matrix.json). Cùng NumPy 2.2.6, SciPy 1.15.3, orjson 3.11.5, CPython x86-64. Bản tham chiếu cục bộ dùng Windows 3.10.7. Các bảng dưới đây đối chiếu với bản tham chiếu.

| Môi trường được đo | `--public` | Kết quả `expm1` P03 khác trong 117 lần | Số dòng đề xuất có ít nhất một số tiền khác | Số ô tiền khác khi cộng từng lịch |
|---|---|---:|---:|---:|
| Windows 3.10.7 và 3.10.11 | 0 | 0 | 0 | 0 |
| Windows 3.13.17 | 1 tại `P03.input_sha256` | 47 | 5 | 5 |
| Ubuntu 3.10.22 và 3.13.18, đợt đầu | 1 tại `P03.input_sha256` | 31 | 21 | 0 |

[Đợt đối chiếu tiếp theo trên cả bốn máy](https://github.com/GauDenAQ/retail-decision-lab/actions/runs/52110483673) tại mã `ef9a3f98b60e05bcb5379ff3ba37e5e44a9bfb0c` đã qua kiểm. Sau mốc này, bổ sung so mục tiêu biểu phí cố định P02 và sáu ca kiểm thử. Bản bổ sung đã qua 118 phép thử, chẩn đoán và giải mới cục bộ trên Windows 3.10.7 và 3.13.17. Lần chạy trước không thay thế việc kiểm lại bản bổ sung trên Linux.

Cột cuối đếm trường số thực, kể cả trường lặp `preferred_net`. Các số thứ tự của dòng đề xuất được tính từ 0 trong `offers`. Mỗi lịch có 33 lượt. Giữ nguyên lịch, phương án phối hợp vẫn nhỉnh hơn khoảng 0,986 theo dự báo và kém khoảng 3,214 khi chấm mô phỏng. Tất cả trường tiền thay đổi đều giữ dấu và giá trị sau làm tròn đến đồng theo quy tắc nửa đơn vị làm tròn ra xa 0. Chỉ kiểm tra tính nhất quán sau làm tròn là chưa đủ.

- **Windows 3.13.17.** Trong 47 giá trị `math.expm1` thay đổi, 44 lệch một bước nhị phân, 3 lệch hai bước. Có 12 trường tiền ở lựa chọn P03 thay đổi, mức lớn nhất 3,411 × 10⁻¹². Năm dòng 158–162 có tổng cộng 14 trường khác. Cả hai lịch chọn dòng 160. Khi chấm lại từng liên hệ, 12 trường khác nhau. Sau cộng sổ, độ lệch tuyệt đối lớn nhất là 2,8422 × 10⁻¹⁴.
- **Ubuntu, đợt đầu.** Cả 31 giá trị `expm1` lệch một bước. Có 15 trường tiền của lựa chọn P03 thay đổi, mức lớn nhất 5,685 × 10⁻¹³. Năm dòng P03 là 147–149, 161 và 162, đều không được chọn. Tuy vậy, còn 16 dòng P02 thay đổi. Tổng cộng 69 trường tiền khác ở 21 dòng, tối đa 2,665 × 10⁻¹⁵. Lịch phối hợp dùng các dòng 14, 74, 137. Lịch gỡ trùng dùng 138, 74, 14. Dòng 2 của cả hai lịch còn chịu sai khác hệ số nhu cầu. Tổng cộng 34 trường tiền ở cấp liên hệ khác nhau, tối đa 5,330 × 10⁻¹⁵. Khi cộng, toàn bộ trường của bảng tổng khớp chính xác.
- **Điều chưa suy ra.** Các phép đo khoanh vùng được phép toán và các giá trị khác nhau. Chưa cô lập được nguyên nhân ở cấp thư viện toán, tập lệnh máy hay bản dựng Python. Không quy lỗi cho riêng BLAS hoặc hệ điều hành. Không suy rộng sang hạt khác, môi trường khác hay mọi nghiệm tối ưu.

Các mức cực đại trên được làm tròn tăng ở chữ số cuối khi cần. `changes` và `contact_changes` trong JSON cho từng giá trị trước, sau và khoảng cách theo số giá trị biểu diễn kề nhau của số thực 64 bit. Khoảng cách này có thể tăng khi trừ hai số gần bằng nhau. Độ lệch trong bảng là quan sát, không phải ngưỡng chấp nhận.

## Kiểm lại từ từng phép tính

1. **Khóa hồ sơ.** [boundary.py](boundary.py) kiểm công thức tạo đề, biên bản, dấu mã nguồn và ba tệp liên thông trước khi so. [diagnose.py](diagnose.py) ghim thêm dấu [evidence.json](evidence.json) làm mốc phụ. `--public` và `RUN` không đọc các bảng biến thể. Không cho phép bỏ qua bất kỳ tệp nào vì lỗi dấu P03 xảy ra sớm hơn.
2. **Tái tục P03.** [precision.py](precision.py) dựng mới cả 72 phương án từ 13 khách, 3 kỳ hạn và 3 mức ưu đãi. Với `x = −bp × (độ co giãn × độ phù hợp)`, xác suất mới bằng `p₀ − (1 − p₀) × expm1(x)`. Tính ngày thực theo lịch, loại phần dịch chuyển, trừ chi phí và lập hạn mức từng kỳ. [expm1.json](expm1.json) lưu đối số và kết quả gốc dạng hex. Trong các chuỗi bước, ký tự 2 giữ nguyên bit, các ký tự 0, 1, 3, 4 dịch mã biểu diễn lần lượt −2, −1, +1, +2. Tất cả đối số ở ca này âm. Các dịch chuyển là theo mã bit, không phải thứ tự số thực. Từng bảng được đối chiếu bằng SHA-256 và kiểm chéo bằng `Decimal` 90 chữ số.
3. **Chứng minh thứ tự P03.** `as_integer_ratio()` trả từng phân số có mẫu là lũy thừa của hai. Chọn mẫu lớn nhất làm mẫu số chung. So tiền, hạn mức và ngân sách bằng số nguyên. Nhánh gồm bỏ qua hoặc chọn một phương án cho mỗi nhóm. Tổng cực đại của các nhóm còn lại khi bỏ ràng buộc là cận trên. Chỉ cắt khi cận không thể vượt hạng hai đã có. Sau 1.951 nút, hạng nhất có giá trị khoảng 733,47125 và hạng nhì khoảng 731,28777, cách nhau 2,1834772003262346 ở cả ba bảng số. Danh sách nhóm, kỳ hạn và điểm cơ bản đứng đầu duy nhất khớp lựa chọn lưu. Kết luận chỉ áp dụng cho mô hình P03 này với dữ liệu số thực đã biểu diễn.
4. **Định giá P02.** [Lần kiểm dừng tại dòng 8](https://github.com/GauDenAQ/retail-decision-lab/actions/runs/52109776000) cho thấy cùng đầu vào P02 vẫn có thể ra giá khác. [Đo trên hai máy Ubuntu](https://github.com/GauDenAQ/retail-decision-lab/actions/runs/52110026405) bằng [market_probe.py](market_probe.py) cho cùng sáu dãy và dấu 77 đề xuất. [market_values.json](market_values.json) chứa 6 × 80 cặp hex mỗi môi trường. Hai dãy `exp` ban đầu khác 3, 2 kết quả. Dãy `log1p` khác 10. Đối số của ba dãy `exp` sau đó thay đổi ở 2, 2, 1 vị trí, kết quả khác 6, 7, 4 vị trí. Có 32 kết quả khác trong 480 phép, tối đa ba bước giữa hai máy. Khi cố định đúng đối số của mỗi máy, từng kết quả cách giá trị tính lại qua `Decimal` tối đa một bước. [market_profile.py](market_profile.py) tái dựng biểu phí đã chọn bằng từng dãy trên bản sao hàm cục bộ, đối chiếu dấu toàn bộ đề xuất và tính đúng mục tiêu biểu phí cố định 1.783,3917370936038. Bộ kiểm không chứng minh lại tối ưu P02.
5. **Dữ liệu chỉ mở khi chấm.** [Đo lại 240 hệ số trên hai máy Ubuntu](https://github.com/GauDenAQ/retail-decision-lab/actions/runs/52109340300) cho cùng kết quả. [profiles.py](profiles.py) xác nhận dấu dãy số chuẩn trước khi lấy hàm mũ, lập lại giá trị qua `Decimal` và các bước lệch đã quan sát. So với Windows, 6 hệ số nhu cầu, 2 hệ số nhạy cảm, 4 hệ số rủi ro khác một bước. Toàn bộ dãy rút thăm hoàn trả `u` khớp. Sổ liên thông dùng nhu cầu và `u`, không thay đổi danh sách khách dựa trên các hệ số chấm.
6. **So từng dòng.** [inputs.py](inputs.py) dựng lại toàn bộ điều kiện liên hệ và giá từng kênh trên máy hiện tại. Các dòng này phải khớp phép tính theo bảng ứng với máy đang đo. Phép tính riêng theo bảng số Windows gốc phải khớp bộ lưu. [ledger.py](ledger.py) kiểm sổ, thứ tự, phân công, ngân sách, doanh thu và quyết toán. Ghim riêng dấu toàn bộ bằng chứng tính lại và dấu chi tiết tiền từng liên hệ, kể cả khi tổng trùng. Chế độ chẩn đoán không gọi bộ giải. [trial.py](trial.py) là thí nghiệm bổ sung, không được dùng thay cho việc giữ cố định và chấm lại lịch.

## Nếu một máy mới bị từ chối

Giữ lại lệnh, phiên bản, `public_error`, `probe` và vị trí sai đầu tiên. Kiểm tra bộ khóa thư viện, mã đã chốt và biên bản trước khi phân tích số. Nếu lệch P02, có thể chạy `python -B -X utf8 -m quality.settlement_review.market_probe` trong tiến trình riêng. Chỉ xem xét bổ sung biến thể sau khi đo lại đầy đủ ở máy liên quan, tái dựng từng toán hạng, so kết quả từng liên hệ và giải mới. [Các kiểm thử](test_precision.py) sửa từng bit, thứ tự lời gọi, dấu liên hệ, môi trường và quyết định để kiểm tra đường từ chối. Một khoảng dung sai chung có thể che thay đổi quyết định khi hai lựa chọn sát nhau.

## Vì sao cùng Ubuntu 26.04 lại có thêm một kết quả?

[Máy Linux trên PR 34](https://github.com/GauDenAQ/retail-decision-lab/actions/runs/52118651459/job/161158135757) trả mã 1 do dấu của ba dãy biến ẩn khác bộ đo ban đầu. [Thử cùng máy hai lần](https://github.com/GauDenAQ/retail-decision-lab/actions/runs/52119038707) trên cả Python 3.10.22 và 3.13.18 đã tái tạo toàn bộ dấu mới khi tắt các nhánh AVX‑512 của NumPy. Máy ban đầu chỉ lưu dấu số học. Kết quả này chưa xác định được cấu hình phần cứng của nó.

| So với hồ sơ Windows 3.10 của 80 khách | Linux, hồ sơ đầu | Linux giới hạn ở AVX2 |
|---|---:|---:|
| Giá trị ẩn khác | 12 | 1 |
| Trường tiền khác trong các lựa chọn P03 | 15 | 15 |
| Trường tiền khác trên các đề xuất liên hệ | 69 | 37 |
| Ô số tiền khác trên 396 ô ở cấp liên hệ | 34 | 20 |
| Trường khác ở sổ tổng hai lịch cố định | 0 | 0 |

Cột cuối dùng [dấu, đối số và kết quả P02](linux_avx2.json) của hai lần chạy AVX2. Cả 240 hệ số sau khi lấy hàm mũ và chặn từ 0,3 đến 2 đều trùng với phép tính tham chiếu dùng 90 chữ số thập phân, làm tròn về số thực 64 bit và chặn như trên. Năm hệ số chạm trần 2 nên không suy ra được độ khớp của giá trị trước khi chặn. So với hồ sơ Windows 3.10, chỉ `default[75]` giảm một nấc biểu diễn. Cả 80 lượt rút ngẫu nhiên để tính hoàn tiền giữ nguyên.

Mỗi lịch có 33 lượt liên hệ, mỗi lượt có 6 trường tiền được so sánh. Với hai lịch, mẫu số là 396 ô, tính cả những người có mặt ở cả hai lịch. Hồ sơ đầu có 17 ô thay đổi trên mỗi lịch, ứng với 4 khách khác nhau khi gộp cả hai lịch. AVX2 có 10 ô thay đổi trên mỗi lịch, ứng với 2 khách.

Ở AVX2, 11 trong 172 dòng đề xuất có ít nhất một giá trị thay đổi, bao gồm 6 dòng P02 và 5 dòng P03. Khoản tiền chênh nhiều nhất trên từng liên hệ là 5,33 × 10⁻¹⁵ nghìn đồng. Xem [lần kiểm lại trên hai phiên bản Python](https://github.com/GauDenAQ/retail-decision-lab/actions/runs/52119325282). Lệnh `--public` vẫn trả 1 tại `P03.input_sha256`. Lệnh `--diagnose` đòi hỏi khớp cả đầu vào, từng lần tính giá, kết quả dựng lại và tiền theo liên hệ. Thay đổi ngoài các hồ sơ đã đo vẫn bị từ chối.
