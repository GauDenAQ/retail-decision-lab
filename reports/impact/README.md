# P10 · Nên dành ngân sách giữ chân cho ai?

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Dùng vào việc gì?** So sánh chính sách khi chi phí và hành động bị giới hạn. Một danh sách dự báo có lợi có thể lỗ sau khi tác động suy giảm. Chương trình chỉ dùng hồ sơ phát sinh trong mô phỏng.

[Mở ứng dụng](https://gaudenaq.github.io/retail-decision-lab/impact/) · [Báo cáo Word](word/Impact_Review.docx) · [Bản trình chiếu](slides/Impact_Brief.pptx) · [Bài thực hành](../../training/impact/README.md)

## Kiểm một nhận định

| Muốn kiểm điều gì? | Nguồn | Phạm vi |
|---|---|---|
| Mô hình phần dư có hơn ba hồi quy riêng? | [Giao thức](../../research/uplift/PROTOCOL.md), [kết quả](../../research/uplift/README.md) | 100 danh mục mới, mỗi danh mục 4.096 hồ sơ, thời hạn 90 ngày. Dùng xác suất ẩn để chấm. |
| Nếu chỉ quan sát một hành động thì sao? | [Kiểm độc lập](../../quality/uplift_confirmation/README.md) | Khoảng ước lượng dựa trên nhật ký còn chứa 0. Không khẳng định hai mô hình tương đương. |
| Tăng quỹ làm dự báo tốt hơn liệu có lợi? | [Dữ liệu quét quỹ](../../quality/impact_frontier/README.md) | 32 mẫu phát triển, 1.537 mức quỹ. 8.094 trong 49.152 bước tăng quỹ làm giảm kỳ vọng của lịch T. Các bước cùng mẫu phụ thuộc nhau. |
| Có khớp trên các máy? | [Phát lại](../../quality/impact/REPLAY.md) | Tách việc trùng quyết định khỏi việc trùng từng byte. |

## Đối chiếu tại chỗ

Trong ứng dụng, mở danh mục 8801. Giữ T và quỹ 3.072.000 đồng. Chọn **Ghim mốc so sánh**, **+4.000**, **Xem hồ sơ thay đổi**. Hồ sơ 41030 được thêm vào lịch. Tải CSV để lưu dự báo. Chốt lịch, chuyển qua từng kịch bản và tải lại CSV. Đối chiếu hai cột `sim_expected_net_vnd` và `pin_expected_net_vnd`. Điểm của hai lịch dùng cùng xác suất ẩn, chỉ thay hành động và chi phí.

Khi đổi mô hình sau khi ghim, phần dự báo của cả hai lịch dùng mô hình đang chọn. Khi đổi danh mục, chương trình xóa mốc ghim. [Lệnh chạy đủ 32 danh mục](../../impact/README.md).

## Kiểm bản bàn giao

Có 12 trang Word, 14 bảng, 2 biểu đồ có bảng tính nhúng và 16 slide với ghi chú, 3 biểu đồ có thể sửa số liệu. Đã render và kiểm bố cục trên Microsoft Office 16.0. Xem [nguồn Word](word/README.md), [nguồn PowerPoint](slides/README.md) và [kết quả kiểm slide](slides/QA.md). Từ gốc kho đã cài phụ thuộc, chạy các lệnh sau.

```sh
python -m impact.examples --check
python -m quality.impact_frontier --check
node --test quality/impact/test_solver.cjs quality/impact/test_client.cjs
python reports/impact/slides/verify.py
python tools/check_public.py
```
