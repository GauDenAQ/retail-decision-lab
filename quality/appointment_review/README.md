# P07 · Kiểm độc lập thử nghiệm giữ hẹn

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Phạm vi** — Bộ đọc kiểm một `trial.zip` phiên bản `p07-appointments/2` đã đóng theo [giao thức](../../research/appointment_trial/PROTOCOL.md) và [lược đồ](../../research/appointment_trial/README.md). Mỗi quan sát là một ca thiếu người, cỡ `small` với 144 hồ sơ. Mọi hiệu lấy lịch đang xét trừ `reference`. Kết quả chỉ có giá trị trong mô hình giả lập đã đăng ký.

## Chạy từ gốc kho

Dùng Python và thư viện theo [requirements.lock](../../requirements.lock). Thay H, C, B bằng ba dấu đã lưu **bên ngoài gói**. Mỗi dấu gồm 64 ký tự hệ 16 viết thường. H là SHA-256 byte kế hoạch, C là dấu danh mục nguồn chuẩn hóa LF, B là dấu của cả lô lựa chọn đã chốt trước khi chấm.

```sh
python -B -X utf8 -m quality.appointment_review trial.zip --sha256 H --code C --seal B
python -B -X utf8 -m pytest -p no:cacheprovider -q quality/appointment_review
```

- Mã thoát 0 cho biết kiểm đủ và khớp sổ. JSON có `verified=true`. Đọc riêng `primary.promising` để biết hai tiêu chí khoa học có đồng thời đạt hay không. **Một kết quả âm vẫn có thể có mã thoát 0.**
- Mã 1 báo lỗi kiểm dữ liệu trên stderr, không công bố điểm một phần. Mã 2 báo sai cú pháp. Tùy chọn lặp lại bị từ chối.
- Chỉ đọc, không giải nén ra đĩa, không gọi mạng hoặc bộ giải. Nạp tuần tự từng bản ghi, giữ lại các dòng tổng hợp. Chạy một luồng. `review.peak_bytes` và `review.elapsed_s` là tài nguyên của lần kiểm. `resources` tổng hợp số đo do bên chạy lô ghi.

## Từ hồ sơ đến quyết định

1. [archive.py](archive.py) bắt buộc đúng 1.024 hạt nguyên khác nhau trong miền đã đăng ký, đúng thứ tự, không nhận gói diễn tập. Kiểm lược đồ, kiểu dữ liệu, dấu thành viên và dấu nguồn cục bộ. Lượt đọc đầu tính lại phần được nhìn thấy, cam kết từng ca và B trước khi dựng lại thời lượng. Lượt sau kiểm lại dấu thành viên để phát hiện thay đổi giữa hai lượt.
2. [replay.py](replay.py) dùng chung bộ sinh nền `make_world`. Tự dựng nhân sự, việc, lịch cũ và thời lượng từ các luồng ngẫu nhiên tương ứng. Dùng lại các công cụ của [kiểm chéo ca](../shift_review/README.md) để xác minh việc khóa, vùng, kỹ năng, người đã nghỉ, quỹ phút, cận danh nghĩa, bước chọn vùng và tìm kiếm cục bộ. Đối với nhãn tối ưu P07 gốc, kiểm số cạnh đủ điều kiện, so với lịch tham lam và các lịch khả thi có sẵn theo chính mục tiêu P07.
3. Bộ chọn độc lập chỉ nhận `problem` và bốn dãy `routes`. Gọi Gₕ là số hẹn cũ đang chờ tại phút 125 được phục vụ trong ca và bắt đầu không muộn hơn giờ hẹn cộng h. Với M hẹn đủ điều kiện, Nₕ = M − Gₕ. Khi so hai lịch, phần việc đã khóa và −cM triệt tiêu. Do đó chỉ cần so kỳ vọng điểm phần dư cộng c lần kỳ vọng Gₕ. Đây là cách kiểm khác với việc đếm hủy và bắt đầu muộn.
4. Tính Gₕ bằng đệ quy ngược trên số nguyên. Với k việc còn lại, luật độc lập I có mẫu số 5ᵏ cho mỗi giờ rảnh ban đầu. Nếu thiếu phút thì bỏ qua việc hiện tại mà không xem thời lượng ẩn. Luật C giữ một nhiễu cho cả vùng. Cộng kỳ vọng của từng người hợp lệ nhờ tính tuyến tính, không giả định họ độc lập dưới C. Cả hai luật loại giờ xong việc dở không còn phù hợp với trạng thái đã thấy. Điểm phần dư dùng đệ quy riêng của [Shift.expected](../shift_review/ledger.py). Chọn lịch có mức tăng thấp nhất giữa I và C lớn nhất. Hòa ưu tiên `reference`, `candidate`, `p07`, `baseline`. Hòa luật ưu tiên I. Kiểm tên lịch, toàn bộ tập hòa, luật và phân số tối giản.
5. Tái chấm cả bốn lịch trên cùng đường thực hiện I bằng [Shift.settle](../shift_review/ledger.py). Kiểm đủ 589.824 dòng hồ sơ theo lịch, gồm cả tiền, giờ, lý do và hàng chờ. Khi chấm, đếm bất lợi trực tiếp bằng hủy hoặc bắt đầu trễ **trên** h phút, mỗi hẹn tối đa một lần. Không đếm việc mới, việc đang làm hoặc đã xong. So từng byte của 4.096 dòng dữ liệu CSV.

