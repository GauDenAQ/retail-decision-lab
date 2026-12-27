# Cách kiểm đường biên phân bổ P10

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

[Đọc kết quả](README.md) · [Giao thức](PROTOCOL.md) · [Công thức gốc](../../research/uplift/METHODS.md) · [Hợp đồng phần mềm](../../impact/README.md)

## Câu hỏi và trình tự

Một phương pháp giữ nguyên mô hình, chỉ thay quỹ thì chỉ tiêu nào phải tăng hoặc giữ nguyên? Có khi nào lịch có điểm dự báo thấp hơn lại tốt hơn khi chấm? Đây là phân tích mô tả trên các hạt phát triển 8801–8832. Không dùng thêm hạt xác nhận hay tìm cách chọn tham số mới.

Mỗi hạt là một danh mục 4.096 người trước lọc. Tổng cộng 42.504 lượt đủ điều kiện. Các mô hình học trên nhật ký lịch sử ngày −240 và chọn mức phạt bằng ngày −120 theo [giao thức P10](../../research/uplift/PROTOCOL.md). Một danh mục chỉ học một lần. Việc tăng quỹ **không** kéo theo học lại. Có thể cấp một hướng dẫn số giá 4.000 đồng hoặc cuộc hẹn giá 12.000 đồng cho mỗi người, hoặc bỏ qua. Chi phí phát sinh dù có giữ được khách hay không.

1. [Bộ điều khiển](assess.py) gọi `impact.examples.prepare(seed)` để nhận các hàng trước quyết định. [Bộ chọn](frontier.py) kiểm đủ mã, thứ tự, tập trường, xác suất và điểm đã làm tròn. Mọi hàng phải không có đáp ứng, xác suất ẩn hoặc biến ngẫu nhiên tương lai.
2. Lập toàn bộ ma trận hành động năm phương pháp, khóa ghi, đối chiếu [mô-đun JavaScript gốc](../../docs/impact/solver.js) tại 15 quỹ bằng [tiến trình Node](bridge.cjs) chỉ nhận đầu vào. Kiểm từ điển kết quả, quỹ, hạt, chuỗi hành động, số từng gói, dự báo đồng và tiền thực chi. Lưu SHA-256 của từng ma trận quyết định theo thứ tự quỹ tăng, rồi UID tăng, mỗi hành động một byte 0, 1 hoặc 2.
3. Chỉ sau đó gọi `impact.examples.outcomes(seed)` và kiểm thứ tự mã, xác suất, số ngẫu nhiên dùng chung và hai kịch bản biến đổi. Tự tính lợi ích cho từng hành động. Dùng ma trận chỉ báo hành động để cộng thành điểm từng lịch. Kiểm lại các dấu hành động sau chấm.
4. Đối chiếu quỹ gốc với đúng dòng của [nhật ký phát triển](../../research/uplift/development.jsonl), kể cả cận, chi, số gói, hành động và hai thước đo kết quả. Mở tiến trình Node thứ hai dùng điểm trước chốt và kết quả để kiểm 5 × 3 cặp kỳ vọng và giá trị một lượt mỗi danh mục. [Bộ thu thập](artifacts.py) kiểm danh mục theo thứ tự và chữ ký tệp nguồn trước, sau lượt chạy. Không nạp tệp kết quả xác nhận.
5. [Tổng hợp](summary.py) tính trung bình và số thắng theo cặp ở mỗi quỹ, giữ các ví dụ gần mức gốc nhất. Với bước tăng, khoảng cách tính từ mức quỹ đầu. Nếu hòa, ưu tiên hạt nhỏ rồi quỹ thấp. Các ký hiệu và quy tắc đã ghi trong [giao thức](PROTOCOL.md) trước khi quét.

## Tính tối ưu bằng hai cách

