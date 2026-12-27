# Kế hoạch phát triển RDL-92 trước phép đo chính

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Câu hỏi.** Một phương án qua kênh gọi có thể làm mất điều kiện áp dụng bộ giải chỉ dành cho kênh số của v2, dù cuộc gọi không tranh tài nguyên. Nếu sau bước v2 còn khoảng trống chứng minh, liệu tách các nhóm quyết định và giải nguyên có kiểm tra được từng nhóm có bù được phần mất điểm này? Chi phí tăng bao nhiêu khi nhóm vẫn tranh nhau tài nguyên?

## Phạm vi đã chọn

Không thay bộ sinh và ba phương pháp trước. v0 là `dispatch.optimizer.solve`. v2 là `research.portfolio_solver.solver.run(mode="guard", strict=True)`. v3 chạy v2 như trên rồi mới cân nhắc bổ sung. So riêng v0, v2 và v3 trên cùng đề đầu vào. Đồng tiền là đồng dự báo ròng cho 30 ngày. Ưu tiên điểm lớn, sau đó là thu hẹp cận, thời gian và bộ nhớ. Giữ lịch v2 khi hòa. Không chọn hạt theo kết quả. Không sử dụng bất kỳ tập xác nhận nào.

- Khảo sát trước phép đo bằng hạt 7401–7405, cấu hình tự tạo, bài nhỏ vét cạn và phản ví dụ đã công khai. Hạt 7401 dùng để khởi động tiến trình, không tính vào kết quả chính.
- Bộ sinh giả lập từ `dispatch.market.eligible`, hạt **7501–7505**, ba cỡ `smoke`, `small`, `standard`. Từng cỡ và hạt gồm đề ban đầu và đề sửa `combined` lấy lịch v0 của đề ban đầu làm mốc. Tổng 30 đề, không coi hai lần đo cùng hạt là độc lập.
- Kiểm soát có chủ đích, riêng bảng. Giữ ca 601 SMS khi có và khi không có cuộc gọi riêng. Thêm các ca ghép vùng dùng kỹ năng, kênh dùng chung, quỹ lẻ hoặc khách có hai đường phục vụ. Kiểm tra cả hai ca khó cũ `last_48`, `last_64`. Dùng hạt 7601–7605 cho ca mới nhiều ràng buộc đồng thời. Giữ cả ca giới hạn không đủ. Danh sách cuối là toàn bộ `cases.panels()`, băm mã trước phép đo.
- Kiểm thử giá bằng nhau và bằng 0, giá lớn, lịch âm, mức chi lẻ, gọi đổi người, thay đề xuất, hủy lịch, rút đồng ý, điều kiện kỹ năng và số phút, giới hạn hữu hạn, sửa chứng cứ, đầu vào bị bộ giải thay đổi. Vét cạn ở cỡ nhỏ. So với công thức hoặc bộ kiểm độc lập khi có.

## Quy tắc đo và xử lý lỗi

Chạy một tiến trình và một luồng thư viện số. Luân phiên thứ tự trường hợp v0, v2, v3. Ghi thời gian tường thực từng phương pháp, không gồm sinh đề, kiểm nguồn và phản biện ngoài. Với v3 ghi tiếp phần v2 bên trong, tìm lịch bổ sung, kiểm chứng bổ sung và chi phí trọn lượt. Ghi đỉnh bộ nhớ của cả tiến trình gồm cả bộ sinh và ba phương pháp. Đây không phải số đo bộ nhớ riêng từng bộ giải. Không cắt đuôi mẫu chậm, không lấy thời gian tốt nhất trong nhiều lần. Lần tái lập kiểm điểm, lịch, cận, dấu vết và nhãn, không so thời gian hay bộ nhớ.

