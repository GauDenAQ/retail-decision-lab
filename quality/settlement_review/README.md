# Kiểm lại sổ chiến dịch liên thông sau khi lưu

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Lịch khả thi vẫn có thể ghi sai tiền.** Nhãn `VERIFIED` của [lệnh liên thông](../../src/retail_lab/integrated.py) cho biết bộ kiểm gốc chấp nhận kế hoạch. Muốn kiểm cả số quyết toán trên đĩa, dùng lệnh dưới đây. Bộ kiểm chỉ đọc, không giải lại và không sửa hồ sơ.

## Dùng từ gốc kho

Dùng Python trong môi trường đã cài theo `requirements.lock`. Gọi từ thư mục chứa `lab.py`. Lệnh đầu tạo **một lần chạy mới**. Nếu đã có hồ sơ, bỏ qua lệnh này.

```text
python lab.py integrated --profile smoke --seed 42
python -B -m quality.settlement_review runs/<run_id>/integrated --expect-seed 42
```

Thay `runs/<run_id>/integrated` bằng đường dẫn lệnh đầu in ra. Có thể đưa thư mục cha `runs/<run_id>` trực tiếp. Khi sao chép, giữ tên hai cấp cuối để đối chiếu mã lần chạy. Không tự tìm lần chạy mới nhất. `--expect-seed` là tùy chọn để so thêm với hạt ghi trước ở ngoài hồ sơ. Hạt trong manifest luôn bắt buộc.

```text
python -B -m quality.settlement_review --public
python -B -m quality.settlement_review --diagnose
python -B -m pytest -p no:cacheprovider -q quality/settlement_review
```

Mỗi lần kiểm trả một đối tượng JSON UTF-8. Mã thoát **0** nếu khớp trong phạm vi của chế độ, **1** nếu thiếu, sai hoặc không thể kiểm. Khi thất bại hãy xem trường `error` đầu tiên. Lệnh `--help` chỉ in cách dùng.

| Chế độ | Điều có thể kết luận |
|---|---|
| `run` | Kiểm cả năm tệp. Cả ba cờ `saved_settlement_checked`, `saved_preferred_checked`, `independent_checked` đều đúng. |
| `public_reconstruction` | Kiểm đầu vào và hai lịch đã lưu. Tính mới quyết toán và lựa chọn dự báo. Ba cờ đều sai vì bản công khai không lưu các giá trị đó hay danh sách trước gỡ trùng. |
| `numeric_diagnosis` | Đối chiếu riêng ca công khai giữa các máy đã đo. Phân biệt `exact` và `known_numeric_variant`. Cả ba cờ vẫn sai. |

**Nếu `--public` dừng ở `P03.input_sha256`, giữ nguyên kết quả đó.** Lệnh `--diagnose` chỉ giải thích các biến thể đã kiểm chứng, giữ cố định hai lịch và chấm lại. Xem [giới hạn số học, lệnh CI và cách giải mới trong bộ nhớ](BOUNDARY.md).

Tệp [evidence.json](evidence.json) ghi kết quả tái lập tối thiểu, gồm số chưa làm tròn của ca công khai và đường dẫn lỗi của sáu phép thử. Hai chế độ `RUN` và `--public` không dùng tệp này làm đáp án. `--diagnose` kiểm thêm dấu của tệp và so bảng mốc sau khi tính lại độc lập. [Các kiểm thử](test_settlement_review.py) đối chiếu nó với kết quả chạy lại.

## Một tình huống để bảo vệ lựa chọn