Quỹ B đồng tương đương số đơn vị b bằng phần nguyên của B/4.000. Quy ước giá trị 0 cho bài toán trần quỹ nếu không còn người hoặc quỹ bằng 0. Gọi d₁ = 1, d₂ = 3. Lợi ích ròng v(i,a) của khách i và hành động a là giá trị đóng góp nhân **hiệu** xác suất giữa a và không hỗ trợ, trừ phí của a. Khi lập lịch dùng dự báo T hoặc R, làm tròn từng số v đến đồng gần nhất, đúng nửa đồng lấy số chẵn. Khi tính cận hậu nghiệm dùng xác suất ẩn và giữ nguyên số thực. Cả hai bài toán đều chọn hành động nguyên.

**Cách 1.** Xét người cuối cùng được liên hệ theo UID tăng. F(b,i) là lợi ích tốt nhất trong i người đầu với trần b. Nếu không bỏ qua tất cả, có một người cuối j nhận hành động a. Khi đó mọi người khác nhận gói đều thuộc j−1 người đầu.

$$
F(b,i)=\max\left(0,\max_{1\le j\le i,\ a\in\{1,2\},\ d_a\le b}
       [F(b-d_a,j-1)+v(j,a)]\right).
$$

Mọi lịch khả thi có một trong các dạng vừa xét. Ngược lại, thêm a tại j vào một lịch hợp lệ của tiền tố j−1 không thể liên hệ trùng hoặc vượt quỹ. Hai chiều cho đẳng thức. Quét b tăng dần, tính cực đại tích lũy theo j. Chỉ giữ bốn hàng vì d lớn nhất là 3. Trước khi lấy cực đại, nếu hai gói cùng điểm thì giữ gói 1. Nếu hai phương án cùng điểm ở hai vị trí cuối khác nhau thì giữ vị trí cuối nhỏ hơn. Đây là ưu tiên bỏ qua người có UID lớn nhất còn khác, rồi ưu tiên gói 1. Khi tối ưu bằng 0, bỏ qua tất cả. Lưu mã người cuối và hành động để truy ngược đồng thời tất cả mức quỹ.

**Cách 2.** Định nghĩa G(i,s) chỉ tính phương án **chi đúng** s. Ban đầu G(0,0) = 0 và các chi phí khác không đạt được. Xét từng người và giữ ba nhánh từ lớp người trước.

$$
G(i,s)=\max\{G(i-1,s),\ G(i-1,s-1)+v(i,1),\ G(i-1,s-3)+v(i,2)\}.
$$

Xem chi phí âm hoặc chưa đạt là âm vô cùng. Nhánh gói 2 không được dùng kết quả vừa tính của gói 1. Với mọi b phải có F(b,n) bằng giá trị lớn nhất của G(n,s) trên s không vượt b. Hai phép tính đều cần O(nb) thời gian. Bảng truy vết cách 1 dùng O(nb) bộ nhớ, bộ kiểm giá trị cách 2 dùng O(b). Trường hợp n tối đa 4.096, giới hạn 1.536 đơn vị và mỗi lợi ích dương không quá 266.000 đồng, nên tổng tối ưu dự báo không vượt 408.576.000 đồng. JavaScript lưu được trong Int32. Python dùng int64 cho điểm dự báo và float64 khi tính riêng theo chi chính xác, các tổng nguyên ở cỡ này vẫn biểu diễn đúng.

## Chỉ tiêu nào không giảm?

**Giữ cách chấm cố định.** Tập lịch của b nằm trong tập lịch của b+1. Vì thế F(b+1,n) ≥ F(b,n). Lập luận áp dụng riêng cho tối ưu T theo T, tối ưu R theo R và cận biết xác suất trong cùng môi trường. Cách phá hòa không phụ thuộc b. Nếu lịch tối ưu đổi ở bước b sang b+1 thì lịch mới phải chi đúng b+1. Nếu nó chi ít hơn, nó đã có thể được chọn trước đó với cùng thứ tự ưu tiên. Vì vậy chi của T và R cũng không giảm.

