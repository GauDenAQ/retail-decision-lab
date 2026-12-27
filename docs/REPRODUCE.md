# Tái lập các phép thử

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Dùng [hướng dẫn cài đặt](../README.md) tại thư mục gốc. Khuyến nghị một bản sao sạch để phân biệt kết quả của bạn và tệp đã công bố. Python 3.10, bản khóa phụ thuộc, bộ xử lý 64 bit. Phiên tham chiếu chạy Windows 11, CPU i5-12400F, RAM 31,84 GiB. Các lệnh CLI đặt số luồng thư viện tính toán bằng 1. Giữ tối thiểu 5 GiB RAM trống trước khi chạy thử tải lớn. Không chạy đo tải đồng thời.

## Đọc và kiểm tệp đã công bố

```sh
python -B -S -X utf8 -m quality.acceptance
python -B -X utf8 -m quality.settlement_review --public
python -B tools/review_evidence.py
python -B reports/source/slides/verify.py
```

[Bộ kiểm nghiệm thu](../quality/acceptance/README.md) đọc 16 bài cùng 100 cặp. Để so byte của 335 quyết định, cần cả cây thư mục chạy gốc, dùng thêm `--runs` như hướng dẫn. [Bộ kiểm liên thông](../quality/settlement_review/README.md) nêu riêng phần phải tái dựng vì bản công khai cũ chỉ còn hai lịch và đầu vào. Lệnh `review_evidence` so 13 biên bản với vân tay mã và các tệp kiểm thử độc lập. Giữ nguyên byte tệp bằng chứng khi tải về.

## Tải đúng sổ quyết định

