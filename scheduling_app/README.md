# Phòng thực hành lập lại lịch

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Công cụ dòng lệnh chạy trọn một tình huống trước khi liên hệ khách. Bạn có thể giảm quỹ, thay số lượt mỗi kênh hoặc cho một nhân viên vắng rồi so sánh các lịch, xem chứng cứ và kiểm lại phép tính. Điểm tính bằng **đồng dự báo trong 30 ngày**. Không dùng dữ liệu thật, không có lệnh liên hệ khách hoặc thực thi lịch.

| Bắt đầu từ một báo cáo có sẵn | Điều cần quan sát |
|---|---|
| [Nhiều biến động](examples/combined/report.md) · [JSON](examples/combined/summary.json) | Ba lịch hòa điểm. Cận giá của v0 còn lỏng, hai cách khác giúp khép cận. |
| [Đổi một đề xuất lấy hai](examples/exchange/report.md) · [JSON](examples/exchange/summary.json) | Tìm thêm 4.874.999 đồng dự báo bằng cách thay đổi ba khách trong phản ví dụ dựng riêng. |
| [Chưa khép cận](examples/open/report.md) · [JSON](examples/open/summary.json) | Khoảng cách 141 đồng. Chứng thư hợp lệ vẫn có thể chưa chứng minh tối ưu. |

## Chạy từ gốc kho

Dùng môi trường dự án có các thư viện trong [khóa phụ thuộc](../requirements.lock). Các lệnh dưới dành cho PowerShell. Khi đã kích hoạt môi trường, có thể thay `& $py` bằng `python`.

```powershell
$py = ".venv/Scripts/python.exe"
& $py -B -m scheduling_app run --out "runs/lich-dau"
& $py -B -S -m scheduling_app verify --input "runs/lich-dau/result.json" --bundle
& $py -B -m scheduling_app verify --input "runs/lich-dau/result.json" --bundle --rebuild
```

Dùng tên thư mục mới cho mỗi lần chạy. Lệnh đầu tạo ba tệp, tự mở lại và đối chiếu trước khi báo kết quả.

- `report.md` là báo cáo diễn giải, có bảng kênh, thay đổi, điểm và cận.
- `summary.json` là bản gọn cho giao diện. Xem [hợp đồng tích hợp](INTEGRATION.md).
- `result.json` giữ đề, lịch trước biến động, các lịch mới, chứng cứ, dấu dữ liệu và bản gọn. Tệp này được ghi cuối. Nếu thiếu, không dùng hai tệp kia như một kết quả hoàn chỉnh.

Lệnh thứ hai dùng Python chuẩn, không cần trình giải. Nó đọc `result.json`, dựng lại biến động từ hạt và thông số, kiểm từng lịch, từng cận và tính lại báo cáo. Bỏ `--bundle` nếu chỉ có hồ sơ đầy đủ. Lệnh thứ ba còn sinh lại đề bằng thư viện dự án, đối chiếu lịch ban đầu, v0, v3 và tính đủ điều kiện của các đề xuất. Không dùng `-S` cho bước sinh đề.

```powershell
& $py -B -m scheduling_app run --seed 13601 --profile small --scenario combined --budget-pct 70 --capacity-pct 85 --seconds 5 --out "runs/lich-thu-hai" --json
& $py -B -m scheduling_app run --help
```

`--json` in đúng nội dung tóm tắt ra luồng chuẩn dưới dạng JSON gọn. Lỗi đi ra luồng lỗi. Mọi tệp văn bản dùng UTF-8.

### Tham số

