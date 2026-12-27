# Kiểm tra phòng thực hành lập lịch

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Còn cách cận 141 đồng nhưng không còn cách tăng điểm.** Mẫu [open](../../scheduling_app/examples/open/report.md) trả đúng mã 3. Tại lúc lập lịch, 1.400.954 đồng là giá trị khả thi còn 1.401.095 đồng là cận trên. Phép kiểm riêng dưới đây loại được mọi lịch tăng thêm dù chỉ 1 đồng. Kết luận sau kiểm không thay đổi trạng thái lịch sử của mẫu.

[Bảng bằng chứng](evidence.json) · [Sổ kiểm và quy hoạch động](audit.py) · [Chạy CLI trong tiến trình riêng](exercise.py) · [Kiểm thử](test_cli_review.py) · [Hợp đồng](../../dispatch/CONTRACT.md)

## Chạy từ gốc kho

Dùng Python 3.10. Lệnh đầu chỉ cần thư viện chuẩn và chạy trên ba mẫu đã đóng gói. Hai lệnh sau cần [môi trường dự án](../../requirements.lock).

~~~sh
python -B -S -X utf8 -m quality.scheduling_cli_review --check
python -B -m pytest -q -p no:cacheprovider quality/scheduling_cli_review
python -B -m quality.scheduling_cli_review --replay
~~~

- `--check` đọc lại điểm, cận, chứng thư và quyền sử dụng tài nguyên. Lệnh gọi riêng `scheduling_app verify --bundle` trên từng mẫu, đối chiếu kết quả với phép tính độc lập, sau đó so các tệp với dấu đã lưu. Nó không sinh lại 14 cấu hình bổ sung.
- `--replay` làm tất cả các bước trên, chạy thêm `--rebuild` cho ba mẫu, sinh lại 14 cấu hình và kiểm hai hồ sơ cố ý gán sai phương pháp. Thư mục tạm do lệnh tạo nằm trong thư mục này. Người chạy cần quyền ghi cục bộ.
- Mã thoát 0 của bộ kiểm có thể bao gồm mã 3 dự kiến từ ứng dụng. Đọc `exit_code` trong tóm tắt ứng dụng. Mã 3 ở hai ví dụ còn hở cận dưới đây là dữ kiện cần giữ. Mốc 0 giây chỉ vô hiệu hóa bước tìm dự phòng sau kiểm giá, v0 và v3 vẫn lập lịch.

## Đối chiếu kết quả

Đơn vị là **đồng dự báo ròng trong 30 ngày**. 17 cấu hình gồm ba mẫu lưu sẵn và 14 lượt sinh thêm. Bảy kịch bản đều có mặt. Có 16 đề sau biến động phân biệt theo dấu. Hai lượt cùng đề 13603 ở cỡ 1.000 chỉ khác thời gian cho phép tìm tiếp. Đây là các ca phát triển chọn có chủ đích, không dùng để ước lượng xác suất hoặc doanh thu.

| Mẫu đóng gói | Điểm cao nhất | Cận chung lúc chạy | Mức tối ưu sau kiểm riêng | Mã ứng dụng |
|---|---:|---:|---:|---:|
| [combined](../../scheduling_app/examples/combined/summary.json) | 133.179 | 133.179 | 133.179 | 0 |
| [exchange](../../scheduling_app/examples/exchange/summary.json) | 10.075.000 | 10.075.000 | 10.075.000 | 0 |
| [open](../../scheduling_app/examples/open/summary.json) | 1.400.954 | 1.401.095 | 1.400.954 | 3 |

Với `combined`, lịch trước biến động có 18 khách. Sau thay đổi có 13 khách giữ nguyên, 2 người đổi đề xuất, 3 mã thuộc lịch cũ bị chặn và thêm 4 người mới. Trong tổng số 4 mã bị chặn, còn 1 mã vốn ở ngoài lịch cũ. Lịch có 19 khách, chịu phí 2 × 200 = 400 đồng. Ba cách hòa điểm nên ưu tiên v0. Nếu quỹ bằng 0 tại hạt 13601, còn 15 khoản phạt hủy, tổng điểm −9.000. Nâng nhận định này thành quy tắc chung sẽ sai. Ở `exchange`, cuộc gọi có khoản giữ chỗ bằng 0 và vẫn tạo 1 đồng khi quỹ cạn.

