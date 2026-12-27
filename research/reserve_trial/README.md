# RDL-106 · Thử nghiệm P04 có hai cổng

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Đã diễn tập trên 10 danh mục phát triển. Chưa có kết luận xác nhận.** Thư mục không chứa lịch hạt mới hay dấu cam kết thật. Mô đun chỉ sinh dữ liệu giả tại chỗ. Không có đường nhập hồ sơ bên ngoài, đề nghị cho vay hoặc tác vụ giao dịch.

[Giao thức trước đo](PROTOCOL.md) · [Giao thức tệp RDL-107](SCHEMA.md) · [Kiểm thử](test_reserve_trial.py) · [Biên bản và tài nguyên](DRY_RUN.md) · [Chứng minh phương pháp](../reserve_design/METHODS.md)

## Đọc kết quả

Đệm đều hiệu chỉnh mang tên `scalar`. Phương án theo vùng mang tên `conditional`. Tên `candidate` chỉ phương án RDL-39 cũ. Hai dãy mới được tạo với cùng ngân sách tính toán. Chọn trong tiền tố đạt kiểm nhị thức bằng một mẫu hiệu chỉnh dùng chung. Mỗi chính sách nhận cùng một nhiễu mới sau khi chốt.

* **Cổng 1** kiểm xác suất vượt tổng hoặc bất kỳ vùng nào khi dùng nhiễu bao. Mỗi danh mục đóng góp đúng một biến cố cho mỗi phương pháp. Ở 1.000 danh mục phải có tối đa 38 lần cho **từng** phương pháp. Dấu hiệu vượt khi thử nhiều vị trí nóng trong cùng danh mục chỉ tính một lần.
* **Cổng 2** chỉ mở khi cổng 1 qua. Dùng cận dưới một phía 95% cho trung bình chênh lệch điểm ghép cặp theo danh mục trên ba thế giới của P04 cũ. Phép t xấp xỉ ngay cả với 1.000 danh mục. Xem cả số lần lùi, SE, P10, các vị trí cực trị, trung bình bỏ 1% hiệu lớn nhất theo trị tuyệt đối và mức thiếu ở đuôi. Không thay tiêu chí chính bằng chỉ tiêu phụ.
* Luật bao dùng D⁺ = max(0,095Z, 0,15Z) với cùng Z. Phần dịch trừ nửa phương sai chỉ áp dụng cho nhiễu riêng. Nếu trừ thêm σ²/2 vào **nhân tố chung** thì hàm theo σ có thể đạt đỉnh ở trong đoạn, không được dùng lập luận lấy hai đầu như ở đây. Cổng điểm dùng luật cũ, không chứng minh lợi ích theo toàn dải biến động. Tỷ lệ vượt EL, tác động hai vùng nóng, tương quan, trần hạ và tăng sử dụng chỉ là chẩn đoán.

## Ai kiểm được điều gì?

| Cách kiểm | Kiểm tra được | Giới hạn |
|---|---|---|
| Đọc lại tiền tố khi nối lô | Manifest, chuỗi dấu, thứ tự, lịch dừng theo số đếm đã lưu, liên kết quyết định, phép trừ điểm | Không tái dựng toàn bộ nhiễu và bộ giải. Cần giữ riêng dấu đuôi sau mỗi lô |
| `verify dry` hoặc `verify trial` | Dựng lại danh mục, giá trị từ picks của cả 43 bản, ma trận, cận đối ngẫu, số đếm từng mức đã thử, điều kiện lùi, mọi số chấm, bảng CSV và hai cổng. Đối chiếu ba thế giới với sổ độc lập kế thừa | Chứng minh tính nhất quán và khả thi. Chưa xác thực nguồn gốc mọi phương án |
| Thêm `--replay` | Tái giải bằng chính quy trình RDL-106 và so khớp toàn bộ từng bản ghi, kể cả sau khi dừng và các đối chứng | Có thể lặp lại cùng lỗi triển khai |
| [Kiểm nguồn gốc](provenance/__main__.py) | Thực hiện kiểm tính nhất quán, sau đó dựng lại 43 danh sách qua RDL-100 và 5 đối chứng qua các hàm gốc. Không dùng `solver.solve` hoặc hàm gói cả năm phương án của RDL-39. So cả danh sách sau khi dừng, danh sách không được chọn, giá trị và cận | Dùng chung bộ giải LP, mô hình và thư viện nền. Không thay thế phản biện độc lập của RDL-107 |

Trong kiểm thử, bỏ hết lựa chọn ở cả hai mức cuối sau khi trượt, đổi giá trị tương ứng thành −3.300 rồi tính lại dấu vẫn cho một nghiệm khả thi dưới cận. Thay `baseline` bằng `scenario_v2` kèm đúng số tiền cũng có thể qua kiểm sổ. Cả hai bị bác khi kiểm nguồn gốc. Vì vậy trước nghiệm thu cần **kiểm nguồn gốc hoặc tái giải toàn bộ**, ưu tiên thêm kiểm chéo riêng. Không dùng một kết quả `audit(...) == []` để chứng nhận danh sách đến từ đúng bộ giải.

## Diễn tập cục bộ

Từ gốc kho, CPython 3.10.7 và phụ thuộc trong requirements.lock. Tệp khô đã lưu giữ dấu môi trường gốc. Dùng thư mục đích trống khác khi muốn đo trên môi trường khác. Không thay `dry/` bằng số liệu mới.