- `--seed` từ 13601 tới 13699, mặc định 13601. Đây là miền riêng của bài tập.
- `--profile smoke` mặc định gồm 80 khách và 4 nhân viên. `--profile small` gồm 1.000 khách và 8 nhân viên. Tên kế thừa từ bộ sinh. Không mở quy mô lớn hơn qua lệnh này.
- `--budget-pct` từ 0 đến 100. Giá trị được chỉ định thay thế tỷ lệ quỹ của kịch bản. Chẳng hạn `combined --budget-pct 70` còn 70% quỹ gốc, không nhân thêm 80%.
- `--capacity-pct` từ 0 đến 100, mặc định 100. Nhân từng trần gọi, tin nhắn và ứng dụng với tỷ lệ rồi lấy sàn. Không sửa số phút hoặc kỹ năng. Quỹ cũng lấy sàn theo đồng.
- `--seconds` từ 0 đến 30, mặc định 5. Đây là mốc mềm của bước tìm dự phòng sau kiểm giá. Đặt 0 vẫn kiểm giá và chạy đủ v0, v3. Mốc này không giới hạn toàn bộ quy trình.
- Chỉ nhận thông số nguyên và tên kịch bản có sẵn. Không nhận tệp khách hàng hoặc dữ liệu tùy ý để tối ưu.

| `--scenario` | Lịch cũ | Quỹ mặc định | Biến động |
|---|---|---:|---|
| `initial` | Trống | 100% | Lập lần đầu |
| `steady` | v0 ban đầu | 100% | Giữ nguyên nguồn lực |
| `absence` | v0 ban đầu | 100% | Một nhân viên còn 0 phút |
| `withdrawals` | v0 ban đầu | 100% | Chặn 10% mã khách, lấy sàn |
| `contraction` | v0 ban đầu | 75% | Giảm quỹ |
| `combined` mặc định | v0 ban đầu | 80% | Vắng một người và chặn 6% mã khách, lấy sàn |
| `exchange` | Trống | 100% | Phản ví dụ có đáp án, dựng riêng |

Mô hình chọn mã bị chặn trên toàn bộ dân số giả lập, kể cả mã chưa có đề xuất hoặc chưa từng vào lịch. Không có bằng chứng từng mã đã đồng ý liên hệ từ trước. Trường `blocked` đếm tất cả mã bị chặn. Trường `withdrawn` chỉ đếm mã bị loại khỏi lịch cũ vì bị chặn. Mọi lịch sau biến động đều dùng **cùng** lịch v0 ban đầu làm mốc phạt, kể cả khi điều chỉnh quỹ hoặc sức chứa.

### Mã kết thúc

| Mã | Diễn giải |
|---:|---|
| 0 | Các lịch và cận đã kiểm, điểm tốt nhất khớp cận chung. Một phương pháp riêng vẫn có thể còn khoảng hở. |
| 2 | Tham số không hợp lệ. |
| 3 | Có kết quả và chứng cứ hợp lệ. Khoảng chung còn mở hoặc một bước phụ của v3 gặp sự cố. |
| 4 | Thiếu hoặc sai chứng thư, báo cáo không khớp, JSON không hợp lệ. Không sử dụng hồ sơ. |
| 5 | Thiếu thư viện, bộ sinh hay bộ lập lịch bắt buộc không chạy được, kể cả ngắt trước khi có lịch. |
| 6 | Thư mục đích đã tồn tại hoặc không đọc hay ghi đủ tệp. |
| 7 | Một bước tùy chọn hết thời gian, vẫn giữ lịch và cận đã kiểm. Mã này ưu tiên hơn 3 và 0. |

Với mã 0, 3 hoặc 7, lệnh `run` có ghi hồ sơ. Lệnh `verify` trả lại trạng thái của hồ sơ đã xác minh. Nếu không có chứng cứ hợp lệ thì không cộng điểm, không tự suy ra tối ưu từ trạng thái của thư viện.

## Ba cách đọc một tình huống

1. [v0](../dispatch/ALGORITHM.md) tạo lịch tham chiếu có giá tài nguyên. Cận giá dùng số nguyên, có thể còn lỏng.
2. [v3](../research/portfolio_components/README.md) thử nhiều phương pháp rồi bổ sung kiểm chứng trên phần dư. Kiểm cả v3 và hồ sơ trung gian với v0 chạy riêng.
3. [Kiểm giá rồi tìm](../research/certificate_engine/followup/README.md) bắt đầu lại từ đúng lịch v0. Nếu chưa khẳng định được bằng giá và liệt kê, tìm phương án tốt hơn hoặc cận chặt hơn trong hạn mức. Không tự sửa v0.

