# Cơ sở phương pháp và giới hạn áp dụng

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Đã kiểm tra trực tiếp các đoạn nêu dưới đây ngày 27/12/2026. Chỉ dùng ý tưởng phương pháp. Không tải bộ số liệu ngân hàng, dùng giá thị trường hoặc suy ra một chuẩn tuân thủ.

| Nguồn gốc | Phần đã đọc | Quyết định trong thí nghiệm | Giới hạn |
|---|---|---|---|
| Basel Committee on Banking Supervision, [SRP50, Liquidity monitoring metrics](https://www.bis.org/committees/bcbs/basel-framework/standard/srp/50/inforce/2019-12-15/published/2019-12-15), bản 15/12/2019 | Mục 50.7, 50.9–50.12 về lịch theo thời gian còn lại, giả định không quay vòng và khác biệt với hành vi | Sau lần tái tục giả định, ghi sự kiện vốn vào và trả gốc khi hết hạn, không tự nối thêm kỳ. Kiểm riêng giả định về người vốn đã tái tục. | Phân tích phần tăng thêm so với đường cơ sở. Không lập bảng nghĩa vụ hợp đồng đầy đủ của một tổ chức. |
| Cùng ủy ban, [Liquidity risk management and supervision](https://www.bis.org/committees/bcbs/basel-consolidated-guidelines/module/lqy/10) | Mục 10.88 về thời điểm dòng tiền và khả năng phát sinh thiếu vốn trong ngày | Tách ngày đáo hạn cũ, ngày có thể sử dụng tiền và ngày nguồn vốn hết hiệu lực. Thử đảo thứ tự hai dòng trong một ngày. | Sổ chấm ở cuối ngày, không chứng minh có tiền đúng giờ thanh toán. |
| IMF, [Sweden, FSAP Technical Note on Stress Testing of the Financial Sector](https://www.imf.org/-/media/files/publications/cr/2023/english/1sweea2023010.pdf#page=34), báo cáo 23/181 | Phần B, đoạn 36–37 và 42–43 về kiểm dòng tiền theo thời điểm, cộng dồn và khả năng bù đắp | Theo dõi gốc cần tài trợ, mức còn thiếu sau phần đệm và các kịch bản thay đổi cùng thời hạn. | Không dùng dữ liệu thực nghiệm, mức độ căng thẳng hay tham số của báo cáo. Đệm tiền giả định 2% P không thay cho tài sản thanh khoản hoặc hạn mức huy động thực. |
| R. T. Rockafellar và S. Uryasev, [Conditional Value-at-Risk for General Loss Distributions](https://sites.math.washington.edu/~rtr/papers/rtr187-CVaR2.pdf) | Phần 3, phương trình 27–28 và Định lý 10 áp dụng cho phân phối rời rạc | Kiểm chéo trung bình đuôi 10% bằng cực tiểu theo ngưỡng. Nếu có nhiều đường đồng hạng, chỉ tính đủ phần khối lượng thuộc đuôi. | CVaR áp dụng cho đỉnh gốc hụt sau đệm và được báo riêng cho từng hạt, không đưa vào mục tiêu lợi ích. |

## Hồ sơ nội bộ dùng để đối chiếu

- [P03 gốc](../../projects/P03/README.md) định giá phần giữ ròng mới và lãi ưu đãi. Dùng quy ước ngày trong [funding.py](../../projects/P03/funding.py).
- [Thiết kế P03 thích nghi](../../pilots/deposits/PROTOCOL.md), [nguồn đầu vào](../../pilots/deposits/population.py), [định giá kế hoạch](../../pilots/deposits/planner.py) và [chấm ẩn](../../pilots/deposits/cash.py). Dùng đúng cùng bộ sinh, không nạp kết quả xác nhận theo từng hạt. Gọi hàm tính điểm trên lịch đã chọn để so lại phần gộp vốn-ngày. Không gọi bộ giải nguyên của P03.
- [Biên bản loại thử nghiệm đầu](../../pilots/round1/README.md), [báo cáo tổng hợp](../../adaptive/REPORT.md) và [kiểm chéo phát triển](../../quality/funding/README.md). Chỉ tham khảo nhận định và thống kê đã báo cáo, không đưa danh sách hạt xác nhận vào bộ chạy.

