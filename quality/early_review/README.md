# Đối chiếu dòng tiền, lịch và miền khả thi của P13

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Kết luận kiểm số.** Các sổ, bảng tổng hợp và 768 cận khớp phép tính khác trên cùng 32 kỳ phát triển. Có một điểm yếu thực hành rõ ở lịch mới. Khi cầu giảm trong tuần đầu rồi bật tăng, nhiều chuyến đến nơi trong khi tồn đã bằng hoặc vượt mức định nạp. Chính sách này chưa đạt điều kiện để cam kết dịch vụ.

Đây là kiểm chéo nội bộ do cùng người thực hiện nghiên cứu viết thêm, độc lập về cách tính. Không có bên thẩm định bên ngoài. Mục tiêu là phát hiện lỗi ghi sổ và tái tạo cận của [thử nghiệm](../../research/early_service/README.md). Không dùng bộ giải để thay đổi lịch.

## Đọc bảng bằng một trường hợp

Trong [movements.csv](movements.csv), lọc `scene=reversal`, `day=3`. Đây là ngày thứ tư vì bắt đầu từ 0. Bảng cộng 32 kỳ theo ngày, mỗi kỳ gồm 180 máy. Bốn cột tồn và luân chuyển tính bằng bó.

| Lịch | Chuyến | Đến mà không nạp | Đầu ngày | Nạp thêm | Khách rút | Cuối ngày |
|---|---:|---:|---:|---:|---:|---:|
| Khóa | 2.215 | 15 | 88.229 | 25.439 | 14.945 | 98.723 |
| Mới | 667 | 316 | 98.761 | 1.254 | 14.945 | 85.070 |

Kiểm tay dòng thứ hai, 98.761 + 1.254 − 14.945 = 85.070. Hôm đó hai lịch đều đủ cầu. Chỉ riêng 316 chuyến không nạp trong dòng này dùng hết 316 suất và tốn 7.900 nghìn đồng cộng dồn. Các chuyến đã được đặt trước khi biết lượng rút từng ngày. Không thể lấy số liệu vừa quan sát để hủy ngược các chuyến ấy rồi ghi nhận tiết kiệm.

Trên cả 14 ngày của 32 kỳ bật tăng, lịch mới có 335 chuyến không nạp trong 19.291 chuyến, lịch khóa có 19 trong 19.280. Các chuyến không nạp vẫn bị tính đủ phí. Ngày 3 và ngày 7–9 là điểm nên xem lại nếu thay đổi định giá lượng tồn mang sang mốc sửa. Số liệu này chưa chứng minh việc bỏ riêng các chuyến đó là khả thi hoặc giúp tăng tỷ lệ đạt.

### Cân bằng tiền toàn mạng

Mỗi bó giả định bằng 5 triệu đồng. [findings.json](findings.json) lưu **tổng theo 32 kỳ** cho tiền ban đầu, tiền đưa thêm, tiền khách rút, tiền cuối kỳ và số chuyến không nạp. Ví dụ với lịch mới khi cầu bật tăng, tính bằng nghìn đồng.

```text
392.060.000 + 1.614.205.000 = 1.792.410.000 + 213.855.000
```

Các khoản trên là luân chuyển tiền mặt. Chi phí mô phỏng riêng tính **bình quân một kỳ 14 ngày**, gồm 25 nghìn đồng mỗi chuyến, 1 nghìn mỗi bó tồn cuối ngày, 12 nghìn mỗi bó không phục vụ và 100 nghìn mỗi lần sửa. Tính thêm 12 nghìn mỗi bó hụt sàn cuối kỳ tạo chỉ tiêu bổ sung.

| Trạng thái | Số kỳ đạt 98%, khóa / mới | Chi phí bình quân chính, khóa / mới | Thêm phạt tồn cuối, khóa / mới |
|---|---:|---:|---:|
| Gốc | 9 / 19 | 47.882,56 / 48.134,13 | 49.155,69 / 49.682,88 |
| Bật tăng | 7 / 4 | 51.307,03 / 51.189,97 | 53.479,41 / 53.655,97 |
| Giảm kéo dài | 32 / 32 | 49.746,75 / 49.781,28 | 49.891,88 / 49.924,91 |

