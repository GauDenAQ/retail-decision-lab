# P03 · Nên cộng thêm lãi khi giá trị nguồn vốn có thể đảo chiều?

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Kết luận phát triển.** Phương án nhiều kịch bản tăng giá trị ròng trung bình so với tối ưu danh nghĩa trong cả ba điều kiện. Khi đường cong đảo chiều, ưu đãi đồng loạt lại hơn phương án mới trung bình 1.027,20 nghìn đồng. Chưa đủ căn cứ để chọn một chính sách duy nhất. Phải giữ cả lựa chọn không tăng lãi và quy tắc đồng loạt khi thiết kế phép thử tiếp theo.

[Đề bài đã chốt](PROTOCOL.md) · [Mô hình, chứng minh và phản ví dụ](METHODS.md) · [Bảng từng hạt](by_seed.csv) · [Thống kê đầy đủ](summary.json) · [Tổng hợp theo hạt](aggregate.json) · [Sổ nguồn](sources.csv)

## Chạy từ thư mục gốc

Dùng môi trường dự án theo [tệp khóa](../../requirements.lock). Lệnh đầu tiên đo và kiểm một hồ sơ quyết định. Lệnh thứ hai chạy các ca kiểm thử. Hai lệnh cuối tái tạo các tệp số liệu phát triển trong thư mục này. Không cần mạng hoặc tài khoản.

```powershell
python -c "import lab; from pilots.deposits.api import run, audit; r=run(4501,'base'); assert audit(r)==[]; print(r['explanation'], r['methods']['candidate'])"
python -m pytest pilots/deposits -q
python -m pilots.deposits.development
python -m pilots.deposits.paired
```

[API](api.py) tuân theo [giao diện nghiên cứu](../../studies/CONTRACT.md), nhận một hạt nguyên không âm và `base`, `shift` hoặc `reversal`. `lab` thiết lập đường dẫn và một luồng tính toán. `audit(record)` trả danh sách lỗi, rỗng khi kiểm tra khớp. Mỗi bản ghi JSON chứa quyết định, điểm và dấu vân tay của đầu vào, quyết định, kết quả ẩn. Đọc chính sách ở `decisions.<phương án>.rows`. Nhóm vắng mặt giữ nguyên. Đọc số tiền ở `methods.<phương án>`. Điểm lớn hơn tốt hơn.

## Quyết định nghiệp vụ

Trước tháng đáo hạn, nhóm nguồn vốn chốt một đề nghị cho mỗi nhóm đủ điều kiện, hoặc giữ nguyên. Chọn kỳ hạn 3, 6, 12 tháng và cộng 10, 20, 30 điểm cơ bản năm. Tính lãi theo ngày thực, mẫu 365. Quỹ phải đủ kể cả khi mọi người đều nhận. Chỉ tính giá trị vốn tăng thêm cho toàn ngân hàng sau khi loại dòng chuyển từ tài khoản khác. Lãi cộng thêm vẫn phải trả cho người vốn đã tái tục. Phí liên hệ, chênh chi phí nền của tiền chuyển và phí vốn dư đều được trừ.

So với [P03 ban đầu](../../projects/P03/README.md), đối chứng chính giữ 12 nhóm, các kỳ hạn, mức cộng và cách ước lượng xác suất. Có ba thay đổi để so sánh cùng một sổ tiền. Chuyển nội bộ tính trên mỗi lần nhận thay vì chặn sau khi lấy kỳ vọng. Vốn có ích chịu trần nhu cầu theo kỳ. Quỹ bao gồm phí liên hệ. Không so trực tiếp điểm mới với các con số của P03 cũ.

| Chính sách | Thông tin dùng để chọn |
|---|---|
| Giữ nguyên | Không đề nghị thêm. Giá trị tăng thêm bằng 0 |
| Đồng loạt | Cộng 10 điểm ở kỳ 6 tháng, duyệt các nhóm theo mã nếu còn đủ quỹ và công suất |
| Số dư lớn | Xét nhóm lớn trước, chọn bước tăng giá trị danh nghĩa tốt nhất có lợi |
| Giá trị biên | Xếp lại theo mức tăng giá trị trên quỹ phải giữ sau mỗi bước |
| Tối ưu danh nghĩa | Tối đa hóa theo một đường biên và nhu cầu tái tục trung bình |
| Nhiều kịch bản | Tối ưu theo bốn đường biên, có nhân tố chung và dành 20% trọng số cho kết quả bất lợi nhất trong bốn đường |

