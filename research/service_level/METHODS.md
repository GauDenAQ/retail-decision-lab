# P13 · Mô hình và phép kiểm

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

[Giao thức chốt trước](PROTOCOL.md) · [Bảng kết quả](README.md) · [Phạm vi đọc sáu nguồn](sources.csv)

## 1. Chọn đại lượng cần bảo vệ

Một kỳ có 180 máy, 14 ngày. Đơn vị luồng là bó, tồn tích lũy đo theo bó-ngày, giá tính theo nghìn đồng. P13 dùng quy đổi giả định 5.000 nghìn đồng mỗi bó để đo quy mô tiền. Giá trị đó không dùng làm chi phí một bó thiếu và không xuất hiện trong hàm mục tiêu. Bài [Tạp chí Ngân hàng về tiếp quỹ](https://tapchinganhang.gov.vn/tu-dong-hoa-va-toi-uu-logistics-trong-quy-trinh-tiep-quy-atm-9441.html) nêu đồng thời chất lượng phục vụ và chi phí. Bài toán này chỉ mô phỏng việc chọn ngày và lượng bổ sung. Không dùng tuyến, địa chỉ hay lịch vận hành.

**Tỷ lệ theo bó.** Nếu kỳ có 1.000 bó yêu cầu và 985 bó được phục vụ ngay, F = 98,5%. Cách đặt mẫu số dựa theo khái niệm đáp ứng tức thì trong [nghiên cứu tồn kho có nhu cầu bị mất, Eindhoven](https://research.tue.nl/en/publications/determination-of-safety-stocks-in-a-lost-sales-inventory-system-w/). Nhu cầu không phục vụ được trong ngày mất luôn. Không coi người yêu cầu sẽ quay lại hay chuyển máy. Chỉ đo tỷ lệ theo số bó, không đếm số khách hay giao dịch.

**Tỷ lệ theo kỳ.** Lấy F riêng cho mỗi kỳ 14 ngày, rồi hỏi bao nhiêu kỳ đạt 98%. Ví dụ hai kỳ có F bằng 96% và 100%, trung bình đúng 98% nhưng mới một kỳ đạt. Bài của [Tan và cộng sự về thời hạn đánh giá hữu hạn](https://www.ceibs.edu/sites/portal.prod1.dpmgr.ceibs.edu/files/2017%20POMS%20Fill%20Rate.pdf) là lý do xem phân phối F thay vì chỉ nhìn kỳ vọng dài hạn. Mô phỏng này dùng ngày chốt riêng và không sao chép mô hình thời gian chờ của bài đó.

**Rủi ro từng máy.** Tính Fᵢ trên cả kỳ theo từng máy có phát sinh cầu. Lấy trung bình không trọng số của nhóm ⌈n/10⌉ máy có Fᵢ thấp nhất. Đếm số máy có Fᵢ < 90% và số máy thiếu thật ít nhất ba ngày. Báo biến cố mạng đạt nhưng trên 10% số máy có cầu nằm dưới 90%. Ví dụ hai máy nhận yêu cầu 98 và 2 bó. Máy thứ nhất phục vụ hết, máy thứ hai không phục vụ bó nào. Mạng vừa đạt 98% trong lúc một nửa số máy có tỷ lệ 0%. Mỗi hạt đánh giá là một cụm, không ghép máy cùng chỉ số ở hạt khác như một thiết bị duy nhất.

## 2. Thông tin và thời điểm quyết định

[Bộ sinh chung](../../src/retail_lab/world.py) phục vụ việc chia luồng ngẫu nhiên. [Mô hình P13](../../projects/P13/model.py) tạo sức chứa 15–39, tồn đầu từ 0 đến sức chứa và lịch sử ngày −42 tới −1. Dữ liệu trễ hoặc không có ghi −1. Giai đoạn lịch sử có thiếu quan sát nhưng chưa có hiện tượng cầu bị che do cạn máy. Trong kỳ chấm mới bắt đầu giới hạn lượng rút theo tồn. Lượng cầu do [môi trường 2.1](../../pilots/refill/engine.py) sinh từ trung bình 42 ngày và 7 ngày quan sát gần nhất với trọng số 75% và 25%, nhân mùa vụ, cú sốc chung ngày và riêng máy lognormal kỳ vọng 1, rồi rút Poisson theo kịch bản. Độ lệch chuẩn trên thang log là 0,19 và 0,14. Cùng hạt luôn giữ cùng lịch sử và hai loại cú sốc.

| Mốc đầu ngày | Dữ liệu mới được phép dùng | Ngày bị khóa sau quyết định |
|---:|---|---|
| 0 | Hồ sơ, lịch sử đã che, tồn đầu | 0–3 |
| 4 | Bó sẵn có và đã phục vụ ngày 0–3 | 4–6 |
| 7 | Bó sẵn có và đã phục vụ ngày 4–6 | 7–9 |
| 10 | Bó sẵn có và đã phục vụ ngày 7–9 | 10–13 |

Cùng lịch đầu `reference` cho mọi phương án thích nghi. Còn giữ đủ phần kế hoạch chưa thực hiện và quỹ còn lại. Trả 100 nghìn cho mỗi mốc sửa cả mạng, kể cả quyết định giữ nguyên. Không cho thêm cơ hội sửa riêng. `shift` với `reversal` có cùng quan sát qua ngày 6 nên cả các quyết định khóa đến ngày 9 phải giống nhau. Trong tính theo lô chỉ tái sử dụng kết quả cho cùng hạt, cùng phương pháp, cùng mốc, cùng quỹ, cùng cửa sổ vật lý và cùng lịch dự kiến. Kiểm thử đối chiếu với chạy đơn, không dùng bộ nhớ đệm qua hạt.

Với tồn I và đích hẹn y, nạp thêm q = max(0,y − I), có A = I + q. Khi cầu D, phục vụ S = min(A,D) và chuyển I′ = A − S. Hộp thông tin cho chính sách chỉ chứa A,S. Lượng D − S chỉ xuất hiện ở bộ chấm. Thí nghiệm khóa các mốc theo chỉ số ngày 0–13. Ngày thiếu thật khi D > A, ngày vừa cạn khi S = A. Không suy ra thiếu từ chỉ báo cạn.

### Cầu bị che do hết tồn

[Huh và Rusmevichientong](https://faculty.marshall.usc.edu/Paat-Rusmevichientong/psfiles/data-lost-sales.pdf#page=1) đặt bài toán học nhu cầu khi chỉ quan sát lượng bán và thiếu không ghi nhận được. [Ước lượng của phiên 2.1](../../pilots/refill/policy.py) được giữ nguyên. Với dự báo μ > 0 và X theo Poisson(rμ), đóng góp vào hợp lý là

- S < A cho xác suất X = S.
- S = A > 0 cho xác suất X ≥ A. Bao gồm khả năng vừa đủ.
- A = 0 cho xác suất 1 với mọi r. Ô đó không cho biết cầu cao hay thấp.

Giữ r từ 0,2 đến 2 và trừ h(r − log r − 1) vào log hợp lý, h là nửa lượng dự báo trung bình ngày toàn mạng ở cửa sổ vừa đóng. Chia đôi để tìm điểm dừng hoặc lấy biên. Nếu mọi ô có A = 0, r = 1 do điều chuẩn. Chính sách đơn giản dùng tỷ số (h + ΣS)/(h + Σμ) có chặn, có thể hạ dự báo khi máy cạn. Mô hình Poisson theo cửa sổ là xấp xỉ vì có cú sốc chung ngày và riêng máy.


## 3. Cách tăng bảo vệ phục vụ

Dự báo lịch sử [RDL-23](../../studies/inventory/forecast.py) dùng mùa vụ gộp 14 ngày, tuần cuối trọng số hai, ba cửa sổ kiểm định lịch sử và 128 đường giả định. Gọi P là một đường dự báo, μ là trung bình, r là hệ số đã ước lượng. Mỗi ô của đường điều chỉnh dùng

```text
x = ⌊ max(0, rμ + √r (P − μ)) + 0,5 ⌋.
```

Với `reserve`, thay r bằng max(r,0,75), kể cả khi lịch sử vừa giảm mạnh. Bộ chấm không dùng các đường dự báo này để rút cầu thật. Dùng 128 đường để tìm lịch. Không đếm đó là thêm 128 kỳ để tính độ tin cậy.

Chi phí chính đo nghìn đồng cả mạng. V là số lượt, H bó-ngày tồn cuối, U bó cầu thiếu, G bó hụt sàn cuối, J số lần sửa. Báo bốn phép tính có thể kiểm từ cột gốc.

| Đại lượng | Biểu thức |
|---|---|
| Chi trực tiếp | 25V + H + 100J |
| C chi phí chính | 25V + H + 100J + 12U |
| Có thêm phạt tồn cuối | C + 12G |
| Điểm 2.1 giữ nguyên | −(25V + H + 12U + 12G) |

Khi lập lịch, tạm định giá L cho một bó thiếu cầu, với L = 30 hoặc 72 thay cho 12. **Không nhân giá phạt cuối kỳ lên theo L**. L là trọng số khuyến khích bảo vệ cầu, không phải hệ số đối ngẫu tối ưu của ràng buộc xác suất. Chỉ báo cáo kết quả theo giá chấm chung đã chốt. Dù bỏ phạt cuối khỏi C, các thuật toán này vẫn giữ mục tiêu cuối trong lúc lập lịch. Phân tích độ nhạy sau chấm giữ nguyên lịch.

### Từ từng đoạn đến lịch mạng

[planner.py](planner.py) dùng cùng cách xây tập lịch như [RDL-23](../../studies/inventory/policy.py) và tách hai khoản phạt. Tạm giả sử đầu đoạn đặt lại đúng y bó. Gọi D là tổng nhu cầu trên đoạn không có chuyến khác, B = (y − D)⁺ là tồn cuối, T là sàn cuối kỳ. Thiếu thực bằng (D − y)⁺. Nếu đoạn kết thúc kỳ, hụt sàn là

```text
G = [T − (y − D)⁺]⁺ = (D + T − y)⁺ − (D − y)⁺.
```

Thử D ≥ y được G = T. Khi D < y, số hạng trừ bằng 0 và phần còn lại đúng bằng hụt tồn. Do đó chi phí phần này là L(D − y)⁺ + 12G. Nếu D = 0, y = 0, T = 3 thì phạt luôn bằng 36, kể cả L = 72. Cộng dồn tồn cuối mỗi ngày trên đoạn và phí ghé. Chọn y từ 1 tới sức chứa làm tổng chi phí 128 đường thấp nhất. Đoạn đầu không ghé xuất phát đúng tồn ban đầu.

Với mỗi số chuyến, ý tưởng quy hoạch động là thử ngày ghé đầu, sau đó thử điểm kết thúc đoạn. Sau khi ấn định đoạn, đuôi chỉ phụ thuộc mốc và số lượt còn lại trong mô hình đặt lại. Duyệt từ đuôi cho ra một đề xuất mỗi số chuyến mỗi máy. Đánh giá **lại** mọi đề xuất theo tồn thực I′ = max(0,max(I,y) − D trong ngày) trên từng đường, không rút bớt nếu tồn cao. Đưa thêm lịch đang có vào đúng số chuyến của nó. Gọi Cᵢₖ là chi phí rẻ nhất còn lại ở máy i với k chuyến. Trạng thái cho tổng đúng b chuyến là

```text
A(0,0) = 0, A(0,b>0) = +∞.
A(i,b) = min theo 0 ≤ k ≤ b của A(i−1,b−k) + Cᵢₖ.
Kết quả = min theo b từ 0 đến quỹ còn lại của A(n,b).
```

Thay một lịch con kém hơn cùng số chuyến bởi lịch tốt hơn bảo toàn mọi ràng buộc còn lại. Quy nạp chứng minh tối ưu trong tập đề xuất. Phần lịch cũ luôn khả thi, nên tổng mục tiêu dự báo mới không cao hơn giữ nguyên trên chính các đường và trọng số đang xét. Phép đặt lại có thể bỏ qua một lịch tốt hơn, và không bảo đảm ưu thế ngoài mẫu hay đủ mức phục vụ. Trạng thái `FEASIBLE` chỉ mô tả lịch hợp lệ.

Gọi n số máy, H số ngày còn, M số đường, c sức chứa lớn nhất, B quỹ còn, K ≤ H số lượt tối đa mỗi máy. Giá đoạn dùng bảng tần số tiền tố cho mỗi điểm kết thúc nên chi phí thời gian cỡ O(nH²(M+c)). Tạo đề xuất O(nKH²), chấm lại O(nKHM), phân quỹ O(nKB). Bộ nhớ chính O(n(H²+KH+KM+HM+B+c)). Đây là đánh giá bậc tăng, không phải cam kết độ trễ cho cấu hình khác.

## 4. Cận khi biết trước và hai nguyên nhân hụt

[bound.py](bound.py) chỉ dùng sau khi khóa kế hoạch, không chuyển số liệu cho người chọn lịch. Với mục đích tối đa hóa số bó phục vụ, bỏ chi phí và sàn cuối kỳ. Nạp đầy ở mỗi lần ghé không thể làm giảm khả năng phục vụ vì tồn dư không cản trở nạp và không có giới hạn tổng số bó nạp. Với ngày ghé cố định, ngay trước mỗi lần ghé, mức mới luôn là sức chứa. Tổng hụt ở một đoạn độc lập là (tổng cầu trên đoạn − mức đầu đoạn)⁺.

Xét một máy. D(t,u) là tổng cầu ngày t tới u−1. Với k chuyến trong u ngày đầu, đặt B(0,u) = (D(0,u) − I₀)⁺. Với k > 0, thử lần ghé cuối ở t từ k−1 tới u−1 và lấy nhỏ nhất của B(k−1,t) + (D(t,u) − sức chứa)⁺. Phân bổ quỹ toàn mạng bằng quy hoạch động theo số chuyến. Tính hai cận, một cận cho phép lập lại toàn kỳ, cận kia giữ bốn ngày mở đầu của lịch chung rồi mới cho biết trước 10 ngày còn lại. [review.py](review.py) kiểm bằng cách khác, duyệt ngày ngược với trạng thái tồn từng mức và số lượt còn, thử ghé đầy hoặc bỏ qua.

Nếu ngay cận biết trước cũng dưới mức cần, kỳ đó không thể đạt với nguồn lực xét trong cận. Khi cận đủ, chỉ biết có một lịch với đầy đủ thông tin có thể làm được. Một chính sách chưa biết cầu tương lai có thể vẫn không đạt. Không dùng cận làm đối chứng triển khai.


## 5. Tại sao lấy giá trị thứ năm từ dưới lên?

Chốt xác suất kỳ đạt yêu cầu là 90%, tổng rủi ro kết luận sai 5% cho chín lịch × ba tình huống. Coi các hạt riêng là các quan sát độc lập cùng phân phối trong từng tình huống. Việc rút 150 hạt không hoàn lại từ hơn hai nghìn tỷ khả năng khiến mô hình độc lập là xấp xỉ. Các lịch trong một hạt phụ thuộc nhau. Phép chặn hợp không đòi độc lập giữa 27 kết luận.

**Kiểm tại b cố định.** Mỗi kỳ là một phép thử đạt F ≥ b. Đếm m kỳ hụt. Ở biên xác suất hụt bằng 0,10, đuôi nhị thức của 150 kỳ là

```text
P(m ≤ 4) = 0,00054755 ≤ 0,05/27 ≈ 0,00185185.
P(m ≤ 5) = 0,00191903 > 0,05/27.
```

Xác suất hụt cao hơn chỉ làm xác suất quan sát ít kỳ hụt thế này nhỏ đi. Chấp nhận chứng cứ khi m ≤ 4. Đối chiếu bằng [cận dưới nhị thức chính xác của NIST](https://www.itl.nist.gov/div898/software/dataplot/refman2/auxillar/exacbici.htm). Với j = 150 − m > 0, lấy phân vị 0,05/27 của Beta(j,151−j). Khi j = 0 cận dưới bằng 0. So với 0,90 cho cùng quyết định. Kỳ không nhu cầu được coi đạt để xét điều kiện, không đưa vào trung bình tỷ lệ.

**Quét mức phục vụ.** Sắp F tăng dần. Nếu b bằng F nhỏ thứ năm thì cao nhất bốn F nhỏ hơn nó. Nếu b tăng dù chỉ một lượng dương, ít nhất năm F hụt. Do đó F thứ năm là trần có đủ chứng cứ trong mẫu này. Dùng phân số chính xác khi so ngưỡng. Hai giá trị trông bằng nhau sau khi làm tròn có thể nằm hai phía của ngưỡng.

Để thấy vì sao cận này vẫn bảo vệ khi xem nhiều giá trị b, gọi q là phân vị trái mức 0,10 của F. Ta có P(F < q) ≤ 0,10 và P(F ≤ q) ≥ 0,10, kể cả khi phân phối rời rạc. Mọi b ≤ q đều có P(F ≥ b) ≥ 0,90. Nếu F thứ năm lớn hơn q thì có tối đa bốn quan sát ≤ q, xác suất biến cố này bị chặn bởi 0,00054755. Với 27 cặp, xác suất ít nhất một cận như vậy vượt q không quá 27 lần mức trên, nhỏ hơn 5%. Đây là một [cận dung sai một phía](https://www.itl.nist.gov/div898/software/dataplot/refman1/auxillar/tolelimi.htm) phi tham số. Cách tính cố ý thận trọng vì mẫu hữu hạn và vì nhị thức rời rạc. Không đủ bằng chứng không tự động có nghĩa xác suất thật thấp hơn 90%.

**Chi phí.** Gọi Δ là C của lịch so sánh trừ C của lịch đã chọn trước. Lấy hiệu theo từng hạt rồi tính trung bình, độ lệch chuẩn mẫu, khoảng t hai phía 95% với 149 bậc tự do. Chỉ phép so với `simple`, ở cầu giảm và cả hai cùng đủ mức phục vụ, mới được dùng để kết luận rẻ hơn. Các khoảng khác mô tả bất định ghép cặp, không đồng thời 95%. Sàng lọc theo F của từng kỳ rồi chỉ lấy chi phí kỳ đạt có thể bỏ sót chi phí ở đúng những kỳ khó. Vì vậy phép tính giữ cả 150 kỳ.

**Đọc các điểm đổi.** Tại ngưỡng b, lọc theo trần rồi so chi phí trung bình. Trong một khoảng ngưỡng chưa loại lịch nào, chi phí từng lịch giữ nguyên. Khi vượt trần lịch rẻ nhất, chuyển sang lịch rẻ tiếp theo còn đủ chứng cứ. Các mức đổi là thống kê từ mẫu, không phải tiêu chuẩn dịch vụ thực tế. Với mỗi cách tính chi phí, ở ngưỡng 98% dùng chi phí Cₐ của lịch thích nghi rẻ nhất đủ điều kiện và C_f của lịch cố định rẻ nhất đủ điều kiện. Phí hòa mỗi mốc sửa là (C_f − Cₐ + 300)/3. Không có một trong hai loại lịch thì không có phép so phí đó.

## 6. Những gì bộ kiểm có thể xác nhận

- [api.py](api.py) lưu kế hoạch toàn phần ở mỗi mốc, đầu vào đã thấy và dấu cam kết. [review.py](review.py) dùng lại bộ tạo hồ sơ, bộ kiểm vô hướng của phiên trước và dự báo lịch sử. Kiểm bộ đếm chuyến, chính xác lượng phục vụ từng ngày, điều kiện của hệ số bằng chuỗi dương, giá trị dự báo của phần đã chọn và phần trước, nhật ký máy, chi phí và cận phục vụ. Không gọi người lập lịch.
- Dấu băm và phép cân sổ chỉ xác nhận nhất quán. Nếu tự sửa lại toàn bộ hồ sơ hợp lệ rồi tính lại mọi dấu, một bộ kiểm không gọi thuật toán chọn lịch chưa thể chứng minh chính thuật toán ấy đã sinh lịch. Vì vậy còn có lệnh `study --check` thực sự chạy lại các bộ giải và so dấu bản ghi đầy đủ.
- [Kiểm thử trước khóa](test_service.py) gồm thay 100 bó bằng 500 bó ở mọi máy-ngày, giữ quan sát giống hệt vì sức chứa dưới 40, rồi xác nhận các hoạt động sửa lịch được thử giữ nguyên. Phép kiểm riêng thay toàn bộ cầu sau mốc cuối cũng không làm thay đổi các lịch được thử. Các phép thử không chứng minh đúng với mọi đường cầu có thể.
- Không mô phỏng sức chở, hạn mức chuyến trong ngày, thời gian di chuyển, sự cố, điều chuyển nhu cầu giữa các máy, phí hủy một chuyến riêng hoặc lỗi đo tồn. Phí mỗi lần sửa là giả định. Mọi kết quả chỉ phản ánh bộ sinh và phạm vi này.

