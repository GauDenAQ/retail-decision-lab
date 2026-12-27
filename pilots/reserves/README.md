# RDL-39 · Nên giữ bao nhiêu vốn khi mô hình sử dụng sai?

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Dự phòng theo vùng giúp giảm phần thiếu khi nhu cầu tăng mạnh và phải trả giá khi nhu cầu thấp.** Trên 30 danh mục phát triển, so với đệm cố định 5%, điểm bình quân giảm 425,01 ở gốc, tăng 1.587,01 ở tình huống tăng mạnh và giảm 372,27 khi đảo chiều. Đơn vị là nghìn đồng trong 12 tháng. Phép trung bình đều ba tình huống theo từng hạt cho +263,24. Khi tăng mạnh, 14/30 danh mục mới vẫn vượt trần tổng. Đệm 10% có điểm trung bình cao hơn trong riêng tình huống này. Đây là thí nghiệm về đánh đổi, chưa đủ căn cứ lựa chọn chính sách thực tế.

[Thiết kế trước thực nghiệm](PROTOCOL.md) · [Chứng minh và thuật toán](MATH.md) · [Kết quả và ca thua](RESULTS.md) · [Bài tự học](EXERCISES.md) · [Bàn giao](HANDOFF.md) · [Phản biện RDL-46](REVIEW46.md)

**Chỉ tiêu chính khi xác nhận** theo [hợp đồng chương trình](../CONTRACT.md) là trung bình ba hiệu điểm `candidate − reference` trên từng hạt, với trọng số bằng nhau cho `base`, `shift` và `reversal`. Giữ riêng phép chính `base` của giai đoạn phát triển. Khi xác nhận, phân tích riêng từng tình huống là chỉ tiêu phụ.

## Chạy lại từ thư mục gốc

Dùng môi trường đã có theo [requirements.lock](../../requirements.lock). Chạy tuần tự, không cần mạng. Các lệnh sau giữ nguyên tệp bằng chứng.

```powershell
$env:PYTHONDONTWRITEBYTECODE = "1"
$env:PYTHONIOENCODING = "utf-8"
$env:PYTEST_ADDOPTS = "-p no:cacheprovider"
$env:OPENBLAS_NUM_THREADS = $env:OMP_NUM_THREADS = $env:MKL_NUM_THREADS = "1"
.\.venv\Scripts\python.exe -m pytest pilots/reserves -q
.\.venv\Scripts\python.exe -c "import lab, json; from pilots.reserves.api import run, audit; r=run(4201,'shift'); print(r['disclaimer'],r['methods']['candidate'],audit(json.loads(json.dumps(r,allow_nan=False))))"
.\.venv\Scripts\python.exe -m pilots.reserves.experiment --verify
```

[Thực nghiệm](experiment.py) chỉ dùng 4201–4230. Không đối số để chạy và in tóm tắt, `--save` chỉ tạo mới nếu chưa có tệp, `--verify` đối chiếu nguồn và kết quả với [development.json](development.json). Mã băm nguồn SHA-256 được tính sau khi đổi CRLF thành LF. Phép so khớp chính xác toàn bộ nội dung ngoài `runtime` dành cho cùng môi trường, vì nền tảng và phiên bản bộ giải có thể làm khác số thực hoặc cách phá hòa. Lỗi đối chiếu dừng phép thử.

## Đề bài

Mỗi hạt sinh 3.000 hồ sơ giả lập thuộc bốn vùng theo [make_world](../../src/retail_lab/world.py). Tại đầu kỳ, mỗi hồ sơ được giữ nguyên hoặc nhận đúng một đề xuất hợp lệ trong bảng [P04](../../projects/P04/model.py). Hồ sơ phải có hạn mức cũ dương, thu nhập dư ít nhất 2.200 và rủi ro dự báo tối đa 6,6% mới có thể tăng hoặc chuyển rà soát. Đề xuất tăng 20% hoặc 55% được làm tròn xuống bội 100. Phần tăng Δ phải dương và tối đa bằng số nhỏ hơn giữa 2,6 lần thu nhập trừ hạn mức cũ và 1,5 lần thu nhập dư. Rà soát mua thông tin, không tăng hạn mức. Giữ nguyên không phát sinh dòng tiền tăng thêm.

