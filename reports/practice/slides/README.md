# Phòng tập bảo vệ thuật toán

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

[PowerPoint 15 trang](Defense_Brief.pptx) · [Nguồn dựng](build.mjs) · [Bộ tự học 12 bài](../../../docs/practice/index.html) · [Hướng dẫn tổ chức](../../../training/defense/README.md)

## Dùng trong câu lạc bộ hoặc buổi luyện phỏng vấn

Chọn một người bảo vệ, một người phản biện và một người ghi lại thời điểm chốt nếu nhóm đủ đông. Mỗi lượt gợi ý 10 phút. Dùng trang 2 để chọn bài, trang 3 để phân thời gian. Lần đầu chiếu, chỉ mở trang đề. Sau khi người học chốt trên giấy hoặc trên trang tự học, đưa riêng phiếu mở sau. Đợi người học tính xong rồi mới chuyển sang trang đối chiếu. Khi tự học, lưu câu trả lời đầu trước khi xem phần sau.

Trang ghi chú của PowerPoint có lời dẫn và vị trí nguồn. Mục lục dưới đây dẫn tới đúng phần của ba phiếu. Các tệp nguồn là Markdown và JavaScript nên không có số trang cố định. Bảng ghi số trang PowerPoint, mục bài và dòng bắt đầu trong phiên bản dùng để dựng.

