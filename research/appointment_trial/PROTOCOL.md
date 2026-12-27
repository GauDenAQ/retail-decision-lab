# Đăng ký trước P07 · Giữ hẹn sau khi có người xin nghỉ giữa ca · Bản 2

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

## Câu hỏi và tiền sử

Liệu chọn một trong bốn lịch theo hai giả thuyết thời lượng có tăng điểm sau khi quy đổi bất lợi cho khách đã hẹn mà không làm tăng số hẹn bị ảnh hưởng trung bình mỗi ca? So với lịch danh nghĩa `reference`. Đợt này chỉ kiểm tra trên thế giới tổng hợp hiện có. Không đo tác động nhân quả trên khách hàng, không nhận dữ liệu thực và không đưa ra chính sách nghiệp vụ.

Trên 30 hạt cũ 19701–19730, nhóm đã thấy điểm tốt hơn của một số lịch có thể đi kèm nhiều hẹn lỡ hơn. [Phân tích thăm dò](../../quality/appointment_cost/PROTOCOL.md) đã thử nhiều trọng số, ngưỡng và quy tắc trên sổ này. Vì thế việc lấy R với ngưỡng 30 phút và trọng số 14.000 làm chính là giả thuyết sau phát triển, cần kiểm riêng trên mẫu mới. Không gộp hạt cũ, ca kiểm tay hoặc lượt đo tải vào kết luận.

## Vì sao đăng ký lại