Số kỳ đạt tính bằng điều kiện nguyên 100 × số bó giao ≥ 98 × số bó yêu cầu, trước khi làm tròn. Mỗi đường có 32 kỳ. Hướng tác động chi phí đảo khi tính thêm hụt sàn trong trường hợp bật tăng. Bốn kỳ dùng lúc thử thiết kế nằm trong 32 kỳ. Các đường cùng kỳ có chung đầu vào, không nhân ba cỡ mẫu.

## Cách kiểm

1. [review.py](review.py) chỉ dùng lại hàm sinh hồ sơ công khai `studies.inventory.spec.instance` và trạng thái bộ sinh giả ngẫu nhiên do hồ sơ trả về. Đối chiếu 32 kỳ theo mã băm tệp phát triển có sẵn. Tính lại mùa vụ, trung bình lịch sử có ngày khuyết và ba đường rút, so từng dấu. Trước mọi kế hoạch chỉ có lịch sử công khai. Khi hậu kiểm mới dùng toàn bộ lượng rút đã sinh.
2. Đọc [lịch đã lưu](../../research/early_service/development.json.gz), kiểm dấu, giới hạn 604, mức nạp và ngày trùng. Đi từng máy, ghi tiền đầu, lượng đưa vào thực, lượng giao và tồn chuyển tiếp. Đối chiếu 7.257.600 ngày-máy trong 2.880 lượt, các trường CSV, tần suất đạt, độ nhạy chi phí, biên hiệu quả và phân nhóm 4, 28, 32 kỳ. Các số đếm so khớp nguyên. Cho sai khác tuyệt đối 2 × 10⁻¹¹ khi tổng hợp số thực theo thứ tự khác.
3. Xác minh cùng tiền tố theo lịch và dấu đề xuất, gồm bốn ngày đầu chung cả ba đường và mười ngày đầu chung cho hai đường có tuần đầu giảm. Dựng lại các mốc thực hiện từ lịch. Phép kiểm này phát hiện khác biệt quá sớm giữa các đường đã thử. Nó không đủ chứng minh mọi đầu vào tương lai đều bị ngăn trong mọi mã. Việc xác minh hệ số từ quan sát thuộc bộ hậu kiểm gốc.
4. [bounds.py](bounds.py) dùng quy hoạch động lùi theo tồn trước ngày và số chuyến còn được phép đi của từng máy. Tại ngày t, tồn s, giới hạn b, thử giữ s hoặc nạp đầy nếu b > 0. Với lượng khả dụng a, cộng min(a, cầu hôm nay) vào giá trị tối ưu từ ngày sau với tồn max(0, a − cầu hôm nay). Khi tối đa số bó giao, nâng mức đích lên đầy không làm xấu bất kỳ kết quả nào cho cùng ngày ghé. Ghép giá trị tối đa giữa máy với giới hạn tổng chuyến bằng cách thử từng cách chia ngân sách. Cách tính này khác với việc ghép các khoảng giữa hai lần nạp rồi tối thiểu hóa lượng mất trong nghiên cứu. Đã khớp mọi mức cận lưu trên 32 × 3 × 8 trường hợp.
5. Duyệt lượng nạp nguyên cả phương án không đầy trên bài nhỏ, thử đặt trùng, vượt sức chứa, đổi thứ tự lịch, tráo CSV, đổi đồng thời phí trong hai bảng và thay kế hoạch khi chưa có quan sát. Thử đổi một lịch tương đương chỉ nhằm kiểm nhận dạng bản ghi. Hai lịch có thể cùng giá trị dù dấu khác.

## Tái lập

Từ gốc kho có đủ nguồn nghiên cứu và hai thư mục kiểm, chạy trong môi trường Python dự án.

```shell
python -B -X utf8 -m quality.early_review --check
python -B -X utf8 -m pytest -q -p no:cacheprovider quality/early_review
```

Đã chạy một luồng trên Windows CPython 3.10.7, đủ 20 kiểm thử. Lần đối chiếu trực tiếp mất 17,67 giây CPU. Công cụ chỉ đọc. Không kiểm lại quyết định tối ưu của từng đề xuất bốn ngày, không truy cập hạt xác nhận, không đánh giá điều xe theo tuyến, an ninh vận chuyển hoặc khả năng triển khai thật. Cận ở đây cho phép biết trước cầu khi chấm và chỉ chứng minh khả thi về số bó giao trong từng quỹ đạo tương ứng.
