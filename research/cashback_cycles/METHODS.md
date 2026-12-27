# Phương pháp, căn cứ và ranh giới kiểm chứng P06

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

## Từ nghiên cứu đến giả định

Đọc trực tiếp các phần nêu dưới đây ngày 27/12/2026. Không nhập dữ liệu, mô hình ước lượng hay tỷ lệ thương mại của các nguồn. Chứng cứ tham khảo chỉ giải thích vì sao cần thử từng cơ chế. Mọi giá trị định lượng dùng để sinh và chấm là **giả định D**, gồm cả quy tắc thu hồi, phí và thời điểm cho phép dồn. Không mô tả sản phẩm hay quy trình thật.

- [Agarwal, Chakravorti và Lunn, *Why Do Banks Reward Their Customers to Use Their Credit Cards?*, Federal Reserve Bank of Chicago, WP 2010-19](https://www.chicagofed.org/-/media/publications/working-papers/2010/wp2010-19-pdf.pdf). Đã đọc tóm tắt và các câu hỏi nghiên cứu trong mở đầu của bản sửa tháng 12/2010. Nghiên cứu phân biệt tăng sử dụng một thẻ với thay đổi trên các thẻ khác. Vì thế ở đây chỉ ghi số tăng trên thẻ đang xét, không coi chuyển ví là tiêu dùng mới.
- [Kivetz, Urminsky và Zheng, *The Goal-Gradient Hypothesis Resurrected*](https://business.columbia.edu/sites/default/files-efs/pubfiles/1200/goalgradient.pdf). Đã đọc tóm tắt và phần *Analysis of nonreinforced behavior (transparent cards)*. Bằng chứng về tăng tốc mua gần mục tiêu trong chương trình tích điểm gợi ý phép thử gần ngưỡng. Không suy ra tỷ lệ đáp ứng cho thẻ hoàn tiền.
- [Hendel và Nevo, *Sales and consumer inventory*, RAND Journal of Economics 37(3)](https://bpb-us-w2.wpmucdn.com/web.sas.upenn.edu/dist/3/499/files/2018/09/sales_rand-ql47hq.pdf). Đã đọc tóm tắt và mở đầu trang 543, phần phân biệt tăng tiêu dùng với mua trước khi tạm giảm giá. Mô phỏng dùng hóa đơn có kỳ gốc để đóng sổ dịch chuyển.
- [Axis Bank, *Terms and Conditions – Cashback on Fibe Axis Bank Credit Card*](https://www.axis.bank.in/docs/default-source/default-document-library/credit-cards/terms-and-conditions-cashback-on-fibe-axis-bank-credit-card.pdf). Đã đọc các đoạn về hoàn giao dịch trong kỳ, sau ngày sao kê và đảo giao dịch. Đây là ví dụ có điều chỉnh muộn ở một sản phẩm khác. Bài này tự đặt tỷ lệ thu hồi 80% và làm tròn trên tổng mỗi thẻ mỗi kỳ theo P06.
- Nguồn nội bộ kỹ thuật là [V1](../../projects/P06/model.py), các hàm `generate`, `_settle`, `policies`, `baseline`, `best_flat`, `solve`, `evaluate`, [sổ vô hướng](../../projects/P06/audit.py) và [bộ sinh](../../src/retail_lab/world.py). Đã đọc mã và đối chiếu bằng chạy lại đúng 30 hạt phát triển.

## Thứ tự sự kiện và phân phối

1. Từ hồ sơ V1, người lập lịch biết chi nền $B_i$, ví khác $W_i$, chỉ số nhạy $I_i$, lưới, quỹ và phân phối giả định. Biết ví khác là giả định mạnh. V1 chia chi tổng thành phần trên thẻ và phần ngoài thẻ. Quyết định dùng cùng luật cho mọi thẻ.
2. [Bộ lập kế hoạch](policy.py) tạo cây hành động với các lịch sử tín hiệu độ dài 0, 1, 2, 3. Tổng cộng $1+3+9+27=40$ nút quyết định. Chỉ lịch sử **trước** kỳ hiện hành được phép làm khóa. Người lập cây không nhận hạt giống, đường biến ẩn, số hủy thực hay tên tình huống.
3. [Bộ chấm](spec.py) chọn đường trạng thái và các số ngẫu nhiên, dùng cùng dữ liệu đó cho chín lịch. Ở mỗi kỳ áp điều khoản đã hứa, phát sinh mua trước khi biết hủy, xử lý hủy sớm, trả thưởng rồi mới có tín hiệu cho kỳ sau. Cuối kỳ kế tiếp nhận hủy muộn của kỳ này và điều chỉnh theo điều khoản gốc, kể cả khi kỳ mới không mở. Mốc 5 chỉ quyết toán. Lịch chỉ dùng tín hiệu khảo sát, không dùng tiền thu hồi để nới quỹ.
4. Thứ tự trạng thái $0,1,2$ là mạnh, yếu, hoàn đơn. Phân phối đầu $\pi=(0.5,0.3,0.2)$. Trên `base`, $P_{ij}=0.7\mathbf1_{i=j}+0.3\pi_j$. Tín hiệu sau sao kê có $E_{is}=0.75\mathbf1_{i=s}+0.25\pi_s$ ở cả bốn tình huống. Ví dụ khi trạng thái thật mạnh, xác suất báo mạnh là 0,875. Con số 0,75 là xác suất dùng nhánh báo đúng trước khi trộn, không phải độ chính xác chung. Tín hiệu đến từ một chỉ báo tổng hợp giả định, không được đo từ giao dịch vừa mô phỏng. Không giả vờ quan sát được lượng tăng phản thực của khách.
5. Từ kỳ 2, `shift` chuyển sang 2 và ở đó. `reversal` chuyển từ 0 sang 1 hoặc từ 1, 2 sang 0. `iid` rút độc lập từ $\pi$. Cây đã được lập theo `base` giữ nguyên. Ma trận $P$ có phân phối dừng $\pi$ nên `base` và `iid` có cùng phân phối trạng thái từng kỳ, khác liên hệ theo thời gian. Từng thẻ còn có yếu tố riêng kéo dài qua các kỳ. Vì vậy `iid` chỉ nói về trạng thái chung.

| Trạng thái | Nhân mức chi | Nhân độ nhạy | Hủy sớm | Hủy muộn |
|---|---:|---:|---:|---:|
| 0 | 1,0 | 1,3 | 1,5% | 1,0% |
| 1 | 1,1 | 0,25 | 2,0% | 3,0% |
| 2 | 1,2 | 0,5 | 4,0% | 30,0% |

Các xác suất hủy là hai khoảng rời nhau trên cùng số nguyên ngẫu nhiên 0–9.999 cho từng hóa đơn. Mọi thẻ cùng trạng thái trong một kỳ. Trạng thái vì thế đồng thời dịch mức chi, khả năng chuyển ví và xác suất hoàn đơn. Hệ số riêng từ `truth.demand` và `truth.sensitivity` V1 được làm tròn theo phần nghìn. Mức chi còn nhân nhiễu đều rời rạc 800–1.200 phần nghìn mỗi thẻ-kỳ, làm tròn xuống sau nhân. Nhiễu từng vị trí giao dịch và từng thẻ giữ chung giữa các phương pháp. Các hành động khác nhau có thể tạo số giao dịch khác nhau.

## Hóa đơn, chi thưởng và bảo toàn

Bỏ chỉ số thẻ cho gọn. Hóa đơn có thể mua sớm là $F=\min(150000,\lfloor B/10\rfloor)$, không bị hủy. Tổng hai giao dịch nền còn lại là $A=\lfloor(B-F)dm\rfloor$, chia thành $\lfloor2A/5\rfloor$ và phần còn lại. Tối đa tám hóa đơn chuyển ví bằng nhau, mỗi hóa đơn $u=\lfloor Wdm/8\rfloor$. Phần lẻ vẫn ở ví ngoài. $d$ là mức chi riêng, $m$ là hệ số chi trạng thái. Độ nhạy nguyên $i=\lfloor I\,s\,f\rfloor$ dùng độ nhạy riêng $s$ và hệ số đáp ứng trạng thái $f$. Tất cả phép nhân hệ số trong mã đều dùng thang nguyên.

Đặt $p_{t-1}=1$ nếu hóa đơn kỳ này đã chuyển sang kỳ trước. Chi nền hiện tại $b=A+F(1-p_{t-1})$. Chọn $(T,r,C)$ gồm ngưỡng VND, tỷ lệ điểm cơ bản, trần VND. Hành động tắt có cả ba bằng 0. Khi mở, dùng dạng đáp ứng của V1 đã rời rạc hóa

$$
r_*=\min(r,\lfloor10000C/\max(b,T,1)\rfloor),\quad
a=\min(900,\lfloor ir_* /(100+r_*)\rfloor).
$$

Đặt $l=1000$ khi $T=0$, nếu có ngưỡng thì $l=\min(1000,\lfloor1000(b+4u)/T\rfloor)$. Số hóa đơn mong muốn là $\lfloor(8al+100U)/10^6\rfloor$, với $U$ đều nguyên từ 0 đến 9.999. Chỉ chuyển đến hóa đơn đầu tiên đạt cả ngưỡng và trần, có thể vượt một phần vì đơn không chia nhỏ. Nếu nền đã đạt trần và ngưỡng hoặc $u=0$ thì không chuyển. Khách kỳ 1, 3 có thể dồn đúng một hóa đơn từ kỳ sau nếu có chuyển ví, thiếu không quá 9% ngưỡng và hóa đơn $F$ đủ bù. Nếu vẫn không thể đạt ngưỡng trước khi biết giao dịch hủy thì hủy ý định chuyển ví. Đây là hành vi giả lập, không phải cách ước lượng tác động nhân quả từ sao kê.

Gọi $K$ là số hóa đơn chuyển ví đã phát sinh và $k$ là số còn hiệu lực. Nếu $G_t$ là tổng trước hủy, $D_t$ là số tiền hủy sớm và $L_t$ là số tiền hủy muộn, thì

$$
R(x)=\mathbf 1_{x\ge T}\min(C,\lfloor xr/10000\rfloor),\quad
R^0=R(G_t-D_t),\quad R^*=R(G_t-D_t-L_t).
$$

Hủy thêm chỉ có thể làm giảm thưởng. Chênh $J=R^0-R^*$ được ghi nhận ở mốc kế, thu về $H=\lfloor4J/5\rfloor$, tổn thất $J-H$. Lãi ghi theo kỳ phát sinh sau quyết toán là

$$
\left\lfloor \frac{180ku}{10000}\right\rfloor
 -(R^0-H)-600\mathbf1_{C>0}-120K-200\mathbf1_{J>0}.
$$

Phần không thu lại đã nằm trong $R^0-H=R^*+(J-H)$, không trừ lần nữa. Lãi tạm ở sao kê đầu dùng số chuyển ví sau hủy sớm, chưa có thu hồi và phí điều chỉnh. Hủy muộn có thể giảm hoặc tăng lãi sau điều chỉnh vì cả biên thu lẫn thưởng bị ảnh hưởng.

**Kiểm dồn.** Ở từng thẻ, giá trị sau hủy trừ nền phản thực cùng cú sốc bằng $ku+F(p_t-p_{t-1})$. Số giao dịch chênh bằng $k+p_t-p_{t-1}$. Chỉ kỳ 1, 3 được dồn nên $p_0=p_2=p_4=0$. Cộng bốn kỳ triệt tiêu toàn bộ phần dồn, kể cả khi tắt kỳ 2 hoặc 4. Hóa đơn không được dồn từ bên ngoài cửa sổ. Đối chứng cấm dồn tính lại cả quyết định chuyển ví của người dùng trên cùng luật, không đơn thuần xóa cột giá trị dồn.

**Kiểm quỹ.** Với mỗi lịch sử tín hiệu, số thẻ $n=1000$, cam kết còn được hứa là $Q_t=140000n-n\sum_{j<t}C_j$. Chỉ mở nếu $nC_t\le Q_t$. Quy nạp cho $Q_{t+1}\ge0$, nên tổng chi thưởng gộp $\sum_{i,t}R^0_{it}\le n\sum_tC_t\le140.000.000$ đồng, ngay cả khi mọi thẻ đạt trần, không thu lại gì. Cam kết thưởng và chi vận hành là hai sổ. Chi vận hành được trừ khỏi lãi, có cận riêng $4n(600+8\times120+200)=7.040.000$ đồng. Nếu gộp cả hai khoản thành một nguồn tiền thì cận bảo thủ là 147.040.000 đồng. Không tuyên bố 140 triệu đủ cho cả hai sổ.

## Tối ưu cây quyết định

[Menu](spec.py) gồm những luật đã nêu trong [giao thức](PROTOCOL.md). Sắp thứ tự tăng theo trần, ngưỡng rồi tỷ lệ, tắt đứng đầu. Không cho một lịch hạ trần của các kỳ đã mở. Trạng thái quỹ chia theo nghìn đồng mỗi thẻ, từ 0 đến 140, là phép chia chính xác vì mọi trần đều là bội của 1.000 đồng.

**Bảng đại diện.** Mỗi hồ sơ công khai được lặp hai lần. Dùng dãy tọa độ đảo chữ số của số nguyên dương theo 13 cơ số nguyên tố 2–41, độ phân giải 1/10.000. Quy đổi thành mức chi 800–1.199 và độ nhạy 700–1.299 phần nghìn, một tọa độ làm tròn và mười tọa độ hủy. Kỳ chẵn dùng khối tọa độ mới, giữ độ nhạy cùng thẻ. Đây là xấp xỉ xác định để lập lịch. Bộ chấm dùng biến ẩn và nhiễu riêng. Không có bảo đảm bảng đại diện tái hiện phân phối thật.

Gọi $O(z,a)$ là lãi kỳ lẻ theo trạng thái và luật, $M_i(z,a)$ là cờ hóa đơn đã dồn ở hồ sơ đại diện $i$. Kỳ chẵn có hai mức lãi cho mỗi hồ sơ là $V_i^0(y,b),V_i^1(y,b)$ khi không có hoặc có hóa đơn đã dùng. Bảng lãi kỳ chẵn là

$$
D(z,a,y,b)=\frac{1}{2}\sum_i\left[V_i^0(y,b)+M_i(z,a)(V_i^1(y,b)-V_i^0(y,b))\right].
$$

Chia hai vì lặp đôi quần thể. Đẳng thức là chính xác cho mô hình đại diện vì mỗi hồ sơ có đúng hai tình trạng hóa đơn. Phép nhân ma trận tránh phải mô phỏng lại mọi cặp hành động và mọi thẻ.

**Quy hoạch động.** Trước kỳ lẻ có niềm tin $p$ về trạng thái. Sau tín hiệu $s$ có xác suất $m_s=\sum_zp_z E_{zs}$, cập nhật $q_z=p_zE_{zs}/m_s$. Đầu kỳ chẵn, xác suất đồng thời của hai trạng thái là $q_zP_{zy}$. Điều này giữ liên hệ giữa hóa đơn đã chuyển và thị trường mới. Với chi phí cam kết theo đơn vị quỹ là $c_a$, giá trị đầu kỳ lẻ thỏa

$$
V_t(p,B)=\max_{a:c_a\le B}\left[\sum_zp_zO(z,a)+
                 \sum_s m_s W_{t+1}(q,a,B-c_a)\right].
$$

Kỳ chẵn chọn luật $b$ theo

$$
W_{t+1}(q,a,B')=\max_{b:c_b\le B'}\left[
 \sum_{z,y}q_zP_{zy}D(z,a,y,b)
 +\sum_{s'}m'_{s'}V_{t+2}(q'P,B'-c_b)\right],
$$

trong đó $m',q'$ tính từ tiên nghiệm $qP$ và tín hiệu $s'$. Sau kỳ 4, $V_5=0$ vì mọi khoản điều chỉnh đã quy về kỳ gốc. Mỗi hành động hiện tại trả đúng phần quỹ tiêu hao, mọi lịch hợp lệ còn lại tương ứng một cây con. Quy nạp lùi chứng minh tối ưu trên bảng đại diện và tập thông tin giới hạn này. Tín hiệu không phụ thuộc luật đã chọn. Nếu dùng phản hồi của chính người nhận thưởng để nhận diện trạng thái thì phải thay hàm quan sát trong truy hồi.

Với $A$ luật, $Z$ trạng thái, $R$ hồ sơ đại diện, $B+1$ mức quỹ, $L$ nút lịch sử, lập bảng cần $O(RZ^2 A^2)$ phép tính, lưu $O(RZA+Z^2A^2)$. Tối ưu có cận $O(LA^2(Z^2+B+1))$, lưu lựa chọn $O(LA(B+1))$ cùng bảng tạm cho từng mức đệ quy. Số nút tăng theo cấp số mũ với số kỳ. Muốn tăng số kỳ cần gom niềm tin hoặc giới hạn lịch sử và định lượng sai số.

## Phạm vi bộ kiểm

- [Sổ vô hướng](audit.py) dựng lại mẫu và từng giao dịch, vòng lặp dừng đúng hóa đơn đạt trần đầu tiên, kiểm riêng ngưỡng, làm tròn, hủy, hoàn dồn, nghĩa vụ trên cả cây và mọi trường số. Chỉ tái sử dụng kết quả khi luật hiện tại và trạng thái dồn ở cùng kỳ giống hệt trong cùng hồ sơ. Dùng chung bộ sinh V1 và danh mục luật đã công bố. Không gọi lại bộ chọn, sổ vector hoặc API khi kiểm. [Bộ kiểm V1](legacy.py) lập bằng chứng từ phép duyệt riêng theo sổ V1 và lưu đệm theo hạt cùng mã đầu vào.
- Dấu vân tay bảo vệ tính nhất quán khi đối chiếu với bản đã giữ. Một người thay cả cây và tự tính lại mọi mã có thể tạo một lịch khác vẫn khả thi. Bộ kiểm không chứng nhận nguồn gốc, thời gian cam kết hoặc tối ưu của một cây tùy ý. [Kiểm thử](test_cycles.py) tách riêng vét cạn, so bảng cờ hóa đơn với mô phỏng trực tiếp và cộng mọi đường để kiểm giá trị.
- [Tích phân điều kiện](conditional.py) dùng lại sổ vector sau quyết định, kiểm khớp từng đường đã lưu rồi mới cộng các đường còn lại. Mẫu số chung $10\cdot100^3\cdot40^3=640.000.000.000$ và tử số tích lũy bằng số nguyên Python. Kiểm riêng một số đường thay thế với sổ vô hướng. Chỉ báo cáo sau khi tổng trọng số đúng bằng mẫu số. Không đưa trạng thái hay mức lãi thay thế vào chính sách.
- Chưa mô phỏng hành vi trả nợ, chi phí vốn theo ngày, tác động giữ chân, chuyển hủy sau nhiều kỳ, khách đoán trước chương trình, thay đổi phí do tăng số thẻ, hay chi phí thật của việc mua tín hiệu. Lãi ở đây chỉ là giá trị theo các khoản đã quy định. Chưa có dữ liệu thực nghiệm hay quyền suy rộng sang tổ chức cụ thể.

