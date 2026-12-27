# P04 · Vì sao cùng giá tài nguyên lại cho hai lịch?

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Phạm vi chỉ gồm diễn tập.** [Nhật ký đối chiếu](../reserve_portability/observed.json) cho thấy chấm lại lịch có sẵn và giải ra một lịch giống hệt là hai phép thử khác nhau. Chúng tôi chọn có chủ đích sáu ca đã từng khác lịch, thuộc hai hạt trong nhóm 4201–4210. Đây là chẩn đoán sau khi biết sai khác. Không suy ra tần suất lỗi, hiệu quả vượt trội hay khả năng tái lập cả lô từ sáu ca này.

**Kết luận chính.** Ngay trong cùng một công việc CI trên Windows, đổi nhân tính toán OpenBLAS từ SkylakeX sang Haswell đã đổi cả sáu lịch. Ma trận, lợi ích, nghiệm liên tục, giá và tập chọn nguyên đều có cùng dấu trước và sau. Sai khác xuất hiện khi tính biên dùng xếp thứ tự bổ sung vào nghiệm. Vì cùng hiện tượng có thể xuất hiện trên một hệ điều hành, tên hệ điều hành không đủ để dự đoán khả năng tái lập.

## Đối chiếu hai nhật ký CI

Chạy `python -m quality.reserve_diagnosis.cross` với Python 3.10 trở lên và thư viện chuẩn. Lệnh kiểm hai tệp trích xuất trong kho, không cần mạng và không giải bài toán. [Bộ đối chiếu](cross.py) dùng lại giá gốc của hai bản ghi diễn tập, số hữu tỉ biểu diễn chính xác đầu vào float64 và bốn thứ tự làm tròn. Kết quả đối chiếu bao gồm từng biên của biến phân số, mã các đề xuất thêm hoặc bỏ và các dấu đầu vào. Dấu SHA-256 khóa bản trích xuất sau chuẩn hóa LF, không xác thực độc lập nguồn từ dịch vụ CI.