Lập danh mục thỏa đồng thời vốn tổng C = 165.000, mỗi vùng R = 51.150, tổn thất kỳ vọng EL tối đa 15.000 và 60 lượt rà soát. Tiền tính bằng nghìn đồng. Mọi hệ số dưới đây là giả định của bài tập. Bản ghi quyết định là danh sách chỉ số tăng dần trong bảng đề xuất tính từ 0, mỗi hồ sơ tối đa một chỉ số.

Với mức tăng tương đối b, hoạt động a và tỷ lệ chi tiêu trên thu nhập f, đặt u = min(0,96, 0,17 + 0,59a + 0,10b) và q = 0,27 + 0,37f. Với xác suất dùng p, lượng rút dự kiến là D = Δqp. Tại lúc chốt lấy p = u. Dư nợ quy ước khi vỡ nợ EAD = 0,31Δ + 0,69D và vốn K = 0,12 EAD. PD bằng mức rủi ro dự báo nhân (1 + 0,9b), LGD = 0,46 + 0,07b và EL = PD × LGD × EAD. Thu ròng của một khoản tăng là 0,083D − 0,10K − 9 − EL. Giá trị rà soát là giá trị thông tin (11 + 270 lần rủi ro − 5a) trừ 12.

**Chấm sau khi chốt.** Bộ sinh có một độ lệch chung và các nhân tố ẩn dạng log-chuẩn bị chặn. Nhu cầu nhân u, nhân tố vỡ nợ nhân PD, cả hai xác suất được chặn trên tại 1. Độ nhạy nhân giá trị thông tin trước khi trừ phí. Các khoản sau biến động là kỳ vọng có điều kiện của mô hình. Hệ số dưới đây chỉ nhân thêm nhu cầu ẩn trước khi chặn. Hai cột là hệ số so với gốc, không nhân nối tiếp.

| Tình huống | Các vùng còn lại | Vùng chịu cú sốc riêng |
|---|---:|---:|
| `base` | 1,00 | 1,00 |
| `shift` | 1,20 | 1,45 |
| `reversal` | 0,80 | 0,55 |
| `uniform10`, chỉ phân tích phụ | 1,10 | 1,10 |

Vùng chịu cú sốc riêng bằng phần nguyên của bốn lần số đều ẩn đầu tiên sau các lượt rút nhiễu của P04. Vùng này chung cho tăng và đảo chiều, độc lập với hồ sơ quan sát. Bảng đầu vào của `plan(data)` chỉ gồm hồ sơ quan sát, đề xuất và trần. Không chuyển hạt, tên tình huống hay biến ẩn cho chính sách. Không điều chỉnh trong kỳ. [Trình chạy](api.py) chỉ áp cú sốc sau khi có nghiệm. Ba lần chạy API cho cùng hạt phải khớp đầu vào, quyết định và chứng nhận cận.

**Giữ nguyên [điểm RDL-21](../../studies/capital/PROTOCOL.md).** Gọi G là tổng thu ròng sau biến động, H = C trừ vốn danh nghĩa đã phân bổ và yᵣ là vốn sau biến động ở vùng r. Khi đó

**E = max(max(0, Σyᵣ−C), Σ max(0,yᵣ−R)) và S = G − 0,02H − E.**

Điểm cao hơn tốt hơn. Phạt một đơn vị cho mỗi đơn vị thiếu và phí 2% trên vốn để trống gồm cả phần lẻ. Cùng một đơn vị vốn bù được thiếu tổng lẫn thiếu tại vùng nên lấy số lớn hơn. EL đã trừ trong thu ròng. Vượt trần sau biến động báo riêng với lỗi cứng lúc lập kế hoạch.