## Nhật ký vùng và trường hợp chạm trần nút

[solver_log.py](solver_log.py) dựng lại thứ tự cột từ hồ sơ chờ, người đủ điều kiện và hai khả năng hoàn tất đúng hạn hoặc muộn. Mỗi cột mang mức tăng so với để việc đó trong hàng chờ. Bộ kiểm đối chiếu giá LP nguyên trước và sau khi chặn theo giá trị tối đa từng việc, rồi kiểm toán lại cận bằng [quy hoạch động độc lập](../shift_review/bound.py). Giá thô và mọi đề xuất vùng đều nằm trong cam kết B, kể cả khi lịch dự phòng thắng.

- Đối chiếu lần lượt vùng, trạng thái, thông báo, số nút và chiều vectơ. Vùng trống hoặc bị bỏ qua không được có kết quả. Khi một vùng đã bị bỏ qua vì hết giờ, không được khởi động lại ở vùng sau.
- Chỉ chấp nhận mã 4 ở MIP vùng với SciPy 1.15.3, đúng thông báo `The HiGHS status code was not recognized. (HiGHS Status 16: Solution limit reached)`, đúng 160 nút và có nghiệm hợp lệ. Phân loại duy nhất là `limit`. Mã 4 ở LP, thiếu nghiệm, thiếu nút hoặc thông báo gần giống đều trượt.
- Mỗi biến phải là số thực hữu hạn, cách 0 hoặc 1 tối đa 10⁻⁶. Kiểm chỉ số toàn cục sau làm tròn, mỗi việc nhiều nhất một lần, kỹ năng, quỹ phút và hạn tích lũy. Với các việc hứa đúng hạn, xếp theo hạn tăng dần và so thời điểm hoàn tất từng việc với hạn của nó. Cách này kiểm được mọi mốc thời gian của ma trận mà không cần gọi lại hàm lập ma trận.
- So mức tăng danh nghĩa từng vùng. Thứ tự phá hòa là `baseline`, `p07`, lịch rỗng, MIP. Ghép nguồn thắng và đối chiếu từng tuyến của `reference`. Với nhãn `finished`, bác bỏ nghiệm có mục tiêu cột kém một lịch khả thi đã biết, kể cả lịch `candidate` tìm được sau đó. Lịch này chỉ dùng để phản chứng, không tham gia bước chọn nguồn. Điều kiện cần này không chứng minh tối ưu toàn cục.
- Trong JSON thành công, `audited.regions` đếm mọi vùng, `audited.status4_regions` đếm riêng vùng có mã 4. Mảng `status4` lưu chỉ số ca từ 0, vùng, số nút, chiều, số cột chọn, nguồn thắng và sai số nguyên lớn nhất. `resources.limits.mip` đếm **ca** có MIP chạm giới hạn hoặc bị bỏ qua, bao gồm cả giới hạn thông thường. Bốn dòng CSV của ca ấy đều mang `timeout=1`.

## Kết luận theo cặp

[summary.py](summary.py) tính lại tổng, trung bình, độ lệch chuẩn mẫu, cực trị và hạt đầu tiên đạt cực trị, số ca thắng/hòa/thua, lựa chọn, hòa khi chọn, hủy, trễ, tỷ lệ gộp và trung bình tỷ lệ theo ca có hẹn. Với số bất lợi, giảm mới là thắng. Ca không có hẹn vẫn tham gia phép so theo cặp. Ca giữ nguyên lịch và hiệu bằng 0 cũng được giữ lại.

| Dòng | h (phút) | c (đồng/hẹn) | Diễn giải |
|---|---:|---:|---|
| R30 | 30 | 14.000 | So với lịch theo hạn, dùng cho cả hai điều kiện |
| candidate | 30 | 14.000 | Lịch theo thời lượng, mô tả |
| R0 | 30 | 0 | Chọn lại theo R khi không tính giá bổ sung, mô tả |
| R60 | 60 | 14.000 | Chọn lại theo R ở ngưỡng 60 phút, mô tả |