Trên 8.000 hồ sơ mỗi hạt, 1.522–1.683 người đủ điều kiện. [Khâu lập kế hoạch](planner.py) chỉ nhận đặc trưng trước quyết định. [Bộ chấm](cash.py) dùng chung nhiễu cho các chính sách sau khi chốt. Hệ số tương quan dưới đây áp dụng cho biến chuẩn ẩn. Đường biên đo lợi ích của vốn sau lãi nền theo kỳ 3, 6, 12 tháng, đơn vị điểm cơ bản năm. Các tham số đều là giả định mức D.

| Điều kiện chấm | Đường biên | Tương quan ẩn |
|---|---|---:|
| Cơ sở | 165, 190, 215 | 0,08 |
| Giảm đồng loạt | 105, 130, 155 | 0,36 |
| Đảo chiều | 235, 165, 75 | 0,36 |

## Số đo phát triển

Ba mươi hạt 4501–4530, mỗi hạt 256 đường chấm và cùng quyết định ở cả ba điều kiện. Đơn vị nghìn đồng cho toàn kỳ hạn. Mỗi ô lấy trung bình theo hạt. Không cộng tiền giữa các hàng. Bảng đầy đủ ghi thêm độ lệch chuẩn, phân vị 10%, trung vị, cực trị, số thắng, hòa và thua. Khoảng t 95% mô tả biến thiên giữa 30 hạt.

| Chính sách | Cơ sở | Giảm đồng loạt | Đảo chiều |
|---|---:|---:|---:|
| Giữ nguyên | 0 | 0 | 0 |
| Đồng loạt | 13.435,21 | −7.562,65 | 3.034,45 |
| Số dư lớn | 21.983,60 | −11.720,55 | −30.630,98 |
| Giá trị biên | 41.712,74 | 3.810,57 | −2.110,84 |
| Tối ưu danh nghĩa | 51.927,35 | 11.483,76 | −12.683,06 |
| Nhiều kịch bản | 54.941,43 | 13.113,59 | 2.007,24 |

| Mới trừ danh nghĩa | Hiệu trung bình | Khoảng 95% | Thắng / hòa / thua | Hạt có điểm mới âm |
|---|---:|---:|---:|---:|
| Cơ sở | +3.014,09 | 1.567,47 đến 4.460,70 | 22 / 0 / 8 | 0 |
| Giảm đồng loạt | +1.629,83 | 623,13 đến 2.636,54 | 20 / 0 / 10 | 6 |
| Đảo chiều | +14.690,30 | 12.827,49 đến 16.553,12 | 30 / 0 / 0 | 9 |

**Giao thức và thời điểm.** [Giao thức riêng](PROTOCOL.md) chốt trước phát triển chọn hiệu ở cơ sở làm so sánh chính trong phân tích này. Sau khi đã có kết quả phát triển, nhóm bổ sung phép tổng hợp theo [giao thức xác nhận chung](../CONTRACT.md), trước khi xem hạt xác nhận. Mỗi hạt cho một trung bình của ba hiệu và một hiệu giữa hai điểm thấp nhất của từng chính sách. Giữ nguyên toàn bộ tham số và quyết định.

- Trung bình ba hiệu đạt +6.444,74 nghìn đồng, khoảng mô tả 95% từ 5.218,40 đến 7.671,08. Cả 30 hiệu theo hạt đều dương. Trọng số đều là quy ước so sánh.
- Hiệu hai điểm thấp nhất đạt +14.690,30. Trong mẫu này cả hai chính sách đều có điểm thấp nhất khi đảo chiều. Phép tính lấy riêng cực tiểu của mỗi chính sách, sau đó mới trừ.
- Chưa có kết luận xác nhận trong thư mục này. Bộ điều phối dùng 100 hạt mới và xử lý kiểm định nhiều giả thuyết. Không dùng 90 lượt phát triển như 90 quan sát độc lập.

### Vì sao có chênh lệch?