Tham chiếu [#31](https://github.com/GauDenAQ/retail-decision-lab/issues/31) và [a40b38e](https://github.com/GauDenAQ/retail-decision-lab/commit/a40b38e). Đợt trước dừng trong pha lập lịch sau 330 lịch, khi bộ kiểm ghi nhận trạng thái lỗi. Chưa chốt đủ dấu B, chưa chuyển sang chấm. Không dùng kết quả từng phần hay nối tiếp lô đó. Chưa xác định nguyên nhân cụ thể từ chẩn đoán của phiên bản đầu.

Ca phát triển riêng 220950 tái hiện một cơ chế có thể gây dừng. SciPy 1.15.3 đưa về mã 4 với thông báo giới hạn của HiGHS trong một vùng, kèm nghiệm. Bản cũ bỏ phương án vùng đó và đánh dấu lỗi. Bản 2 chỉ cho phép một ngoại lệ hẹp đã ghi dưới đây. Phương án vùng được giữ lại sau kiểm có thể đổi lịch tham chiếu và các lựa chọn tiếp theo. Vì thế cần đăng ký lại rồi dùng lô mới, giữ nguyên giao thức cũ trong lịch sử kho.

## Thứ tự khóa và phạm vi

1. Trước khi sinh hạt, công bố phiên bản và dấu C của mã, giao thức này, lược đồ, cấu hình nguồn và phụ thuộc đã liệt kê trong `registry.sources`. SHA-256 dùng đường dẫn tương đối, nội dung văn bản chuẩn LF. Trước khi chạy, kiểm đúng C, phiên bản thư viện khóa và một luồng số học. Một tiến trình, từng ca nối tiếp.
2. Sau khi khóa C bản 2, Leader sinh và chốt một lần danh sách đúng 1.024 hạt nguyên khác nhau, lấy ngẫu nhiên đều không hoàn lại trong [1.000.000, 2³¹−1] sau khi loại **toàn bộ 1.024 hạt của lô đã dừng**, kể cả hạt chưa chạy, cùng mọi hạt P07 đã biết trước. Miền này loại cả 19701–19730 và 220950. Leader ghi nhận riêng cách lấy ngẫu nhiên, thời điểm sinh và kiểm giao hai danh sách bằng rỗng. Bộ chạy không truy cập kế hoạch cũ. Lưu SHA-256 H của byte tệp kế hoạch UTF-8 và công bố H trước khi chạy lô. Không sắp lại, không thay hạt xấu, không dừng sớm theo kết quả. Đơn vị là một ca, xem các hạt là gần độc lập dưới bộ sinh này. Lấy không hoàn lại từ miền lớn tạo phụ thuộc hữu hạn rất nhỏ.
3. Chỉ chạy cỡ small có 144 hồ sơ và 12 chuyên viên thuộc 4 vùng, mốc 125 trong ca 360 phút, kịch bản absence. Mỗi vùng có đúng một chuyên viên đa kỹ năng xin nghỉ sau việc đang làm. Giữ nguyên [giao thức xếp ca](../shift_assignment/PROTOCOL.md). Cùng vùng, đủ kỹ năng, khóa từng việc đã bắt đầu, không biết trước giờ xong việc dở, không vượt trần giờ. Các việc được xem là đã sẵn sàng, kể cả khi giờ hẹn còn ở tương lai.
4. Chỉ truyền `problem` vào [solver.decide](solver.py) đúng một lần cho mỗi ca được lưu. P07 cũ có 2 giây cho bộ giải. Bản danh nghĩa có 2 giây riêng tính cho LP/MIP, tối đa 160 nút mỗi vùng. Vẫn giữ phương án khả thi khi hết giờ hoặc nút và ghi riêng số ca đó. Giữ đúng cách phá hòa của mã đã khóa. Tìm kiếm ứng viên tối đa bốn lượt mỗi vùng, mỗi lượt 2.000 sửa đổi. Không đổi thời hạn, thuật toán hoặc dữ liệu sau khi xem kết quả.
5. Chỉ tách `routes` của bốn lịch làm đầu vào cho `choice.decide(problem, routes, delay=h, fee=c, rule="R")`. Không dùng hạt, nhãn tình huống, thời lượng ẩn, cận, nhật ký giải hay điểm thực hiện để chọn. Gọi cho từng cấu hình định trước khi chưa chấm. Phần tạo đề phải rút thời lượng để dựng tiền sử, nhưng tách riêng, không chuyển chúng cho bộ chọn. Đóng toàn bộ lô trước khi chấm bất kỳ lịch nào. Lưu và công bố dấu B của các lựa chọn theo [định dạng](README.md). Điểm, thời gian đo và RAM không nằm trong B.
6. Chỉ sau khi công bố B, dựng lại cùng thế giới, đối chiếu đầu vào, chấm bốn lịch bằng cùng đường thực hiện và gọi `api.audit` độc lập với bộ giải. Trong pha này không gọi lại hàm xếp lịch hoặc hàm ra quyết định. Phép kiểm phải khôi phục đúng mức cải thiện và tập hòa đã chốt từ các xác suất của lịch cố định. Không dùng lựa chọn khác dù lịch đã chốt cho kết quả xấu.

## Cách xử lý trạng thái của bộ giải danh nghĩa

Giữ nguyên bảng biến và ràng buộc của [nominal._matrix](../shift_assignment/nominal.py), chứng thư `certificate`, lớp `Board`, bước sàng và tìm lịch. Vẫn dành tối đa một phần tư ngân sách danh nghĩa cho LP, sau đó chia thời gian còn lại cho số vùng còn lại theo thứ tự tăng dần. Mỗi MIP dùng một luồng, bật tiền xử lý và đặt sai số tương đối mục tiêu bằng 0. Kiểm nghiệm nguyên sau các lần gọi thay vì kéo dài thời hạn cho HiGHS. Thời gian quyết định đo cả phần kiểm. Không tăng số nút, không thử lại.

- Mã 0 thành `finished` khi đúng thông báo thành công và có nghiệm nếu là MIP. Mã 1 đi với thông báo thời gian hoặc lượt lặp thành `limit`. Nếu mã 1 không có nghiệm, dùng các phương án có sẵn. Vùng không có biến ghi `empty`. Vùng có biến nhưng thời gian còn lại đã hết trước khi gọi ghi `skipped`, tính vào giới hạn chung.
- Riêng **MIP theo vùng**, yêu cầu đồng thời SciPy 1.15.3, mã nguyên 4, thông báo **đúng từng ký tự** như dòng dưới, số nút nguyên bằng 160 và một nghiệm qua đủ phép kiểm sau. Chỉ khi đó mới ghi `limit`. Không áp dụng ngoại lệ cho LP hoặc P07 gốc.

~~~text
The HiGHS status code was not recognized. (HiGHS Status 16: Solution limit reached)
~~~

Mọi nghiệm MIP trả về phải có đúng số cột, từng biến hữu hạn và cách tập {0,1} tối đa 10⁻⁶. Làm tròn trước khi cộng hệ số bằng số nguyên. Kiểm mọi dòng của A x ≤ b, gồm một lượt mỗi việc, tổng phút mỗi người và từng tiền tố hạn với biến hoàn tất sớm. Dựng lại tuyến theo thứ tự việc sớm trước, hạn tăng dần rồi chỉ số. Gọi `Board.check` trên từng vùng, tổ hợp các đề xuất MIP và lịch chọn cuối. Kiểm cả vùng có phương án bị loại. Chọn nguồn cho từng vùng theo điểm danh nghĩa lớn nhất, hòa lấy theo thứ tự `baseline, p07, empty, mip`. Không suy ra tối ưu từ mã trả về. Cận riêng được kiểm bằng chứng thư số nguyên. Các lỗi khác dừng lô.

Cam kết B bao gồm [phiếu bộ giải](README.md) và các lựa chọn của mỗi ca. Khi kiểm sổ, dựng lại cột và cấu hình theo vùng, phân loại lại từ số liệu lưu, so nguồn thắng, lịch tham chiếu, tổng số nút và chứng thư. Việc khớp phép cộng và dấu B không tự chứng minh lịch sử chạy phần mềm hoặc thời điểm công bố.

## Đối chứng, điểm và hậu quả của lỡ hẹn

Mỗi lịch j có điểm toàn ca S bằng tổng giá trị hoàn tất trừ bốn khoản trong sổ gốc. Trễ **hạn hoàn tất** mất phần nguyên của 40% giá trị. Tiếp quản khác chủ quan hệ khi có chủ và thực sự phục vụ tốn 18.000 đồng. Thay người hẹn hoặc hủy mất 6.000 đồng một lần. Mỗi việc tồn tốn 8.000 đồng. Giữ các khoản này ngay cả khi dùng trọng số bổ sung.

Tập hẹn cố định gồm hồ sơ có lịch hẹn từ đầu và chưa bắt đầu lúc chốt. Một hồ sơ trong tập đóng góp một đơn vị vào Nₕ nếu không phục vụ trong ca, hoặc đã phục vụ nhưng **bắt đầu sau** giờ hẹn gốc cộng h. Bắt đầu đúng ngưỡng không tính. Không nhập nhằng hai loại hạn. Đặt Uₕ,꜀ = S − cNₕ, đơn vị đồng mô phỏng mỗi ca. Số c là trọng số giả định cho bất lợi **bổ sung** do lỡ hẹn, có thể trùng một phần chi phí đã ghi, không phải phí thu, tiền bồi thường quan sát hay lợi nhuận thực.

Hai luật dự báo dùng cùng biên −5, 0, +5 phút với xác suất 1/5, 3/5, 1/5. I độc lập theo việc. C dùng chung một nhiễu cho mọi việc chưa bắt đầu trong cùng vùng. Cùng điều kiện đã biết về việc dở. Luật **thực hiện** trong mẫu này luôn là I. Giữ C như kịch bản nhạy cảm khi lựa chọn. Kết quả này không xác nhận chất lượng thực hiện dưới C.

Quy tắc R lấy lịch có giá trị lớn nhất của min theo m thuộc {I,C} của Eₘ[Uₕ,꜀(j) − Uₕ,꜀(reference) | quan sát]. Tính bằng phân số chính xác. Khi hòa giữ thứ tự `reference`, `candidate`, `p07`, `baseline`. Hòa luật lấy I trước C. Vì có thể giữ đối chứng, mức tăng kỳ vọng thấp nhất theo hai giả thuyết phải không âm. Điều này không bảo đảm thắng từng ca hoặc bảo đảm Nₕ không tăng. `reference` là lịch danh nghĩa có tiền tố hạn và dự phòng phương án khả thi. Cận danh nghĩa chỉ cho phần chưa nhận, không xác nhận tối ưu kỳ vọng hoặc cả ca.

Cặp chính R30 lấy h = 30 và c = 14.000. Mọi hàng so cùng `reference` theo đúng h, c của hàng đó. Ba cặp mô tả gồm lịch `candidate` cũ với 30 và 14.000, R0 chọn lại theo **quy tắc định trước** ở 30 và 0, R60 ở 60 và 14.000. Không dùng ba cặp này để kết luận hai điều kiện chính hay chọn phương án sau chấm.

## Hai điều kiện chính bắt buộc

Với ca i, đặt Xᵢ = U(R30) − U(reference) và Yᵢ = N₃₀(R30) − N₃₀(reference). Dùng hiệu từng cặp trên cùng ca, bao gồm cả ca chọn giữ nguyên và mọi trường hợp bằng điểm. Chênh trung bình của số hẹn là theo ca, không phải tỷ lệ gộp trên mọi khách.

Với dãy Z, gọi z̄ là trung bình và s là độ lệch chuẩn mẫu với mẫu số n−1. Cố định n = 1.024 và t = 1,6463444953385555 theo `scipy.stats.t.ppf(.95,1023)` của SciPy 1.15.3. Tính hai cận t một phía 95% theo ca.

- Điều kiện lợi ích yêu cầu Lₓ = x̄ − t sₓ/√n **lớn hơn 0**.
- Điều kiện giữ hẹn yêu cầu Uᵧ = ȳ + t sᵧ/√n **không lớn hơn 0**.

Chỉ ghi nhận có triển vọng khi **cả hai** điều kiện đồng thời thỏa và toàn bộ sổ được kiểm đủ. Không làm tròn trước khi so. Để tránh sai số sát 0, so tổng có dấu và bình phương bằng số nguyên với t coi là phân số thập phân đã ghi. Nếu độ lệch chuẩn bằng 0 thì công thức cho cận bằng trung bình. Đánh dấu riêng trường hợp suy biến vì không thể diễn giải độ bao phủ t thông thường ở đó.

Yêu cầu đồng thời là cách ra quyết định theo giao hai điều kiện. Không tuyên bố hai khoảng có độ bao phủ đồng thời 95%. Khi một điều kiện không đúng thì để kết luận có triển vọng vẫn phải vượt điều kiện đó. Bảo đảm sai lầm dựa trên từng cận riêng chỉ có tính xấp xỉ, do hiệu theo ca rời rạc, có khối xác suất tại 0, có thể lệch hoặc chịu ngoại lệ. Không suy ra bình quân từng khách hay tổng doanh thu. Nếu một điều kiện không đạt, kết luận chưa đủ căn cứ theo tiêu chí đã đăng ký.

## Công bố và trường hợp dừng

Báo đủ bốn cặp, số ca được chọn mỗi lịch, số hòa lúc lựa chọn, trung bình, độ lệch chuẩn mẫu, cực trị cùng hạt xuất hiện đầu tiên, thắng/hòa/thua. Điểm lớn là tốt, số hẹn lỡ nhỏ là tốt. Đếm cả trường hợp điểm sau quy đổi tăng nhưng nhiều hẹn bất lợi hơn và trường hợp điểm S tăng nhưng nhiều hẹn bất lợi hơn. Báo hủy riêng, trễ riêng, tỷ lệ gộp và trung bình tỷ lệ ở ca có hẹn. Trường hợp mẫu hẹn rỗng giữ nguyên hiệu theo ca, tỷ lệ riêng để trống. Báo thời gian, CPU, đỉnh RAM và tổng số ca bộ giải dừng ở giới hạn.

Không in hay tổng hợp điểm giữa lô. Không sửa một quyết định đã lưu, không lấy lại hạt khác. Khi gián đoạn giữ đóng góp đã ghi nguyên vẹn, nối đúng tiền tố và pha bằng cùng H, C và B nếu đang chấm. Giao dịch chưa lưu bền vững không tạo bản ghi, được chạy lại đúng hạt trước khi chuyển pha. Sai nguồn, thiếu ca, đứt thứ tự, đổi dấu, phiếu lỗi thư viện, vi phạm kiểm toán hoặc sai thống kê thì dừng, giữ nguyên trạng thái và báo lỗi. Không tự bỏ ca hoặc thay giao thức. Nếu lô hỏng không khôi phục được, phải lưu sự cố, không kết luận và đăng ký riêng trước đợt sau. Rà lỗi bằng hạt phát triển riêng. Tuyệt đối không thử trên hạt xác nhận trước mốc công bố nguồn và kế hoạch của Leader.
