# Đối soát thống kê của năm thử nghiệm

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Trình kiểm thứ hai của nhóm dự án chỉ dùng thư viện chuẩn Python. Kiểm thử dựng dữ liệu giả và dùng SciPy, NumPy làm đối chiếu. Không đọc tập hạt xác nhận trong khi kiểm thử.

Từ gốc dự án, thay `THU_MUC` bằng thư mục chứa `observations.csv` và `summary.json`.

```powershell
.venv/Scripts/python.exe -B -m quality.adaptive.verify --folder THU_MUC
.venv/Scripts/python.exe -B -m pytest quality/adaptive -q -p no:cacheprovider
```

Lệnh đầu trả JSON và mã thoát 0 khi khớp, 1 nếu có lỗi dữ liệu. Có thể gọi `verify_folder(path)` hoặc `verify_bytes(csv_bytes, json_bytes)`, nhận ngoại lệ khi dữ liệu lỗi.

## Khóa dữ liệu và phạm vi kiểm

Theo [giao thức xác nhận](../../pilots/CONTRACT.md), một mẫu là một hạt kèm đủ ba kịch bản `base`, `shift`, `reversal`. Năm nghiên cứu có 100 hạt riêng mỗi nghiên cứu. Bảng CSV UTF-8 có dòng tiêu đề dưới đây.

```text
study,seed,scenario,method,role,score,violations,sha256
```

- Cùng khóa `study,seed,scenario` có một dòng mỗi phương pháp, cùng một dấu 64 ký tự hexa. Hai khóa khác nhau không được trùng dấu. Thứ tự dòng tùy ý. Điểm hữu hạn, số vi phạm bằng 0.
- Vai trò `candidate` và `reference` trùng tên phương pháp. Các dòng còn lại có vai trò `alternative`, gồm cả `baseline`. [Danh sách phương pháp](verify.py) cho ra 8.700 dòng, 1.500 tình huống và 500 hạt. Kiểm cả các khoảng hạt phát triển đã liệt kê trong mã.
- `summary.json` có `disclaimer` và `studies`. Mỗi nghiên cứu có `primary`, `worst`, `holm_p` và `scenarios`. Từng kịch bản có `means` cho đủ phương pháp và `paired` cho mọi phương pháp trừ ứng viên. Nếu có `rows` hoặc `observations_sha256` ở gốc thì đối chiếu số dòng hoặc mã SHA-256 của CSV chuẩn hóa CRLF thành LF.
- Có 87 trung bình điểm và 82 dãy hiệu điểm cần tính lại, gồm 5 dãy chính, 5 dãy điểm xấu nhất và 72 dãy theo kịch bản. Mỗi dãy báo `n, mean, sd, min, max, median, p10, wins, ties, losses, ci95, p_two_sided`.

## Cách tính độc lập

Ký hiệu C và R là điểm ứng viên và đối chứng chính. Điểm cao hơn tốt hơn. Trong mỗi hạt, `primary` là trung bình của ba hiệu C − R. Phép so cơ sở của báo cáo phát triển được giữ riêng trong `scenarios.base.paired.reference`. `worst` là min(C) − min(R). Với C = (−10, 50, 0) và R = (20, −40, 0), hiệu chính bằng 20, hiệu hai cực tiểu bằng 30, còn cực tiểu của ba hiệu bằng −30. Trong mỗi kịch bản, hiệu với một phương pháp là điểm ứng viên trừ điểm phương pháp ấy trên cùng hạt.

[Mã công thức](reference.py) biểu diễn các hiệu bằng phân số chính xác của số thực binary64, tính trung bình và phương sai mẫu chia cho n − 1. Trung vị lấy trung bình hai số giữa nếu n chẵn. Phân vị 10% nội suy tuyến tính ở vị trí 0,1(n − 1), đánh số từ 0. Giá trị tuyệt đối của hiệu tối đa 10⁻⁸ tính là hòa, phía trên khoảng hòa là thắng, phía dưới là thua.

Kiểm định t hai phía dùng t = trung bình / (sd / √n), bậc tự do ν = n − 1. Tính p bằng hàm beta không đầy đủ chuẩn hóa Iₓ(ν/2, 1/2) với x = ν/(ν+t²). Khai triển chuỗi dương và dùng tính đối xứng để tránh trừ hai số gần nhau khi p nhỏ. Tìm phân vị t bằng chia đôi tại p = 0,05 rồi nhân sai số chuẩn để được nửa độ rộng khoảng 95% riêng từng dãy. Khi phương sai bằng 0, khoảng và p để `null`.

Chỉ năm phép so chính thuộc họ Holm. Với p xếp tăng dần, p hiệu chỉnh ở hạng k bằng giá trị lớn nhất của (6 − j)pⱼ qua j = 1…k, chặn trên tại 1. Trường hợp phương sai bằng 0 có `holm_p=null` và vẫn giữ cỡ họ bằng 5. Không diễn giải khoảng riêng thành khoảng đồng thời.

Đối chiếu số nguyên chính xác. Dung sai thường là 32 khoảng cách giữa hai số thực biểu diễn kề nhau tại thang đo tương ứng. Khoảng t và p còn cho phép sai số tương đối 5 × 10⁻¹⁰. Không chấp nhận biến p khác 0 thành 0. Nên xuất điểm CSV đủ chữ số để đọc lại đúng số thực gốc.

## Bằng chứng và giới hạn

[63 kiểm thử](test_verify.py) trên dữ liệu tự dựng đã qua. Có ca đổi hai điểm giữ nguyên trung bình, tráo cả một kịch bản giữa hai hạt giữ nguyên mọi hiệu chính, bỏ phương pháp, làm sai trung vị, sai p và dùng sai chỉ tiêu chính. Đã thử CLI với cả bảng đủ và thiếu dòng.

Đây là kiểm tra nhất quán giữa hai tệp, không xác thực tập hạt cam kết, nguồn gốc từng mã băm hay tính khả thi của quyết định. Phải đối soát riêng với bản ghi và kế hoạch đã khóa. Một phép đổi đồng thời cả bảng và báo cáo cho ra thống kê tự nhất quán có thể qua bước này. Các kiểm thử trên dữ liệu giả không chứng minh bộ xác nhận thật đã qua.