Ở cơ sở, phương án mới giữ thêm 14.488.582,38 nghìn đồng tại sản phẩm, trong đó 2.911.081,74 là dịch chuyển nội bộ. Vốn mới ròng còn 11.577.500,64. Lợi ích sử dụng vốn bình quân 132.774,41. Trừ lãi ưu đãi 66.043,51, phí liên hệ 486,97, phí dịch chuyển 10.474,27 và phí vốn dư 828,22, còn 54.941,43 sau khi làm tròn từ số gốc. Trong lãi ưu đãi có 55.828,34 trả cho người vốn đã tái tục. Phương án mới cũng có trung bình 13,07 đường lỗ trong 256 đường, cao hơn 12,37 của đối chứng. Cải thiện kỳ vọng không đảm bảo cải thiện mọi rủi ro.

Khi đảo chiều, vốn ròng nhân số ngày ở kỳ 12 tháng giảm từ 1.721,45 tỷ đồng-ngày ở đối chứng danh nghĩa xuống 1.349,02 tỷ đồng-ngày ở phương án mới. Đó là kỳ có biên thấp nhất. Giá trị sử dụng vốn nhờ đó có thể tăng dù tổng chi phí tăng. Ưu đãi đồng loạt chỉ dùng kỳ 6 tháng và chi ít hơn. So với đồng loạt, phương án mới thắng 16 hạt, thua 14, chênh lệch trung bình −1.027,20 với khoảng 95% từ −5.740,67 đến +3.686,27. Chưa thể khẳng định ưu thế của một trong hai.

| Tách từng thay đổi, so mới với danh nghĩa | Chỉ đổi đường biên | Chỉ tăng tương quan | Đổi cả hai |
|---|---:|---:|---:|
| Giảm đồng loạt | +742,38 | +4.147,61 | +1.629,83 |
| Đảo chiều | +14.801,08 | +4.147,61 | +14.690,30 |

Các cột đo **mức chênh** sau can thiệp mô phỏng trên quyết định giữ nguyên. Chẳng hạn hiệu lúc chỉ đổi biên đảo chiều cao hơn mức cơ sở 11.786,99. Tăng tương quan mà giữ nguyên biên cho mức tăng 1.133,52. Cả hai cùng đổi cho mức tăng 11.676,21. Có tương tác vì đường biên định giá phần vốn nằm dưới trần cầu.

| Phương án mới trừ biến thể lập lại chính sách | Cơ sở | Giảm đồng loạt | Đảo chiều |
|---|---:|---:|---:|
| Chỉ dùng đường danh nghĩa, giữ nhân tố chung | +1.030,55 | +361,05 | +11.862,26 |
| Bỏ nhân tố chung, giữ bốn đường | +316,37 | +319,37 | +655,38 |
| Bỏ trọng số đường xấu nhất | +1.176,03 | +659,72 | +9.389,51 |

Mức chênh khi bỏ nhân tố chung có khoảng 95% chứa 0 trong cả ba điều kiện, hòa 16 trên 30 hạt. Không đủ căn cứ quy phần lớn lợi thế cho mô hình tương quan. Trường hợp đường biên đảo chiều chịu ảnh hưởng lớn hơn từ việc xét cả bốn đường và bảo vệ điều kiện bất lợi.

### Những ca cần mở lại

- Hạt 4513 ở cơ sở. Mới đạt 19.507,99, danh nghĩa đạt 22.178,01. Chênh lệch thấp nhất −2.670,02.
- Hạt 4509 khi giảm đồng loạt. Mới đạt −14.762,67, danh nghĩa −12.406,43. Không can thiệp sẽ hơn cả hai.
- Hạt 4519 khi đảo chiều. Chênh lệch thấp nhất vẫn dương 5.810,48 nhưng giá trị mới là −15.392,81. Hạt 4522 ở cùng điều kiện, phương án mới lỗ 32.743,11 trong khi đồng loạt lỗ 3.203,36.

## Chất lượng và khả năng sử dụng

