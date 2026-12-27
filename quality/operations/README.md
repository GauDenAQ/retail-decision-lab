# RDL-54, RDL-60 và RDL-62 · Kiểm tra chéo vận hành P09

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

## RDL-62 · Kết quả sau đợt sửa thứ hai

**Cả 13 ca từng thất bại ở RDL-60 đã qua.** Kiểm riêng 25 ca biên đạt 25/25. Khi ghép cùng hai bộ kiểm, đạt 167/167, gồm 80 ca của nhóm kiểm chéo và 87 ca của nhóm phát triển. Không sửa hay bỏ qua ca thử để thay đổi kết quả.

- 12 ca từng lọt nay đều dừng với mã 3 và `STOP`, không trả điểm. Gồm bốn ca khác cờ hoặc tải lịch sử giữa hai lần sinh, hai ca nới hạn khi đo công suất, năm ca sửa hồ sơ, nhân sự hoặc hành động sau bước kiểm và một ca ghi sai số đúng hạn ở hàm so KPI.
- Ca thứ 13 có chủ đích ghi số lượt sửa xong thành 999 vào kết quả cũ do bộ đo còn giữ. [Cơ chế tách bản sao](../../commercial/operations/snapshot.py) đã cắt liên hệ giữa đối tượng cũ và kết quả được trả. CLI trả mã 0 với đúng 109 ở `night`. Cách tương tự ở `studio` cho 118. Đối chiếu cả hai phản hồi với lịch và từng chỉ tiêu tính lại từ đầu đều khớp. Hai giá trị này là số lượt sửa xong, không phải số hồ sơ đúng hạn.
- [Ma trận chéo](review.py) chạy lại 360 tổ hợp CLI trong tiến trình, mã thoát 0. Kết quả là 120 `READY`, 120 `BLOCK_DATA` và 120 `BLOCK_LOAD`. Trên 480 lịch đối chiếu được, đủ 392.195 hành động, 11.520 trường chỉ tiêu và 10.768 lượt qua nửa đêm đều khớp như trước khi sửa. Lệnh `verify` trả `REPORT_MATCH`.