| Khóa trong `generated` | Điều thay đổi | Điểm | Khoảng hở | Mã |
|---|---|---:|---:|---:|
| `zero_cash`, `no_slots` | Cùng hạt 13601. Lần lượt hết quỹ hoặc hết lượt | −9.000 | 0 | 0 |
| `initial` | Hạt 13699, 80 khách, không tìm dự phòng | 110.697 | 836 | 3 |
| `steady` | Hạt 13603, 80 khách, giữ điều kiện | 131.029 | 0 | 0 |
| `absence` | Hạt 13611, một người vắng | 103.971 | 0 | 0 |
| `withdrawals` | Hạt 13607, chặn 10% khách | 125.167 | 0 | 0 |
| `cut` | Hạt 13612, còn 75% quỹ | 94.644 | 0 | 0 |
| `override` | Hạt 13699, 83% quỹ gốc, 49% lượt gốc | 65.750 | 0 | 0 |
| `one_free_call` | Đổi đề xuất, quỹ 0% | 1 | 0 | 0 |
| `at_50`, `at_51` | Cùng hạt 13604, quỹ 50% rồi 51% | 4.975.001 rồi 5.100.000 | 0 | 0 |
| `no_calls` | Còn 99% lượt. Một suất gọi làm tròn xuống 0 | 10.074.999 | 0 | 0 |
| `no_pair` | Còn 99% quỹ, giữ nguyên lượt | 5.200.001 | 0 | 0 |
| `closed` | Đề `open`, cho phép tìm 5 giây | 1.400.954 | 0 | 0 |

Trong bài `exchange`, bảng kiểm duyệt riêng mọi tin nhắn đơn và mọi cặp. Ba tin rẻ nhất đã vượt quỹ. Cuộc gọi độc lập chỉ được cộng khi còn hạn mức. Ở hạt 13601, giảm quỹ 1% loại cặp vừa hết quỹ 101 triệu đồng. Giảm số lượt 1% lại chỉ loại cuộc gọi 1 đồng. Dùng cùng cụm từ “giảm 1%” mà bỏ tên giới hạn có thể khiến người đọc hiểu sai gần 4,9 triệu đồng trong ví dụ này.


Làm lại phép so trên **cùng nguồn** giúp loại ảnh hưởng của quy mô. Trong bảng, `no_calls` dùng 80 khách còn `no_pair` dùng 1.000 khách. Ca `test_one_percent_on_identical_thousand_customer_source` chạy lại cả hai thay đổi với đúng dữ liệu nguồn của mẫu 1.000 khách. Phép thử so từng byte JSON chuẩn hóa của nguồn trước khi đối chiếu mức tối ưu.

## Vì sao có thể xác nhận cả mẫu còn mở?

Với mỗi khách còn quyền liên hệ, lập danh sách hành động hợp lệ kể cả bỏ qua. Có thể loại hành động cho điểm bằng hoặc thấp hơn bỏ qua vì bỏ qua không dùng tài nguyên. Lựa chọn gọi gắn với một người cụ thể. Mỗi hành động có điểm ròng sau phạt `g` và lượng dùng `u` trên quỹ, ba hạn mức kênh và số phút từng người. Hành động bỏ qua chịu phí hủy nếu khách đã ở lịch cũ. Khách bị chặn nằm ngoài danh sách và được miễn phạt.

Dùng một vectơ giá nguyên không âm `q` do v0 đưa ra, kiểm kích thước và tính lại mọi tích với thang `D = 1.000.000`. Ký hiệu `H` là tổng hạn mức, `Mᵢ` là mức lớn nhất của `Dg − q·u` với khách i. Với bất kỳ lịch khả thi nào, chênh lệch giữa cận chưa làm tròn và điểm của lịch có phân tích chính xác

~~~text
R = q·H + Σ Mᵢ
R − D × điểm = Σ [Mᵢ − (Dgᵢ − q·uᵢ)] + q·(H − Σ uᵢ).
~~~

Cả hai số hạng ở vế phải đều không âm. Để đánh bại điểm nguyên `L`, tổng phải không vượt `R − D(L + 1)`. Giữ các lựa chọn có phần mất riêng **bằng** ngưỡng. Với cùng vectơ tài nguyên còn lại, chỉ cần giữ mức mất nhỏ nhất. Nếu các nhóm khách chưa xét cộng lại chỉ dùng được nhiều nhất 30 phút mà một người còn 40 phút, có thể tính ngay phí lãng phí 10 phút theo giá người đó và giảm số dư xuống 30. Đây là thao tác gộp trạng thái bảo toàn phép kiểm ngưỡng.

[Hàm kiểm](audit.py) chỉ lấy các hành động của đề, giá v0 và điểm cần vượt. Nó không đọc cây tìm kiếm hoặc trạng thái tối ưu của ứng dụng. Mỗi đề được thử cả `L` và `L − 1` trong kiểm thử. Mức thứ hai phải giữ được ít nhất một lịch.