Ba cách có chung thành phần, không phải ba mẫu thống kê độc lập. Công cụ tính lại tiền sau phạt, tài nguyên, điều kiện kỹ năng và các chứng cứ bằng số nguyên. Chọn lịch đạt điểm cao nhất. Nếu hòa, ưu tiên v0, v3, rồi lịch sau kiểm giá. Cận chung là cận riêng nhỏ nhất trên cùng đề. Nếu một lịch vượt cận của cách khác, từ chối xuất. Điểm khớp cận chung chứng minh giá trị tốt nhất theo đề, không chứng minh số lần đổi là nhỏ nhất.

Bộ sinh [dispatch.market](../dispatch/market.py) dùng các đề xuất P02–04, đã lọc điều kiện trước khi lập lịch. Mã chỉ chuyển ảnh chụp này cho các phương pháp, không gọi quyết toán. Phí hủy, đổi đề xuất và đổi người lần lượt là 600, 200 và 50 đồng trên mỗi khách theo [quy tắc](../dispatch/CONTRACT.md). Mã bị chặn phải loại khỏi lịch và miễn phạt. Khoản giữ chỗ chỉ ràng buộc ngân sách.

## Ba bài thực hành

### 1. Lịch trống có thể âm bao nhiêu?

```powershell
& $py -B -m scheduling_app run --scenario combined --seed 13601 --budget-pct 0 --out "runs/lich-quy-khong"
```

Lịch cũ có 18 người, trong đó 3 mã bị chặn nên miễn phạt. Không đủ quỹ cho liên hệ nào. Còn 15 khoản hủy, tổng 9.000 đồng, điểm ròng −9.000. Đặt `--capacity-pct 0` thay cho `--budget-pct 0` và dùng tên đầu ra khác để kiểm cùng kết luận ở hạt này.

### 2. Có nên giữ đề xuất lớn nhất?

```powershell
& $py -B -m scheduling_app run --profile small --scenario exchange --out "runs/doi-hai"
& $py -B -m scheduling_app run --profile small --scenario exchange --budget-pct 99 --out "runs/doi-hai-quy-99"
```

Ca này phát triển từ [phản ví dụ ghép cuộc gọi](../research/portfolio_components/cases.py). Với hạt 13601, quỹ 101 triệu. Một tin nhắn cần 52 triệu và có điểm 5.200.000. Tin nhắn rẻ nhất cần 50 triệu. Chọn tin đầu xong chỉ còn 49 triệu. Ghép hai tin 51 triệu và 50 triệu thì vừa hết quỹ, đạt 5.099.999 + 4.975.000. Cộng cuộc gọi riêng có điểm 1 và không dùng quỹ, tổng 10.075.000. Không thể chọn ba tin vì mỗi tin cần ít nhất 50 triệu. Khi chỉ còn 99% quỹ, không cặp nào vừa. Chọn tin 52 triệu cộng cuộc gọi đạt 5.200.001. Mỗi giá trị được đối chiếu bằng công thức độc lập sau khi các bộ giải đã trả kết quả.

Trong ca dựng riêng này, tăng hạt thêm một đơn vị sẽ tăng đơn vị dự trữ 1.000 đồng từ mốc một triệu. Phí và lợi ích không được hiệu chỉnh theo dữ liệu tài chính thực. Không dùng độ chênh trên ca dựng riêng để quảng bá hiệu quả kinh tế.

### 3. Cận chặt hơn có nhất thiết đổi lịch?

```powershell
& $py -B -m scheduling_app run --profile small --seed 13603 --seconds 0 --out "runs/chua-khep"
& $py -B -m scheduling_app run --profile small --seed 13603 --seconds 5 --out "runs/thu-tim"
```

Trong phép chạy đã lưu, mốc 0 trả mã 3, đạt 1.400.954 và còn cách cận 141 đồng. Cho phép tìm tiếp đã khép cận ở chính điểm đó, mã 0. Đây là lợi ích về mức chắc chắn của quyết định. Mốc mềm, tải máy hoặc phiên bản thư viện có thể làm lần dựng mới khác đi. Có thể kiểm ngay hồ sơ đã lưu bằng `verify --input scheduling_app/examples/open/result.json --bundle`.

[Chi tiết kiểm thử](QA.md) · [Cấu trúc dữ liệu dùng cho giao diện](INTEGRATION.md)