[Lần chạy 52081801232](https://github.com/GauDenAQ/retail-decision-lab/actions/runs/52081801232) dùng [mã a2deec0](https://github.com/GauDenAQ/retail-decision-lab/commit/a2deec0454d60c32c40d241955e7a6497797fdfd). Mỗi bản trích có 18 dòng JSON từ nhật ký công việc, bỏ mốc thời gian và khoảng trắng bên ngoài. Hai lượt đều dùng một luồng, NumPy 2.2.6 và SciPy 1.15.3.

| Công việc và tệp trích | Mặc định | Ép Haswell | Số lịch thay đổi khi đổi thiết lập |
|---|---|---|---:|
| [Windows](https://github.com/GauDenAQ/retail-decision-lab/actions/runs/52081801232/job/161040103578) · [JSONL](probe-161040103578.jsonl) | SkylakeX | Haswell | 6/6 |
| [Linux](https://github.com/GauDenAQ/retail-decision-lab/actions/runs/52081801232/job/161040103831) · [JSONL](probe-161040103831.jsonl) | Haswell | Haswell | 0/6 |

Ở Windows, các biên của SkylakeX khớp phép gộp tích thứ hai khi cộng vào tích thứ nhất đã làm tròn cho ba ca 4206. Với ba ca 4209 thì thứ tự ngược lại cũng tái hiện được. Sáu ca Haswell khớp cách làm tròn từng tích trước khi cộng. Phép đối chiếu không đọc mã máy, nên chỉ kết luận các phép tính đó giải thích được sai khác quan sát. Không suy ngược thiết bị của lượt CI trước vốn chưa ghi thông tin thư viện.

Khi cùng chọn Haswell, sáu lịch và toàn bộ trường chẩn đoán cho sáu bài trùng giữa hai hệ điều hành ngoại trừ dấu toàn ma trận tài nguyên ở 5/6 bài. Đây là một sai khác riêng. Chưa xác định giá trị nào khác ngoài các hàng đã ghi, hoặc liệu khác biệt có ảnh hưởng tới bài khác hay không. Lượt Linux không có sự thay đổi nhân tính toán thực sự, nên chưa kiểm được tác động của SkylakeX trên Linux.

## Tái tạo từ gốc kho

Dùng môi trường theo [requirements.lock](../../requirements.lock). Các lệnh sau chỉ đọc và tự giới hạn một luồng. Không có tùy chọn chạy trên hạt khác, không tạo hồ sơ mới.

```sh
python -m quality.reserve_diagnosis --full
python -m quality.reserve_diagnosis.counterexample
python -m quality.reserve_diagnosis.portable
python -m pytest -q quality/reserve_diagnosis
```

Lệnh đầu in các trường CPU và thư viện toán, đối chiếu chuỗi diễn tập, sau đó giải lại sáu bài quy hoạch tuyến tính. [Bộ dò](probe.py) ghi dấu ma trận tài nguyên `A`, lợi ích `gain`, nghiệm liên tục `x`, giá đối ngẫu `prices` và tập chọn nguyên từ nghiệm liên tục `core`. Dấu của mảng số dùng float64 theo thứ tự hàng, byte thấp trước. `native` là kết quả tại máy chạy. `matching` liệt kê các cách làm tròn cho cùng biên, nhánh và lịch. Nhiều cách có thể cho cùng kết quả. Khớp đầu ra không xác định duy nhất lệnh máy được thực thi.

[Xem bằng chứng Windows](witness.json). Ba tiến trình Python 3.10.7 trên cùng máy với `OPENBLAS_CORETYPE` lần lượt là Haswell, Sandybridge và Nehalem. Mỗi tiến trình ghi nhận đúng nhân thư viện yêu cầu, dùng một luồng. Cả ba cho cùng thông tin chẩn đoán của sáu ca và đều khớp lịch lưu. Ba cấu hình trên cùng bộ xử lý không phải ba máy độc lập. Không ép một nhân dùng tập lệnh vượt khả năng CPU.

## Một phản ví dụ đủ để đổi kết quả

Ở hạt 4209, mức `d=0.27`, [bộ lập lịch](../../pilots/reserves/robust.py) trước hết giải bài toán liên tục. Khi bổ sung đề xuất, khóa xếp đầu tiên là lợi ích đã trừ chi phí tài nguyên, tức `gain[j] − prices @ A[:, j]`. Nếu hòa mới so mật độ rồi số thứ tự. Mã đề xuất và mã hồ sơ dưới đây đánh số từ 0.

Với đề xuất 1394, chỉ hai tích trong tổng khác 0. Hai giá lần lượt là 0,10322846015434844 và 0,04580303642885443. Hệ số tài nguyên của cả hai là 1.449,8227893980559. Nếu làm tròn float64 từng phép nhân trước khi cộng, chi phí là 216,06926008442605. Nếu tính bằng phân số chính xác từ chính các số float64 đó và chỉ làm tròn tổng cuối, chi phí là 216,06926008442602. Hiệu đúng một đơn vị ở chữ số nhị phân cuối của chi phí (2,84217 × 10⁻¹⁴). Ở riêng cột này, giữ chính xác một tích cho tới khi cộng với tích đã làm tròn cũng đủ cho giá trị thứ hai.

[Phép can thiệp](counterexample.py) giữ ma trận, giá, nghiệm LP và mọi khóa còn lại. Đầu tiên, các vị trí phân số của nghiệm LP được tính theo thứ tự nhân riêng rồi cộng. Bước thứ hai chỉ thay chi phí đề xuất 1394.

| Kết quả | Nhân và cộng riêng | Chỉ thay một chi phí |
|---|---:|---:|
| Khóa của đề xuất 1393 | 2,802420973601258 | 2,802420973601258 |
| Khóa của đề xuất 1394 | 2,8024209736012438 | 2,802420973601272 |
| Lựa chọn cho hồ sơ 1275 | mức thấp | mức cao |
| Mục tiêu dự báo, nghìn đồng | 31.482,591286 | 31.482,707141 |
| Số lần thiếu vốn trong 1.024 lượt hiệu chỉnh | 36 | 37 |
| Mức được chốt ở ngưỡng 5% | d=0,27 | d=0,27 |
| Biến cố được chấm | 0 | 0 |

Cùng nhánh bổ sung trên tập nguyên của nghiệm LP, đề xuất 1394 thay ba đề xuất 26, 1393, 3265. Cả hai lịch đều qua [đối chiếu ràng buộc và cận](../../research/reserve_trial/solver.py). Số đếm 37 **bằng** ngưỡng cho phép. Giữ nguyên tên mức và cùng biến cố vẫn có thể đổi danh sách ở nhánh `conditional`.

Để kiểm số đếm, chương trình tính lại nhu cầu vốn bằng vòng lặp vô hướng trên bốn khả năng vùng tăng mạnh và dùng `math.fsum`. Chỉ lượt hiệu chỉnh có chỉ số 709 đổi phía, từ dư 18,507443 sang thiếu 16,269028 nghìn đồng so với giới hạn bất lợi nhất. Hai mức đều cách xa dung sai 10⁻⁷. Cách tính thay thế kiểm sự tồn tại vi phạm tổng hoặc một vùng, không dùng để chấm độ lớn khoản phạt.

Dùng lại [bộ chấm gốc](../../research/reserve_trial/record.py) sau khi chốt danh sách, chênh điểm của lịch thứ hai trừ lịch đầu là +39,072397 ở cơ sở, +19,039053 khi dịch chuyển và +59,105742 nghìn đồng khi đảo chiều. Chênh lớn nhất khớp [nhật ký lần khác lịch](../reserve_portability/observed.json). Đó là hiệu giữa hai lần giải cùng chính sách. Không dùng để xếp hạng chính sách kinh doanh.

## Hai cách thử cho phiên bản mới

[Nguyên mẫu](portable.py) nằm ngoài mã nghiên cứu đã khóa. Dùng cùng nghiệm LP gốc, chỉ thay phép xếp thứ tự trong bước sửa nghiệm. Mọi lịch vẫn được kiểm với ma trận, giá đối ngẫu, dung sai và cận gốc.

1. **Nhân riêng rồi cộng từng hàng.** Dùng `np.multiply` với bộ đệm riêng cho từng hàng rồi `np.add` theo thứ tự cố định. Cách này tránh phụ thuộc việc thư viện chọn nhân cộng gộp cho tích ma trận ở khâu xếp hạng. Trên máy thử khôi phục 6/6 lịch. Không đảm bảo các máy dùng hệ số khác nhau, cơ sở LP khác nhau hay lịch hết giờ khác nhau sẽ cho cùng lịch.
2. **Xếp đồng hạng theo điều kiện tối ưu LP.** Với mỗi hồ sơ, các biến dương trong nghiệm phân số có lợi ích sau trừ giá tài nguyên bằng giá của ràng buộc chọn tối đa một đề xuất. Điều này theo điều kiện bù trừ của bài toán liên tục. Khi tổng biến của nhóm nhỏ hơn 1, giá này bằng 0. Khi tổng bằng 1, dùng trung bình các khóa ấy cho cả nhóm, sau đó xét mật độ rồi mã. Chỉ áp dụng nếu các biên đang xét lệch giá trị chung tối đa 10⁻⁸, cùng quy ước nhận diện biến phân số như mã cũ. Nếu sai lớn hơn, dừng kiểm. Đây là cách thử sắp thứ tự. Không làm tròn dữ liệu gốc, thay cận hay nới kiểm tiền.

Với bốn phép mô phỏng tính tích vô hướng ở các biến phân số (nhân cộng riêng, gộp tích thứ nhất, gộp tích thứ hai, làm tròn tổng chính xác), cả sáu ca đều có ít nhất một cách làm thay lịch trước khi xếp đồng hạng. Sau khi xếp đồng hạng, mỗi ca cho cùng lịch qua cả bốn cách. **Ba lịch khác lịch gốc** ở `4206 d=0.18`, `4209 d=0.12` và `4209 d=0.10`. Chênh mục tiêu dự báo lần lượt +4,530178, −5,438471 và −1,455991 nghìn đồng. 24 phép thử độ nhạy vẫn dùng cùng sáu bài ban đầu.

**Khuyến nghị.** Lưu nguyên môi trường, cận, lịch và tiêu chuẩn của bản đã khóa. Chấm lại lịch lưu và giải mới cần hai biên bản riêng. Nếu thay cách tính khóa cho phiên bản mới, khóa quy tắc trước khi kiểm, ghi cấu hình CPU và nhân toán học, kiểm thêm nhiều hạt diễn tập chưa dùng chọn quy tắc, buộc so cả danh sách, số đếm, điểm, biến cố và cận. Không dùng một kết quả khớp do ép nhân toán học để công nhận tính khả chuyển chung.

**Tự kiểm của nhóm.** Đã chạy [20 ca thử](test_diagnosis.py) trên Windows với Python 3.10.7, gồm thay dấu ma trận, nghiệm, giá, tên nhân và biên làm tròn trong bản sao trên bộ nhớ. Không sửa bản ghi cũ, không đọc tập xác nhận và không dùng kết quả diễn tập để điều chỉnh giao thức đang chạy.
