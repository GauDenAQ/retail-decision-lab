# P03 · Khắc phục nghiệm nguyên không khớp cận

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Kết luận kỹ thuật.** Bộ kiểm gốc đã từ chối đúng một nghiệm khả thi nhưng kém hơn phương án khác. Phiên bản này thay bước giải bài nguyên bằng ghép hai nửa danh mục theo cận trên. Giữ nguyên [giao thức](../../pilots/deposits/PROTOCOL.md), [hàm mục tiêu](../../pilots/deposits/METHODS.md), dữ liệu, ràng buộc, các chính sách đơn giản, mô phỏng phản ứng, sổ tiền và toàn bộ bộ kiểm gốc. Chỉ kết quả của lượt xác nhận mới do bộ điều phối công bố mới được dùng cho suy luận.

## Tái hiện ca dừng

Ca 135912259, tình huống cơ sở, được tách riêng để chẩn đoán. Không đưa hạt này vào bảng phát triển hay dùng các điểm chấm sau quyết định để chọn chính sách. [Số liệu tái hiện](incident.json) ghi giá trị **mục tiêu lập kế hoạch**, đơn vị nghìn đồng, cao hơn tốt hơn.

| Phương pháp | Mục tiêu danh nghĩa | Mục tiêu bền vững |
|---|---:|---:|
| Giải nguyên gốc | 56.190,620826 | 46.481,173628 |
| Giữ mô hình, tắt tiền xử lý bộ giải nguyên | 61.857,319905 | 46.481,173628 |
| Ghép hai nửa theo giá đối ngẫu | 61.857,319905 | 46.481,173628 |

Môi trường dùng SciPy 1.15.3. Ở mô hình danh nghĩa, HiGHS trả thành công, số nút bằng 0 và độ hở báo cáo bằng 0. Khi đổi dấu về bài toán cực đại, giá trị nghiệm là 56.190,620826 nhưng cận đối ngẫu do chính bộ giải trả là 61.857,319905. Sai khác 5.666,699079 vượt xa dung sai. Tắt tiền xử lý trên cùng ma trận khiến hai giá trị khớp lại. Điều này khoanh vùng hiện tượng trên môi trường đã chạy. Chưa có bằng chứng để quy lỗi cho một phép biến đổi nội bộ cụ thể của thư viện.

Chứng cứ quyết định là hai danh mục khả thi theo thứ tự cột đánh số từ 0 của mô hình gốc. Danh mục cũ gồm 7, 21, 42, 51, 78, 87, 102. Danh mục 7, 16, 18, 40, 51, 78, 87, 102 có điểm lớn hơn. [Kiểm thử](test_repair.py) tính lại cả hai từ dữ liệu từng khách bằng mô hình kiểm độc lập và từ hệ số cột của bên lập kế hoạch. Cả hai cách khớp nhau. Chỉ cần một phương án tốt hơn là đủ bác bỏ nghiệm đã nhận. Không nới dung sai hoặc bỏ qua ca lỗi.

## Thuật toán thay thế và chứng minh

[API](api.py) giữ nguyên lược đồ bản ghi. [Bộ giải](solver.py) xây bài toán tuyến tính nhỏ trực tiếp trên tập giá của [cận cũ](../../pilots/deposits/METHODS.md). Các biến gồm phân phối đường giá trị, giá hạn mức, giá phần dư và cận từng nhóm. Tối thiểu hóa tổng cận. Sau đó chuẩn hóa phân phối, chặn giá phần dư trong miền cho phép và tính lại cận trên mọi lựa chọn từ hệ số gốc. Chỉ cần giá hợp lệ. Bước tìm nghiệm nguyên không sử dụng nghiệm hay trạng thái tối ưu của bộ giải MILP.

Thêm lựa chọn bỏ qua có giá trị 0 vào từng nhóm. Gọi $U$ là cận trên đã tính lại, $m_j$ là giá trị cột sau điều chỉnh giá, $d_j$ là chênh lệch từ giá trị tốt nhất của nhóm tới $m_j$. Với mọi phương án khả thi $x$, giá nguồn lực $u$ không âm, ma trận tiêu hao chuẩn hóa $H$, ta có

$$
J(x) \le U - \sum_{j:x_j=1}d_j - u^\top(\mathbf{1}-Hx).
$$

