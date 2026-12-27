# Đề xuất đóng dấu P01 trước đợt dữ liệu mới

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Trạng thái là đề xuất.** Chưa phê duyệt, chưa tạo danh sách hạt, chưa chạy thử quy mô này. Mã phát triển hiện chỉ nhận các ca đã công khai đến 50.000. Cần phiên bản kế tiếp được duyệt và thử lại giới hạn mới trước khi tiếp nhận kế hoạch. Không mở rộng bằng cách bỏ các cổng hiện có trên một máy đang chạy.

## Nội dung chốt trước khi mở dữ liệu

1. Bên điều phối chốt bản nguồn mới và các phụ thuộc, dấu mã P01, bộ sinh, công thức, kiểm thử, bộ kiểm chéo và giao thức trên một mốc công khai bất biến. Chốt định dạng LF UTF-8, thứ tự khóa JSON và phiên bản Python, NumPy, SciPy. Xác nhận bộ kiểm lỗi từ RDL-132 đã qua trên nhánh mới. Lập bản kê SHA-256 của các nguồn và giao thức, kèm dấu riêng của danh sách hạt chưa công khai.
2. Đề xuất bên điều phối tự rút 30 hạt mới, đồng đều không hoàn lại từ một miền số nguyên 63 bit chưa dùng, độc lập với điểm và tách khỏi các chương trình trước. Lưu thứ tự rút, không sắp theo kết quả. Cam kết một mảng JSON một dòng, không khoảng trắng, kết thúc LF. Chỉ công bố nội dung theo chính sách của dự án sau khi đã khóa nguồn. Giữ danh sách riêng tới thời điểm đó. Mỗi ca mở phải có kế hoạch và dấu liên kết đúng vị trí trong danh sách. Không dùng lại hạt thay thế khi lỗi.
3. Một quy tắc duy nhất cho đề xuất chính. Cỡ 100.000, khối 10.000, 50 sản phẩm. Cùng dữ liệu quan sát, cùng thứ tự, v0 như mã gốc, phương án pooled dưới trần tiền tố P và free dưới trần cuối kỳ F. Không chấm ẩn. Áp dụng phép làm tròn của [báo cáo trước](../stream_bound/README.md). Cấm thay lưới cột, trọng số, số khách sửa, trần và chỉ tiêu sau khi mở hạt.
4. Ở từng hạt đặt G₀ = U_v0 − L_v0, G₁ = U_nested − L_pooled tính nguyên theo đồng. Dùng **nguyên phương án mới trước khi giữ v0**, tránh chiến thắng hiển nhiên do lấy min/max với đối chứng. Hạt đạt nếu G₀ > 0, 5G₁ ≤ 4G₀ và L_pooled ≥ L_v0. Điều này đòi thu hẹp khoảng chứng nhận tối thiểu 20% mà không giảm cận dưới. Mức 20% là tiêu chuẩn kỹ thuật đề xuất sau phát triển, không có ý nghĩa lợi ích kinh tế được xác nhận. Nếu G₀ bằng 0, tính là không đạt, công bố riêng.
5. Kiểm chính một phía H₀ là xác suất đạt trong tổng thể giả lập không quá 1/2. Mốc đề xuất ít nhất 20/30. Với rút độc lập, tổng đuôi từ 20 tới 30 của C(30,k)/2³⁰ bằng 0,0493685734. Nếu lấy không hoàn lại như bước 2, dùng đuôi siêu bội với N là kích thước miền đủ điều kiện đã khóa, K = floor(N/2), số rút 30, tính bằng tỉ số số nguyên. Chỉ chấp nhận khi đuôi này ≤ 0,05. Không gọi đây là xác suất hiệu quả thật của hệ thống. Chỉ một phép kiểm chính, không dừng sớm vì điểm, không kiểm từng khối như mẫu độc lập.
6. Chỉ tiêu phụ mô tả gồm G_F, G_P sau dự phòng, độ rộng tương đối, thay cận và thay lịch riêng, mất do ràng buộc tiền tố, mức vi phạm tiền tố của free, lượng dư, thời gian cả chuẩn bị, kiểm, bộ nhớ, số byte và chi phí tiếp tục sau ngắt. Báo cả ca thua. Đo riêng thời gian v0 cùng phạm vi xử lý trước khi cân nhắc đổi thuật toán.

## Cổng kỹ thuật và kiểm chéo

- Mọi ca phải có chứng thư nguyên hợp lệ, không có hai dòng cùng khách, sai đồng ý, thời hạn, tần suất, sản phẩm, tiền hoặc kênh. Kiểm cả trạng thái, chính sách dữ liệu, đối soát số hàng, liên kết SHA từng bước, khôi phục sau ngắt và từ chối sửa dữ liệu. Bộ kiểm độc lập duyệt tất cả hàng và kiểm lại các giá không âm, tính chung của giá F, đơn điệu của giá P, trị số cận, lượng dùng và lịch chọn từ đầu vào tái sinh. Đối chiếu tối ưu nguyên trên ca nhỏ trước khi mở hạt.
- Buộc ghi nhận cả lỗi và thời gian. Khi lỗi do gián đoạn, chỉ tiếp tục cùng chuỗi và dấu đầu đã ghi nhận, tính cả tài nguyên chạy lại. Khi lỗi mô hình, tràn, sai chứng thư hay lệch nguồn, dừng đợt và báo không đạt. Nếu phải sửa phương pháp, khóa phiên bản mới, xếp dữ liệu đã thấy về phát triển. Không loại ca khó để tính lại tỷ lệ.
- Đề nghị 100 nghìn trước, sau khi duyệt kỹ thuật mới mở 1 triệu trên ba vị trí đầu của danh sách đã khóa. Chỉ sau khi duyệt tiếp mới mở 10 triệu trên vị trí đầu tiên. Hai bậc sau chỉ khảo sát chi phí trên mẫu lồng, không thêm vào 30 mẫu chính. Không chọn hạt theo độ thuận lợi của kết quả. Mọi hạn mức dưới đây là đề xuất cần duyệt, không hoạt động trong CLI hiện hành.

| Số khách | Khối | Giây mỗi lệnh | MiB đỉnh tiến trình | MiB tệp hoàn tất | Cổng trước khi tăng |
|---:|---:|---:|---:|---:|---|
| 100.000 | 10 | 180 | 512 | 16 | 30 cặp đầy đủ, không lỗi cứng, xem lại chi phí LP |
| 1.000.000 | 100 | 600 | 768 | 32 | 3 cặp đầy đủ, diễn tập phục hồi, kiểm chéo trước khi tăng |
| 10.000.000 | 1.000 | 3.600 | 1.024 | 128 | Duyệt riêng, kiểm hệ thống tệp, thời lượng và diện tích đĩa trước chạy |

Gắn ngưỡng cứng bên ngoài tiến trình nếu bắt buộc không vượt đỉnh RAM hay thời gian ngay trong thư viện. Khi thay máy, cần kiểm hỗ trợ công bố tệp bằng hard link, dung lượng tệp nén và chi phí thực tế trên đĩa. Khóa giới hạn thời gian cộng dồn qua các lần tiếp tục thay vì đặt lại vô hạn. Kiểm kế hoạch lớn nhất với dữ liệu giả nhỏ bằng kiểm thử cấu trúc trước khi cho phép chạy. Nếu mục tiêu là khẳng định hiệu quả kinh tế, phải thiết kế thí nghiệm khác. Chỉ tiêu trên chứng nhận mục tiêu dự báo của P01.