| Mẫu | Bản tải | Cách kiểm lại |
|---|---|---|
| 100 cặp, 335 quyết định ban đầu | [portfolio-100.zip · v2.4.0](https://github.com/GauDenAQ/retail-decision-lab/releases/download/v2.4.0/portfolio-100.zip) | [So từng tệp](../quality/acceptance/README.md#kiểm-cả-335-quyết-định-từ-bản-tải-công-khai). [Chấm lại 60 điểm ở 3 bài](../quality/decision_replay/README.md) với cùng ZIP. |
| P01 tới 10 triệu hồ sơ | [scale-10m.zip · v2.11.0](https://github.com/GauDenAQ/retail-decision-lab/releases/download/v2.11.0/scale-10m.zip) | [Kiểm các cận và sổ xét theo khối](../reports/scale_study/README.md). |
| P07 trên 1.024 ca thiếu người | [trial.zip · v2.11.0](https://github.com/GauDenAQ/retail-decision-lab/releases/download/v2.11.0/trial.zip) | [Kiểm bằng hai bộ đọc](../reports/appointment/README.md). Dấu ZIP bắt đầu bằng `c9bff1c0`. Tham số `--sha256` bắt đầu bằng `18e2cb82` vì dùng dấu của `plan.json` trong gói. |

Ba gói phục vụ các câu hỏi khác nhau. Hãy dùng đúng mã SHA-256 đầy đủ trong hướng dẫn từng gói trước khi mở dữ liệu.

## Kiểm trước khi xuất

Đứng ở gốc dự án trong môi trường đã cài theo [bản khóa](../requirements.lock). Ba lệnh dưới chỉ đọc. Các lệnh trả 0 khi đủ chứng cứ đúng phạm vi, 1 khi có lỗi dữ liệu và 2 khi sai cú pháp. Đọc cả trường `scope` và `verified` của JSON.

| Lệnh | Phạm vi |
|---|---|
| `python -B -X utf8 -m tools.verify_reports` | Đầu vào sinh báo cáo 16 bài gồm 100 cặp, biên bản, đo tải, giới hạn thời gian và đối soát |
| `python -B -X utf8 -m tools.verify_reports --extensions` | Đầu vào của P13–P16 gồm 20 cặp đã báo cáo |
| `python -B -X utf8 -m tools.verify_reports --local P01 P07` | Lượt chạy cục bộ gần nhất của hai bài được chọn sau khi chạy cả hai trên máy. Cho phép chọn bất kỳ tập con không rỗng của P01–P12 |

Phép kiểm đầu vào cho phép thời gian đo và mã lượt mới. Muốn so với đúng tệp phát hành gốc, dùng `quality.acceptance` như trên. Để kiểm lượt cục bộ, không dùng `runs/latest.csv` làm đầu vào. Công cụ đọc trực tiếp tệp của lần chạy gần nhất, từ chối cả khi thiếu hoặc lệch phiên bản và không lùi về một lần thành công cũ.

Ở bộ công cụ trước khi bổ sung [kiểm đầu vào](../tools/report_guard.py), đổi riêng trạng thái bộ giải P13 thành `FAILED` trên một bản sao vẫn có thể tạo một hàng `PASS`. Trình tạo báo cáo hiện kiểm trước khi ghi. Hai lệnh xem nhanh `lab.py report` và `extended.py report` của mã thí nghiệm đã khóa vẫn có phạm vi hẹp. Không dùng mã thoát của hai lệnh đó làm căn cứ phát hành.

## Dựng lại trên bản sao

Chỉ làm trong **bản sao riêng**. Lệnh cuối sẽ ghi lại hai tệp nghiệm thu.

```sh
python -m pip check
python -B -X utf8 -m quality.scale_portability.batches
python tools/release.py
```

Lệnh `release.py` kiểm thêm bốn biên bản mở rộng, tái tính so sánh và xuất lại [FINAL.md](../FINAL.md), [summary.csv](../runs/summary.csv) từ bằng chứng khóa. Việc chạy mã kiểm thử cũ không tạo ra một đợt đánh giá bên ngoài mới. Xem [lệnh riêng cho bốn bài mở rộng](../reports/extended/README.md).

Để chạy tất cả tệp theo quy ước pytest của kho, cài thêm Node.js để đối chiếu phần JavaScript rồi dùng `python -B -X utf8 -m quality.scale_portability.batches` tại gốc kho. Có thể thêm một trong ba đối số `product`, `research` và `quality` để chạy từng phần. Chương trình ghi cả lỗi thô và tổng số mã kiểm thử đã chạy. Từng phần bắt đầu bằng bước liệt kê đầy đủ mã, sau đó so với danh sách thực thi đúng một lần. Thiếu, trùng, lọc ca kiểm hoặc lỗi khi chuẩn bị đều chặn nghiệm thu. Trên hệ khác Windows, 11 ca gọi tệp CMD dành riêng cho Windows được ghi từng tên ở mục bỏ qua, tách khỏi số ca đã chạy. Trên Windows phải chạy đủ cả 11. Các phép kiểm Office và Node riêng nằm trong [quy trình liên tục](../.github/workflows/validation.yml) và tài liệu từng báo cáo. Dùng môi trường sạch, không đặt `PYTEST_ADDOPTS`, `PYTEST_PLUGINS` hoặc `PYTHONOPTIMIZE`.

Một số bài P01 đo đỉnh RAM **từ lúc tạo tiến trình** và dừng khi vượt 512 MiB, kể cả bộ nhớ của bài chạy trước. [Lần chạy chung](https://github.com/GauDenAQ/retail-decision-lab/actions/runs/52114608356/job/161145219063) có lỗi này. Quy trình trên tách tiến trình cho từng nhóm có đo tài nguyên. Giữ nguyên mã thử, giới hạn và kết quả thô. Trên Linux, xem thêm [đối chiếu theo nền](../quality/scale_portability/README.md).

## Chạy mới từ đầu

```sh
python tools/acceptance.py
python tools/evaluate.py
python tools/reconcile.py
python tests/test_counterchecks.py
python tools/load_study.py
python tools/time_limit.py
python tests/independent/review.py all
python tests/independent/review.py --check-latest all
python tools/build_demo.py
```

- Dùng các lệnh trong bản sao riêng. Chúng ghi đè báo cáo tổng hợp được sinh tự động và 44 kết quả trang web tại bản sao đó. Mọi lần chạy chi tiết đi vào thư mục mới. Không trộn hồ sơ các phiên bản.
- [Cấu hình](../configs/evaluation.json) tách seed phát triển 42–51 và đánh giá 3127, 9001, 62, 207, 954, 7401, 102, 811, 9037, 661. Bốn bài chính dùng cả mười, tám bài sau lấy năm đầu. Nếu đổi thuật toán sau khi xem kết quả, cần chọn trước một tập xác nhận mới và công bố thay đổi.
- acceptance.py chạy 15 lệnh gồm kiểm tra giao diện dòng lệnh, bài học, xuất 14 bảng và 5 lượt liên thông. evaluate.py lưu đầu vào, lựa chọn và báo cáo theo đường dẫn runs / mã lượt / seed / Pxx. Mỗi lệnh in mã lượt. `python lab.py audit ĐƯỜNG_DẪN_THƯ_MỤC_PXX` đọc lại bằng chứng. reconcile.py tính độc lập từng dòng của P01, P03 và P07. test_counterchecks.py dùng bộ công thức riêng cho bốn bài chính và một ca vốn bất lợi.
- Sau khi thay phiên bản, người đánh giá phải xem xét lại toàn bộ kết quả trước khi xuất biên bản bằng `python tools/review_evidence.py --export`. Phải tái tạo cả bộ đo tải theo khối trước khi gộp thành báo cáo mới. Tên lượt, thời gian, RAM và nghiệm hòa có thể khác. So sánh điểm, cấu hình, vi phạm và trạng thái dừng. Không lấy một lần chạy để ước lượng độ trễ đuôi.

## Đối chiếu hai lần chạy

Giữ nguyên kho thứ nhất. Trong bản sao thứ hai đã cài cùng phụ thuộc, chạy `python tools/evaluate.py` và `python extended.py evaluate`. Từ kho thứ nhất, chạy `python tools/reproduce_check.py "../ban-sao-thu-hai" --output runs/comparison.json`, thay đường dẫn bằng thư mục thật. Công cụ từ chối bản sao có cùng mã lượt. Công cụ so vân tay phiên bản, tham số, seed, dữ liệu, từng tệp quyết định, điểm theo phương pháp và trạng thái dừng của bộ giải đề xuất. Mã thoát khác 0 nếu có sai khác, kể cả hai nghiệm khác nhau cho cùng điểm.

Trong [lần chạy kiểm chứng](../reports/reproduction.json) trên cùng máy Windows, hai môi trường Python 3.10.7 dùng cùng bản khóa. Cả 100 kịch bản và 335 tệp quyết định khớp. Khác biệt thời gian và RAM không được tính vào kiểm tra này. Kết quả này chưa kiểm tra khả năng tái lập từng byte giữa các hệ điều hành.

## Kiểm tra 10 triệu khách theo khối ở danh mục gốc

Các lệnh bên dưới dùng [lượt P01 ban đầu](../reports/scale/ten-million.json) với hạt 42 và 178.689.244 đề xuất hợp lệ. Để kiểm con số **0,0052732%** của lịch hai lượt, dùng [thí nghiệm riêng với 178.662.840 đề xuất](../reports/scale_study/README.md) và `scale-10m.zip` ở bảng tải phía trên. Cùng số hồ sơ nhưng hai mẫu khác nhau. Không lấy hiệu điểm hay tỷ số thời gian giữa hai mẫu để đo cải tiến thuật toán.

Trên PowerShell đặt `$env:PYTHONPATH = "src"`. Trên Linux đặt `export PYTHONPATH=src`. Để kiểm một khối cùng toàn sổ của bản phát hành, chạy lệnh đầu bên dưới. Các lệnh sau tạo lượt hoàn toàn mới theo thứ tự tăng tải.

```sh
python -m projects.P01.stream --replay reports/scale/ten-million --index 999
python -m projects.P01.stream --n 1000 --block 1000 --exact
python -m projects.P01.stream --n 1000 --block 250 --exact
python -m projects.P01.stream --n 50000 --products 50 --block 10000 --seed 42
python -m projects.P01.stream --n 1000000 --products 50 --block 10000 --seed 42
python -m projects.P01.stream --n 10000000 --products 50 --block 10000 --seed 42
```

Mỗi lượt có một sổ độc lập. Để xuất gói tương ứng, chạy `python tools/scale.py THƯ_MỤC_LƯỢT` cho bốn cỡ single, split, million, ten-million. Lượt 50.000 chỉ để ước lượng tài nguyên, không đưa vào báo cáo cuối. Tệp blocks.jsonl lưu dấu vân tay của từng khối. So khớp từng byte có thể nhạy với nền tảng và bản thư viện. Trên máy khác, nếu phát lại khác dấu vân tay, giữ cả hai bộ bằng chứng để so sánh, không tự đánh dấu đạt.

## Đọc kết quả

[Phản ví dụ và độ nhạy](../research/CHALLENGE.md) giải thích các trường hợp có thể làm đổi quyết định. [Nghiên cứu nghiệp vụ](../RESEARCH.md) phân biệt căn cứ A–D. Các bảng study.csv trong bốn thư mục chính là thí nghiệm phát triển, tách khỏi báo cáo đánh giá khóa. Xem README và experiment.py của mỗi bài để dựng lại. [Cách chấm](../training/README.md) có cả lỗi nghiêm trọng buộc kiểm lại.