Tất cả $d_j$ và phần khấu trừ từ hạn mức chưa dùng đều không âm. Với bề rộng $r$, nghiệm có thể đạt ít nhất $U-r$ phải có tổng $d_j$ trong mỗi nửa không vượt $r$. Chia xen kẽ tối đa 12 nhóm thành hai danh sách, mỗi danh sách tối đa 6 nhóm. Bỏ các tiền tố đã vượt quỹ số nguyên hoặc vượt $r$. Sắp từng danh sách theo tổng $d_j$. Mỗi hàng bên trái chỉ cần ghép với một đoạn đầu bên phải, tìm bằng tìm kiếm nhị phân. Kiểm quỹ số nguyên một lần nữa rồi trừ phần hạn mức chắc chắn chưa dùng. Tính trực tiếp dòng vốn, phần vượt cầu và cực tiểu theo đường biên cho các cặp còn lại.

Nếu điểm tốt nhất đã đạt ít nhất $U-r$ với khoảng đệm số học thì các cặp chưa xét không thể tốt hơn. Nếu chưa đủ, tăng gấp đôi bề rộng, với ngưỡng cuối bao trùm khoảng cách tới cận trên. Lựa chọn rỗng luôn khả thi và cho điểm 0. Đệm tính toán $10^{-7}$ không thay dung sai của bộ kiểm gốc. Với mỗi lô tối đa 16.384 cặp, số cặp tích lũy được giới hạn ở 120 triệu. Khi vượt giới hạn, mã dừng và không trả một nghiệm chưa chứng nhận. Thời gian xấu nhất vẫn có thể tăng theo hàm mũ. Cận dùng số thực trên mô hình hữu hạn, không bảo đảm điểm ngoài mẫu.

**Kiểm độc lập.** Hàm `audit` được nhập nguyên trạng từ `pilots.deposits.api`. [Cây kiểm](../../pilots/deposits/proof.py) dựng lại hệ số từ lát cắt từng nhóm và xét tiền tố theo thứ tự số lựa chọn còn lại. Nó không gọi bộ giải ghép cặp. Ở hạt sự cố, mô hình danh nghĩa xét 579.834 cặp tích lũy qua bốn bề rộng, tính đầy đủ 16.258 cặp, có thể trùng giữa các lượt. Bộ kiểm gốc xét 134.590 nhánh và tính trực tiếp 10.551 lá. Với mô hình bền vững, các con số tương ứng là 189.576 cặp, 892 cặp, 34.446 nhánh và 675 lá.

## Chạy lại

Từ thư mục gốc, dùng môi trường đã khóa của dự án và một luồng tính toán.

```powershell
.venv/Scripts/python.exe -B -m repair.deposits.diagnose
.venv/Scripts/python.exe -B -m repair.deposits.development
.venv/Scripts/python.exe -B -m pytest -p no:cacheprovider repair/deposits pilots/deposits -q
```

Lệnh đầu chỉ tái hiện ca sự cố. Lệnh hai chạy [30 hạt phát triển](development.json) từ 4501 đến 4530, mỗi hạt đủ ba điều kiện, đối chiếu sáu chính sách với [bảng đã khóa](../../pilots/deposits/by_seed.csv). Các hành động, mục tiêu và cả 540 điểm trùng hoàn toàn. Tất cả 90 bản ghi đã qua kiểm gốc sau khi mã hóa và đọc lại JSON. Cả 30 mã băm quyết định thay đổi vì chứng nhận chứa giá đối ngẫu mới. Không dùng mã cũ thay cho chứng nhận mới. Hai lượt tái lập cho hai tệp JSON trùng từng byte. Ở lượt sau, trung vị tạo bản ghi 0,067 giây và kiểm 0,077 giây, tối đa lần lượt 0,373 và 0,102 giây. Đây là phép đo cục bộ.

Lệnh ba qua 53 ca, gồm 12 ca của bản sửa và 41 ca gốc. Kiểm trên 18 bài theo dữ liệu khách nhỏ và 60 bảng chi phí giả tự dựng bằng liệt kê toàn bộ, cùng các trường hợp sát quỹ, quần thể rỗng, giá lỏng, hết ngân sách kiểm tra, thay nghiệm rồi tính lại hàm mục tiêu, sổ tiền và mã băm. Ba lệnh đều thoát mã 0. Đây là kiểm tra kỹ thuật trước xác nhận độc lập.
