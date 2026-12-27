# Phí bổ sung cho phần vốn cần bắc cầu

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Phân tích hậu nghiệm sau khi xem đỉnh thiếu, số ngày thiếu và điểm trong hai phần trước, ghi trước khi tính tổng vốn-ngày thiếu. Câu hỏi là liệu lợi thế của lịch theo ngày có đảo khi phải mua thêm nguồn vốn bù đắp với phụ phí theo số tiền và thời gian. Không hiệu chỉnh, không giải lại và không bổ sung hạt.

Giữ nguyên `base`, 30 hạt phát triển 4501–4530, cùng 256 đường và bốn lịch đã chốt của [phép so sánh hạn chế](../PROTOCOL.md) và [lưới đủ ba mức](../menu/SCOPE.md). Tiền gốc được bù giữa các kỳ trong ngày. Phần đệm 2% P được giữ cho toàn bộ danh mục, tái sử dụng sau khi dòng tiền trở lại. Số vốn-ngày phải mua thêm là tổng số gốc còn hụt cuối từng ngày sau đệm, ký hiệu S. Không dùng đỉnh hụt nhân số ngày. Tính trực tiếp từ hồ sơ bằng hai sổ, đối chiếu đỉnh và số ngày với tệp trước.

Giả định có nguồn bổ sung không giới hạn, rút và trả theo ngày, chịu **phụ phí ngoài biên đã tính** là b điểm cơ bản năm. Không đặt giá thị trường. Nếu biên cũ đã phản ánh toàn bộ phần này thì đặt b = 0, để tránh tính hai lần. Giá trị gia tăng mới so với không mời là V + b(S_giữ nguyên − S)/3.650.000. So từng cặp `dated − bucket` ở hai miền lựa chọn, lấy trung bình số vốn-ngày theo hạt rồi theo danh mục. Xét điểm đổi dấu của hiệu trung bình theo b ≥ 0, các mức 0, 25, 100, 250, 500 giả định, khoảng t mô tả đơn vị hạt và nhạy cảm khi lần lượt bỏ một hạt. Nếu hệ số góc không gây đổi dấu ở b ≥ 0, ghi rõ. Không dùng trung bình tỷ số từng hạt để suy ra ngưỡng tổng thể. Không diễn giải là phương án tối ưu sau khi thay hàm giá, xác nhận độc lập hoặc khuyến nghị huy động.