[Bộ kiểm riêng](validator.py) tự dựng xác suất, lịch, tiền, cận và thứ tự của các quy tắc đơn giản. Khoảng cách lớn nhất giữa cận từ giá đối ngẫu và mục tiêu lập kế hoạch là 629,75 nghìn đồng cho mô hình mới, 1.274,44 cho danh nghĩa. Kiểm cận đơn thuần từng bỏ lọt hai ca thay phương án và tính lại điểm. [Bộ kiểm nghiệm nguyên](proof.py) dùng cận để loại nhánh rồi đánh giá toàn bộ các lá còn lại, phát hiện được cả hai ca. Nó chỉ kiểm giá trị tối ưu trong mô hình lập kế hoạch hữu hạn với dung sai số thực, cho phép nhiều nghiệm cùng điểm. Xem [chứng minh và giới hạn](METHODS.md).

Với bản kiểm bổ sung, 90 bản ghi phát triển đều khớp. Ba tệp số liệu tái tạo trùng từng byte với trước khi sửa. Trung vị thời gian chạy và kiểm lần lượt 0,186 và 0,080 giây, cao nhất 0,306 và 0,107 giây. Số đo trên một máy cục bộ với một luồng cho mỗi thư viện số. Trước khi bổ sung kiểm nguyên, bộ nhớ làm việc cực đại của tiến trình thử nghiệm là 107,72 MiB. Không diễn giải cận của kế hoạch thành sai số của điểm tương lai.

Giới hạn chính là chưa có quan sát về hành vi rút trước hạn, tái tục một phần, cạnh tranh theo kênh, ảnh hưởng lãi suất lên chính xác suất tái tục và nguồn gốc tiền. Trước khi thử thực tế cần đối soát biểu lãi, quy ước ngày, quy trình đồng ý liên hệ và giá vốn tại thời điểm ra quyết định. Dừng nếu không truy được tiền dịch chuyển, phát sinh một lỗi quỹ hay không tách được nhóm giữ nguyên. Không suy ra mức lãi nên áp dụng từ thí nghiệm này.

### Tự luyện và chấm

1. Tính tay ví dụ trong giao thức, rồi thay người nhận bằng người vốn đã tái tục. 20 điểm cho đơn vị, số ngày và dòng tiền.
2. Giải bài ba nhóm bằng vét cạn. Chứng minh cận trong [METHODS.md](METHODS.md) và kiểm cả trường hợp sát quỹ. 30 điểm.
3. Chọn một hạt thua, tái lập quyết định, sửa một mức lãi rồi tính lại dấu vân tay. Chứng minh bộ kiểm vẫn phát hiện. 25 điểm.
4. Phân rã ảnh hưởng của đường cong và tương quan. Đề xuất một thiết kế thu thập dữ liệu có đối chứng, nói rõ khi nào giữ nguyên. 25 điểm. Dùng nhãn tương lai, tính trùng vốn hoặc vượt quỹ đều chưa đạt.

## Căn cứ và mức bằng chứng

Mức C. [FSI, Liquidity transfer pricing](https://www.bis.org/publications/fsi-paper-10-liquidity-transfer-pricing-guide-better-practice) gợi ý khớp giá trị nguồn vốn với kỳ hạn. [BCBS, SRP31.42–46 và 31.90](https://www.bis.org/committees/bcbs/basel-framework/standard/srp/31/inforce/2026-01-01/published/2024-07-16) gợi ý kiểm tra giả định hành vi và cả biến động song song lẫn thay đổi độ dốc. Các nguồn này không cung cấp tham số thực nghiệm ở đây.

Mức C về phương pháp. [Rahimian và Mehrotra](https://optimization-online.org/2024/07/distributionally-robust-optimization-with-decision-dependent-polyhedral-ambiguity/) trình bày tối ưu trên tập phân phối hữu hạn có thể phụ thuộc quyết định. Ở đây tập được cố định. [Kleywegt, Shapiro và Homem-de-Mello](https://www.im-uff.mat.br/puc-rio/disciplinas/2006.1/soe/arquivos/kleywegt-shapiro-homem-de-melo-siam-2001.pdf) phân tích tối ưu rời rạc ngẫu nhiên và xấp xỉ bằng mẫu. Bài này chấm trên đường mô phỏng nhưng lập kế hoạch bằng [cầu phương Gauss–Hermite](https://docs.scipy.org/doc/scipy-1.15.3/reference/generated/scipy.special.roots_hermitenorm.html). Mọi đường biên, xác suất, hệ số, chính sách và kết quả cụ thể thuộc mức D.
