# P02 · Một biểu phí chung khi dự báo sai

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Chưa có căn cứ thay phương án tối ưu danh nghĩa.** Trên 30 hạt phát triển, phương án giảm mức lãi bỏ lỡ lớn nhất kém đối chứng chính trung bình 1.044,71 nghìn đồng ở cơ sở. Khi thị trường xấu đi, nó hơn đối chứng 2.849,79 nghìn nhưng vẫn lỗ **30/30 lần**. Nếu mô hình bắt buộc có hai gói, ngay cả người biết trước tình huống cũng chỉ tìm được một lần không lỗ trong 30 lần đó. Quyền hoãn mở gói đáng được nghiên cứu riêng.

Đây là phân tích thăm dò RDL-43 sau Decision Studio. Không dùng các hạt xác nhận cũ hoặc mới. Toàn bộ tham số, phí, chi phí và cú sốc là giả định mô phỏng. Không áp dụng cho khách thật. Bài này tách biệt với kết quả [P02 gốc](../../projects/P02/README.md).

**Phân biệt hai phép so sánh.** [Giao thức P02](PROTOCOL.md) chốt kịch bản cơ sở làm phép so chính khi phát triển. [Giao thức chương trình](../CONTRACT.md) dùng trung bình cộng ba chênh lệch trong từng hạt cho tập xác nhận mới. Tính bổ sung theo quy tắc chương trình trên 30 hạt phát triển hiện có cho chênh lệch −1.269,21 nghìn đồng, khoảng t 95% từ −2.078,67 đến −459,76 và 6 thắng, 0 hòa, 24 thua. Trọng số bằng nhau là quy ước khảo sát. Kết quả bổ sung này vẫn thuộc tập phát triển.

[Giao thức trước chạy](PROTOCOL.md) · [Mô hình và kiểm cận](METHODS.md) · [90 lượt](by_seed.csv) · [Thống kê](summary.json) · [Nguồn và giới hạn](sources.csv) · [Bàn giao](HANDOFF.md)

## Đọc đúng quyết định

Một thị trường gồm 1.000 hồ sơ giả lập. Chốt một biểu phí dùng chung suốt 12 tháng. Mỗi bậc có ba mức phí, hai ngưỡng miễn theo số dư và hai mức quyền lợi. Hai bậc đầu bắt buộc. Bậc ba có thể bỏ. Khách chọn một gói hoặc giữ dịch vụ cũ, dùng lẻ, ngừng dùng. Ba lựa chọn ngoài vẫn góp vào mẫu số khi thêm gói. Kết quả là **lãi đóng góp kỳ vọng tăng thêm** sau chi phí so với tình huống không mở gói mới. Dịch vụ cũ vẫn hoạt động trong tình huống so sánh này.

Cả năm phương án biết cùng lịch sử. Tại thời điểm chọn, chúng chưa thấy biến động thật của độ nhạy với phí, mức sử dụng và cơ cấu khách. Hồ sơ, số ngẫu nhiên, biểu phí và dự báo khớp theo hạt giữa ba tình huống.

| Phương án | Quy tắc chốt trước | Lãi danh nghĩa | Lãi thấp nhất trong kế hoạch | Bỏ lỡ lớn nhất trong kế hoạch |
|---|---|---:|---:|---:|
| Cố định, `baseline` | Phí tháng 25 và 65 theo P02 | −5.258,97 | −36.988,00 | 46.537,78 |
| Danh nghĩa, `reference` | Tối đa lãi theo dự báo trung tâm | 20.922,22 | −27.969,44 | 20.914,90 |
| Giảm bỏ lỡ, `candidate` | Giảm chênh với danh mục tốt nhất của từng trạng thái trong trường hợp chênh lớn nhất | 19.619,88 | −19.965,45 | 12.324,37 |
| Giữ điều kiện, `guard` | Cùng mục tiêu giảm bỏ lỡ, thêm trần phí và ngưỡng miễn ở hai bậc đầu | 453,34 | −44.049,70 | 38.212,31 |
| Bảo vệ mức sàn, `worst` | Tối đa lãi thấp nhất trong sáu trạng thái | 17.847,28 | −8.066,33 | 21.694,82 |

