# Kiểm tra độc lập thống kê ghép cặp

**Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận**

Chạy tại gốc kho sau khi đã tạo bốn tệp bằng chứng. Lệnh đọc `paired.csv`, `confirmation-plan.json`, `freeze.json`, `summary.json` trong thư mục được chỉ định cùng bản mã nguồn tương ứng và cam kết kế hoạch tại `studies/plan.sha256`. Mã 0 đi kèm JSON có `verified=true`. Mã 1 báo lỗi bằng chứng. Bộ kiểm không nhập mô-đun `workbench`.

```sh
python -m quality.paired.verify --folder evidence
python -m pytest tests/test_independent_pairs.py -q
```

## Cách kiểm

1. Kiểm sáu nghiên cứu, mỗi bài 100 hạt rời, đủ hai kịch bản, tổng 600 cụm và 1.200 dòng. Khóa ghép là tên nghiên cứu và hạt. Không dựa vào thứ tự CSV. Hai bài hàng đợi và điều phối liên thông phải có mã băm đầu vào khác giữa hai kịch bản vì lịch đến hoặc nhân lực thay đổi trước quyết định. Bốn bài vốn, danh mục, hỗ trợ và tồn quỹ chốt kế hoạch trước khi thay biến chấm nên yêu cầu cùng mã băm đầu vào.
2. Tính lại từ ba cột điểm. Với từng kịch bản, so ứng viên với `reference` và `baseline`. Hiệu ứng dịch chuyển là chênh lệch ứng viên trừ `reference` lúc dịch chuyển, trừ chênh lệch đó lúc cơ sở trên đúng hạt. Không gộp điểm giữa các đơn vị.
3. [Mã tham chiếu](reference.py) tính trung bình và phương sai mẫu bằng phân số chính xác của các số nhị phân đã đọc. Nội suy phân vị 10% trên thứ tự tăng, hòa ở trị tuyệt đối không quá 10⁻⁸. Dùng beta không đầy đủ và hàm ngược cho kiểm định t hai phía và khoảng 95%. Mẫu hằng trả `null` cho cả hai. Holm chỉ áp dụng cho sáu đối chiếu chính ở kịch bản cơ sở, vẫn giữ kích thước họ là sáu khi có mẫu hằng.
4. Kiểm riêng sai số làm tròn của số mô tả và phép tính phân phối. Với dữ liệu CSV ghi đủ độ chính xác, `delta` phải bằng kết quả trừ hai điểm sau khi đọc. Dùng 32 bước số thực ở thang đo tương ứng cho đại lượng mô tả, cho phép thêm sai số tương đối 5 × 10⁻¹⁰ khi kiểm phân phối, giữ độ phân giải ở đuôi nhỏ.

5. Với gói xuất phiên bản 1, kiểm cả mã băm CSV, tổng số dòng, mã phiên bản từng nghiên cứu và các thống kê thời gian giải, thời gian kiểm, bộ nhớ đỉnh. Dòng được ghép theo khóa kể cả khi CSV đã sắp xếp lại. Đổi thứ tự sau khi xuất mà giữ mã băm cũ sẽ báo sai tệp. Trường `checked_versioned_metadata` chỉ bật khi có phiên bản gói.

## Hai lần cam kết kế hoạch

Khi có `studies/plan-v2.sha256`, bộ kiểm đối chiếu kế hoạch tại `round1/confirmation-plan.json` với `studies/plan.sha256` và kế hoạch cuối tại `confirmation-plan.json` với cam kết thứ hai. Năm mảng hạt của các bài khác phải trùng từng vị trí. Cả 100 hạt liên thông thay thế phải rời toàn bộ 600 hạt ban đầu. Chỉ dấu băm cam kết thứ nhất thuộc tập nguồn mã cố định. Trường `checked_replacement` xác nhận đã đối chiếu cả hai vòng. Việc kiểm không tự chứng minh thứ tự thời gian khóa mẫu.

[51 kiểm thử](../../tests/test_independent_pairs.py) dùng bộ giả tự tạo. Có ca hoán đổi hai chênh lệch vẫn giữ nguyên thống kê từng kịch bản nhưng làm sai kết quả ghép, ca thiếu mẫu, sai khoảng, sai Holm, thay nguồn, đảo thứ tự hạt và tái dùng một hạt đã rút. Đã chạy CLI trên bản thử cách ly. Kết quả này chưa xác nhận một bộ bằng chứng chưa được đưa qua lệnh kiểm.

## Giới hạn

Đây là kiểm tra nội bộ từ bảng xuất. Mã băm của dữ liệu và tệp được kiểm định dạng, tính nhất quán theo giao thức và trùng lặp ở mức bản ghi. Không thể tính lại mã băm tệp nén nếu chỉ có bảng, xác minh mọi hoán đổi đồng bộ hoặc xác nhận chất lượng sinh dữ liệu. Cần phát lại bản ghi gốc để kiểm nghiệm, tính điểm, chỉ tiêu phụ, lỗi ràng buộc và nguồn của từng dòng. Chỉ đối chiếu các thước đo tài nguyên có trong CSV, không đo lại thời gian hoặc RAM. Tính đúng thống kê chưa cho phép kết luận về hiệu quả thực tế.
