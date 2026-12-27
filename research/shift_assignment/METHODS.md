# Vì sao phải chốt lịch trước khi biết việc nào kéo dài?

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

## 1. Phần mới của thí nghiệm

Một ca đã có lời hẹn. Phút 125 có thể xuất hiện thông báo nghỉ sau việc dở hoặc cảnh báo xử lý chậm. Trưởng ca chỉ được sửa phần chưa bắt đầu. Không chuyển người đang phục vụ, không bỏ qua lĩnh vực chuyên môn hoặc vùng. Thời gian đã tiêu tốn là chi phí chìm của quyết định sửa lịch. Cần giữ chúng trong sổ cả ca để người quản lý đối chiếu.

| Bài trong kho | Quyết định | Dữ liệu thấy được |
|---|---|---|
| [Phân công P07 gốc](../../projects/P07/README.md) | Phân một lần theo kỹ năng, địa bàn và tổng phút | Hồ sơ có từ trước ca. Hạn được giám sát sau khi xếp |
| [Điều phối chiến dịch](../../dispatch/CONTRACT.md) | Đổi người, kênh, sản phẩm hoặc hủy trước khi thực hiện | Có lịch cũ, hạn ngạch kênh, quỹ và thời lượng cố định |
| [Xếp ca P09](../../pilots/shifts/PROTOCOL.md) | Điều động tổ sang ca sớm, chọn việc từ hàng đã tới | Hồ sơ đến trong ngày, nghỉ giữa ca và có thể phải sửa |
| Nghiên cứu này | Sửa thứ tự, đổi người, nhận thêm từ hàng chờ hoặc hủy một hẹn còn lại | Công việc đã biết từ đầu, chỉ lộ thời lượng đã tiêu, giờ vào việc và thông báo tại mốc chốt |