| Trang | Bài và phần phải chốt | Đề | Mở sau | Lời giải |
|---|---|---|---|---|
| 4–5 | P08, chọn giữ X hoặc chia đôi và ghi 4 ô số | [Dòng 41](../../../training/defense/questions.md#p08) | [Dòng 7](../../../training/defense/reveal.md#p08) | [Dòng 37](../../../training/defense/answers.md#p08) |
| 6–7 | P09, chỉ ghi quy tắc nhận việc và cách đếm | [Dòng 54](../../../training/defense/questions.md#p09) | [Dòng 11](../../../training/defense/reveal.md#p09) | [Dòng 47](../../../training/defense/answers.md#p09) |
| 8–10 | P10, hai danh sách độc lập và 2 ô lãi dự báo | [Dòng 64](../../../training/defense/questions.md#p10) | [Dòng 25](../../../training/defense/reveal.md#p10) | [Dòng 57](../../../training/defense/answers.md#p10) |
| 11–12 | P13, lịch tiếp quỹ và 4 ô số | [Dòng 96](../../../training/defense/questions.md#p13) | [Dòng 40](../../../training/defense/reveal.md#p13) | [Dòng 87](../../../training/defense/answers.md#p13) |

Trang 13 đổi vai theo từng bài. Trang 14 áp dụng [thang tự chấm](../../../training/defense/README.md#tự-chấm-từng-bài-theo-thang-100) ở dòng 77 cho một bài làm P09 giả định. Tổng 75/100 là ví dụ do người hướng dẫn đặt. Phần mềm chỉ đối chiếu ô số. Phải tự đánh giá lý do và chứng cứ. Trang 15 hướng dẫn mở lần lượt các phiếu từ dòng lệnh.

**Gợi ý phản biện.** Nếu chọn khác đáp án, hãy tính các ô chấm theo lịch hoặc danh sách chuẩn rồi ghi thêm kết quả phương án riêng. Người hỏi cần yêu cầu chỉ ra dòng dữ liệu làm thay đổi quyết định. Dù đạt ngưỡng gợi ý 80/100, vẫn làm lại nếu xem trước dữ kiện, tự bỏ ràng buộc, xóa việc tồn, nhầm cận với lợi ích đã thu hoặc suy kết quả mô phỏng cho đơn vị thật.

## Tái kiểm

Dùng Python 3.10 trở lên tại thư mục gốc. Đổi biến `$py` nếu môi trường dự án nằm ngoài thư mục này. Ba lệnh đầu đọc từng phiếu theo thứ tự trình bày. Các lệnh sau dùng cho người soát số sau buổi luyện tập.

```powershell
$py = ".venv/Scripts/python.exe"
& $py -B -S -X utf8 -m training.defense --case P10 --ask
& $py -B -S -X utf8 -m training.defense --case P10 --reveal
& $py -B -S -X utf8 -m training.defense --case P10 --answer
& $py -B -S -X utf8 -m training.defense
& $py -B -S -X utf8 -m training.defense.publish
& $py -B -S -X utf8 -m unittest training.defense.test_readback training.defense.test_publish
```

Dữ liệu [exercises.js](../../../docs/practice/exercises.js) có SHA-256 `4f0942a873bec4f37f0e25c11bc37739b49348e809a24b3e021cd5b774ec85c6`. Nguồn dựng kiểm đúng dấu tệp, đọc JSON và tính lại riêng 26 ô từ bảng đầu vào và quy ước trong đề. Khi thay phiên bản phải rà cả nội dung bằng lời trước khi chủ động cập nhật dấu. Xem thêm [phép tính của bộ bài](../../../training/defense/proofs.py).

| Bài | Cách thử độc lập khi dựng | Điều cần kiểm tra sau khi chốt |
|---|---|---|
| P08 | Tính lỗ theo từng hàng và thử sắp riêng hai cột | Với phương án chia đôi, đuôi tăng từ 4 lên 8 triệu đồng, điểm từ 3 xuống 1. Giữ X được 2 điểm. |
| P09 | So mốc trở lại với lúc kỹ năng 1 rảnh | Phút 361 là mốc giả định. Giới hạn 360 chỉ cho B hoàn tất. Khi B ngắn hơn một phút thì cả hai đều kịp. |
| P10 | Duyệt người và ngày, so hiệu hai nhánh, cộng bình phương sai số | Phần Brier tăng thêm là 1/1875 và 0,01. Lãi kỳ vọng chấm theo danh sách chuẩn là −2 và 4 nghìn đồng. |
| P13 | Liệt kê bỏ qua và hai ngày với năm mức tồn nguyên ở từng mức phí | Phí 7 cho lịch chuẩn D1 đến 3 bó. Phí 9 chọn bỏ qua khi hòa. Theo cầu mở sau, hai mức chi ở phí 7 là 27 và 35 nghìn đồng. |

## Dựng lại

Giữ nhận diện bộ lập lịch P01 với nền xanh đậm, điểm nhấn xanh bạc hà, phông Segoe UI và [biểu trưng dự án](../../../docs/mark.svg). Cần Node.js 24, môi trường Presentations có `container_tools`, Python đi kèm công cụ kiểm gói và các gói Node `@oai/artifact-tool`, `sharp`, `jszip`. Đặt `SKILL_DIR` thành đường dẫn tới thư mục chứa `container_tools`, `RUNTIME_NODE_MODULES` tới thư mục thư viện Node, `RUNTIME_NODE` và `RUNTIME_PYTHON` tới tệp thực thi tương ứng.

```powershell
$env:LAB_PYTHON = (Resolve-Path $py).Path
$env:PYTHONDONTWRITEBYTECODE = "1"
$env:OPENBLAS_NUM_THREADS = $env:OMP_NUM_THREADS = $env:VIPS_CONCURRENCY = "1"
$env:UV_THREADPOOL_SIZE = $env:RAYON_NUM_THREADS = "1"
$env:TMP_DIR = Join-Path $PWD ".cache/practice175"
New-Item -ItemType Directory -Path $env:TMP_DIR -Force | Out-Null
& $env:RUNTIME_NODE reports/practice/slides/build.mjs review01
```

Chọn tên lượt mới nếu `review01` đã tồn tại. Tệp mới ở `.cache/practice175/review01/output/Defense_Brief.pptx`, giữ nguyên bản bàn giao. Các tệp `proof.json`, `content.json`, `validation.json` lưu số tính lại, nội dung và biên bản kiểm gói. Để xuất ảnh kiểm tra bằng PowerPoint trên Windows, dùng cùng tên lượt.

```powershell
$folder = Join-Path $env:TMP_DIR "review01"
$app = New-Object -ComObject PowerPoint.Application
$deck = $app.Presentations.Open((Join-Path $folder "output/Defense_Brief.pptx"),-1,0,0)
try {
    foreach ($slide in $deck.Slides) {
        $slide.Export((Join-Path $folder ("ppt"+$slide.SlideIndex+".png")),"PNG",1280,720)
    }
} finally {
    $deck.Close()
}
```

## Bản đã kiểm

- Đã khớp 62 kết quả của 12 bài, kiểm tệp hiển thị và chạy 10 phép thử đọc lại, xuất dữ liệu. Đã chạy cả ba lệnh đọc từng phiếu cho bốn bài trọng tâm.
- Đã xem đủ 15 trang bằng PowerPoint ở 1280 × 720, so bảng, biểu đồ, 60 ý ghi chú, nguồn và dòng mô phỏng. Trên bản sao, đã sửa ô đầu và cuối ở tám bảng, thay dữ liệu bảng tính nhúng ở trang 5 và dịch một thành phần bố cục chung, lưu và mở lại để kiểm tra.
- Chưa kiểm thao tác trình duyệt hoặc phần mềm trình chiếu khác. Bộ bài tự học có sẵn đáp án, việc tách phiếu chỉ hỗ trợ tập luyện. Chưa có căn cứ suy rộng kết quả ra ngoài các tình huống này.
- SHA-256 của bản PowerPoint đã kiểm là `53155e5d2588c105933c6981a8bf93bc9dd06ad2ee691e431a947f526f1ea1f6`. Khi dựng lại cần so nội dung vì siêu dữ liệu của gói có thể thay đổi.
