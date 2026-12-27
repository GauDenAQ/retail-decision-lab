# P04 · Dự phòng vốn theo vùng

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

[Bộ trình chiếu](Reserve_Brief.pptx) gồm 13 trang có ghi chú và nguồn. [Phần kiểm số](build.py) đọc bằng chứng tại chỗ. [Phần trình bày](build.mjs) dựng trang, bảng, biểu đồ và ghi chú. Đơn vị tiền là nghìn đồng trên 3.000 hồ sơ trong 12 tháng. Mọi hiệu dưới đây lấy phương án theo vùng trừ phương án siết đều.

## Cách dùng khi phỏng vấn

- Trang 1–2 nêu đánh đổi. Điểm trung bình tăng 106,14 và mức thiếu ở 5% lượt xấu nhất tăng 355,08. Hai đại lượng dùng các lượt chấm khác nhau.
- Trang 3–4 giải thích cách lập phương án, mốc chốt quyết định và thời điểm kiểm. Hãy phân biệt ngưỡng hiệu chỉnh 37 trên 1.024 lượt với ngưỡng xác nhận 38 trên 1.000 danh mục.
- Trang 5–7 trình bày hai cổng. Mỗi cách đều phải qua cổng rủi ro. Có 28 biến cố khi siết đều và 33 biến cố khi dự phòng theo vùng. Cận dưới một phía 95% của hiệu điểm ghép cặp là +88,58 theo xấp xỉ t. Đơn vị phân tích là danh mục, mỗi danh mục góp một hiệu trung bình trên ba kịch bản.
- Trang 8–10 kiểm tra điều dễ bỏ sót. Hãy cho người nghe dự đoán mức thiếu đuôi ở vị trí 19 và 757 trước khi đọc bảng. Đây là ví dụ chọn sau khi xem kết quả. Các phép đổi luật sinh là chẩn đoán ngoài hai cổng.
- Trang 11–13 đặt câu hỏi về cách lấy mẫu và khả năng giải lại trên máy khác. Cấu hình Haswell khớp trên 10 danh mục diễn tập. Chưa có căn cứ từ đó để kết luận tương tự cho toàn bộ lô xác nhận. Bài tập cuối là đề xuất cách kiểm so sánh hai phương án ở cùng mức rủi ro trên mẫu mới.

## Phạm vi bằng chứng

Đối chiếu [giao thức](../../../research/reserve_trial/PROTOCOL.md), [bản khóa](../../../research/reserve_trial/FREEZE.json), [thông tin lô](../evidence/manifest.json), [danh sách theo thứ tự](../evidence/reserve-plan.json) và [nhật ký thực thi](../evidence/reserve-execution.jsonl). Nhật ký ghi nhận đợt đầu và cuối ngày 27/12/2026 lúc 07:41:59 và 09:03:42 UTC. Quy tắc yêu cầu cam kết trước khi đo. Các tệp này tự thân chưa xác minh giờ công bố cam kết hay tính ngẫu nhiên của cách chọn mẫu.

Từ [bảng điểm](../evidence/scores.csv), chương trình đối chiếu 15.000 dòng theo thứ tự, các giới hạn có trong bảng, phí vốn, điểm từng kịch bản, thống kê ghép cặp, ngưỡng và hai cổng với [bản tổng hợp](../evidence/summary.json). Mã SHA-256 sau khi chuẩn hóa CRLF thành LF của bản tổng hợp là `8388e8c60439ee0d6ee81ac4119fd5a3a0b4410f1d79c49e68cb956df33ba04f`. Bảng điểm có mã `0c6ffc988470507cb1d8f599c0c6a903d2b2c750b67d17ad79d5714915fb05af`.

Bản dựng chỉ tổng hợp lại mức thiếu đuôi từ cột `aux_es95_k`. Dữ liệu từng cú sốc và lịch đầy đủ nằm ngoài bộ báo cáo. Ba lần kiểm chứng thư, nguồn gốc và chạy lại nghiêm ngặt trong ghi chú trang 4 trích từ nhật ký hậu kiểm, cùng mã thoát 0 và cùng dấu cuối. Lệnh dựng không chạy lại các phép kiểm đó hay bộ giải. Đọc thêm [phép thử hữu hạn](../../../quality/reserve_finite/README.md) và [đối chiếu môi trường](../../../quality/reserve_portability/README.md). Lần kiểm đầu dùng [dữ liệu diễn tập](../../../quality/reserve_portability/observed.json), hai lần tiếp theo lấy thông tin từ biên bản.

## Kiểm số

Từ gốc kho, dùng môi trường dự án có SciPy. Bản bàn giao dùng CPython 3.10.7 và SciPy 1.15.3.

```powershell
$py = ".venv/Scripts/python.exe"
& $py -B -X utf8 reports/reserve/slides/build.py --check
```

## Dựng lại

Giữ nhận diện bộ kiểm tra sức chịu đựng với nền xanh đậm, điểm nhấn xanh bạc hà, phông Segoe UI và [biểu trưng dự án](../../../docs/mark.svg). Cần Node.js 24, môi trường Presentations có `container_tools`, Python đi kèm công cụ kiểm gói và các gói Node `@oai/artifact-tool`, `sharp`, `jszip`. Đặt `SKILL_DIR` thành đường dẫn tới thư mục chứa `container_tools`, `RUNTIME_NODE_MODULES` tới thư mục thư viện Node, `RUNTIME_NODE` và `RUNTIME_PYTHON` tới tệp thực thi tương ứng.

```powershell
& $py -B -X utf8 reports/reserve/slides/build.py review01
```

Chọn tên lượt mới nếu `review01` đã tồn tại. Tệp mới ở `reports/reserve/slides/.cache/qa184/review01/output/Reserve_Brief.pptx`, giữ nguyên bản bàn giao. Các tệp `recomputed.json`, `content.json`, `validation.json` lưu số tính lại, nội dung và biên bản kiểm gói. Để xuất ảnh kiểm tra bằng PowerPoint trên Windows, dùng cùng tên lượt.

```powershell
$folder = Join-Path $PWD "reports/reserve/slides/.cache/qa184/review01"
$app = New-Object -ComObject PowerPoint.Application
$deck = $app.Presentations.Open((Join-Path $folder "output/Reserve_Brief.pptx"),-1,0,0)
try {
    foreach ($slide in $deck.Slides) {
        $slide.Export((Join-Path $folder ("ppt"+$slide.SlideIndex+".png")),"PNG",1280,720)
    }
} finally {
    $deck.Close()
}
```

## Bản đã kiểm

Bản bàn giao có SHA-256 `3fcc402069a4a8d9aebf400bbda8e0186c26ac2a9b8165c7d6f476d8c89a6cee`. Khi dựng lại, đối chiếu nội dung và số liệu vì siêu dữ liệu trong gói có thể đổi.

- Đã xuất và xem từng trang bằng PowerPoint ở 1.280 × 720. Kiểm vùng chữ và ô bảng không phát hiện tràn.
- Đã kiểm 13 ghi chú với 54 ý thuyết trình, nguồn, nhãn mô phỏng, 6 bảng và 2 biểu đồ. Số liệu của hai sổ tính nhúng khớp các chuỗi hiển thị sau làm tròn.
- Đã thử trên bản sao bằng cách đổi bố cục chung, sửa ô đầu và cuối mỗi bảng, sửa dữ liệu trong cả hai sổ tính, lưu và mở lại. Khi sửa dữ liệu biểu đồ, cần tự cập nhật các con số viết trong tiêu đề và lời bình.
