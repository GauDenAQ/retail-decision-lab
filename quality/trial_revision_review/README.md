# RDL-86 · Phản biện độc lập bản bổ sung P12

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

## RDL-99 · Tái kiểm sau RDL-93 trên Windows

**Sáu lỗi đã đóng trên bản được kiểm.** Giữ nguyên [32 ca kiểm chéo](test_rdl86.py), hai bộ đối chiếu và trình chạy lệnh từ RDL-86. [Dấu nguồn cũ](reviewed.json) và [dấu nguồn tái kiểm](rechecked.json) tách riêng. Các bảng gốc, bản đính chính, bảng drift, ví dụ đúng và giả, giao thức và hai mô-đun P12 có cùng dấu SHA-256 chuẩn hóa LF như trước. Chỉ đánh giá hành vi của phiên bản trong biên bản.

| Ca cũ | Kiểm trên bản sửa |
|---|---|
| Danh sách checks rỗng hoặc thêm error trong test_report | Cả hai thư mục được tính lại dấu toàn vẹn và qua kiểm nền, nhưng lệnh check-run nay bác cả hai, trả mã 1 và verified bằng false. [records.py](../../research/trial_revision/records.py#L130) so trọn cấu trúc báo cáo thành công. |
| Xóa bands trên bản trả về của plan(4) | Bảng ánh xạ mới tách khỏi dữ liệu bất biến đã lưu. Bốn mốc chứng nhận vẫn đủ. [limits.py](../../research/trial_revision/limits.py#L65) còn kiểm số mốc, thứ tự, mốc cuối và tổng mức lỗi. |
| Thiếu nhóm hoặc số cặp 81 không chia hết cho 20 | [calendar](../../research/trial_revision/drift.py#L95) bác cả hai, giữ đủ ba nhóm và cỡ đăng ký hợp lệ. |
| Gọi với 4.0 sau khi đã tra 4 | [risk](../../research/trial_revision/drift.py#L67) kiểm kiểu trước khi tra bộ đệm. Số thực bị từ chối dù bộ đệm đã có kết quả số nguyên. |

Từ gốc kho, cùng các lệnh ở phần môi trường bên dưới, cả Python 3.10.7 và 3.13.17 đều **32/32 đạt, mã 0**. Trình kiểm lệnh trả 0 ở cả hai. Dãy mã con là 0, 1, 1, 0, 0, 0. Lệnh chẩn đoán thống kê phát hiện đúng 27 ô ở bảng cũ và 0 ở bảng đính chính. Đã kiểm lại đầy đủ sau khi giao diện lệnh và phép kiểm nhiễu đổi trong lúc chạy. Không trộn lượt đang có thay đổi với kết quả trên.

Phạm vi là Windows với phép so dấu nhiễu chính xác mặc định. Tùy chọn `drift --verify --portable` và kiểm Linux do nhóm tích hợp phụ trách. Chưa kết luận về hai phần này. Biên bản phía dưới giữ nguyên kết quả lịch sử để so sánh.

## Biên bản RDL-86 trước sửa

**Chưa nghiệm thu RDL-78.** Các con số và lịch đã lưu qua kiểm độc lập trên Windows. Còn sáu ca thất bại ở phiên bản trong [dấu nguồn đã đọc](reviewed.json). Hai ca có thể làm lệnh tích hợp xác nhận một bộ bằng chứng mâu thuẫn, bốn ca còn lại thuộc các hàm Python nội bộ. Chưa thấy sai lệch do sáu lỗi này trong chính các bảng phát triển đã lưu. Giữ sáu kiểm thử đỏ để chủ bài sửa ở nguồn và kiểm lại.

## Bằng chứng lỗi

| Vị trí | Cách tái hiện và kết quả | Mức ảnh hưởng và cách sửa |
|---|---|---|
| [records.py dòng 137](../../research/trial_revision/records.py#L137) | Trong thư mục do engine sinh, giữ passed bằng true nhưng thay checks bằng danh sách rỗng **hoặc** thêm error ghi thất bại. Tính lại dấu tệp, manifest và integrity. Hai lần check-run đều trả mã 0 và verified bằng true. | Chặn nghiệm thu tích hợp. Bộ kiểm chỉ đọc passed. Nên đối chiếu toàn cấu trúc báo cáo thành công, đủ bốn phép kiểm và nhãn test_suite theo [engine](../../src/retail_lab/engine.py). Từ chối tệp vừa báo lỗi vừa ghi đạt. |
| [limits.py dòng 65–99](../../research/trial_revision/limits.py#L65) | Gọi plan(4), đặt phần bands của từ điển trả về thành tuple rỗng, sau đó certificate(4) trả danh sách rỗng. Tổng cận bằng 0 vẫn qua điều kiện cuối. | Dữ liệu có thể đổi qua tham chiếu chung trong cùng tiến trình. Lưu bản bất biến bên trong bộ nhớ đệm và trả bản sao. Kiểm số mốc, mốc cuối và tổng mức lỗi phân bổ trước khi cấp chứng nhận. |
| drift.py dòng 86 trước sửa · [calendar hiện tại](../../research/trial_revision/drift.py#L95) | Giữ traffic bằng [77,106,57]. calendar chấp nhận [81,180,100] và tính phí 81 cặp ở nhóm đầu dù lịch chỉ có 4 khối 20 cặp. Cũng chấp nhận [80,180] và chỉ trả hai nhóm. | Hai lỗi hợp đồng ở API nội bộ. Phải đủ ba nhóm và cỡ đăng ký mỗi nhóm phải là bội 20 trong 20–240 trước khi chia lấy phần nguyên. Điều này khác việc có người tuyển dư trong ngày khi dừng sớm trên một cỡ đăng ký hợp lệ. |
| drift.py dòng 65 trước sửa · [risk hiện tại](../../research/trial_revision/drift.py#L67) | Sau risk("edge",4,"bands"), gọi lại với 4.0 được trả kết quả lưu đệm dù plan(4.0) vốn bác kiểu float. | Kiểm kiểu số khối trước khi tra bộ nhớ đệm hoặc dùng bộ đệm phân biệt kiểu. Kết quả kiểm tham số phải độc lập thứ tự gọi. |

Tất cả thay đổi tái hiện chỉ tác động đến bản sao thử nghiệm tạm hoặc đối tượng trong tiến trình kiểm. Không thay nghiên cứu hay bằng chứng gốc. Sáu ca nằm cuối [test_rdl86.py](test_rdl86.py), không có dấu bỏ qua hoặc xfail. Các lỗi nội bộ không có nghĩa người nộp JSON có thể thay trực tiếp bộ nhớ đệm.

## Phần đã qua kiểm

### Đính chính

[oracle.py](oracle.py) đọc cả hai cây JSON của [báo cáo cũ](../../research/sequential/development.json) và [bản đính chính](../../research/trial_revision/corrected.json). Trong 1.482 ô, đúng 27 ô khác nhau. Chỉ se và ci95 đổi. Đã đối chiếu dấu của nội dung, danh sách thay đổi và từng trường còn lại. Mỗi ô sửa chỉ phụ thuộc lịch có đúng một lần xem ở cả ba nhóm. Do đó số cặp và ngày chốt đã xác định trong mỗi hạt. Với hiệu ứng d tính theo 1/20 nghìn đồng, số cặp n, lưu lượng t và ngày chốt D tính cả độ trễ, tiền trong thử bằng nd và tổn thất chờ bằng max(d,0)tD − nd. Trừ từng vế theo hạt đối với hiệu. Từ các số nguyên này đã tính lại trung bình, độ lệch chuẩn giữa lịch và hai cực trị cho cả 27 ô. SE **điều kiện** bằng 0 trong khi độ phân tán giữa lịch có thể dương.

### Biên phương sai và độ nhạy

- [Phép kiểm độc lập](oracle.py) không gọi hàm sinh biên của RDL-78. Kiểm đủ 12 lưới, 42 mốc và 1.920 góc dải của 30 lần xem sau mốc đầu. Dùng phân số tính phương sai cực đại, cộng trực tiếp hạng hiệp phương sai có phần tử mới. Tính xác suất góc bằng cách tích phân đạo hàm theo tương quan từ 0 tới r. Tính cận tổng trái bằng phép cộng từng phần có cả đuôi vô hạn. Mỗi mốc thỏa mức chi và tổng cho ba nhóm dưới 5% trong giả định đã nêu.
- Chứng minh trong [MATH.md](../../research/trial_revision/MATH.md) dùng đúng phần tăng của cùng ma trận cực đại, tương quan không âm và kỳ vọng không dương ở **mọi** mốc. Khi bỏ ngưỡng dừng dưới, sự kiện báo thắng nằm trong hợp các lần vượt trên của đường đã bỏ trung bình. Cận cặp mốc xét lần vượt đầu trong hợp này. Không cần giả định AR(1) để áp dụng chặn. Phép mô phỏng thì chọn AR(1) cụ thể. Các kiểm số không phải chứng nhận làm tròn có hướng.
- Tự vét lịch tối thiểu phương sai trên ba cỡ nhóm. Sinh nhiễu chung theo giao thức, nhân nhân tử Cholesky của ma trận hiệp phương sai đầy đủ. Theo dõi các đường còn tiếp tục, số đến cùng ngày, lãi, phí và số quyết định thắng. Khớp thống kê từng lịch và đủ 294 ô của [drift.json](../../research/trial_revision/drift.json), kể cả hiệu ghép cặp. Xác suất toàn không tính riêng qua mật độ chung các mốc trước trên miền tiếp tục và xác suất có điều kiện mốc cuối. Sai khác tích phân lớn nhất quan sát khi chạy trực tiếp trên 3.10 khoảng 2,2 × 10⁻¹⁵.
- Tại edge, bands báo nhầm 12.208/300.000 đường, khoảng 4,0693%, tích phân 4,0390%. Công suất 7,729% dưới fixed 9,378%. Ngoài miền, tỷ lệ báo nhầm tăng lên 15,5470% ở outside và 8,3710% ở bias. Không dùng 21 triệu lượt chấm làm số đường độc lập, không suy diễn kết quả thực tế từ ví dụ. Đây là hậu kiểm cùng hạt phát triển.

### Lịch gốc và lệnh tích hợp

[p12_oracle.py](p12_oracle.py) duyệt trực tiếp mọi bộ ba lịch khả thi, tính giá trị kỳ vọng theo xác suất còn tiếp tục, kiểm cận và lịch chứng minh. Dựng riêng luồng hiệu ứng và nhiễu, xác định ngày kết thúc bằng điều kiện dừng sau lần đầu, kiểm KPI và xác suất báo nhầm. Đã đối chiếu đủ 30 hạt 5201–5230, mỗi hạt bốn phương pháp trên hồ sơ small. Ca 5201 có 3.163 lịch khả thi, cận dự báo 10.798,918680 nghìn đồng. Lịch giả chỉ đạt 8.363,810998 nghìn đồng bị bác. Các ca ngân sách hoặc số ngày bằng 0, hiệu ứng âm, hai đầu alpha và giới hạn quỹ đều đã thử. Các ca sai hạt, tham số lệnh, lịch tự nhận tối ưu, KPI, delta, cờ lặp trộn dấu bằng và cấu hình lạ bị từ chối đúng.

Demo được gọi trực tiếp với **duy nhất nơi tạo thư mục tạm** chuyển vào thư mục kiểm chéo. Thử check-run thật bằng tiến trình con. Không gọi demo nguyên trạng vì demo mặc định ghi thư mục tạm vào vùng nghiên cứu. Báo cáo đã xác minh xuất xứ tính toán theo nguồn tại chỗ, không chứng thực danh tính, thời gian, tốc độ hay số bước solver thực sự thực hiện.

## Môi trường và lệnh kiểm lại

Windows Python 3.10.7 và 3.13.17, NumPy 2.2.6, SciPy 1.15.3, một luồng. Hai môi trường cùng **26 đạt và 6 thất bại** trong bộ kiểm chéo. Trình đối chiếu CLI [commands.py](commands.py) trả 0 ở cả hai môi trường. Các lệnh con check golden, check forged, diagnose cũ, diagnose mới, report --verify, drift --verify có mã lần lượt 0, 1, 1, 0, 0, 0. Hai mã 1 này là bác bản sai như dự kiến. Pytest còn mã 1 do sáu ca ở trên.

Từ gốc kho dùng các lệnh sau với Python đã chọn. Với bản Python nhúng cần đặt thư mục kho hiện hành trước bản sao cũ có sẵn trong đường dẫn nhập. Không sửa cài đặt Python.

```powershell
$env:PYTHONUTF8 = $env:PYTHONDONTWRITEBYTECODE = "1"
$env:OPENBLAS_NUM_THREADS = $env:OMP_NUM_THREADS = $env:MKL_NUM_THREADS = $env:NUMEXPR_NUM_THREADS = "1"
$py = ".venv/Scripts/python.exe"
& $py -B -m quality.trial_revision_review.commands
& $py -B -m pytest -q -p no:cacheprovider quality/trial_revision_review --tb=short
```

Với Python nhúng, đặt biến $py trỏ đến trình thông dịch đó, rồi dùng hai lệnh dưới. Trình kiểm con cũng đặt ưu tiên thư mục hiện hành như vậy.

```powershell
& $py -B -X utf8 -c "import os,sys,runpy;sys.path[:0]=[os.getcwd(),os.path.abspath('src')];runpy.run_module('quality.trial_revision_review.commands',run_name='__main__',alter_sys=True)"
& $py -B -X utf8 -c "import os,sys,runpy;sys.path[:0]=[os.getcwd(),os.path.abspath('src')];runpy.run_module('pytest',run_name='__main__',alter_sys=True)" -q -p no:cacheprovider quality/trial_revision_review --tb=short
```

**Giới hạn nền tảng.** Chưa chạy Linux. [drift.py dòng 124](../../research/trial_revision/drift.py#L124) đòi băm nhiễu trùng từng byte với Windows. [Biên bản tương thích](../portability/README.md) ghi nhận dòng nhiễu này có thể khác trên Linux. Cần kiểm thực tế bởi người phụ trách Linux. Giữ đối chiếu chính xác ở Windows. Tách cảnh báo khác byte khỏi kiểm số học ở nền tảng khác nếu cần chỉnh.