Đặt X là hiệu điểm sau phí U = S − cN, đơn vị đồng mô phỏng/ca. Đặt Y là hiệu số hẹn bất lợi/ca. Với 1.024 cặp, dùng t một phía 95% bằng 1,6463444953385555, 1.023 bậc tự do. Đối chiếu phân vị bằng SciPy. Chỉ ghi nhận triển vọng khi cận dưới của X **lớn hơn 0** và cận trên của Y **không lớn hơn 0**. Kiểm dấu trung bình rồi so bình phương bằng phân số trước khi hiển thị. Ghi cờ suy biến nếu phương sai bằng 0. Không diễn giải thành mức bao phủ đồng thời 95%.

## Thử trên ca cũ và giới hạn

Chỉ dựng lại các ca phát triển 19701–19730 từ [sổ cũ](../../research/shift_assignment/development/manifest.json) và [phân số dự báo cũ](../appointment_cost/cases.json). Riêng trên 30 ca này, R30 chọn theo hạn 18 lần, theo thời lượng 10 lần, P07 gốc 2 lần. Tổng hiệu S là +226.011 đồng, N giảm 1 hẹn nên hiệu U là +240.011 đồng. Theo U có 8 thắng, 19 hòa, 3 thua. Đây là mốc kiểm mã đã biết từ phát triển, **không phải kết quả xác nhận**.

- [Kiểm thuật toán](test_appointment_review.py) đối chiếu 30 ca, vét cạn đề nhỏ với việc dở, kiểm đúng biên 30 và 60 phút, điều kiện t chạm 0 và các sửa đổi hồ sơ sau khi tính lại dấu.
- [Kiểm nhật ký vùng](test_appointment_solver.py) dựng vectơ nhị phân tương thích với lịch đã lưu vì sổ phát triển cũ thiếu nhật ký gốc. Đây là dữ liệu thử do người kiểm tạo. Ví dụ tại vùng 2 ca 19710, chỉ chọn cột 19 (việc 27, người 6) tăng 64.911 đồng so với bỏ trống vùng. Lịch P07 tăng 1.070.904 đồng. Nghiệm yếu hợp lệ khi chạm giới hạn và bị loại bởi lịch P07, nhưng đủ để bác nhãn “đã giải tối ưu” nếu ai gắn nhãn đó cho nghiệm yếu.
- Riêng [phiếu chẩn đoán phát triển 220950](../../research/appointment_trial/diagnostic.json), chỉ đọc chứng cứ đã cung cấp và kiểm dấu cam kết, thông báo, mã 4 ở vùng 1, 160 nút, 42 biến, 14 biến chọn, sai số lớn nhất khoảng 4,55 × 10⁻¹⁵. Không dựng lại hạt này, không xác nhận tính khả thi từng hàng của phiếu này từ một đề độc lập. Không suy diễn nguyên nhân lô cũ đã dừng.
- [Kiểm tệp](test_appointment_archive.py) tạo ZIP diễn tập ba ca cũ trong bộ nhớ. Chỉ mã thử thay cỡ mẫu và bỏ kết luận xác nhận khi diễn tập. Lệnh công khai bác bỏ cùng ZIP này. Thử riêng phép tổng hợp 1.024 hàng mỗi cấu hình bằng cách lặp số liệu cũ, không sinh hạt mới. Thử sai dấu, tráo thứ tự, đổi điểm, lỗi số liệu hoặc cổng kết luận dù đã tính lại dấu thành viên. Thử cả một ZIP có mã 4 hợp lệ và một biến thể sửa biến thành 0,5 rồi tính lại cam kết, B và các dấu thành viên. Biến thể vẫn trượt ở bước kiểm nghiệm nguyên.
- Không nhập bộ giải, bộ chấm hay bộ tổng hợp của `research.appointment_trial`, `research.shift_assignment` hoặc `quality.appointment_cost.choice`. Việc tái dùng bộ sinh nền và một phần mã kiểm chéo cũ vẫn có rủi ro lỗi chung. Bộ đọc kiểm sự nhất quán của các lịch đã lưu và dấu công bố, không chứng minh lịch sử chạy bộ giải, tính ngẫu nhiên của kế hoạch, tính xác thực của đồng hồ hay thời điểm công bố B. Nếu H, C, B chỉ được sao chép từ chính gói thì không có chứng cứ độc lập cho thứ tự chốt.