Mọi cột tiền là nghìn đồng trong 12 tháng cho cả thị trường, trung bình 30 hạt. Hai cột cuối tính cực trị trong từng hạt trước khi lấy trung bình. Mức sàn chỉ có giá trị trên **sáu trạng thái kế hoạch hữu hạn**. Dùng tiêu chí bỏ lỡ giúp bám sát phương án tốt nhất khi thị trường thuận lợi, song có thể lỗ nhiều hơn phương án bảo vệ mức sàn khi thị trường xấu.

## Kết quả sau khi chốt

Mỗi ô là lãi kỳ vọng có điều kiện trên thế giới ẩn. Mốc 0 thể hiện không mở thêm gói. Mỗi cột dùng lại cùng 30 hạt, không cộng ba cột. Cột cơ sở là phép so sánh chính.

| Phương án | Cơ sở | Bất lợi | Đảo chiều |
|---|---:|---:|---:|
| Không mở gói, chỉ dùng làm mốc | 0,00 | 0,00 | 0,00 |
| Cố định | 102,26 | −24.534,49 | 30.867,78 |
| Danh nghĩa | **28.548,99** | −17.593,34 | **81.931,68** |
| Giảm bỏ lỡ | 27.504,28 | −14.743,55 | 76.318,97 |
| Giữ điều kiện | 7.890,08 | −29.141,68 | 54.672,94 |
| Bảo vệ mức sàn | 21.760,89 | **−7.906,59** | 51.556,45 |
| Biết trước thế giới ẩn, duyệt 1.872 danh mục | 30.232,79 | −7.837,48 | 93.463,75 |

Chữ đậm đánh dấu lãi cao nhất trong năm chính sách thực sự có thể chọn. Hàng cuối là cận tham chiếu tính riêng sau khi đã chốt. Hàng này vẫn phải mở ít nhất hai gói. Ở kịch bản bất lợi, phần lỗ trung bình 7.837,48 nghìn đồng còn tồn tại ngay cả khi biết trước thế giới ẩn. So với cận này, phương án bảo vệ mức sàn còn bỏ lỡ trung bình 69,11 nghìn, phương án giảm bỏ lỡ còn 6.906,07 nghìn.

### Chênh lệch giảm bỏ lỡ trừ danh nghĩa theo hạt

| Tình huống | Trung bình | Độ lệch chuẩn | Khoảng t 95% | Trung vị | Phân vị 10% | Nhỏ nhất / lớn nhất | Thắng / hòa / thua |
|---|---:|---:|---:|---:|---:|---:|---:|
| Cơ sở | −1.044,71 | 1.830,85 | −1.728,36 đến −361,06 | −1.546,45 | −2.671,68 | −5.381,09 / 3.582,12 | 7 / 0 / 23 |
| Bất lợi | +2.849,79 | 3.532,23 | 1.530,83 đến 4.168,75 | 3.444,29 | −2.187,53 | −8.153,30 / 9.949,82 | 25 / 0 / 5 |
| Đảo chiều | −5.612,71 | 8.068,39 | −8.625,50 đến −2.599,93 | −7.222,44 | −11.002,03 | −26.632,62 / 17.845,16 | 6 / 0 / 24 |

Khoảng t mô tả độ biến động trung bình giữa 30 hạt, không phải khoảng dự báo tương lai hoặc bảo đảm vận hành. Số hòa lấy dung sai 10⁻⁸. Kịch bản bất lợi cũng là trường hợp có điểm thấp nhất trong ba tình huống của từng phương pháp tại từng hạt. So sánh sàn trên ba tình huống cho cùng chênh lệch +2.849,79. Chỉ tiêu này khác sàn trong **sáu** trạng thái kế hoạch ở bảng đầu. Cả 90 bản ghi đều hợp lệ khi lập kế hoạch, nhưng điểm âm sau biến động vẫn có thể xảy ra.

### Vì sao thay đổi kết luận?

Lần lượt đưa từng yếu tố của kịch bản bất lợi vào cơ sở, giữ bốn yếu tố còn lại và mọi quyết định như cũ.