## Năm chính sách

| Khóa | Cách chọn trước chấm |
|---|---|
| `baseline` | Bộ giải P04 gốc không buộc chừa đệm, gồm bước sửa nghiệm khi danh mục lớn. |
| `reference` | Cùng bộ giải với 95% trần tổng và trần từng vùng. |
| `fixed_10` | Cùng bộ giải với 90% hai loại trần vốn. |
| `scenario_v2` | Phương án kịch bản của [RDL-21](../../studies/capital/policy.py), tính phí và thiếu vốn kỳ vọng trên năm trạng thái, có so lại các nghiệm dự phòng gốc. |
| `candidate` | Tối đa thu danh nghĩa trừ phí giữ chỗ với ràng buộc bảo vệ cú sốc chung và tối đa một vùng tăng thêm. |

Ở chính sách mới, dự báo vốn khi nhân xác suất dùng với 1,16 trong mọi vùng và tới 1,32 trong một vùng bất kỳ, có chặn xác suất. Ngân sách một vùng cho phép chia một phần cú sốc cho nhiều vùng trên thang vốn. Bốn giới hạn vốn tổng cộng với bốn giới hạn vùng bảo vệ cả tập. [Bộ giải](robust.py) dùng thư giãn tuyến tính thưa, giá đối ngẫu để mở lại các hồ sơ có chi phí đổi thấp, rồi liệt kê và bổ sung đến nghiệm khả thi. Đệm sinh ra theo cơ cấu danh mục, trung bình 7,32% ở dãy phát triển. Mức tăng mạnh có chủ đích vượt giả định. [Cận trong và ngoài tập](MATH.md) cho thấy lý do có thể còn vượt trần khi mô hình sai.

## Đọc và kiểm tra bản ghi

- `run(seed, scenario)` nhận số nguyên không âm và một trong ba tên chính. `input_hash` dùng chính quy ước RDL-21 cho bảy cột đầu vào theo thứ tự mã hồ sơ, float64 little-endian, để đối chiếu thế giới gốc. `version` phân biệt thí nghiệm, `checksum` băm nội dung còn lại của bản ghi. Đây là dấu vết phát hiện thay đổi, không xác thực tác giả. Hai bảng `methods` và `decisions` có cùng năm khóa.
- Hậu tố `_k` và `score` dùng nghìn đồng trong 12 tháng. `plan_net_k`, `plan_capital_k`, `plan_region_max_k`, `plan_el_k` là dự báo thu, vốn tổng, đỉnh vùng và EL. `plan_value_k` là thu dự báo trừ phí, `scenario_value_k` dùng mục tiêu kịch bản cũ. `certificate.upper_k` chỉ chặn trên tối ưu của bài bảo vệ mới lúc chốt, `prices` là giá tài nguyên. Chỉ nhận `status = FEASIBLE` cho cả năm phương pháp. Hết giờ ở bộ giải nội bộ khiến API báo lỗi trước chấm. Cận của phương án mới luôn bắt buộc.
- `headroom_k`, `reserve_pct`, `fee_k` là H, tỷ lệ phần trăm và phí. `net_k`, `capital_k`, `region_peak_k` và `el_k` đo sau biến động. `excess_k`, `region_excess_k` và `el_excess_k` đo vượt tổng, tổng phần vượt vùng và vượt EL. `shortfall_k` là E và `penalty_k` là tiền phạt. `over_count` là cờ vượt tổng, `regions_over_count` đếm vùng vượt, `reviews_count` và `increases_count` đếm hành động. `violations` chỉ đếm lỗi cứng lúc chốt.
- `robust_total_k`, `robust_peak_k` và `worst_shortfall_k` là cực đại vốn tổng, vốn một vùng và E trong tập bảo vệ. `distance_k` là khoảng cách theo tổng trị tuyệt đối từ vốn thực hiện đến tập. `outside_count` là cờ khoảng cách lớn hơn 10⁻⁷.
- [audit(record)](verify.py) trả `[]` khi khớp. Bộ kiểm dùng luồng dựng lại của [kiểm toán P04](../../research/p04_audit/audit.py) và sổ dòng tiền độc lập của [RDL-21](../../studies/capital/verify.py). Tự tính thêm hệ số vùng, hai mức vốn, cực trị, khoảng cách theo đối ngẫu và cận từ giá. Đối chiếu tiền với dung sai tuyệt đối 10⁻⁷ hoặc tương đối 10⁻¹¹. [Kiểm thử](test_reserves.py) chặn lời gọi lại bộ giải và phép chấm chính, thử sửa quyết định, giá và điểm kể cả sau khi tính lại checksum. Bộ kiểm còn dựng lại hai quy tắc dự phòng của P04, kiểm thu dương và tính đầy đủ của danh mục theo từng trần, kiểm mức sàn kịch bản cũ. Với phương án mới, bộ kiểm dựng độc lập mức sàn tham lam và từ chối danh mục còn bỏ sót hành động khả thi làm tăng giá trị. Nghiệm rỗng vẫn hợp lệ khi không thể cải thiện. Tái giải riêng để xác minh nguồn gốc trong các trường hợp [nhiều phương án hợp lệ](REVIEW46.md).
- [Dữ liệu phát triển](development.json) lưu từng hạt trong `traces`, thứ tự cột trong `fields`, mã băm quyết định gồm cả biến thể, checksum ba bản ghi API và cận. `summaries` là bảng mức tuyệt đối, `candidate_minus` là chênh lệch theo cặp. `optimization` ghi nhỏ nhất, trung bình, lớn nhất. `runtime.measurements` ghi trung bình và lớn nhất. Dùng API để tái tạo danh sách chỉ số đầy đủ.