```powershell
$py = ".venv/Scripts/python.exe"
$env:OMP_NUM_THREADS = $env:OPENBLAS_NUM_THREADS = $env:MKL_NUM_THREADS = $env:NUMEXPR_NUM_THREADS = "1"
$mod = "research.reserve_trial"
$dry = "research/reserve_trial/dry"
$tail = "cb975b5581168402d18f801ca402c35e03c3eed098a6b740eeec97c728c03a48"
$review = "d73415c228332e70bfd3f99c7914f732992827d14b2072a241f3c70cf5d00fb5"
& $py -B -X utf8 -m pytest -p no:cacheprovider research/reserve_trial -q
& $py -B -X utf8 -m $mod verify dry --count 10 --out $dry --tail-sha256 $tail
& $py -B -X utf8 -m $mod verify dry --count 10 --out $dry --tail-sha256 $tail --replay
& $py -B -X utf8 -m research.reserve_trial.provenance dry --out $dry --tail-sha256 $tail --review-sha256 $review
```

Tạo lại từ đầu trong thư mục thử riêng bằng `python -B -X utf8 -m research.reserve_trial dry-run --count 10 --out runs/reserve-dry-copy --batch 10`. Có thể dùng `--batch 3` và gọi tiếp cùng đích để diễn tập nối lô. Mã thoát 0 cho một lô ghi thành công, kể cả khi `complete=false`. Không diễn giải mã thoát là đã vượt hai cổng. Lỗi CLI chính trả 1 và JSON có trường error.

## Quy trình chỉ dành cho điều phối sau khi được phép

**Chưa chạy các lệnh dưới đây trên dữ liệu xác nhận.** Các biến `$planHash`, `$list`, `$out`, `$lock` và `$tailTrial` phải do điều phối cung cấp hoặc giữ độc lập. `$out` là thư mục riêng cho một lần chạy. Không dùng chung với lô khô. Không tự tạo lịch từ ví dụ. Không đặt tệp lịch riêng trong thư mục phát hành.

1. Cam kết danh sách chuẩn ở nơi riêng. Ghi nhận độc lập dấu của [PIN.json](provenance/PIN.json) và phiên bản nguồn được reviewer duyệt. Chạy hai lệnh khóa. Lệnh đầu tạo mới độc quyền `research/reserve_trial/FREEZE.json`, chỉ cần chuỗi SHA-256 và không mở danh sách. Lưu `lock_sha256` trả về làm `$lock` ở nơi độc lập trước khi mở danh sách.

```powershell
& $py -B -X utf8 -m $mod freeze --plan-sha256 $planHash
& $py -B -X utf8 -m $mod verify freeze --plan-sha256 $planHash --lock-sha256 $lock
```

2. Mở tệp lịch sau khi khóa. Lô đầu ghi từng hạt, mặc định 25. Kết thúc mỗi lô lưu `committed` và `tail_sha256` bên ngoài thư mục kết quả. Dùng giá trị mới nhất cho `$tailTrial` khi gọi lô tiếp theo. Không mở bảng kết quả giữa kỳ. Dừng nếu mã thoát khác 0 hoặc không khớp dấu.

```powershell
& $py -B -X utf8 -m $mod run --plan $list --lock-sha256 $lock --out $out --batch 25
& $py -B -X utf8 -m $mod run --plan $list --lock-sha256 $lock --out $out --batch 25 --tail-sha256 $tailTrial
```

3. Khi `complete=true`, giữ riêng dấu cuối và dấu summary. Với cùng môi trường đã khóa, chạy cả hai kiểu kiểm sau. Lệnh nguồn gốc cần dấu riêng của mô đun kiểm được chốt trước. Không tự tính lại mốc kỳ vọng từ bản vừa nhận để thay dấu đã lưu.

```powershell
& $py -B -X utf8 -m $mod verify trial --plan $list --lock-sha256 $lock --out $out --tail-sha256 $tailTrial --replay
& $py -B -X utf8 -m research.reserve_trial.provenance trial --plan $list --lock-sha256 $lock --out $out --tail-sha256 $tailTrial --review-sha256 $review
```

## Giới hạn an toàn và phục hồi

* Khóa chính gồm mã sinh, chọn, chấm, tổng hợp, CLI, tệp phụ thuộc được liệt kê trong [seal.py](seal.py), giao thức và quy cách lưu. Nó so đúng môi trường hệ điều hành, Python và bốn thư viện chạy, không chứng thực máy hay các tệp nhị phân. Mã kiểm nguồn gốc đọc riêng có khóa riêng để giữ nguyên mã đã diễn tập. Dấu không thay chữ ký. Giữ riêng cả hai dấu.
* Chỉ một tiến trình ghi trên ổ cục bộ hỗ trợ hard link và khóa tệp. Ghi tệp tạm cùng thư mục, flush, fsync rồi tạo hard link độc quyền ở tên cuối. Không ghi đè. Trên Windows không cam kết độ bền khi ổ đĩa hoặc điện nguồn hỏng. Hệ thống không tự xóa tiền tố đã hoàn chỉnh. Tệp tạm dang dở không được dùng làm dữ liệu.
* Khi ngắt đột ngột, có thể đã ghi thêm vị trí sau dấu cuối cùng điều phối nhận. Kiểm từ manifest đến vị trí đã giữ dấu, đối chiếu các bản ghi bổ sung và lập biên bản trước khi tiếp tục với dấu đuôi đã kiểm. Nếu không có mốc ngoài đáng tin, chỉ kiểm chuỗi nội bộ không thể loại trừ việc thay toàn bộ dữ liệu. Không xóa `HALT.json` hoặc thay hạt. Nếu có tệp này, trạng thái sai hoặc khóa đổi, dừng và điều phối xem xét. Không tự nối bằng mã mới.
* Không ghi dấu tốc độ vào dữ liệu tham gia suy luận. Việc chạy một phần chỉ cung cấp tình trạng tiến độ và tài nguyên. Kết luận chỉ được đọc sau đủ mẫu, đối chiếu độc lập và rà soát sự cố.
