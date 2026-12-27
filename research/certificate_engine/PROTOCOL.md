# RDL120 · Giao thức phát triển bộ hậu kiểm lịch

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Chốt trước khi chạy bảng đo chính. Đây là đánh giá kỹ thuật trên các đề phát triển đã biết. Nguồn ý tưởng gồm [v3](../portfolio_components/README.md) và [sáu ca khó](../../quality/components_review/residual/README.md) đã được phân tích trước. Không dùng các hồ sơ kết quả cũ làm đầu vào chứng minh. Không có suy luận trên tập xác nhận, không đo hiệu quả thật.

## Đơn vị và tiêu chí

- Mỗi đề nhận đúng hai lịch, do v0 và v3 ở chế độ strict tạo mới. Mỗi lịch chỉ chuyển sáu trường chuẩn [dispatch](../../dispatch/CONTRACT.md) cùng đề vào bộ hậu kiểm. Không có đáp án, chứng cứ v3, lịch của đối thủ hoặc biến hậu nghiệm. Kiểm cả hai theo cùng giới hạn. Đề có biến động cố định prior bằng lịch v0 ban đầu, kể cả khi hậu kiểm đã tìm ra cách khác.
- Câu hỏi chính là trong bao nhiêu trên 30 đề chứng minh được tối ưu toàn cục cho lịch tốt nhất đã biết khi bắt đầu từ từng phương pháp. Phân biệt lịch gốc đã tối ưu, lịch gốc bị bác bỏ bằng đề xuất khả thi tốt hơn và lịch gốc chưa rõ. Mức tăng tính bằng đồng dự báo trong 30 ngày, so với lịch nhận vào. Không cộng thành lợi nhuận. Phân biệt cận giá chuẩn, cận riêng và điểm khả thi.
- Ghi số khách đổi hành động so với lịch nhận vào, theo bốn nhóm thêm, bỏ, đổi đề xuất, đổi người trên cùng đề xuất. Số thao tác xóa rồi thêm từng dòng báo riêng. Phí phạt trong điểm luôn đối chiếu prior của đề. Giữ nguyên lịch gốc, không thay khi hòa, không tuyên bố ít thay đổi nhất.
- Kiểm chứng bằng số nguyên độc lập với bộ giải số. Tính lại tính khả thi, phí, tổng tài nguyên, các cận và mọi phân nhánh. Kiểm cặp khoảng của hai lịch trên cùng đề phải giao nhau. Không nhận chứng minh từ nhãn của trình giải. Sai điểm, vi phạm, sai hồ sơ, đề bị thay đổi hay nghiệm vượt cận đều làm dừng phép đo.

## Dữ liệu và tài nguyên

1. Khởi động bằng đề smoke hạt 7401, bỏ khỏi bảng. Sau đó lần lượt smoke, small và standard tương ứng 80, 1.000 và 10.000 khách. Mỗi cỡ dùng các hạt phát triển 7501–7505, hai pha initial và combined từ dispatch.market.eligible và revise. Tổng cộng 30 đề ghép cặp. Đảo thứ tự v0/v3 sau mỗi đề. Gọi source_check chỉ để đối chiếu đủ điều kiện. Không chạy quyết toán hoặc dùng dữ liệu tương lai.
2. Một tiến trình, mỗi bộ tính toán một luồng. Chạy lần lượt, đo riêng tạo lịch, tạo chứng cứ và đọc lại kiểm chứng. Ghi đồng hồ thực, CPU tiến trình, đỉnh bộ nhớ tiến trình tích lũy và kích thước hồ sơ. Không trừ chi phí Python. Không so tốc độ giữa các máy. Các đồng hồ không phải bằng chứng toán học.
3. Cùng chính sách mặc định. Giới hạn cứng cho phần chứng minh gồm 120.000 lựa chọn sau lọc, 127 nút cây, độ sâu 24, bảng quy hoạch động 4.096 trạng thái, bảng mỗi nửa tối đa 450.000 khóa, 40 triệu lượt chuyển và tra phần bù cộng dồn. Bộ tìm gợi ý MILP dùng tối đa 4.096 nút yêu cầu và 8 giây. Đồng hồ toàn bộ tìm kiếm đặt mốc mềm 30 giây mỗi lịch, không chạy thêm nhánh khi hết. Kiểm chứng lại không phụ thuộc đồng hồ. Đăng giới hạn chính xác trong mã, kể cả giới hạn phụ cho kích thước mô hình và bảng. Khi dừng phải giữ cận hợp lệ, đánh dấu còn mở nếu chưa gặp điểm khả thi.
4. Băm nguồn và đề, lưu lịch gốc cùng hồ sơ, kiểm lại hồ sơ không dùng trình tối ưu, có lệnh dựng lại. Thời gian và dấu vết tìm kiếm có thể khác trên môi trường khác. Nếu sửa mã sau phép đo phải phân biệt rõ lần đo cũ và đo mới.

## Thử thách bổ sung tách riêng

Đối chiếu với liệt kê ngoài bộ chứng minh ở các đề tí hon ngẫu nhiên có prior, phí, vùng, kỹ năng, hạn mức bằng 0 và quyền bị rút. Thử lịch thô không giá, cận âm, giá lớn, nhánh thiếu, thay dữ kiện và ép giới hạn rất thấp. Dùng phản ví dụ 601 tin nhắn cộng cuộc gọi độc lập và ca tương tác từng làm hỏng phương pháp chuyên biệt. Bổ sung trường hợp nhiều lựa chọn đồng giá hoặc vượt hạn mức bộ nhớ để kiểm cách báo khoảng mở. Các thử thách này không thuộc mẫu số 30.