## Nguồn và giới hạn

Tra cứu công khai ngày 27/12/2026. Các nguồn cung cấp bối cảnh và phương pháp. Toàn bộ hệ số tiền, biên, tần suất, mức phạt và kết quả thuộc cấp giả định mô phỏng D.

- Bertsimas và Sim, [The Price of Robustness](https://web.mit.edu/~dbertsim/www/papers/melvyn/The-Price-Of-Robustness-OR52.pdf#page=3), Operations Research 52(1), 2004. Đọc phần 3 trang 37–38, các công thức (4)–(8), Mệnh đề 1, Định lý 1 và đầu phần 4. Áp dụng ngân sách bất định cho vốn tổng hợp theo vùng. Không áp chuyển bảo đảm xác suất của bài báo.
- BCBS, [General credit risk management](https://www.bis.org/committees/bcbs/basel-consolidated-guidelines/module/cri/10), đọc các đoạn 10.67–10.72 về tập trung, giới hạn và đánh giá điều kiện bất lợi. Dùng làm bối cảnh cho việc tách trần toàn danh mục và từng vùng. Không suy ra ngưỡng pháp lý hoặc chính sách của tổ chức nào.
- [SciPy 1.15.3, linprog highs-ds](https://docs.scipy.org/doc/scipy-1.15.3/reference/optimize.linprog-highs-ds.html), đọc Options về thời hạn, Returns và Notes về `ineqlin.marginals` và quy ước dấu. Cận được kiểm riêng bằng bất đẳng thức.
- Mô hình chốt một lần, không có phản hồi hành vi qua nhiều kỳ, chi phí vốn thị trường, dữ liệu thực hay kiểm định công bằng. Lỗi đối xứng ở hệ số nhu cầu không tạo dòng tiền đối xứng. Không dùng để cấp hạn mức, đưa ra khuyến nghị tín dụng hoặc suy luận về vận hành ngân hàng thật.