Không dùng giới hạn giờ cho toàn bộ v0 và v2. Phần bổ sung dừng theo trần xác định về số hành động, trạng thái, truy vết và phép chuyển. Thời hạn đồng hồ là van an toàn có kiểm tra định kỳ. Nếu thiếu tài nguyên hoặc lỗi, không tuyên bố tối ưu từ phần đã duyệt. Lưu nguyên điểm tốt nhất qua kiểm khả thi. Bộ soát độc lập dựng lại từ đề, không gọi hàm lập lịch. Không dùng chứng nhận phụ để đổi nhãn `BOUND_MET` của hợp đồng.

**Điều kiện bắt buộc.** Không đề nào qua chế độ chặt được kém hơn v0 hoặc v2 cùng lần chạy lại. Không được vi phạm điều kiện, báo cận thấp hơn lời giải khả thi hay tái lập khác lịch, điểm, bằng chứng. Dừng và ghi nhận nếu bộ vừa chạy vi phạm. Số liệu là phát triển, không kiểm định giả thuyết, không diễn giải thành kết quả kinh doanh. Công khai giới hạn, phản ví dụ và các tầng chứng cứ. Quyết định có đổi mặc định thuộc về người nghiệm thu độc lập.

## Chốt phương pháp và mẫu trước khi chạy hạt mới

Hồ sơ phát triển có 63 đề. Các hàng trong `development.json` nối theo thứ tự cố định sau.

| Nhóm | Đề | Tình trạng trước phép đo |
|---|---:|---|
| `smoke`, `small`, `standard` | 30 | Năm hạt 7501–7505, ba cỡ, hai lịch. Chưa dùng khi xây phương pháp. |
| `known`, `links` | 13 | Đã khảo sát. Hai dạng 601 SMS, hai dạng khách cuối, sáu dạng liên kết vùng, hai dãy lũy thừa và một dãy có thưởng tỷ lệ. Dùng để kiểm hồi quy. |
| `teams`, `mixed` | 10 | Hạt 7601–7605, mỗi hạt một đề bốn vùng độc lập và một đề có nhiều ràng buộc dùng chung. Chỉ thử cấu trúc trên hạt khác. |
| `ragged` | 10 | Hạt 7701–7705, mỗi hạt 16 và 36 khoản lẻ. Có công thức tối ưu nhưng không cung cấp cho bộ giải. Chỉ thử cấu trúc trên hạt khác. |

Mỗi phần bổ sung có ngân sách riêng, tối đa 120.000 hành động dương sau lọc, 24.000 trạng thái một lớp, 250.000 liên kết lưu sau rút gọn, 1.200.000 phép chuyển dự toán, 12 giây mềm. Kiểm tra lại chứng cứ ngoại tuyến dùng các trần số đếm và bỏ giới hạn đồng hồ. Ghi số giây tìm kiếm, cứu lịch, kiểm bổ sung và xác minh v2 riêng.

Bắt đầu bằng DP đầy đủ trên các thành phần. Chỉ khi gặp trần trạng thái, liên kết hay phép chuyển mới thử lại. Với một tài nguyên dùng chung, ghép hai nửa theo chi phí, giữ tối đa 4.096 mức mỗi lớp mỗi nửa, gồm những mức phân bố đều theo thứ hạng chi và mức có lợi ích cao nhất. Với nhiều tài nguyên, giữ tối đa 96 phương án mỗi lớp sau lọc trội, chia đều theo lỗ so với cận và theo điểm đã thu. Các thao tác cắt này chỉ nhằm tìm lịch, không là căn cứ hạ cận. Không có kết quả hợp lệ thì giữ lịch v2. Nếu hết giờ, lỗi nghiệp vụ hoặc kiểm độc lập bác bỏ phép giải đầy đủ, dừng phép đo, không bỏ một ca riêng lẻ. Nếu phép kiểm cạn số trạng thái thì chỉ giữ cận trước đó.

Tất cả là so sánh trong phát triển. Các họ nhân tạo được thiết kế từ điểm yếu đã biết, kể cả khi chưa mở hạt cụ thể. Không gộp với mẫu nguồn và không gọi là kiểm định xác nhận. Bản ghi lưu dấu băm mã và giao thức. Không điều chỉnh ngưỡng theo bảng kết quả.