| Đề | Khách chưa bị chặn | Khách còn nhiều lựa chọn sau lọc | Số cặp trạng thái và lựa chọn đã xét | Số trạng thái lớn nhất một lớp |
|---|---:|---:|---:|---:|
| combined | 76 | 43 | 21.196 | 767 |
| exchange | 1.000 | 1.000 | 5.988 | 3 |
| open | 940 | 100 | 778.309 | 41.752 |

Các số trên lấy từ `examples.*.posthoc`. Vượt 65.536 trạng thái trong một lớp hoặc 2.500.000 phép ghép sẽ dừng kiểm, không cấp kết luận. Có thêm 80 bài nhỏ với bốn khách, hai nhân viên và tổng cộng 80 × 256 cấu hình trước lọc. Phép duyệt tích Descartes chấm điểm riêng để đối chiếu hai ngưỡng quanh đáp án của từng bài.

## Phạm vi kiểm so với bộ chứng thư gốc

1. [Sổ độc lập](../certificate_review/contract.py) kiểm giới hạn, nhân viên, kênh, kỹ năng, vùng, ngân sách, mã bị chặn và cận theo giá. Mã ở đây dựng lại cú sốc từ hạt, đối chiếu tiền phạt với lịch cũ, rồi kiểm danh sách thay đổi so với v0 trên **đề mới**. Chọn điểm lớn nhất, cận chung nhỏ nhất, phá hòa theo thứ tự v0, v3, kiểm giá. Đối chiếu bản tóm tắt đến từng trường.
2. [Bộ kiểm chứng thư riêng](../certificate_review/proof.py) tính lại hồ sơ `screen_evidence`, gồm kiểm giá, bảng quy hoạch động hoặc cây số nguyên. Bộ kiểm chia sẻ quy ước thứ tự cột với bộ tạo. Dạng `halves` nằm ngoài phạm vi kiểm và sẽ bị từ chối. Trên ba mẫu gốc, phép thử ngưỡng ở trên còn xác nhận giá trị tốt nhất theo đường riêng.
3. Đối với v3, kiểm lịch thắng của nhóm, giá công khai, mối liên hệ với v0 và thứ tự các cận. Một cận được chứng minh chặt hơn cũng đủ xác minh bất đẳng thức lỏng hơn. Không khẳng định đã dựng lại từng bước nội bộ của v3 từ bất đẳng thức này. `--rebuild` được gọi thêm để so với lần tạo lại. Chứng thư `dispatch-offline-1` xét một lịch đã có. Hồ sơ ứng dụng `dispatch-case-1` còn chứa công thức tạo đề, lịch cũ, nhiều lịch đề xuất và quyết định cuối.
4. Báo cáo Markdown được thử sự hiện diện của cảnh báo, mã và dấu đề. Bản đối chiếu đầy đủ văn bản do lệnh `--bundle` của sản phẩm thực hiện. Phần kiểm toán độc lập dùng tệp JSON với số nguyên, không dùng văn bản để suy ra điểm.


## Hai phản ví dụ đã được sửa

| Trường hợp | Trước sửa | Sau sửa |
|---|---|---|
| Hồ sơ `tree` của 13603 ở 5 giây, sửa cả công thức và nhãn thành 0 giây, `disabled` rồi tính lại dấu | Cả kiểm thường lẫn `--rebuild` nhận mã 0. Cận toán đúng nhưng người đọc tưởng không cần tìm | Cả hai trả 4. Với 0 giây chỉ chấp nhận kiểm giá trước hoặc giá gốc của v0, không đề xuất mới |
| Thay v3 của `combined` bằng lịch rỗng khẩn cấp, ghi hai bộ giải cùng hỏng và căn cứ `degraded` | Nhận mã 3 với v3 −9.000, v0 133.179. Lịch cuối vẫn đúng nhưng đối chứng v3 trái chế độ bắt buộc | Kiểm thường trả 4. Cần lịch v0 đã so sánh hoặc căn cứ tối ưu và điểm v3 ít nhất bằng v0 |

[Đoạn tái hiện](exercise.py) sửa trong thư mục tạm. [Nhật ký sửa của tác giả](../../scheduling_app/QA.md) và kết quả tự chạy đều phân biệt sửa nhãn với sửa điểm. Khi đối chiếu lại sau lần sửa thứ hai, cả 17 hàng cũ giữ nguyên số, dấu đề và dấu tóm tắt. Tệp bằng chứng hiện ghi dấu mã mới, thêm kết quả hậu kiểm riêng và ca từ chối lịch khẩn cấp.

### Các điều chưa thể suy ra từ một hồ sơ hợp lệ