| Chỉ thay một yếu tố | Chênh so với danh nghĩa | Thay đổi chênh so với cơ sở |
|---|---:|---:|
| Hệ số nhạy phí | +2.315,51 | +3.360,22 |
| Số dư dùng xét miễn | +1.346,73 | +2.391,44 |
| Tần suất dùng quyền lợi | +455,10 | +1.499,81 |
| Nhu cầu chung | −1.374,47 | −329,75 |
| Tỷ trọng phân khúc | −2.843,10 | −1.798,38 |
| Thay đồng thời | +2.849,79 | +3.894,50 |

Sai số nhạy phí và thay đổi tỷ trọng phân khúc có tác động ngược chiều lên chênh lệch trong phép thử. Không cộng từng dòng để giải thích tổng vì nhu cầu và điều kiện miễn cùng ảnh hưởng xác suất chọn, giá thu và chi phí quyền lợi.

### Hai phản ví dụ đối lập

- Hạt **4617**. Danh nghĩa và giảm bỏ lỡ cùng mở hai bậc đầu phí 39 và 49, quyền lợi mức 2. Danh nghĩa còn mở bậc ba phí 95. Bỏ bậc ba khiến điểm thấp hơn 5.381,09 ở cơ sở, cao hơn 7.745,98 khi bất lợi và thấp hơn 26.632,62 khi đảo chiều.
- Hạt **4622**. Phương án giảm bỏ lỡ mở thêm bậc ba và giảm mức quyền lợi hai bậc đầu. Chênh lệch là +896,34 ở cơ sở, −8.153,30 khi bất lợi và +17.845,16 khi đảo chiều. Tối ưu bền vững không bảo đảm thắng ở mọi hạt hoặc mọi cú sốc.


## Giám sát điều kiện miễn và nguy cơ phí cao

Tại cơ sở, nhóm dưới 9.000 nghìn đồng thu nhập tháng có trung bình 164 hồ sơ giả lập. Báo riêng số người kỳ vọng phải trả phí tháng trên 0,5% thu nhập. Mẫu số tỷ lệ là toàn bộ nhóm, gồm cả người không chọn gói. Mỗi tỷ lệ được tính trong từng hạt rồi lấy trung bình. Ngưỡng chỉ để khảo sát, chưa có căn cứ coi đó là mức gây tổn hại.

| Phương án | Chọn gói trong nhóm | Số chịu phí cao | Phí cao trong nhóm | Phí cao ở nhóm khác | Phí bình quân mỗi hồ sơ nhóm, nghìn/năm |
|---|---:|---:|---:|---:|---:|
| Cố định | 17,48% | 5,38 | 3,28% | 0,62% | 41,65 |
| Danh nghĩa | 16,32% | 16,57 | 10,12% | 0,92% | 71,83 |
| Giảm bỏ lỡ | 15,80% | 10,83 | 6,57% | 0,86% | 60,19 |
| Giữ điều kiện | 18,96% | 8,42 | 5,13% | 0,79% | 50,83 |
| Bảo vệ mức sàn | 15,82% | 8,65 | 5,27% | 0,21% | 53,80 |

Giữ trần hai bậc đầu giúp giảm tỷ lệ chịu phí cao so với giảm bỏ lỡ và tăng tỷ lệ mua trong nhóm. Tỷ lệ chịu phí cao vẫn vượt biểu cố định. Quyền lợi khác nhau, lựa chọn bậc ba và xác suất đổi gói khiến trần phí chưa đủ để chứng minh công bằng.

| Giảm bỏ lỡ, trên toàn bộ thị trường | Chọn gói | Được miễn | Không còn đủ điều kiện miễn | Tỷ lệ mua nhóm theo dõi | Tỷ lệ phí cao nhóm theo dõi |
|---|---:|---:|---:|---:|---:|
| Cơ sở | 241,14 | 87,92 | 3,71 | 15,80% | 6,57% |
| Bất lợi | 134,64 | 76,96 | 0,15 | 5,90% | 1,56% |
| Đảo chiều | 303,14 | 76,76 | 24,04 | 24,62% | 12,51% |