[Bài viết về dịch vụ cá nhân hóa](https://www.vietinbank.vn/vietinbank-nang-tam-dang-cap-khach-hang-uu-tien-bang-he-sinh-thai-toan-dien-20260417031432-00-html) và [bài về công cụ hỗ trợ cán bộ](https://www.vietinbank.vn/khach-hang-uu-tien/tin-tuc-khcn/vietinbank-du-lieu-lam-nen-tang-ai-lam-dong-luc-chuyen-doi-so-20260818082602-02-html) chỉ cung cấp bối cảnh mức B. Quy trình, năng lực, thời lượng và đơn giá ở đây đều là giả định D. Không có nguồn xác nhận ngân hàng dùng mô hình này.

[Hall và Potts (2004)](https://doi.org/10.1287/opre.1030.0101) phân biệt gắn chi phí cho mỗi thay đổi với giới hạn trực tiếp độ xáo trộn. Trong [bản tác giả, mục 2.1](https://bpb-us-w2.wpmucdn.com/u.osu.edu/dist/d/122813/files/2023/05/HallPottsOR2004.pdf), việc đã xong và việc đang thực hiện ảnh hưởng cách chuyển tới bài toán còn lại. [Liu và Zhou (2013)](https://doi.org/10.1016/j.cie.2013.02.018) xem số công việc đổi máy như một thước đo ổn định. [Emmons và Pinedo (1990)](https://www.sciencedirect.com/science/article/abs/pii/037722179090088S) nghiên cứu kỳ vọng trọng số việc trễ khi thời lượng ngẫu nhiên. Hai tài liệu sau chỉ được đọc phần tóm tắt. Các bài trên cung cấp câu hỏi nghiên cứu. Chứng minh cho cấu trúc cụ thể bên dưới được xây dựng trực tiếp. Xem [sổ nguồn](sources.csv).

## 2. Trục thời gian và chống nhìn trước

1. [market.draw](market.py) tái dùng `make_world` và bộ sinh P07. Công việc i có vùng, kỹ năng, phút gốc, hạn hoàn tất, giá trị nếu đúng hạn tính tới đồng và có thể có một người quản lý quan hệ cũ. Mỗi hồ sơ có một thời lượng tiềm ẩn chung cho tất cả người phục vụ. Không nhân thêm hiệu ứng cầu ẩn.
2. [market.announce](market.py) chạy P07 tham lam theo giá trị sau phí trên phút. Mỗi người xử lý theo hạn rồi mã. Lịch hẹn là tổng lũy tích thời lượng gốc. Mọi hồ sơ sẵn từ phút 0 nên có thể phục vụ sớm hơn hẹn. Giả định này quan trọng nếu áp dụng cho khách bắt buộc phải có mặt theo giờ.
3. Đến thời điểm T, khóa mọi việc bắt đầu **trước** T. Nếu kết thúc đúng T, trạng thái là đã xong. Nếu vẫn đang làm, ghi giờ bắt đầu và để trống giờ kết thúc. Những người xin nghỉ có trách nhiệm hoàn tất việc dở, không được nhận thêm. Tình huống phải ngưng ngay khi một người đang xử lý việc đòi hỏi mô hình bàn giao khác.
4. [api.decide](api.py) chỉ nhận `problem` với lược đồ chặt ở [validation.py](validation.py). Không có hạt, tên kịch bản, nhiễu hay thời lượng tương lai. Khi thực hiện cặp chậm độc lập và chậm theo vùng, [trial.py](trial.py) kiểm dấu đầu vào, dùng lại quyết định, đối chiếu cả bằng chứng cận và nhật ký tìm kiếm. Cách này tránh sai khác do dừng theo giờ khi giải hai lần.
5. [scoring.simulate](scoring.py) áp riêng thời lượng đã rút sau khi kiểm có được nhận việc. Nếu còn ít phút hơn mức tối đa cho việc này thì hoãn sang kỳ sau, xét tiếp việc kế. Không xem trước liệu việc vừa bỏ có thể làm xong sớm. Không biến một hồ sơ chờ thành hồ sơ mất tích.

Thời lượng mỗi việc là phút danh nghĩa cộng nhiễu −5, 0 hoặc +5 với xác suất 1/5, 3/5, 1/5. Với việc bắt đầu trước T, danh nghĩa vẫn là phút gốc. Ví dụ việc 20 phút đã làm 15 phút và chưa xong thì chỉ còn thời lượng 20 hoặc 25, trọng số hậu nghiệm 3/4 và 1/4. Từ T trở đi, số phút danh nghĩa pᵢ bằng phút gốc cộng cảnh báo 0 hoặc 5 phút. Cảnh báo và nhiễu không phải một đại lượng. Ca chậm có thể tốn thêm tổng cộng từ 0 đến 10 phút cho một việc so với phút gốc.

Gọi rⱼ là phút rảnh muộn nhất có thể của người j, bằng T nếu đã rảnh. Còn Cⱼ = max(0, H − rⱼ − 5) phút cho lịch danh nghĩa, H là giờ đóng. Người xin nghỉ có Cⱼ = 0. Chừa 5 phút để việc cuối thỏa điều kiện nhận khi mọi việc trước đó mất đúng thời lượng trung tâm. Không chừa 5 phút riêng cho từng việc, vì thế vẫn có nguy cơ hoãn trong thực thi. Dù nhiễu thế nào trong miền, một việc chỉ được nhận ở phút t khi t + pᵢ + 5 ≤ H. Quy nạp theo từng người cho thấy không có chồng giờ hay vượt cuối ca, kể cả khi liên tiếp gặp các việc kéo dài nhất.

## 3. Kế toán và bài toán danh nghĩa

Với mỗi việc chưa nhận, ký hiệu aᵢ là người đã hẹn, hᵢ là chủ quan hệ. Cả hai đều có thể trống và có thể khác nhau. Mỗi phương án chỉ giao việc trọn vẹn một lần. Giá trị vᵢ, mất do trễ ℓᵢ = ⌊0,4vᵢ⌋, phí đổi chủ sᵢ, phí cập nhật hẹn c và chi phí tồn b đều là đồng. Kết thúc đúng hạn vẫn được tính đủ.

Để tất cả việc chưa nhận vào hàng chờ có điểm B = −∑ᵢ (b + c·1[aᵢ có giá trị]). Giao cho j đủ kỹ năng và đúng vùng, nếu được phục vụ đúng hạn, tăng thêm

> gᵢⱼ = vᵢ + b + c·1[aᵢ = j] − sᵢ·1[hᵢ có giá trị và hᵢ ≠ j].

Phục vụ muộn tăng gᵢⱼ − ℓᵢ. Bị chặn trước khi bắt đầu tăng 0, giữ nguyên mất mát đã tính trong B. Vì vậy với một hẹn bị hủy không cộng thêm lần thứ hai phí đổi hẹn. Việc phục vụ bởi người mới có thể phát sinh cả chi phí tiếp quản chuyên môn và chi phí thông báo lịch. [Sổ từng việc](scoring.py) tính theo chiều ngược lại, lấy tổng thực hiện trừ trực tiếp từng khoản, rồi cộng cả việc đã khóa.

Mô hình nguyên trong [nominal.py](nominal.py) có hai lựa chọn nhị phân cho mỗi cặp hợp lệ. xᵢⱼ xếp vào nhóm dự kiến kịp hạn, yᵢⱼ xếp vào nhóm còn lại. Tối đa

> B + ∑ᵢⱼ (gᵢⱼ xᵢⱼ + (gᵢⱼ − ℓᵢ)yᵢⱼ).

Các điều kiện sau là đủ khi mọi hồ sơ đã sẵn sàng và thời lượng không phụ thuộc thứ tự.

- Mỗi i có ∑ⱼ (xᵢⱼ + yᵢⱼ) ≤ 1. Hàng chờ gồm phần bù.
- Mỗi j có ∑ᵢ pᵢ(xᵢⱼ + yᵢⱼ) ≤ Cⱼ.
- Với từng hạn d trên người j, tổng pᵢxᵢⱼ của các việc có hạn ≤ d không được vượt max(0, d − rⱼ). Hạn sau giờ kết thúc kế hoạch của người đó không cần thêm điều kiện.

**Chứng minh.** Từ một thứ tự khả thi, gắn x cho công việc kịp, y cho công việc muộn. Mọi việc kịp hạn d đều nằm trong khoảng từ rⱼ tới d, nên thỏa các tổng tiền tố. Theo chiều ngược lại, xử lý toàn bộ x theo hạn tăng dần. Khi đến việc có hạn d, tổng phút x từ đầu không lớn hơn d − rⱼ. Vậy nó kịp hạn. Xếp y cuối cùng. Nếu một y thực sự kịp thì giá trị còn tốt hơn dự kiến. Hai chiều cho cùng cực đại. Những việc có lợi ích biên không dương có thể để chờ, và không cần tạo bản sao muộn khi mọi giờ kết thúc khả thi đều kịp. Lập luận không giả sử toàn bộ việc xếp theo hạn sẽ là tối ưu. Ca `deadline` cho phản ví dụ.

Việc không được đổi vùng cho phép tách thành bốn bài nguyên. Trong mỗi vùng giữ phương án danh nghĩa tốt nhất giữa giữ rồi vá, P07, hàng chờ toàn bộ và nghiệm nguyên được trả về, hòa theo thứ tự này. Dùng [SciPy 1.15.3 milp](https://docs.scipy.org/doc/scipy-1.15.3/reference/generated/scipy.optimize.milp.html) với dấu âm cho điểm. Nhãn finished phản ánh bộ giải số. Mức tối ưu chỉ được chứng nhận cho bài danh nghĩa khi cận nguyên khớp điểm. Không dùng kết luận dừng sớm để khẳng định vô nghiệm.

## 4. Chứng thư nguyên ngay cả khi dừng sớm

Thả ràng buộc một việc chỉ do một người phục vụ. Chọn giá λᵢ ≥ 0 cho mỗi việc ở đơn vị 1/1.000 đồng. Gợi ý lấy từ đối ngẫu của [linprog](https://docs.scipy.org/doc/scipy-1.15.3/reference/generated/scipy.optimize.linprog.html), đổi dấu, làm tròn và chặn. Có thể dùng toàn số 0 nếu không có LP tin cậy. Với mỗi người j, Fⱼ là lợi ích lớn nhất người đó tự đạt được sau khi trừ giá λᵢ mỗi việc được giao.

> U = B + ⌊(∑ᵢ λᵢ + ∑ⱼ Fⱼ) / 1.000⌋.

Mỗi nghiệm chung khả thi trừ mỗi giá nhiều nhất một lần. Cộng lại toàn bộ giá và thay mỗi phần đã trừ bằng cực đại riêng chỉ có thể nâng tổng. Điểm danh nghĩa là nguyên nên được phép lấy phần nguyên xuống. Không cần giá đối ngẫu dấu phẩy động đúng tuyệt đối. Có thêm cận B cộng tổng lợi ích tốt nhất khi từng việc được làm một mình hoặc để chờ. Chọn cận thấp hơn trong hai cận.

**Tính Fⱼ.** Duyệt theo hạn. Trạng thái (a,u) lưu số phút phải xếp kịp và tổng phút đã nhận. Có ba đường đi cho một việc đủ điều kiện.

| Cách xử lý | Trạng thái mới | Lợi ích tăng ở đơn vị 1/1.000 đồng |
|---|---|---:|
| Bỏ qua | (a,u) | 0 |
| Xếp sau nhóm ưu tiên | (a,u + pᵢ) | 1.000(gᵢⱼ − ℓᵢ) − λᵢ |
| Xếp kịp | (a + pᵢ,u + pᵢ) | 1.000gᵢⱼ − λᵢ |

Không vượt Cⱼ, riêng hàng cuối cần rⱼ + a + pᵢ ≤ dᵢ. Các lựa chọn tái hiện mọi tập hợp khả thi theo chứng minh tiền tố ở trên. Với cùng trạng thái, phần lợi ích lớn nhất chi phối các phần nhỏ hơn. Mọi thời lượng là bội 5 phút. Nếu L = ⌊Cⱼ/5⌋ thì số trạng thái không quá (L+1)(L+2)/2. Mỗi người tốn O(nⱼL²) phép cập nhật nếu có nⱼ việc hợp lệ, bộ nhớ hai lớp O(L²) cho quy hoạch động. Kiểm riêng trong [audit.py](audit.py) dùng đệ quy theo số phút còn lại và giờ kết thúc nhóm kịp, đảo thứ tự mã khi cùng hạn và tính lại từ λ. Bộ nhớ bộ kiểm có thể lên O(nⱼL²).

**Ví dụ.** Hai việc trong ca `deadline` có thể lần lượt đóng góp tối đa 60 và 75 nghìn đồng khi tính riêng. Việc đầu 20 phút có hạn 15 nên chắc chắn trễ trong mô hình danh nghĩa. Lịch đảo thứ tự lấy đủ 135 nghìn. Cận này không giới hạn điểm một lần thực hiện khi việc đầu có thể xong trong 15 phút hoặc khi một phần việc của ca đã trở thành quá khứ.

## 5. Quyết định theo kỳ vọng

[plan.Board](plan.py) tính kỳ vọng của một thứ tự đã chọn bằng cách lưu phân phối phút rảnh của từng người. Trạng thái t có xác suất q. Nếu t + pᵢ + 5 vượt H, chuyển nguyên q sang t, không cộng lợi ích. Nếu đủ phút, với mỗi nhiễu z có trọng số w lần lượt là 1, 3, 1, chuyển qw/5 tới t + pᵢ + z. Cộng qw/5 nhân gᵢⱼ khi kịp hoặc gᵢⱼ − ℓᵢ khi trễ.

Tổng xác suất không đổi sau mỗi bước. Điều kiện đã biết của việc dở chỉ tạo mẫu số từ 1 đến 5, đều chia hết 60. Sau k việc có thể giữ toàn bộ xác suất và điểm kỳ vọng với mẫu số 60 × 5ᵏ. Quy về cùng mẫu số trước khi so sánh, không có sai số làm tròn khi chọn lịch. Chỉ làm tròn đến đồng gần nhất khi xuất số, nếu đúng giữa thì chọn số chẵn. Bộ kiểm tính lại qua `Fraction`. Với K việc và A trạng thái phút rảnh, một lần tính mất O(KA) lượt chuyển, dùng số nguyên có độ dài tăng theo K. [search.py](search.py) dùng lại tối đa 4.096 kết quả tiền tố để giảm chi phí khi thử đổi thứ tự.

Chọn theo vùng giữa ba lịch có sẵn, rồi thử rút một việc, đổi chỗ trong một hàng, thay bằng hồ sơ chờ, chuyển sang người khác hoặc trao đổi hai việc. Mỗi lượt nhận bước tăng kỳ vọng nhiều nhất trong các cách đã xét, hòa thì giữ cách gặp đầu. Kiểm sau mỗi bước về vùng, kỹ năng, quỹ phút, bảo toàn việc và tăng kỳ vọng nghiêm ngặt. Tối đa bốn lượt và 2.000 cách mỗi lượt trên một vùng. Đây là tìm kiếm hữu hạn. Không có chứng minh tối ưu kỳ vọng toàn cục. Bằng cách giữ ứng viên cũ khi không tìm được cải thiện, kỳ vọng **theo mô hình đang dùng** luôn ít nhất bằng kỳ vọng của mỗi đối chứng, dù điểm sau thực hiện vẫn có thể thấp hơn.

Trong kịch bản chậm theo vùng, thứ tự xử lý không tiết lộ được kết quả trước khi chốt lịch. Khi nhiều việc trong cùng vùng có chung nhiễu, giả định độc lập giữa các bước mất hiệu lực. [Phụ lục hậu nghiệm](posthoc/README.md) tính lại chênh lệch kỳ vọng theo cả hai cơ chế, vẫn giữ nguyên các lịch.

## 6. Giới hạn của chứng cứ

- `audit` tái dùng bộ sinh thế giới, tham số và trường quan sát P07. Nó tự dựng thứ tự tham lam, mốc khóa, lượng công, lịch thừa, từng khoản phí và điểm, cận, các thay đổi trước và sau tìm kiếm. Trong kiểm thử, các hàm giải và hàm chấm chính bị thay bằng hàm làm bài kiểm tra thất bại nếu bị gọi.
- Nhãn BOUND_MET đòi điểm danh nghĩa đúng bằng cận nguyên. Nhãn FEASIBLE cho biết còn khoảng hở. Cả hai chỉ cho phần chưa bắt đầu. Không trừ điểm thực hiện toàn ca khỏi cận này.
- Nhật ký lưu số cách được duyệt, thay đổi được nhận, nguồn lịch theo vùng, trạng thái thư viện và số nút. Kiểm lại thứ tự phá hòa giữa các lịch đã biết, số cách khả dụng và việc từng thay đổi nâng kỳ vọng. Không duyệt thay bộ giải để chứng thực lịch sử tìm mọi nghiệm đồng hạng, nội dung mọi phép thử bị loại, số nút báo cáo hoặc đồng hồ máy. Dấu tệp chỉ giúp phát hiện sai khác so với một bản lưu đáng tin.
- Mỗi giờ chăm sóc, quyền xử lý và quy tắc nghỉ trong thí nghiệm đều giả lập. Việc cấm làm quá giờ dựa trên cận thời lượng có thể sai trong đời thực. Nếu không thể tin cận hoặc không thể làm nốt việc dở, cần cơ chế chuyển cấp và bàn giao an toàn riêng. Cấm giải thích số 0 vi phạm trong mô phỏng như bảo đảm vận hành.