- **Nguồn tạo đề.** Ở bài lập lịch đầu kỳ không có cú sốc, đổi hạt từ 13601 sang 13602 trong hai bản công thức của hồ sơ rồi tính lại dấu. Kiểm không sinh đề vẫn trả 0 vì đề toán không đổi. `--rebuild` phát hiện nguồn khác và trả 4. Nếu cần kiểm xuất xứ theo công thức thì chạy thêm bước này.
- **Lịch sử thời gian.** Tín hiệu `complete` không bảo đảm từng bước đã duyệt hết. Với `open`, lần theo dõi bổ sung ghi `search=links`, `repair=complete`, `check=skip`. Quy trình chuyển sang sửa khi chạm hạn mức lưu liên kết. Không suy ra đã tối ưu hoặc đáp ứng thời hạn từ tín hiệu này.
- **Tính khái quát.** Cùng nhóm phát triển, có dùng lại sổ kiểm chứng thư của nhóm phản biện. Chưa có xác nhận của tổ chức ngoài. Không kiểm dịch vụ nhiều yêu cầu, giao diện web hay hiệu quả sau liên hệ. Số khách thay đổi trong `decision.edits` là của lịch được chọn, chưa chứng minh là ít nhất.

## Biên bản kiểm trước lần chỉnh diễn đạt cuối

Ngày 27/12/2026 trên Windows, Python 3.10.7 của dự án. Giới hạn một bộ xử lý logic và một luồng cho các thư viện số. Lượt sinh lại ghim các tệp Python của ứng dụng và ba bộ mẫu theo SHA-256 sau chuẩn hóa xuống dòng LF. Trường `proof` là phương pháp trong chứng thư kiểm từ v0. Trường `checked_by` chỉ đường mà phép đối chiếu dùng để xác nhận bất đẳng thức, `screen` ở đây bao gồm cả hồ sơ dùng giá gốc. Trường `posthoc` tách riêng phép chứng minh sau khi có lịch.

| Lệnh hoặc phạm vi | Kết quả | Thời gian quan sát | Mã thoát |
|---|---|---:|---:|
| `pytest quality/scheduling_cli_review` | 40 bài qua | 20,00 giây | 0 |
| `pytest scheduling_app/test_app.py` | 42 bài của tác giả qua | 20,76 giây | 0 |
| `--check` | 3 bộ mẫu, 3 chứng minh theo ngưỡng | 2,65 giây | 0 |
| `--replay` | 3 lần kiểm nguồn, 14 cấu hình bổ sung, 2 phản ví dụ | 33,17 giây | 0 |

Kiểm thử còn bao gồm JSON trùng khóa, số thực, số không hữu hạn, UTF-8 lỗi, giới hạn 16 MiB và thêm một byte, thư mục có dấu, từ chối ghi đè, báo cáo sai sau khi tính lại dấu, gán người sai và ưu tiên mã 7 khi giả lập bước bị ngắt. Thời gian phụ thuộc môi trường, không phải cam kết tốc độ. Nếu khác phiên bản thư viện, cách phá hòa hoặc giới hạn tìm kiếm, giữ lại hồ sơ và so dấu đề trước khi so lịch.


### Kiểm lại sau khi sửa nhãn mã bị chặn

Phạm vi cập nhật gồm 5 trong 15 tệp đã chốt. Hai tệp nguồn `rules.py`, `report.py` và ba tệp `examples/*/report.md` chuyển cách gọi sang “mã bị chặn”. Trường `withdrawn` trong giao diện JSON vẫn đếm các mã của lịch cũ bị loại bởi hạn chế mới. Không tự suy ra nguyên nhân chặn.

[Ca hồi quy](test_cli_review.py) `test_wording_change_preserves_existing_decisions` đảo bốn cụm từ trong bộ nhớ và đối chiếu từng dấu SHA-256 cũ. Sau đó phục hồi năm giá trị dấu cũ trong bản sao bảng bằng chứng rồi so dấu toàn tệp. Dấu của các tệp văn bản đều tính sau chuẩn hóa xuống dòng LF.

| Phiên bản `evidence.json` | SHA-256 |
|---|---|
| Trước chỉnh nhãn | `d7f5c25aff9b22a05f765927c818156337a9e9bbdc1c072ae5dd3f07b5f6f58e` |
| Sau chỉnh nhãn | `5a153ad59a6244c88cdf4b978710b74d6f029088d623050b62e333c7d7e925f2` |

Đã chạy lại toàn bộ ma trận và đối chiếu trước khi cập nhật dấu. Ba tệp `result.json`, ba tệp `summary.json` cùng mười bảy hàng kết quả, điểm, cận và kết luận từ chối hai phản ví dụ giữ nguyên.

Lượt xác minh cuối bằng `--check`, 41 kiểm thử độc lập và `--replay` đều trả 0. Pytest ghi 24,12 giây. Chạy lại đủ ma trận từ dòng lệnh mất 33,70 giây trên máy kiểm.