Các cột số khách dùng kỳ vọng có trọng số nên có phần thập phân. Mất miễn tính trên người chọn gói có số dư ban đầu đạt ngưỡng và số dư khi chấm xuống dưới ngưỡng. Trong tình huống bất lợi, tỷ lệ phí cao giảm đi cùng tỷ lệ mua. Cần xem cả hai để tránh kết luận sai rằng mọi người đều được lợi.

## Tái lập từ gốc kho

Dùng Python của dự án với [requirements.lock](../../requirements.lock). Không kết nối dịch vụ ngoài, không dùng tài khoản hoặc dữ liệu doanh nghiệp.

```powershell
.\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider pilots/pricing -q
.\.venv\Scripts\python.exe -B -m pilots.pricing.experiment --check
.\.venv\Scripts\python.exe -B -c "import lab, json; from pilots.pricing.api import run,audit; r=run(4617,'shift'); print(json.dumps(r,ensure_ascii=False,indent=2)); print(audit(r))"
```

`--check` chạy lại 90 lượt và đối chiếu toàn bộ nội dung bằng chứng, gồm mã băm nguồn và số thực chưa làm tròn. `--write` ghi lại hai tệp bằng chứng phát triển trong thư mục này. Không dùng để thay kết quả đã chốt khi có sai khác. Các thư viện toán hoặc nền tảng khác có thể đổi chữ số cuối. Giữ đầu ra cũ để đối chiếu trước khi cập nhật. Một bản ghi được chấp nhận khi `audit(record)` trả danh sách rỗng.

## Bài thực hành 10 điểm

1. **3 điểm.** Giải thích tại sao thêm bậc ba có thể giảm lãi. Tự tính ví dụ hai gói ở [phương pháp](METHODS.md), tách phần giành khách giữa các gói và chi phí mở.
2. **3 điểm.** Chạy hạt 4617 ở cả ba tình huống. So sánh mã băm, danh mục và chênh lệch lãi. Nêu cách phát hiện nếu bộ chọn vô tình dùng nhãn tương lai.
3. **2 điểm.** Kiểm số liệu nhóm ở cơ sở. Giải thích vì sao tỷ lệ phí cao giảm chưa chứng minh lợi ích tăng.
4. **2 điểm.** Đề xuất một phép thử có quyền hoãn mở gói và một quy tắc chốt trước trên bộ hạt mới. Không được dùng điểm thật sau biến động để quyết định mở.

## Giới hạn và đường nghiên cứu tiếp

- Hệ số nhạy phí là giả định của bộ sinh, chưa phải ước lượng nhân quả. Xác suất dùng quyền lợi, số dư đại diện và phân khúc cố định chưa mô phỏng hành vi đổi gói hằng tháng. Mô hình logit giản lược tương quan giữa các gói gần giống nhau.
- Không định giá riêng theo đặc điểm cá nhân. Thu nhập và các biến hoạt động có trong mô hình sở thích P02 dùng chung. Biến giám sát được tạo sau khi chốt. Điều này không loại bỏ tác động gián tiếp qua số dư hoặc sở thích ước tính.
- Kịch bản đảo chiều không phải dự báo và không có xác suất gán sẵn. Để đánh giá tiếp, nên khóa quy tắc có quyền trì hoãn trong một thí nghiệm mới, kiểm chứng bằng hạt riêng và đo riêng chi phí trì hoãn. Không thay đổi năm phương án sau khi thấy kết quả hiện tại.

Bối cảnh gói theo bậc tham khảo [công bố sản phẩm ngày 16/06/2026](https://www.vietinbank.vn/ca-nhan/tin-noi-bat/nang-tam-trai-nghiem-cung-2-goi-tien-ich-tai-chinh-moi-v-plus-and-v-advance-20260616092541-00-html). Việc theo dõi đồng thời nguy cơ phí và khả năng tiếp cận dựa trên [tổng quan OECD](https://www.oecd.org/en/topics/sub-issues/financial-consumer-protection.html). Hai nguồn không xác nhận các giả định số của mô hình.