**Đổi cách chấm.** Lịch do T chọn rồi chấm bằng R không phải nghiệm tối ưu của R. Trên 49.152 bước, điểm theo R của lịch T giảm 2.454 lần, còn điểm theo T của lịch R giảm 4.395 lần. Giữ nguyên cách chấm ẩn cơ sở cũng không buộc lịch tối ưu dự báo phải tốt lên theo thước đo ẩn này. Trong một lượt, thay xác suất p bằng chỉ báo số ngẫu nhiên u nhỏ hơn p. Chênh lệch thực hiện ở một người có thể lớn hơn kỳ vọng nhiều lần. Cận biết xác suất chỉ chặn **kỳ vọng**.

**Phản ví dụ hai người.** Cho lợi ích dự báo ròng của hai gói lần lượt là (5.000, 11.000) và (5.000, 0). Với quỹ 8.000, chọn hai gói rẻ được 10.000. Với quỹ 12.000, chọn một gói đắt được 11.000. Nếu giá trị ròng ẩn của gói đắt thứ nhất là −3.000 và hai gói rẻ vẫn được 5.000, kỳ vọng chấm giảm từ 10.000 xuống −3.000. [Ca kiểm](test_frontier.py) tính cả chuỗi điểm.

**Hai luật đơn giản.** Nguy cơ luôn thêm đúng một gói rẻ cho tới hết người. Nếu gói thêm có dự báo ròng âm thì điểm dự báo giảm. Với tỷ số, xét bước đầu tiên trong hàng đợi mà hai lịch ở quỹ liền nhau quyết định khác. Mọi quyết định trước đó trùng nên lịch quỹ lớn hơn có thêm đúng một đơn vị. Khác biệt chỉ có thể là lịch lớn nhận gói vừa đủ trả, trong khi lịch nhỏ thiếu một đơn vị. Lịch lớn đã hết tiền. Lịch nhỏ mua các gói còn lại với tỷ số không cao hơn và tổng chi nhỏ hơn giá gói vừa nhận. Vì chỉ xét lợi ích dương, tổng lợi ích **dự báo T** của phần còn lại phải nhỏ hơn lợi ích gói mới. Vậy điểm T của tỷ số không giảm theo quỹ. Điều đó không bảo đảm tối ưu hoặc sự ổn định của số liên hệ.

## Đọc tệp và xác minh

- [frontier.csv](frontier.csv) có một dòng mỗi giới hạn nguyên hữu hiệu. `budget_vnd` là trần. `upper_*` là cận trung bình theo môi trường. Tên bắt đầu bằng phương pháp chứa trung bình `cheap`, `assisted`, `contacts`, `spent`, `forecast`, `by_T`, `by_R`, các kỳ vọng `future`, `shock`, `null` và giá trị một lượt có đuôi `_draw`. `forecast` trùng `by_R` cho R và trùng `by_T` cho bốn lịch còn lại. `*_beats_*` đếm số danh mục tốt hơn trong cùng môi trường. `*_T_among_best` cho phép T đồng hạng nhất.
- [report.json](report.json) ghi `decreases` theo từng bước, số danh mục có bước giảm và `decreases_in_sample_means` sau khi lấy trung bình. `witnesses` ghi ví dụ có thật trong mô phỏng, gồm tối đa tám thay đổi đầu tiên dạng [mã, gói cũ, gói mới] tại mỗi bước minh họa. Không lưu xác suất ẩn làm đầu vào lựa chọn. `development` dùng dấu ma trận thay cho việc lưu lặp hàng trăm triệu mã hành động.
- [manifest.json](manifest.json) chứa các dấu tính sau chuẩn hóa CRLF thành LF. [first-export.json](first-export.json) lưu dấu lần xuất đầu. Sau lượt đó chỉ bổ sung cột thông báo `notice` vào CSV và cập nhật kiểm định dạng, không thay số liệu. [Phép kiểm riêng](test_evidence.py) loại cột này trong bộ nhớ rồi đòi từng byte CSV cũ và toàn bộ JSON hiện tại khớp chữ ký lần đầu. Không đổi giao thức, hàm chọn hoặc chấm. Đây là bằng chứng nội bộ, tự nó không xác nhận thời điểm hoặc chống sửa mọi tệp đồng thời.

