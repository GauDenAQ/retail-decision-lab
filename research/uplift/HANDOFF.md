# RDL-88 · Biên bản phát triển và thủ tục chạy lại

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Biên bản của nhóm phát triển ngày 27/12/2026. Chỉ dùng dữ liệu tổng hợp. Phần này chưa được kiểm toán bên ngoài. Kết quả dưới đây chỉ thuộc tập phát triển 8801–8832. Người xây dựng bài đã không sinh hoặc mở kế hoạch xác nhận.

## Kiểm tra thực hiện

Đã chạy trên Windows với Python 3.10.7 trong môi trường ảo của dự án và CPython 3.13.17 nhúng. Cả hai dùng NumPy 2.2.6 và SciPy 1.15.3. Không cài thêm phụ thuộc. Hai thư viện số được kiểm bằng `threadpoolctl` đều báo một luồng. Chưa thử Python 3.11, 3.12 hoặc hệ điều hành khác.

| Lệnh tại gốc dự án | Kết quả quan sát |
|---|---|
| `.venv/Scripts/python.exe -B -m pytest -p no:cacheprovider -q research/uplift` | Sau RDL-96, 86 qua, mã 0 |
| `ruff check --no-cache research/uplift` | Không báo lỗi |
| `.venv/Scripts/python.exe -B -m research.uplift study --phase development --write` | Sau RDL-96, 32/32 hạt, mã 0. 16,38 giây, 94,84 MiB bộ nhớ thường trú đỉnh của tiến trình Windows |
| `.venv/Scripts/python.exe -B -m research.uplift study --phase development --check` | Sau RDL-96, 32/32 hạt, mã 0. 14,89 giây. Khớp cả ba tệp với PYTHONHASHSEED khác |
| `study.batch("development", None, False)` trên Python 3.13.17 | Mã 0, 15,90 giây, 32/32 hạt. JSON, JSONL và CSV đều khớp bản 3.10.7 sau sửa |
| `run --seed 8801 --out` rồi `audit` trên một tệp riêng | Gốc mã 0, khớp từng byte dòng đầu JSONL. Tăng điểm T thêm một nghìn rồi kiểm lại trả mã 1 |
| `explain --seed 8801`, `frontier --seed 8801` | Tính được tổn thất khi ép từng lựa chọn và so quỹ trên 10 tổ hợp mô hình và mức quỹ |
| Đọc 480 dòng CSV với thư viện chuẩn | Tái tính R trừ T bằng −104,079108 nghìn, số hạt khác dấu với AIPW là 12 |

Lệnh kiểm bắt buộc cho đúng bản phát triển là `study --phase development --check`. Lệnh này chạy lại toàn bộ, đối chiếu nội dung văn bản sau chuẩn hóa xuống dòng. Lệnh `--write` từ chối thay tệp khoa học có nội dung khác. Tệp tài nguyên ghi riêng lần xuất đầu, không yêu cầu tái hiện từng giây. Khi chưa có tệp kết quả, `--check` dừng. Nếu đổi thư viện số, trình biên dịch hoặc nền tảng CPU, chữ số cuối có thể khác. Phải soát nguyên nhân trước khi dùng lại dấu vân tay.

Các kiểm tra có thể đọc trực tiếp trong [test_budget.py](test_budget.py), [test_trials.py](test_trials.py), [test_evaluation.py](test_evaluation.py), [test_numeric.py](test_numeric.py) và [test_replay.py](test_replay.py). Vét cạn các ca nhỏ không thay cho kiểm toàn bộ môi trường. [verify.py](verify.py) dùng một phép cộng khác để kiểm sổ tiền. [moments.py](moments.py) đối chiếu kỳ vọng của ước lượng ngoài mẫu theo từng hồ sơ. [api.audit](api.py) còn chạy lại chính mã học và chấm, nên không phát hiện được mọi lỗi chung của hai lượt.

## RDL-96 · Đối chiếu trước và sau kiểm chéo

[Nhóm kiểm tra RDL-91](../../quality/uplift_review/README.md) phát hiện bốn ca biên khi đối chiếu bản đầu. Đã tái hiện đủ bốn lỗi bằng chính lệnh sau, sau đó chạy lại trên bản sửa mà không thay đổi các ca phản biện.

```powershell
.venv/Scripts/python.exe -B -m pytest -p no:cacheprovider -q quality/uplift_review/test_rdl91.py -k "narrow or cutoff" --tb=short
```

