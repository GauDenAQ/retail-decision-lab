# Bàn điều phối

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Bạn đang giữ một lịch 30 ngày. Một nhân viên vắng mặt, quỹ chỉ còn 80% và một số khách vừa rút đồng ý. Bạn giữ việc nào, thay việc nào, và khi nào nên dừng?

[Thử trên trình duyệt](https://gaudenaq.github.io/retail-decision-lab/desk/) · [Bằng chứng 400 tình huống](../dispatch/evidence/REPORT.md) · [Mô hình](../dispatch/CONTRACT.md) · [Kiểm giao diện](AUDIT.md) · [Sổ trên máy](LEDGER.md)

## Dùng ở đâu?

| | Web công khai | Máy cá nhân |
|---|---|---|
| Tình huống | 3 danh mục × 4 biến động đã tính sẵn | Cùng 12 ví dụ và tự đặt hạt, quỹ, người vắng, nhóm chặn |
| Chốt hoặc dừng | Chỉ trong trang đang mở | Sổ SQLite, kiểm soát phiên bản, mở lại được |
| Dữ liệu | Mẫu công khai. Tệp kết quả chỉ tải khi chốt | Máy tự sinh. API không trả điểm cuối kỳ trước khi có lựa chọn |
| Tải xuống | CSV đã lọc, JSON cả sáu lịch | Thêm mã lượt, trạng thái và thời gian UTC trong JSON |

Cài môi trường theo [hướng dẫn chung](../README.md). Từ gốc dự án, dùng `python -m desk` để mở thẳng ứng dụng. Trên Windows có thể chạy `Open_Lab.cmd` rồi chọn **Điều phối** từ Studio. Máy chủ chỉ nghe ở 127.0.0.1. Kết thúc bằng Ctrl+C.

## Diễn tập trong ba phút

1. Mở danh mục 3701, chọn **Kết hợp**. Lịch cũ có 335 việc. NV07 vắng và quỹ còn 1.320.000 đồng. Trong 1.000 hồ sơ, 60 mã bị chặn. Có 52 mã từng đồng ý liên hệ và 8 mã vốn chưa đồng ý. Cần hủy 16 việc đã xếp cho các mã bị chặn.
2. Chọn **Tính phí khi xếp**, mở phép tính và so với **Lập từ đầu**. Điểm dự báo cao hơn 8.422 đồng. Mở chú thích **Đổi đề xuất**, xem một khách đổi kênh, rồi kiểm cột phí trong CSV. Một lượt đổi nhân viên không chịu thêm phí nếu đã chịu phí đổi đề xuất.
3. Chốt một lịch. Ở đây phương án ban đầu dự báo tốt hơn lại thua 7.277 đồng sau thực chi. Kết quả đã chốt không đổi khi bạn bấm xem một phương án khác. Không dùng một ví dụ này để ước lượng lợi ích trung bình.
4. Thử lại và chọn **Tạm dừng** nếu chưa xác minh mức phí. Lý do được ghi riêng. Sáu kết quả sau đó là tình huống giả định. Không chấm điểm việc chờ vì chưa có mô hình chi phí chờ.

## Kiểm thử có thể tự làm

Đặt hạt 4417, quỹ 79%, NV01 và NV07 vắng, rút đồng ý 0%, loại thêm mã 0001 và 0008. Kiểm tra dòng đầu hiện hai khách bị chặn và không có ai rút đồng ý. Ở phương án tính phí khi xếp, chọn **Đổi đề xuất**. Bảng có 23 dòng, tổng phí 4.600 đồng. Thử chốt ở hai cửa sổ đang mở cùng một mã lịch. Cửa sổ thứ hai phải đọc lại lịch sử nếu cửa sổ đầu đã ghi quyết định.

CSV dùng mã KH0001 cho người đầu tiên, nhân viên đầu tiên là NV01. Tệp JSON dùng chỉ số bắt đầu từ 0. Mỗi hàng lịch là danh sách `[khách, sản phẩm, vùng, kênh, người phụ trách hoặc null, phút, giá trị trước phí đổi, tiền giữ chỗ]`. `viewed` là phương án đang xem lúc xuất, `choice` là quyết định đã lưu hoặc null. Tên bắt đầu bằng `hold_` là mã lý do tạm dừng. Cột giá trị đã trừ chi phí kênh.

## Đọc lại hồ sơ tải xuống

```powershell
python -m desk.receipt rdl-4417-custom-candidate.json
python -m desk.receipt rdl-4417-custom-candidate.json --local
python -m desk --verify
python -m desk.examples
```

Thay tên tệp bằng đường dẫn đến JSON đã xuất. Lệnh đầu dựng lại những gì trình duyệt đã hiển thị từ hạt và điều kiện, kiểm cả sáu lịch và số tiền nếu có. Chỉ nhận hồ sơ mô phỏng theo đúng cấu trúc. Nếu bộ giải trên môi trường khác trả một lịch hòa nhưng không giống hệt, lệnh sẽ báo không xác minh được.

**Giới hạn của bằng chứng.** Một tệp rời không chứng minh ai chọn lịch hay khi nào. Cờ `--local` kiểm thêm trạng thái hiện tại của cùng mã lượt trên máy đã tạo. Bản tải lúc chưa chọn sẽ không còn khớp sổ sau khi chốt. Lệnh `--verify` kiểm cấu trúc và tính liên tục của sổ. Để giải lại một ca đã lưu dùng `python -m desk --replay MA_LUOT` với mã đủ 32 ký tự ở cuối trang. Lệnh cuối trong khối ví dụ giải lại 12 tình huống công khai.

## Phạm vi sử dụng

Đây là ứng dụng thực hành một người. Kết quả giả định nằm trong tệp công khai hoặc sổ cục bộ. Mục đích ẩn điểm trước khi chốt là tạo bài tập. Bất kỳ ai đọc được các tệp đó đều có thể xem số liệu. Không có định danh, ký duyệt, phân quyền, kết nối ngân hàng hoặc phát lệnh. Không nhập dữ liệu thật. P04 chỉ xếp việc rà soát. [Biên bản kiểm tra đồng thời và đối chiếu từng khách](../quality/desk_review/README.md).
