# Kiểm chéo mức phục vụ P13

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Đây là phép kiểm thứ hai trong nhóm dự án cho [nghiên cứu mức phục vụ](../../research/service_level/README.md). Các con số của bản khóa khớp trong phạm vi kiểm dưới đây. Đã phát hiện và thử lại một lỗi ở công cụ đọc bảng sau khóa.

## Kết luận có thể dùng

Với cầu còn 40% trong suốt hai tuần, `premium` đạt mức phục vụ 98% ở 150/150 kỳ. Bảy trong chín lịch có đủ bằng chứng cho xác suất đạt ít nhất 90%. Trong nhóm đó, `premium` có chi phí trung bình mẫu thấp nhất. Nó tốn **thêm 1.320,67 nghìn đồng** mỗi 180 máy mỗi 14 ngày so với `simple`, lịch chỉ đạt 111/150 kỳ. Chênh lệch cùng chiều ở cả 150 cặp. Khoảng t ghép 95% cho phần chi tăng thêm từ 1.266,45 tới 1.374,90 nghìn. Bảng JSON lưu chiều ngược lại, lấy `simple` trừ `premium`. Quyết định giữa hai lịch này dựa vào điều kiện phục vụ.

Trong 100/150 kỳ của `premium` khi cầu giảm, vẫn có ít nhất một máy phục vụ dưới 90% cầu của chính máy. Trong 15 kỳ có máy thiếu từ ba ngày trở lên. Đạt trên toàn mạng không bảo đảm từng máy đạt.

| Tình huống | Số lịch đủ bằng chứng | Kỳ bất khả thi nếu lập lại từ ngày 0 | Kỳ đã hụt quá mức trong 4 ngày đầu | Kỳ bất khả thi nếu khóa 4 ngày đầu |
|---|---:|---:|---:|---:|
| Giảm còn 40% | 7 | 0 | 0 | 0 |
| Gốc | 0 | 0 | 36 | 39 |
| Từ 40% lên 160% | 0 | 0 | 0 | 10 |

Hai cột bất khả thi dùng **nhu cầu đã biết trước của từng kỳ**. Với cầu gốc, trong 39 kỳ bất khả thi có 36 kỳ đã mất quá nhiều bó sau bốn ngày đầu. Dù được biết trước từ ngày 4 và bỏ mọi chi phí, ba kỳ nữa cũng không đạt. Khi cầu đảo chiều, mười kỳ bất khả thi sau khi khóa lịch không thể giải thích chỉ bằng lượng thiếu đã phát sinh trong bốn ngày. Các kết luận này gắn với 604 chuyến, sức chứa và lịch mở đầu của từng kỳ. Không thể suy ra rằng tồn tại một lịch khả thi trước khi biết cầu chỉ vì lịch biết trước đạt 98%.

## Tính độc lập từ bảng

[Kiểm tệp và khóa](common.py) đọc theo UTF-8 chuẩn hóa LF. Dấu [LOCK.json](../../research/service_level/LOCK.json) là `08a65686899d1e9133fc44ff0df9c4c0a4267859d02c248bdc6d453f1138b5fc`. Dấu [evaluation.json](../../research/service_level/evaluation.json) là `21221ce50a00fdcdbd00fae32b730cb3aa4889cb58d78bf90c04c4984ba99921`. Các dấu nội bộ cho biết phiên bản được kiểm, không xác thực thời gian bằng bên thứ ba.

[Phép tính số](numbers.py) không gọi trình phân tích của tác giả hoặc SciPy. Đã kiểm 864 dòng phát triển, 4.050 dòng đánh giá, 546 bản ghi giới hạn và 756 dòng tổng theo ngày. Đối chiếu hai tập hạt rời nhau và rời 100 hạt của vòng trước. Tái lập lựa chọn trong ba biến thể mới trên đúng 32 kỳ phát triển. Khớp cả hai báo cáo JSON, gồm chi phí từng thành phần, khoảng ghép, số thắng hòa thua, điểm chuyển ngưỡng theo phân số, độ nhạy giá và tỷ lệ từng máy.

- Cộng 25 mỗi chuyến kể cả chuyến rỗng, một mỗi bó-ngày tồn, 12 mỗi bó thiếu và 100 mỗi lần sửa cho cả mạng. Số lần sửa là 3 với mỗi lịch thích nghi. Phạt hụt sàn cuối 12 mỗi bó chỉ cộng cho phép tính có phạt cuối. Giá 30 hoặc 72 khi lập lịch không thay giá 12 khi chấm.
- Tính xác suất đuôi nhị thức bằng phân số nguyên chính xác. Khi cho phép 4 kỳ hụt trong 150 kỳ, xác suất tại biên là 0,000547546325. Cho phép 5 kỳ, xác suất tăng thành 0,001919034464, vượt 0,05/27. Do đó giữ giá trị phục vụ nhỏ thứ năm và chấp nhận dấu bằng. Cận dưới nhị thức tại một mức cố định được kiểm lại bằng cách đảo tổng xác suất thay cho phân vị Beta.
- 27 cặp lịch và tình huống không cần độc lập với nhau để dùng chặn hợp. Với độ bao phủ mục tiêu 90%, xác suất có ít nhất một trần vượt phân vị trái 10% bị chặn bởi 27 × 0,000547546325. Khi quy chiếu về quần thể hạt hữu hạn, 150 lần rút độc lập có xác suất gặp hạt phát triển hoặc trùng nhau không quá (32 × 150 + 150 × 149 / 2) / 2⁴¹. Chia chặn hợp cho xác suất tối thiểu không trùng vẫn cho giá trị dưới 0,014784. Lập luận này chỉ nói về trần dung sai ở độ bao phủ đã đặt, với giả thiết rút đều và mô hình cố định. Không phải độ tin cậy chung cho mọi khoảng chi phí.
- Kiểm khoảng t bằng tích phân lũy thừa cosin sau phép đổi biến `t = √ν tan θ`. Tại 149 bậc tự do, phân vị khác SciPy khoảng 1,0 × 10⁻¹¹. Khi trừ hai số lớn gần nhau, đầu khoảng có thể rất gần 0. Dùng dung sai tuyệt đối 2 × 10⁻⁸ nghìn đồng cho các đầu khoảng, 2 × 10⁻¹⁰ cho số thực còn lại, dung sai tương đối 2 × 10⁻¹¹. Số nguyên, mã, phân số ngưỡng và quyết định đạt so chính xác.