| Ca | Trước sửa | Sau sửa |
|---|---|---|
| Điểm 40 và 50 nghìn, quỹ 12, kiểu int16 | Bỏ cả hai gói, điểm 0 | Chọn gói 2, điểm 50.000 đồng |
| Cùng ví dụ, kiểu float16 | Chọn gói 2, điểm 49.984 đồng | Chọn gói 2, điểm 50.000 đồng |
| Chín người cùng hai điểm int16, quy tắc tỷ số, đủ quỹ | Không liên hệ | Cả chín người nhận gói 1 |
| Ngày kiểm nhãn bị khuyết NaN | Nhật ký qua kiểm tra | Từ chối trước khi so thời gian |

[allocate.py](allocate.py) và [schema.py](schema.py) nâng số lên float64 trước đổi đơn vị, lấy hiệu xác suất và kiểm biên. Chỉ nhận ma trận số thực hữu hạn hoặc số nguyên, tối đa 8 byte mỗi phần tử. Điểm phân bổ nằm trong ±300 nghìn đồng. Lý do là lãi đóng góp tối đa 270 và phí không quá 12. Bộ tính cận còn nhận điểm nguyên theo đồng, giới hạn ±300.000. Việc mở rộng kiểu không khôi phục độ chính xác đã mất khi người gọi tự làm tròn dữ liệu trước khi truyền.

Kiểm ngày và mốc nhận nhãn phải là số nguyên Python. [simulate.py](simulate.py), [learn.py](learn.py) và [score.py](score.py) buộc dữ liệu ẩn, danh sách và nhật ký cùng gắn với một dãy hồ sơ đã sắp theo thứ tự đang dùng. Kiểm lại cách phá hòa và hai đối chứng phụ. [analysis.py](analysis.py) loại trường hợp gắn nhãn xác nhận cho hạt phát triển. [Phương pháp](METHODS.md) bổ sung giới hạn của điều kiện đủ chín ô và tính phụ thuộc của ba môi trường. Giao thức, giá, cỡ mẫu, siêu tham số, mốc thời gian và công thức sinh kết quả giữ nguyên.

Trước sửa, bộ kiểm nội bộ có 59 ca đạt. Sau sửa, thêm 27 ca biên và mở rộng kiểm lỗi phân loại tập. Đã chạy 86 ca nội bộ và 27 ca nghiệp vụ của RDL-91 trên cả hai phiên bản Python, đều đạt. Trong lượt hậu kiểm này, ca so vân tay phiên bản của nhóm phản biện được tách riêng để chính nhóm đó giữ và đối chiếu bằng chứng cũ. Phần tái hiện tại đây không thay thế biên bản của họ.

Khi kiểm riêng `test_public_evidence_and_coupling` với tệp chứng cứ RDL-91 trước sửa, ca này trả mã 1 vì tám tệp nguồn trong phạm vi đối chiếu đổi dấu. Đã chạy lại [phép tái dựng độc lập](../../quality/uplift_review/review.py) trên đủ 32 hạt và dùng hàm `match` của nhóm phản biện so mọi trường ngoài bảng dấu nguồn. Các trường khoa học đều khớp dung sai của bộ kiểm. Không thay bằng chứng RDL-91 trong vòng này. Việc xác nhận đúng phiên bản mới thuộc về nhóm kiểm tra.

Bản trước sửa giữ tại [bảng mã nguồn](before_rdl96/source.json), [tổng hợp](before_rdl96/development.json) và [tài nguyên](before_rdl96/development_resources.json). Dấu nguồn cũ là `5d80e8ed4ea55d188e5156b750cac2a91f3b8a5f9a277baf30e3d17b269d9b6c`. Dấu tổng hợp cũ là `f0d964a5ff96e6a096bbc58cca515c83eb4c390924e043406a633b624bb31e33`. Bản cũ và mới dùng chung JSONL cùng CSV vì kết quả khớp từng byte. So hai bảng tổng hợp chỉ thấy khác trường `source_sha256`. Các phép đo thời gian và bộ nhớ lưu riêng từng lượt, không dùng chênh thời gian để tuyên bố cải thiện tốc độ.

## Vân tay SHA-256 trên văn bản LF