## Biên bản chạy cục bộ

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Windows, Python 3.10.7, NumPy 2.2.6, Node 24.11.1. Tính số và giải tuần tự một luồng với các biến môi trường trong [README](README.md), `threadpool_limits` và Node `--single-threaded`. Không cần gói Node bên ngoài. Lệnh `--write` chỉ tạo gói kết quả khi chưa có tệp đích. Lệnh `--check` không ghi đè và từ chối phiên bản các nguồn đã ghim bị thay đổi.

| Hạng mục | Kết quả đã chạy |
|---|---|
| `python -B -m quality.impact_frontier --check` | Mã 0, 38,43 giây, trùng từng byte sau chuẩn hóa LF trên OpenBLAS Haswell |
| Lịch và điểm | 245.920 lịch, 2.400 lịch kiểm trực tiếp bằng Node, 480 cặp điểm JavaScript ở quỹ gốc |
| `python -B -m pytest -p no:cacheprovider -q quality/impact_frontier` | 27/27 đạt, mã 0 |
| [Bài nhỏ và liệt kê](test_frontier.py) | Vét cạn 81 bảng hai người với mỗi điểm nhận −1, 0, 1, kiểm tính không giảm của dự báo tỷ số trên 729 bảng ba người, thêm trường hợp hòa, rỗng, biên và kiểm số không hợp lệ |
| [Chấm và từ chối](test_assess.py) | Sai hạt, lẫn nhãn trước chốt, sai giá trị sau chốt, thay hành động, sai tiền, đổi tệp kết quả và lỗi cận |

Đổi riêng biến `OPENBLAS_CORETYPE` thành `Nehalem` để thử ảnh hưởng của thứ tự phép tính trên cùng máy Windows. Lệnh kiểm vẫn đạt và báo `exact_lf=false`. Các dấu quyết định và đại lượng rời rạc khớp. Hậu kiểm trực tiếp thấy 157 ô số thực trong JSON lệch tối đa 7,46 × 10⁻⁹ đồng và 821 ô CSV lệch tối đa khoảng 1,003 × 10⁻⁶ đồng sau khi định dạng sáu chữ số thập phân. Cận tuyệt đối đã đặt trước là 10⁻⁵ đồng. Dữ liệu gốc vẫn giữ nguyên. Đây là phép thử độ nhạy số học trên một hệ điều hành.

[Biểu đồ](frontier.png) có [mã vẽ PowerShell](diagram.ps1) riêng. Chạy lệnh dưới từ gốc bằng PowerShell 7.7 trên Windows có Segoe UI và System.Drawing. Mã kiểm dấu bảng đầu vào rồi vẽ lại trong bộ nhớ và so hai dấu PNG đã quan sát. Hệ thống vẽ có hai dạng làm mịn chữ chỉ khác 12 điểm ảnh ở dòng tiêu đề trên cùng. Bản lưu bắt đầu bằng `4ED3DEA4`, lần vẽ lại bắt đầu bằng `CEA0DD93`. Đã xem ảnh lưu ở kích thước 1.480 × 930. Cơ chế vẽ khác có thể cho ảnh khác và bị từ chối. Lệnh Python kiểm bảng số tách biệt khỏi phép kiểm ảnh Windows.

```powershell
./quality/impact_frontier/diagram.ps1 -Check
```

**Giới hạn.** Một nhóm trong cùng dự án tự phản biện. Dùng chung dữ liệu sinh, dự báo và đầu ra xác suất với phần mềm nên có thể bỏ sót lỗi ở nguồn. Bước giải và chấm lại được viết riêng, hai phép giải cùng dựa trên quy hoạch động nên cũng so thêm với vét cạn. JavaScript được kiểm trực tiếp tại 15 mức trên mỗi hạt, không gọi JavaScript ở mọi quỹ. Đây là kiểm bộ giải và chỉ tiêu. Các kiểm thao tác giao diện có [biên bản riêng](../impact/CLIENT.md). Không quy kết hiệu quả tại ngân hàng.