[Phạm vi tin cậy](../../commercial/operations/CONTRACT.md#phạm-vi-tin-cậy-nội-bộ) giới hạn ở một tiến trình với bộ sinh và phép chụp dữ liệu đáng tin. Các thử nghiệm cho thấy sai lệch ở biên lời gọi được chặn hoặc bị cô lập ở những ca đã khảo sát. Không chứng minh khả năng phát hiện sửa rồi hoàn nguyên bên trong một hàm, hai lượt sinh cùng có sai sót hoặc tính đúng ở mọi cách các luồng có thể xen kẽ.

Đã đối chiếu mã băm SHA-256 chuẩn hóa LF sau sửa với [bàn giao của nhóm phát triển](../../commercial/operations/HANDOFF.md). Mã sau đây nhận diện đợt kiểm gần nhất.

| Tệp | SHA-256 |
|---|---|
| `api.py` | `5d36356b35c01b5478d25d40a75a625712a68ba617f67e04a1750f26d2c91c72` |
| `gate.py` | `f0152ba2ef10bfe91d11bbb6de9fa40751a31e266bcadbcf6638e261125e687a` |
| `snapshot.py` | `aa409405933f473f927eab68c5d899abd8f279e46e75ce9fbff545b8897344c5` |
| `verify.py` | `3d28f92087897bbd7bbbe1d6d57362a572a778692783c2c6c39f188dd9e0fa27` |

## Kết quả kiểm lại sau RDL-48b

**Sáu lỗi cũ đã được chặn.** Cả 55 phép kiểm chéo cũ và 64 phép kiểm của nhóm phát triển đều qua. Phát lại 360 tổ hợp thu được đúng 120 lô có thể so sánh, 120 lô sai và 120 lô thiếu công suất. Đối chiếu từng lượt được 392.195 hành động và 11.520 trường chỉ tiêu khớp. Không phát hiện kết quả sai trong luồng CLI nguyên trạng đã khảo sát.

**RDL-60 mở rộng kiểm tra.** [25 ca mới](test_operations_boundaries.py) có 12 ca qua và 13 ca thất bại trên bản RDL-48b. Cả 13 thất bại đều do chủ động chèn lỗi trong tiến trình. Việc này đòi hỏi khả năng thay tạm cách hoạt động của các hàm Python. Giao diện CLI của [hợp đồng OPS-P09/1](../../commercial/operations/CONTRACT.md) không nhận những dữ liệu hoặc thao tác đó.

### Các ca chèn lỗi trên bản RDL-48b

Lô `3401 / base / clean` có 750 hồ sơ. Trong bảng, hai số cách nhau bằng dấu gạch chéo là số đúng hạn và số tồn của `candidate`. Mốc ban đầu là 667/71 ở `night`, 700/44 ở `studio`. “Lọt” nghĩa là vẫn nhận được `READY` và điểm sau khi chèn lỗi.

| Thử nghiệm | Kết quả trước khi sửa RDL-60 | Số ca lọt |
|---|---|---:|
| Đổi cờ cần sửa thành sai cho những hồ sơ còn đợi lượt đầu trong lịch gốc. Lần tạo dữ liệu đối chiếu giữ nguyên. | Sổ gốc không thấy cờ này vì lượt đầu chưa hoàn tất. Lịch mới có thể làm đến các hồ sơ ấy. Điểm đổi thành 678/61 và 707/37. | 2 |
| Cộng 0,001 vào một ô tải lịch sử ở lần sinh thứ nhất. | Không phát hiện hai đầu vào khác nhau dù chỉ tiêu không đổi. | 2 |
| Trong hàm tính tải, sau khi tính xong, nới hạn của các lượt đầu còn đợi thành min(600, phút đến + 180). | Bản chụp đưa sang điều phối được tạo muộn hơn lần ghi. Điểm thành 672/68 và 699/45. | 2 |
| Ghi sau khi kiểm hành động, mỗi lần chỉ đổi một giá trị hoặc một danh sách. | Thay hạn đầu vào hoặc kỹ năng nhân sự lọt ở cả hai lịch. Xóa hành động lọt ở lịch đêm. Đảo sổ lượt luôn bị chặn. | 5 |
| Thay số đúng hạn thành 750 ngay sau khi kiểm KPI. | Ở lịch đêm vẫn báo 750 đúng hạn kèm 71 hồ sơ tồn. Studio dừng. | 1 |
| Giả lập bên tính KPI giữ tham chiếu. Luồng thứ hai sửa số lượt sửa xong thành 999 sau khi kiểm hành động. | Ở lịch đêm, 999 xuất hiện trong kết quả. Studio dừng. | 1 |

Các ca này kiểm việc giữ nguyên dữ liệu qua từng bước, gồm cả thay đổi trung tính về chỉ tiêu. Bản sửa cần phát hiện sai lệch và dừng với mã 3, không xuất điểm. Riêng khi bên tính KPI còn giữ một đối tượng cũ, trả kết quả đã tách hẳn khỏi đối tượng bị sửa cũng hợp lệ nếu từng chỉ tiêu khớp với tính lại độc lập.

### Đồng thời, thử lại và cờ cần sửa

- Gọi API bằng hai luồng với cùng một yêu cầu, rồi với hai yêu cầu khác hạt và khác lịch. So từng phản hồi với bộ kiểm độc lập. Sửa dữ liệu lồng nhau trong kết quả của bên gọi thứ nhất không làm đổi phản hồi thứ hai hay lần chạy mới. Hai ca này dùng API nguyên trạng.
- Giả lập ngắt ở phương án cuối. Lần đầu nhận `STOP`, không lộ điểm dở dang. Khi thử lại, cả bốn phương pháp đều chạy lại, khớp lịch tính độc lập. Đây là kiểm thử một tiến trình trong bộ nhớ. Chưa kiểm độ bền khi máy mất điện hay tính chất giao dịch của một dịch vụ lưu trữ.
- Ở cả hai lịch và hai luồng đến, quan sát đủ đúng một lần truy vấn cờ cho mỗi lượt đầu đã hoàn tất. Thứ tự truy vấn khớp thứ tự hoàn tất, không đọc cờ cho lượt đầu chưa được làm. Hàm truy vấn không đưa ra đồng hồ, nên riêng phép quan sát này không chứng minh thời điểm đọc chính xác đến từng phút.
- Các phép thử đồng thời dùng hai luồng Python có điểm đồng bộ rõ ràng, mỗi thư viện số học dùng một luồng. Không suy ra năng lực chịu tải hay tính đúng với mọi cách xen kẽ.

Phiên bản RDL-48b dùng để đối chiếu có SHA-256 chuẩn hóa LF của `api.py` là `5436b12d870ee06dd686d8897239c43955eee53d6bcc10aa07de458c16603cd6`, của `verify.py` là `3d28f92087897bbd7bbbe1d6d57362a572a778692783c2c6c39f188dd9e0fa27` và của `gate.py` là `3aecbd7197a0d352e162fdbea544d82c4336874df7d3e9f0012f6d28f8671916`. Không thay đổi dấu kiểm của mô-đun thương mại.

## Đợt đầu · Phản ví dụ cần xử lý

Ở lô sinh tại chỗ `3401 / night / base / clean`, phương án mới ban đầu đúng hạn 667 và còn tồn 71. [Kiểm thử chèn lỗi](test_operations_faults.py) dùng bản sao và thay tạm hàm trả lịch ngay trong tiến trình thử. Không sửa nguồn vận hành. Không có đường nhập lô từ bên ngoài. Dưới đây là các lỗi **nội bộ được chủ động mô phỏng**, không phải kết luận rằng CLI nguyên trạng đã tự thay đổi dữ liệu.

| Ca thử | Hành vi quan sát ban đầu | Điều kiện cần |
|---|---|---|
| `relax_due` | Đổi hạn riêng lịch cuối sau điều phối thành min(600, phút đến + 180). Cùng phân công, số đúng hạn tăng từ 667 lên 679, tỷ lệ từ 88,933333% lên 90,533333%. | Giữ bản gốc độc lập, so dữ liệu sau mỗi bước. |
| `clear_actions`, `same_total_wrong_minute` | Xóa toàn bộ nhật ký hành động hoặc dời hành động đầu một phút. Cả hai vẫn trả 667 đúng hạn. | So hành động với sổ lượt, gồm phút, người, hồ sơ và thứ tự. |
| `pending_all` | Để nguyên nhật ký nhưng chuyển toàn bộ hồ sơ thành đợi. Vẫn trả 750 tồn và 0 đúng hạn. | Sổ lượt và nhật ký phải nhất quán. |
| `different_rule` | Thay chính sách mới bằng EDF thích nghi. Có 664 đúng hạn, 73 tồn, nhãn vẫn là `candidate`. | Đối chiếu lại quy tắc lựa chọn tại mỗi quyết định khi có nghỉ. |
| `boolean_attempt` | Đổi số lượt 0 thành `False` sau khi qua cổng. | Kiểm kiểu dữ liệu tại bước đối soát sổ kết quả. |

Sáu biến thể trên đều trả mã 0 và `READY` ở lần kiểm đầu. Mong đợi dừng với mã 3, `STOP`, không có chỉ tiêu so sánh. Có thể tái hiện bằng `python -m pytest quality/operations/test_operations_faults.py -q -k corrupted_night`.

Ở phiên bản đầu, [api.py](../../commercial/operations/api.py) dòng 19–29 dùng chung danh sách hồ sơ cho điều phối, tính điểm và đối soát. Nhật ký hành động chỉ được kiểm trong nhánh Studio. [verify.py](../../commercial/operations/verify.py) dòng 37–52 so lượt bằng phép bằng thông thường, chưa phân biệt kiểu số nguyên với boolean. Sổ thời gian hợp lệ và KPI khớp chính sổ ấy chưa đủ chứng minh đã dùng đúng lịch. Mã nguồn ban đầu sau chuẩn hóa CRLF thành LF có SHA-256 của `api.py` là `63cb95ce8dee3c9319d05cedd42416f8a75a42fdf8080d0ca33f3bc91d72e4d1` và `verify.py` là `8893c216ca1da533d524441a844b172a119d6cd2efc1a1b9807af4837adbe687`.


## Chạy lại và đối chiếu lịch sử

Ở đợt đầu RDL-54, các lô nguyên trạng đều khớp. Sáu ca âm nêu trên thất bại và đã được giữ nguyên để kiểm lại sau sửa. Những kết quả của đợt đầu dưới đây chỉ dùng làm mốc so sánh.

Chạy tại gốc kho trong môi trường có sẵn. Không cần đầu vào từ tệp, tham số đường dẫn, mạng hoặc nhật ký thực. Các lệnh không ghi đè kết quả hay cập nhật khóa.

```powershell
$env:PYTHONDONTWRITEBYTECODE = "1"
$env:PYTHONIOENCODING = "utf-8"
$env:OMP_NUM_THREADS = $env:MKL_NUM_THREADS = $env:OPENBLAS_NUM_THREADS = $env:NUMEXPR_NUM_THREADS = "1"
.\.venv\Scripts\python.exe -B -m quality.operations.review
.\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider -q quality/operations/test_operations_cross.py
.\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider -q quality/operations/test_operations_faults.py
.\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider -q quality/operations/test_operations_boundaries.py --tb=line
.\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider -q quality/operations commercial/operations --tb=short
.\.venv\Scripts\python.exe -B -m commercial.operations.cli verify
.\.venv\Scripts\python.exe -B -m commercial.operations.cli suite
```

Đọc `$LASTEXITCODE` ngay sau từng lệnh. Chạy không bật tùy chọn tối ưu bỏ `assert` của Python.

| Lệnh | Mã thoát đã quan sát | Kết quả |
|---|---:|---|
| `quality.operations.review` | 0 | 360 lời gọi CLI trong tiến trình. 120 lô sạch đủ điều kiện, 120 lô sai bị chặn trước đo tải và 120 lô thiếu công suất bị chặn trước so sánh. |
| `test_operations_cross.py` | 0 | 31 ca đạt, bao gồm CLI ở tiến trình mới, ca qua đêm, đối chiếu sổ và kiểm chính bộ chấm độc lập. |
| RDL-54, toàn bộ `quality/operations` lúc đó | 1 | 49 đạt, 6 thất bại trên tổng số 55. Tất cả thất bại thuộc `test_reject_corrupted_night_replay`. |
| RDL-48b, `test_operations_faults.py` | 0 | 24 đạt, gồm cả sáu trường hợp trên. |
| RDL-48b, gộp hai nhóm trước khi thêm RDL-60 | 0 | 119 đạt. |
| RDL-48b, `test_operations_boundaries.py` | 1 | 12 đạt, 13 thất bại trên 25 ca mới. |
| RDL-62, `test_operations_boundaries.py` | 0 | 25 đạt. |
| RDL-62, cả hai nhóm | 0 | 167 đạt. |
| RDL-62, `commercial.operations.cli verify` | 0 | `REPORT_MATCH` |
| RDL-62, `commercial.operations.cli suite` | 0 | `SUITE_MATCH`, đủ 360 phản hồi gộp. Dấu SHA-256 là `b3a58ec96b7314e2e7b034f878088e0f2a9f198e16151487174930fc11c3a374`. |

Mã của CLI vận hành được kiểm riêng. Lô sạch trả 0, lô sai và lô quá tải trả 1, tham số sai trả 2, lỗi đối soát phải trả 3. Một lô bị chặn đúng dự kiến được tính là ca kiểm thành công. Việc lệnh ma trận trả 0 không xóa các lỗi ở lệnh cuối.

## Cách kiểm độc lập

- [Mô hình đối chiếu](oracle.py) chỉ dùng thư viện chuẩn. [Trình chạy](review.py) tạo mới lô từ `commercial.operations.source.generate` cho từng yêu cầu, dùng cùng quy cách, lịch sử và cờ cần sửa giả lập. Đọc lại thời điểm bằng `strptime` với độ lệch múi giờ và mốc 13 giờ UTC. Đo khoảng thời gian bằng ngày có dấu và số giây trong ngày. Công suất tính từ độ dài phần giao giữa ca với mỗi giờ trừ phần giao với giờ nghỉ. Đối chiếu đủ 10 giờ và bảy tập kỹ năng, nhân sự đa kỹ năng chỉ cộng một lần.
- Phát lại theo hàng đợi sự kiện, không gọi hàm lập lịch, đo KPI hay kiểm toán của mô-đun để tính đáp án. Lịch tham chiếu dùng 17 người đầu vào sớm. Tự tính điều chuyển từ lịch sử và số lượt đến trước phút 30, tính tồn dự báo từ tổng công trừ công suất tích lũy và mức đáy đã đi qua. Chỉ mở lượt sửa khi lượt đầu hoàn tất. Mỗi lần sẵn sàng, kết thúc việc hoặc mở cửa sổ phục vụ, chọn việc vừa đủ chỗ theo quy tắc EDF hoặc ưu tiên chờ của [chính sách P09](../../studies/queueing/policy.py). Giữa hai sự kiện không có việc mới, người mới hay công việc kết thúc, khoảng có thể nhận việc chỉ thu hẹp. Việc đổi thứ tự chờ khi ấy không thể làm phát sinh một hồ sơ vừa chỗ trước đó chưa nhận được.
- Lượt kiểm ma trận theo dõi lời gọi `api.dispatch` trong bộ nhớ và chuyển tiếp nguyên vẹn tới hàm gốc. So dấu vân tay JSON theo đúng kiểu của đầu vào, danh sách nhân sự, lượt phục vụ và nhật ký hành động với lịch tính lại. Dấu chỉ dùng tạm khi so, không ghi tệp khóa hoặc hồ sơ. Kiểm thêm bốn cặp lịch và luồng ở 3401 bằng cách so trực tiếp kết quả từng phương pháp và thử sáu yêu cầu `compare` bằng tiến trình CLI riêng không cài hàm theo dõi.
- Xác định tập hoàn tất từ lượt bắt buộc cuối cùng. Đếm cả lượt đầu đang chờ và lượt sửa chưa xong trong mẫu số 750. Tính P95 bằng bảng tần số chờ từ 0 tới 600 phút. Vị trí 711,55 theo chỉ số bắt đầu từ 0 cho trọng số 9/20 và 11/20 ở hai ô thứ tự 711 và 712. Tỷ lệ tính từ phân số, làm tròn sáu chữ số sau dấu phẩy. Mọi trường chỉ tiêu, kể cả độ nhạy và hiệu số so lịch gốc, phải khớp.
- [Ca thử sửa sai](test_operations_faults.py) thay riêng từng KPI, gồm chấm bằng lần đầu, bỏ tồn, đếm sai công sửa, tính cả 12 phút chuẩn bị vào thời gian phục vụ, sai P95, kiểu số và bỏ hồ sơ. Chèn lỗi vào hàm nội bộ chỉ trong phạm vi từng ca thử rồi phục hồi. Kiểm cả stdout, stderr và log khi đưa chuỗi đánh dấu giả vào lỗi. Các ca trên dữ liệu nguồn ở [bộ kiểm chéo](test_operations_cross.py) còn yêu cầu mã lỗi cụ thể cho thời điểm, trùng lịch, sửa thiếu và mất lượt. Chỉ phát hiện khác nguồn chưa đủ cho các ca này.
- Lúc chạy lô lỗi lần đầu, bộ kiểm chéo đã đòi mã sai giờ sửa ngay cả khi chính lượt cha bị mất thông tin. Tại 3404, night, base, cùng một hồ sơ chịu cả hai lỗi và không có mốc kết thúc hợp lệ để đối chiếu. Đã sửa phép dự đoán mã lỗi dựa trên vị trí phát sinh lỗi của lô sinh tại chỗ. Khi không có lượt cha hợp lệ phải báo `visits.rework_chain`, khi có cha hợp lệ phải báo `visits.rework_ready`. Lô vẫn phải bị chặn.

## Số kiểm chứng và ví dụ tính tay

Ma trận gồm 30 hạt phát triển 3401–3430, hai lịch, hai kịch bản và ba loại lô. Trên các lô sạch, bốn phương pháp cho 480 lịch với 11.520 trường KPI và 392.195 hành động khớp. Có 10.768 lượt phục vụ có đầu trước và cuối sau nửa đêm, 2.537 hồ sơ hoàn tất đúng bằng hạn, 22.907 hồ sơ tồn, gồm 2.579 hồ sơ chờ sửa, trong đó 1.347 lượt sửa chưa sẵn sàng khi đóng cửa. Đây là số đếm cộng qua các cách phục vụ cùng tập giả lập, không suy thành số khách hàng riêng hay số phép thử độc lập.

Ở lịch gốc `3401 / night / base`, các phút tính từ 20 giờ đầu ca.

- Một lượt đến phút 224, bắt đầu 230 và xong 270. Lượt này qua nửa đêm ở phút 240, chờ 6 phút và làm 40 phút. Dời cả hai đầu thêm một ngày giữ nguyên thời lượng và giờ trên mặt đồng hồ, nhưng phải báo `visits.outside_shift`.
- Một lượt đến 451, làm từ 565 đến 580 rồi sửa từ 592 đến 600. Công ban đầu 15 phút, sửa 8 phút do làm tròn lên. Chờ 600 − 451 − 15 − 12 − 8 = 114 phút. Lượt hoàn tất muộn vì hạn là 571.
- Hai hồ sơ cùng kết thúc lần đầu ở phút 600 đúng hạn gốc. Hồ sơ đầu không cần sửa nên được tính đúng hạn. Hồ sơ kia còn lượt sửa sẵn sàng ở 612, vẫn tồn và cộng 0 phút chờ cho lần sửa. Trường hợp sẵn sàng đúng 600 cũng cộng 0.
- Đúng hạn 472, muộn 90, tồn 188, tổng 750. Tỷ lệ chuẩn 62,933333%. Chỉ chia trên 562 hồ sơ đã xong cho 83,985765%, tăng giả 21,052432 điểm phần trăm. Chấm chỉ lượt đầu cho 499 đúng hạn. Có 100 lượt sửa đã phát sinh, hoàn tất 89 và còn 11. Công sửa 1.191 phút nằm trong 16.336 phút phục vụ. Tổng chờ 32.974 phút, P95 bằng 157 phút và 72 hồ sơ chờ trên 120 phút.

## Phạm vi kết luận

Điều kiện kiểm là giữ ảnh chụp bất biến của hồ sơ, hạn, kỹ năng, ca, tải lịch sử và cờ sửa trong suốt phép so. Đối chiếu lại các đầu vào sau khi điều phối và trước khi công bố chỉ tiêu. Kiểm kiểu chặt ở sổ đã phát lại, so cả hành động từng phút và lựa chọn đúng chính sách ở lịch có nghỉ. Nếu sửa cấu trúc hàm, bảo đảm phép chèn lỗi thật sự đi qua đúng biên cần thử. Không dùng điểm đúng trên lô sạch thay cho ca âm.

Phạm vi chỉ gồm lô được tạo bởi [mô-đun vận hành](../../commercial/operations/README.md) trong bộ nhớ. Bộ sinh và dữ liệu dự báo là đầu vào dùng chung. Không kiểm định tính đại diện thực tế, tính tối ưu hay tính đúng của phân phối gốc. Không nhận tệp bên ngoài, không truy cập tập xác nhận, không dùng số liệu báo cáo có sẵn làm đáp án, không thay khóa hoặc mã vận hành.