## Kiểm vật lý và dựng lịch đạt cận

[Kiểm vật lý](physical.py) dùng lại bộ sinh đầu vào và gọi `api._build` của bản khóa để lấy lịch. Đã đối chiếu dấu 450 hồ sơ, tính lại đường cầu, kiểm 4.050 lịch và cân tồn qua 10.206.000 máy-ngày. Tổng hợp lại theo máy và ngày. Đối chiếu ngân sách chuyến, cửa sổ quan sát, phần chốt từng lần sửa, lịch chung đầu kỳ và việc hai tình huống giữ cùng lịch đến hết ngày 9. Không dùng cận do trình lập lịch báo để tính cận đối chiếu.

Với mục tiêu duy nhất là tối đa hóa lượng phục vụ, có thể nạp đầy mỗi lần ghé vì tồn cao không làm giảm lượng phục vụ và không có giới hạn tổng số bó mang theo. Duyệt ngày **từ đầu kỳ**, giữ phương án tốt nhất với từng hạn mức chuyến và ngày ghé gần nhất, kể cả chưa ghé. Hai phương án cùng ngày ghé gần nhất có cùng tồn hiện tại sau khi đều nạp đầy vào ngày đó. Phương án đã phục vụ nhiều hơn có thể thay thế phương án còn lại. Khi sang ngày mới, hoặc tiếp tục dùng tồn, hoặc mở nhánh nạp đầy với hạn mức còn ít hơn một chuyến. Sau cùng chia quỹ chuyến cho các máy bằng quy hoạch động. Lần ngược các nhánh rồi chạy cân tồn thêm một lần trên lịch thu được.

Đã dựng **900 lịch đạt đúng cận** cho 450 kỳ, mỗi kỳ gồm bài tự chọn từ đầu và bài giữ nguyên bốn ngày mở đầu. Kiểm thêm 405 bài nhỏ đối chiếu mọi mức nạp từng phần. Một phản ví dụ cho cách đi sớm nhất là máy còn 1 bó, sức chứa 2, cầu hai ngày đều bằng 2, được ghé một lần. Ghé ngày đầu hụt 2 bó, đợi tới ngày thứ hai chỉ hụt 1 bó.

Đây là kiểm độc lập của sổ và cận trên các quyết định được tái lập. Nó không chứng minh thuật toán chọn lịch thích nghi tối ưu trong mọi chính sách. Cùng dùng bộ sinh và hình thức dữ liệu của dự án nên sai lệch chung trong giả định mô phỏng vẫn có thể tồn tại.

## Lỗi trình đọc đã sửa

Trước sửa, bản sao trong bộ nhớ của `evaluation.csv` có một dòng `2229289905959, shift, premium` đổi phí chuyến từ 8.050 thành 188.050 nghìn, giữ nguyên 322 chuyến. Trình đọc cũ đổi lựa chọn từ `premium` sang `shield`. Tệp chính thức không bị sửa. Sau khi tác giả thêm đối chiếu dấu trước khi đọc, [bốn kiểm thử](test_reader.py) chấp nhận dữ liệu gốc và dạng CRLF, từ chối sửa phí hoặc sửa hạt. Mỗi tệp dùng đúng một lần đọc. Vị trí sửa là [compare.py](../../research/service_level/compare.py) ngoài khóa, không thay điểm của lô đã chạy.

## Chạy lại

Chạy từ thư mục gốc với môi trường của dự án. Lệnh thứ hai có thể bỏ `--full` để thử hai hạt đã công bố. Không có lệnh ghi đè kết quả cũ.

```text
python -B -m quality.service_review.numbers
python -B -m quality.service_review.physical --full
python -B -m pytest -p no:cacheprovider -q quality/service_review
```

Phiên kiểm trên Windows dùng `.venv/Scripts/python.exe`, Python 3.10.7, một luồng số học. Cả ba lệnh trả mã 0, 39/39 kiểm thử đạt, Ruff không báo lỗi. Đường dẫn xác định theo vị trí mô-đun, mã dùng cú pháp Python 3.10 trở lên. Chưa chạy phiên này trên Linux hoặc các bản 3.11–3.13. Khác thư viện số, nền tảng hoặc phiên bản bộ sinh có thể làm lệch dấu hồ sơ khi phát lại. Khi đó cần đối chiếu phiên bản và khác biệt trước khi kết luận.