Ca công khai lấy đúng công thức trong [test_integrated.py, dòng 54–60](../../tests/independent/test_integrated.py#L54-L60), hồ sơ `smoke` hạt 98001, ngân sách mỗi hồ sơ 7, tỷ lệ nhân sự 10%. Dấu SHA-256 của mã đề và [biên bản](../../reports/reviews/integrated/review.json) được ghim sau chuẩn hóa CRLF thành LF. Từ biên bản kiểm ba tệp [đầu vào](../../reports/reviews/integrated/linked_input.json), [gỡ trùng](../../reports/reviews/integrated/linked_repaired.json) và [phối hợp](../../reports/reviews/integrated/linked_joint.json). Không ghép với năm dòng tổng hợp khác trong `reports/acceptance.json`.

**Nghìn đồng cho chiến dịch 30 ngày, 80 hồ sơ, ngân sách 560.** Mỗi lịch thực hiện 33 liên hệ, không còn khách trùng.

| Lịch | Ròng dự báo | Dự phòng tối đa | Chi kỳ vọng | Chi mô phỏng tính lại | Ròng mô phỏng tính lại |
|---|---:|---:|---:|---:|---:|
| Gỡ trùng, `repaired` | 157,362 | 264,898 | 177,635 | 170,209 | 245,002 |
| Phối hợp, `joint` | 158,348 | 269,283 | 180,266 | 177,388 | 241,788 |

Chọn **joint** vì ròng dự báo cao hơn khoảng 0,986. Khi mở dữ liệu chấm, joint lại thấp hơn khoảng 3,214. Chọn lại theo ròng mô phỏng sẽ dùng thông tin tương lai. Đây là một ca minh họa, chưa cho phép kết luận phương án nào thường tốt hơn.

## Quy tắc đối chiếu

1. [review.py](review.py) yêu cầu `run_manifest.json`, `input.json`, `decisions.json`, `metrics.json`, `validator.json`. Kiểm trạng thái kết thúc, mã chạy, tuyên bố mô phỏng, dấu mã năm dự án và SHA-256 trên byte gốc của đầu vào. Mỗi tệp tối đa 64 MiB. Từ chối khóa JSON trùng, NaN, vô cực, kiểu sai và trường thừa ở các sổ liên thông. Không có chế độ tự hạ xuống kiểm công khai khi thiếu tệp.
2. [inputs.py](inputs.py) yêu cầu `profile`, hạt nguyên không dấu 64 bit và đối tượng `params` rõ ràng. `{}` là yêu cầu dùng mặc định. Mất hẳn trường này, thiếu số tiền hoặc thiếu sổ đều trượt. Chỉ nhận các cấu hình liên thông của kho tới 10.000 hồ sơ, tỷ lệ trong [0, 100], ngân sách hữu hạn không âm và 1–6 vòng nguyên. Mặc định 1,65 nghìn mỗi hồ sơ, nhân sự 4%, gọi 10%, SMS 15%, ứng dụng 17%, 3 vòng.
3. Dựng lại thế giới từ hạt. Kiểm cấu hình, dấu dữ liệu và chính sách đã lưu của P02, P03, P04. Tự lập lại danh sách đề xuất, lý do loại, kênh, ngày, phí, quyền liên hệ, năng lực nhân viên, ngân sách và mọi dòng đầu vào, kể cả dòng không được chọn. P02 phân bổ giá trị năm trên 12 tháng. P03 quy đổi theo số ngày. P04 chỉ mời rà soát bằng cuộc gọi, không hạch toán cấp vốn.
4. [ledger.py](ledger.py) tính số khách nhận từ hai đề xuất trở lên trước gỡ trùng. Một khách xuất hiện ba lần vẫn là một khách trùng. Mẫu số là số khách phân biệt, quy ước tỷ lệ bằng 0 nếu rỗng. Mỗi nguồn được kiểm riêng, không cộng lợi ích của lịch xung đột. Tái hiện thứ tự gỡ trùng theo dự báo giảm dần rồi chỉ số tăng dần. Kiểm năng lực trước phân công, lịch sau phân công, hàng chờ, vùng, kỹ năng, phút, vòng, điều kiện dừng và không dùng lại cạnh đã bị loại. Chỉ dòng đã xếp mới ghi thu chi. Hai lịch đều phải có đúng một dòng cho mỗi khách được liên hệ.
5. So khớp từng sổ và bảng tổng hợp. `delta = joint.net − repaired.net`. `preferred` chọn dự báo cao hơn, hòa chọn joint. Vòng joint hòa lấy vòng sớm hơn. Trạng thái, thời lượng và đầu ra bộ kiểm cũ chỉ được kiểm tính hợp lệ và nhất quán khi có bản sao.

### Dòng tiền một liên hệ

Gọi $r$ là `raw_net` sau quy đổi kênh, đã trừ chi sản phẩm kỳ vọng $e$, và $f$ là phí liên hệ. Dự báo ròng bằng $r-f$, chi kỳ vọng bằng $e+f$. Phí gọi, SMS, ứng dụng lần lượt 3, 0,7 và 0,18 nghìn đồng.

- P02/P03 giữ tối đa $f+e/0{,}6$. Trả khoản đó khi $u<0{,}6$, còn lại chỉ trả $f$. P04 giữ và trả cố định $f+e$.
- Dùng cùng $u$ và hệ số nhu cầu $d$ theo mã khách ở cả hai lịch. Cộng thu gộp $(r+e)d$ rồi trừ tổng chi mô phỏng đúng một lần. Không trừ lại dự phòng, chi kỳ vọng hay phí. Không cộng điểm phân công P07.
- Kiểm tay với $r=7,e=6,f=3,d=1$. Thu gộp 13, trả 13 hoặc 3, trung bình chi 9 nếu xác suất trả cao là 60%. Ròng kỳ vọng 4 khớp dự báo. Tại đúng $u=0{,}6$ chỉ trả 3.

Tiền là số thực nhị phân 64 bit, đơn vị nghìn đồng, cộng bằng `math.fsum`. So khớp đúng giá trị số và kiểu sau đọc JSON, chỉ làm tròn khi trình bày. Dung sai tuyệt đối $10^{-8}$ nghìn đồng dùng cho bất đẳng thức ngân sách và dự phòng. Bộ kiểm nguồn giữ dung sai riêng. Mã, chỉ số, phút và số đếm là số nguyên, không nhận boolean thay thế. Tải đỉnh và tỷ lệ xung đột là tỷ số, thời gian là giây.

## Minh chứng từ chối và giới hạn

Trên Windows Python 3.10.7, một luồng, kiểm thử tạo hồ sơ bằng lệnh gốc qua `integrated.run`, chỉ chuyển thư mục đích sang chỗ tạm riêng. Ca `smoke` hạt 42 với `params={}` qua kiểm. Với mỗi lịch, sửa đồng thời cùng chỉ tiêu ở quyết định và bảng tổng trên bản sao riêng. Ba phép sửa là chi bằng dự phòng cộng 1, ròng mô phỏng bằng −1.000.000 và số khách trùng bằng 1. Bộ kiểm khả thi gốc vẫn trả danh sách rỗng. Cả sáu lần CLI mới trả 1 đúng trường. Thử thêm tăng chi 0,001 và giảm ròng tương ứng dù vẫn dưới trần, sửa đầu vào rồi tính lại dấu, thiếu tệp, không nhân viên, ngân sách 0 và chọn theo kết quả đã mở.

- Bộ kiểm dùng chung bộ sinh, cấu hình, hàm băm của kho, các bộ kiểm nguồn, định giá `Market.offer` của P02 và `quote` của P03. Không gọi bộ giải, hàm đề xuất nguồn, điều phối, kiểm kế hoạch hay quyết toán của `integrated`. Vì vậy đây là kiểm độc lập phần liên thông, chưa kiểm độc lập mọi giả định nguồn.
- Chỉ vòng thắng lưu đủ dòng. Các vòng khác kiểm được cấu trúc, hàng chờ, tính nhất quán và thứ tự chọn theo số đã ghi. Không thể cộng lại các dòng vắng mặt, xác nhận tối ưu, chứng minh lịch thực sự do bộ giải sinh hay đo lại thời lượng. Dấu băm không xác thực tác giả. Thay cả bộ bằng hồ sơ khác tự nhất quán cần mốc tham chiếu ngoài để phát hiện.
- Khác phiên bản mã, thư viện hoặc số học nền tảng có thể làm lệch dấu hay giá trị cuối. Khi đó kiểm dừng, cần đối chiếu trong môi trường tương ứng. Các máy Ubuntu được đo có [khác biệt số học đã truy vết](BOUNDARY.md). Dự phòng chỉ chặn chi trong [mô hình liên thông](../../docs/INTEGRATION.md), không bảo đảm thanh toán hợp đồng thật.
