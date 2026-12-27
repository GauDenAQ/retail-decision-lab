# Bốn tuần tự học từ một quyết định bán lẻ

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Mỗi tuần có một sản phẩm nộp được vào Git. Làm trên nhánh cá nhân, ghi phiên bản Python, lệnh, hạt, cấu hình và cách phát hiện một kết luận sai. Chạy từ gốc kho tin cậy sau [bước cài đặt](../README.md). Lệnh `grade --own-code` chạy Python của chính bạn trên máy. Khi nhận bài từ người khác, chỉ dùng `check` trong kho của mình và đọc mã dưới dạng văn bản.

**Tự chấm từng kỹ năng.** Chọn [P02 biểu phí](labs/p02/README.md), [P03 tiền gửi](labs/p03/README.md), [P04 hạn mức](labs/p04/README.md), [P07 phân công](labs/p07/README.md) hoặc [P10 đánh giá chính sách](impact/README.md). Các bài này yêu cầu ít nhất 80/100 và qua các điều kiện bắt buộc của từng bài. Xem [cách nộp một tệp quyết định](labs/README.md) cho bốn bài đầu. Mốc 75/100 phía dưới dành riêng cho hồ sơ tổng kết bốn tuần.

**Luyện một lượt trong 10 phút.** [Chọn một trong 12 đề](https://gaudenaq.github.io/retail-decision-lab/practice/), thử [bản in](../reports/practice/word/Defense_Workbook.docx) hoặc [bộ trình chiếu](../reports/practice/slides/Defense_Brief.pptx). Dùng [quy tắc mở phiếu và chấm lập luận](defense/README.md) khi đổi vai. Muốn bắt đầu từ sổ thu chi, làm [bài P02](labs/p02/README.md) trước.

## Tuần 1 · Chọn đúng đối chứng

Đọc [đề hai kênh](starter/README.md). Với mỗi khách, ghi giá trị khi gọi, nhắn và không liên hệ. Thử hai chiến lược là gọi người có lợi ích lớn nhất và gọi người mất nhiều nhất nếu phải chuyển sang nhắn. Hãy tìm ví dụ chiến lược thứ hai cũng sai khi thiếu cả hai kênh.

Tạo [bài làm riêng và biên nhận](submission/README.md) ở ngoài `runs/`. Dùng tên thư mục mới. Nếu dùng bộ cài Windows, thay dòng đầu bằng `$py = ".\.local\win313\python.exe"`. Chạy trọn từng khối PowerShell để đọc đúng đường dẫn tiếng Việt. Khối `finally` khôi phục bảng mã cũ sau khi đọc JSON.

```powershell
$py = ".\.venv\Scripts\python.exe"
$work = "Bài tự làm/P01"
$prior = [Console]::OutputEncoding
try {
    [Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
    $job = & $py -B -X utf8 -m training.submission new $work | ConvertFrom-Json -ErrorAction Stop
    if ($LASTEXITCODE -ne 0) { throw "Chưa tạo được bài mới" }
    if (!(Test-Path -LiteralPath $job.edit) -or !(Test-Path -LiteralPath $job.tests)) {
        throw "Không tìm thấy hai tệp của bài vừa tạo"
    }
} finally {
    [Console]::OutputEncoding = $prior
}
$job | Format-List
```

Giữ riêng mã `$job.id`. Kiểm đường dẫn `edit`, tự viết `assign` trong đúng `student.py`, thêm ít nhất một ca có đáp số tính tay vào `tests.json` theo [lược đồ](submission/README.md#tự-viết-ca-thử). Thử ngay khi đã đọc và tin cậy mã.

```powershell
$proof = "Hồ sơ nộp/P01 lần 1"
$prior = [Console]::OutputEncoding
try {
    [Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
    $r = & $py -B -X utf8 -m training.submission grade $work --id $job.id --own-code --out $proof | ConvertFrom-Json -ErrorAction Stop
    $code = $LASTEXITCODE
    if ($code -notin 0,1) { throw "Chưa tạo được biên nhận" }
    if ($r.graded -ne $job.edit -or !(Test-Path -LiteralPath $r.packet -PathType Container)) {
        throw "Kiểm lại bài đã chấm và thư mục biên nhận"
    }
} finally {
    [Console]::OutputEncoding = $prior
}
$r | Format-List
& $py -B -X utf8 -m training.submission check $proof --id $job.id --seal $r.seal --source $work
if ($LASTEXITCODE -notin 0,1) { throw "Cần kiểm lại đường dẫn và dấu của bài" }
& $py -B -X utf8 lab.py run P01 --profile small --seed 42
```

Giữ `$r.seal` riêng với bản chụp, kể cả lần chưa đạt. Chép lại đúng thư mục `runs/…` lệnh cuối vừa in. Trong thư mục con `P01`, đối chiếu một đề xuất được chọn và lý do một hồ sơ bị loại trong `metrics.json` với dữ liệu đầu vào. Ở cỡ small, hạt 42, hồ sơ 4 bị lọc trước khi chấm do thiếu đồng ý tiếp thị. Nộp bản chụp sáu tệp cùng một trang giải thích khác biệt giữa dự báo và kết quả chấm. Giữ trang giải thích ở bên cạnh thư mục sáu tệp.

Lệnh cũ `python lab.py exercise P01 --new` vẫn tạo bản nháp trong `runs/`, nơi Git bỏ qua. Nếu đã làm tại đó, chuyển phần hàm tự viết sang thư mục mới và thêm ca thử của mình. `tests/test_training.py` chỉ kiểm bản trắng với đáp án mẫu.

## Tuần 2 · Mô hình hóa và kiểm chứng

Vẽ cây lựa chọn cho ba khách. Định nghĩa trạng thái, quy tắc chuyển, điều kiện cuối và số trạng thái tối đa trước khi tối ưu. Chứng minh tính đúng bằng quy nạp ngược. So với vét cạn ở các bộ tự sinh tối đa bảy khách. Thêm một ca công suất bằng 0, một ca lợi ích âm và một ca hòa. Chấm lại đúng mã bài với đích `Hồ sơ nộp/P01 lần 2`. Sau đó [thử lặp khách trên bản sao P01](submission/README.md#tạo-lỗi-trên-bản-sao-p01) bằng `lab.py audit`. Lệnh `verify` tạo lượt mới, không kiểm bản đang sửa.

```sh
python -m pytest -q tests/test_submission.py tests/test_training.py tests/independent/test_p01.py
python lab.py verify P03 --profile small
```

Ba tập pytest ở đây kiểm công cụ và mô hình của kho. Bằng chứng cho bài đã tự làm là biên nhận khớp mã bài, nguồn và ca thử của mình. Nộp thêm kiểm thử và bản giải thích vì sao chi ưu đãi trên toàn khoản tái tục có thể làm đảo chiều quyết định. Phân biệt điều kiện khả thi với chứng minh tối ưu.

## Tuần 3 · Dữ liệu, tác động và hiệu năng

Trước khi ghi con số lên CV, chạy `python -B -S -X utf8 -m quality.acceptance --json` tại gốc và tìm P09. Trong 5 ngày giả lập, mỗi ngày 750 hồ sơ, ba mức bình quân là 524,0 của quy tắc gốc, 703,6 của `roster_edf` và 688,2 của đề xuất. Tự tính hai hiệu và ghi rõ lịch nào đứng sau dấu trừ.

- **Quy tắc gốc** · `delta` trong hồ sơ một lần chạy lõi và `runs/latest.csv`, hoặc `delta_baseline` trong `runs/summary.csv` ghi nhận 15 / 0 / 1 bài cao hơn / hòa / thấp hơn.
- **Một đối chứng cố định cho mỗi bài, chọn theo trung bình cả mẫu** · `delta` trong `runs/summary.csv` ghi nhận 11 / 2 / 3 bài cao hơn / hòa / thấp hơn.
- **Đối chứng tốt nhất riêng từng hạt, chọn sau khi biết điểm** · `delta_vs_best_each` của [bộ kiểm](../quality/acceptance/README.md) ghi nhận 10 / 3 / 3 bài cao hơn / hòa / thấp hơn.

Ba bộ đếm dùng cùng 16 bài, cùng 100 cặp ban đầu. So chênh của P14 khi đổi cột và giải thích vì sao việc chọn sau khi biết điểm không phải một chính sách có thể áp dụng trước lúc ra quyết định. Ghi phiên bản, quy mô, đơn vị, kỳ và đối chứng trong mọi kết luận.

```sh
python lab.py data --profile small --seed 42
python lab.py learn --profile standard --seed 42
python lab.py run P10 --profile small --seed 42 --set shock=-0.8
python lab.py benchmark P01 --profile standard --seed 42
```

Kiểm khóa ghép và mốc biết thông tin theo [từ điển](../docs/DATA.md). Cho ba xác suất dự báo 0,2, 0,5 và 0,9 với nhãn quan sát lần lượt là 0, 1 và 1. Tự tính điểm Brier bằng trung bình bình phương sai số. Vì sao điểm Brier thấp hơn chưa bảo đảm xác suất dự báo sát tỷ lệ quan sát hơn trong từng nhóm? So với các chỉ số trong tệp `P10/calibration.json` mà lệnh `learn` vừa in đường dẫn.

Ở P01, lệnh `benchmark` in chênh lệch với quy tắc ban đầu. Mở `series.json` của lượt vừa chạy, lấy `runs[*].scores`, lập thêm cột `solve − greedy` cho từng hạt. Ghi hạt có chênh lệch nhỏ nhất và đối chiếu với `paired.greedy.worst`. Vẽ thời gian theo quy mô từ [phép đo](../reports/loads.json), ghi rõ phần khởi động và giới hạn RAM. Không suy rộng từ một hạt sang quy mô ngân hàng.

## Tuần 4 · Liên thông và bảo vệ

Với [bài P12](../projects/P12/README.md), hãy ghi riêng chi phí bình quân và số tiền cần dành sẵn nếu thử đủ cả hai đợt. Sau đó tự trả lời [Chi bình quân có đủ để quyết định mở thử?](defense/questions.md#p12) trước khi đọc lời giải.

```sh
python lab.py integrated --profile small --seed 42
python lab.py integrated --profile small --seed 43
python lab.py integrated --profile small --seed 43 --set budget_each=0.95
python lab.py integrated --profile small --seed 42 --set staff_pct=0
python -m pytest -q tests/test_integrated_campaign.py
```

So hai lượt cùng hạt 43 để đo thay đổi khi giảm quỹ. So hai lượt cùng hạt 42 để xem tác động khi mất toàn bộ chuyên viên. So hai lượt mặc định để thấy biến động giữa các quần thể giả lập. Theo dõi một khách từ điều kiện hợp lệ đến lịch phục vụ. Giải thích cách xử lý một đề xuất bị từ chối, phí liên hệ và giới hạn số vòng.

Bảo vệ trong 10 phút theo [kịch bản](../commercial/DEMO.md) rồi trình bày một trường hợp nên dừng. Nộp bản ghi kiểm thử, sơ đồ dòng dữ liệu, [đề xuất thử nghiệm giới hạn](../commercial/README.md) và [bảng giá ba kịch bản](../commercial/COSTS.md).

## Chấm trên 100 điểm

**30/30 là số ca đạt của bài hai kênh**. Ca tự viết được đếm riêng. Dù đạt cả hai nhóm, biên nhận vẫn để trống điểm hồ sơ. Người phản biện phải đọc chứng minh, xem cách sửa lỗi và chấm đủ sáu mục dưới đây. Không cộng 30 vào thang 100 hay quy đổi phần trăm ca đạt sang điểm hồ sơ.

| Nội dung | Điểm | Bằng chứng |
|---|---:|---|
| Xác định quyết định và đối chứng | 15 | Đơn vị, kỳ, tùy chọn bỏ qua, ví dụ phản chứng |
| Thuật toán và lập luận | 20 | 30/30 ca chấm đúng bản, chứng minh và độ phức tạp |
| Kiểm định độc lập | 20 | Ca tự viết có đáp số đúng, vét cạn, thử sửa nghiệm, kiểm biên và hồi quy |
| Thực nghiệm | 20 | Khóa seed, dữ liệu đúng thời điểm, chênh lệch ghép cặp, chi phí tài nguyên |
| Liên thông | 15 | Đếm trùng, tải, chi thực, phương án dự phòng |
| Bảo vệ | 10 | Nêu một kết quả xấu, điều kiện dừng, giới hạn và giá có thể tính lại |

Mức đề xuất để tự đánh giá là 75 điểm. Chưa đạt ở mọi mức điểm nếu dùng nhãn tương lai để ra quyết định, làm rò dữ liệu, bỏ qua từ chối liên hệ, tính hai lần, tự nới giới hạn, sửa bộ chấm để qua, giấu lần thất bại hoặc tuyên bố hiệu quả tại một tổ chức thật.

Sau khi nộp mới mở [gợi ý và lời giải](answers/README.md). [Ghi dự án vào hồ sơ nghề nghiệp](PORTFOLIO.md).
