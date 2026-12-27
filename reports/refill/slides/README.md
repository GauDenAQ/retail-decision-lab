# P13 · Tiếp quỹ cho mạng lưới ATM

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

[Bản trình chiếu](Refill_Brief.pptx) gồm 14 trang. Phần ghi chú có 55 ý thuyết trình và vị trí tra nguồn. [Bảng ánh xạ số liệu](manifest.json) ghi tên tệp, trường dữ liệu, quy tắc tính và nguồn theo từng trang. Bản dựng dùng nhận diện của [bộ lập lịch P01](../../scheduling/slides/Scheduling_Brief.pptx).

## Luyện phỏng vấn

- Trang 2–3 bắt đầu ở máy 65. Dùng 28 bó tồn đầu và 29 bó nạp thêm để giải thích vì sao máy chỉ giao được 57 bó. Tách nhu cầu dùng để chấm khỏi phần giao dịch quan sát được khi lập lịch.
- Trang 4 kể thí nghiệm cũ, so `locked-72-150` với `menu-72-150`. Trang 5–6 giải thích thời điểm quan sát và hai thay đổi trong thiết kế mới.
- Trang 7–9 so `p180-w75-c1-s1` với `p180-w75-c0-s0`. Khi nhu cầu bật tăng, lịch chính đạt thêm 3 kỳ và tốn thêm 2.647 nghìn đồng mỗi kỳ. Trang 10 chuyển sang đối chứng lịch sử `joint-180-150`. Cũng trên hướng bật tăng, lịch chính đạt thêm 11 kỳ và rẻ hơn 271,47 nghìn đồng mỗi kỳ. Hai kết quả trả lời hai câu hỏi khác nhau.
- Trang 11–14 trình bày giới hạn ở từng máy, phép tính biết trước, phạm vi kiểm chéo và thiết kế cần đo tiếp. Toàn bộ 32 kỳ đã dùng trong phát triển, kể cả 4 kỳ chọn tham số. Ba hướng của một kỳ dùng chung hồ sơ. Kết quả chưa xác nhận ngoài mẫu.

## Kiểm số từ gốc kho

Dùng Python trong môi trường dự án có NumPy. [build.py](build.py) kiểm SHA-256 của các tệp trong bảng ánh xạ, chuẩn hóa CRLF thành LF cho tệp văn bản và giữ nguyên byte hai kho nén. Sau đó dựng lại trường hợp máy 65, kiểm dòng tiền, số kỳ đạt, chi phí, phân bố thiếu tại máy và các kết quả cận đã lưu. Nếu nguồn đổi, xem lại nội dung liên quan trước khi cập nhật dấu. Không tự động chấp nhận phiên bản mới.

```powershell
$py = ".venv/Scripts/python.exe"
& $py -B -X utf8 reports/refill/slides/build.py --check
& $py -B -X utf8 -m quality.contingent_review.case
& $py -B -X utf8 -m quality.contingent_review --solve --verbose
```

Lệnh cuối là bước kiểm chéo đầy đủ, tách khỏi dựng slide. Lần chạy khi bàn giao đã trả mã 0, khớp 2.208 lượt, 5.564.160 ngày-máy, 8.832 mốc và 3.456 đoạn của 9 lịch mới, gồm 1.984 bài phân biệt. Bộ kiểm chấm lại 14 lịch cũ từ hồ sơ lưu. Cận biết trước ở trang 12 lấy từ [bảng chẩn đoán](../../../research/contingent_refill/diagnostics.json), đối chiếu từng kỳ với ngưỡng thiếu. Lệnh dựng không giải lại bài toán cận.

## Dựng lại

[Bố cục và nội dung](build.mjs) cần Node.js 24, các gói `@oai/artifact-tool`, `sharp`, `jszip`, phông Segoe UI và môi trường dựng có các tiện ích `container_tools`. Dùng biến `RUNTIME_NODE` và `RUNTIME_PYTHON` trỏ tới tệp thực thi trong môi trường này, `RUNTIME_NODE_MODULES` trỏ tới thư mục thư viện Node và `SKILL_DIR` tới thư mục chứa `container_tools`. Phần dựng dùng [biểu trưng](../../../docs/mark.svg) có sẵn trong kho. Không cần môi trường này khi chỉ mở PowerPoint hoặc thực hiện bước kiểm số ở trên.

```powershell
& $py -B -X utf8 reports/refill/slides/build.py review01
```

Chọn tên khác nếu lượt đã tồn tại. Bản dựng mới nằm tại `.cache/refill200/review01/output/Refill_Brief.pptx`. Chương trình giữ nguyên bản bàn giao. `recomputed.json`, `content.json` và `validation.json` trong thư mục lượt ghi lại số đối chiếu, nội dung và kết quả kiểm gói. Có thể xuất ảnh bằng PowerPoint trên Windows.

```powershell
$folder = Join-Path $PWD ".cache/refill200/review01"
$app = New-Object -ComObject PowerPoint.Application
$deck = $app.Presentations.Open((Join-Path $folder "output/Refill_Brief.pptx"),-1,0,0)
try {
    foreach ($slide in $deck.Slides) {
        $slide.Export((Join-Path $folder ("ppt"+$slide.SlideIndex+".png")),"PNG",1280,720)
    }
} finally {
    $deck.Close()
}
```

## Kiểm bản bàn giao

Đã mở bằng PowerPoint, xuất và xem đủ 14 trang, kiểm tràn chữ, đối chiếu ghi chú và số trong bảng, chuỗi biểu đồ với sổ tính nhúng. Đã thử sửa 5 bảng, 3 biểu đồ và bố cục chung trên bản sao, lưu rồi mở lại. Khi thay dữ liệu biểu đồ cần tự cập nhật các câu nhận xét liên quan.

SHA-256 bản bàn giao là `944e37ea4ddcd28458b11fd917504cf1bbab020a1a3a0bf7fe63cfbfac31ef69`. Dựng lại có thể thay đổi siêu dữ liệu gói. Đối chiếu nội dung, nguồn và số liệu khi so hai lượt dựng.