| Đối tượng | SHA-256 |
|---|---|
| Bảng tệp nguồn có thứ tự khóa chuẩn hóa | `c758fb244ba42ef99b2319b8606609807dc16c94dd7b2118950869e374e179e0` |
| [development.json](development.json) | `17569487c6a6635c92465d800627172a41ff530e3fc2b7e507ed0f370d87a55a` |
| [development.jsonl](development.jsonl) | `7cc0568ce8f5dd399ad8c4b970494de876fa313594acfade7cf354afc9ce2706` |
| [development.csv](development.csv) | `24bb80b8cc444a9e5617657b8c5ba0a01bc8fd864a6930a516cfe2d30a3bd3f4` |

[study.sources](study.py) lấy mọi tệp Python trực tiếp trong thư mục này gồm cả kiểm thử, [PROTOCOL.md](PROTOCOL.md), bộ sinh chung và mô-đun học P10 cùng hai tệp khởi tạo liên quan, và [requirements.lock](../../requirements.lock). [api.fingerprint](api.py) băm JSON có khóa được sắp xếp, không khoảng trắng, UTF-8. Các tệp giải thích ngoài giao thức không thay đổi quy tắc.

## Khi cần xác nhận độc lập

1. Đội điều phối giữ riêng một mảng JSON đúng 100 số nguyên khác nhau, trong khoảng từ 1 đến 4.294.967.295, loại hạt phát triển. Bảo đảm không tái sử dụng tập đã xem và không chọn theo kết quả. Định dạng UTF-8 không BOM. Chủ kế hoạch tính SHA-256 trên **đúng toàn bộ byte** của tệp, kể cả xuống dòng. Mã học chỉ nhận dấu băm ở bước khóa.
2. Kiểm tra lại kết quả phát triển. Gọi `freeze` một lần. Lưu dấu SHA-256 của `FREEZE.json` vào một mốc độc lập do Leader kiểm soát **trước** khi mở kế hoạch. Cổng khóa kiểm tra tính nhất quán trong dự án. Nó không thay thế dấu thời gian độc lập, kiểm soát quyền truy cập hay chữ ký số.
3. Sau khi đã lưu mốc, chạy trọn bộ một lần với `--write`, sau đó dùng `--check` đối soát. Đưa ra đủ mọi hạt và ba môi trường. Không bỏ trường hợp thua. Nếu có sự cố, giữ nguyên tệp cũ và ghi rõ mốc, lỗi, phần đã chạy. Đổi cấu hình hoặc mã sau khi xem đợt xác nhận đòi hỏi một kế hoạch xác nhận mới.

```powershell
.venv/Scripts/python.exe -B -m research.uplift freeze --plan-sha256 $digest
.venv/Scripts/python.exe -B -m research.uplift check-freeze
```

Sau khi giữ mốc độc lập, biến `$plan` chỉ tệp kế hoạch có dấu `$digest` đã cam kết.

```powershell
.venv/Scripts/python.exe -B -m research.uplift study --phase confirmation --plan $plan --write
.venv/Scripts/python.exe -B -m research.uplift study --phase confirmation --plan $plan --check
```

Trước khi đọc kế hoạch, chương trình đòi nguồn, quy tắc và kết quả phát triển khớp khóa. Tệp kế hoạch được nạp một lần, băm và giải mã từ cùng dãy byte. Trước khi ghi, chương trình đối chiếu lại nguồn và khóa. Các tệp mới đặt tiền tố `confirmation`. So chính duy nhất là R trừ T về giá trị kỳ vọng tăng thêm sau phí ở chế độ `future`. Khoảng t 95% hoàn toàn trên hoặc dưới 0 được ghi lần lượt là `positive` hoặc `negative`, còn lại `uncertain`. Tập phát triển luôn mang nhãn `exploration`.

## Giới hạn

Trình sinh gần với mô hình logistic T, có lợi cho cách học này. Các hỗ trợ không liên tục, không có cạnh tranh công suất ngoài quỹ hay phản ứng lan truyền giữa khách. Ngân sách sinh nhật ký ngẫu nhiên được tách riêng. Một lần cân ngân sách thành công chưa đủ để đánh giá tính thương mại. Cần đo chi phí thử nghiệm thực tế, chất lượng phân công và độ trễ theo dõi, tính ổn định qua kỳ, tỷ lệ từ chối và phản ứng bất lợi trước khi cân nhắc thí điểm khác.
