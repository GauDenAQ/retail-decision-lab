# Phiếu quyết định · kiểm nhận một ngày vận hành P09

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Có thể diễn tập lô sạch. Dừng lô lỗi và lô thiếu công suất.** Không tiếp nhận dữ liệu ngoài và chưa có quyết định triển khai. Ngày minh họa dùng hạt phát triển 3401. Luồng base bắt đầu lúc 20:00 UTC+07 ngày 30/09/2026, kết thúc 06:00 hôm sau. Tất cả bảng do chương trình tính lại.

## 1. Có thể nhận lô nào?

| Lô night, base | Trạng thái | Hồ sơ | Người | Lượt | Dòng lỗi hồ sơ / người / lượt | Công gốc / phút hữu dụng |
|---|---|---:|---:|---:|---:|---:|
| clean | READY | 750 | 68 | 850 | 0 / 0 / 0 | 20270 / 23460 |
| dirty | BLOCK_DATA | 749 | 68 | 850 | 8 / 3 / 46 | Dừng trước đo |
| overload | BLOCK_LOAD | 750 | 34 | 811 | 0 / 0 / 0 | 20270 / 11730 |

Lô thiếu người hụt ít nhất **8540 phút** ngay cả khi bỏ qua sửa và hạn. Không nới chuẩn để chạy tiếp. Lô lỗi phải sinh lại. Một lỗi khóa có thể kéo theo nhiều lỗi tham chiếu, không cộng số lần vi phạm thành số dòng mất.

### Lỗi trong lô dirty

| Mã quy tắc | Số lần |
|---|---:|
| header.jobs_count | 1 |
| header.source_mismatch | 1 |
| jobs.duplicate | 1 |
| jobs.duplicate_original | 1 |
| jobs.duration | 1 |
| jobs.fields | 1 |
| jobs.no_initial | 1 |
| jobs.skill | 1 |
| jobs.timestamp | 1 |
| jobs.window | 1 |
| staff.break | 1 |
| staff.shift | 1 |
| staff.skill | 1 |
| visits.duplicate | 1 |
| visits.duplicate_original | 1 |
| visits.duration | 1 |
| visits.initial_ready | 2 |
| visits.missing_rework | 1 |
| visits.orphan_job | 6 |
| visits.orphan_worker | 28 |
| visits.outside_shift | 1 |
| visits.overlap | 2 |
| visits.overlap_other | 2 |
| visits.partial | 1 |
| visits.premature | 1 |
| visits.rework_ready | 1 |
| visits.skill | 1 |

### Phân bố tải gốc của lô sạch theo giờ bắt đầu, giờ UTC+07

| Giờ | Công đến (phút) | Khả dụng (phút) | Vượt (phút) |
|---|---:|---:|---:|
| 20:00 | 555 | 2040 | 0 |
| 21:00 | 1080 | 2040 | 0 |
| 22:00 | 1010 | 1770 | 0 |
| 23:00 | 2425 | 1800 | 625 |
| 00:00 | 2405 | 4080 | 0 |
| 01:00 | 1430 | 4080 | 0 |
| 02:00 | 3755 | 1770 | 1985 |
| 03:00 | 3660 | 1800 | 1860 |
| 04:00 | 2900 | 2040 | 860 |
| 05:00 | 1050 | 2040 | 0 |

Có 4 giờ vượt công suất trong giờ. Đây là cảnh báo dồn hàng. Mỗi tập con kỹ năng đều qua điều kiện cần cả ngày. Số phút khả dụng được tính sau nghỉ. Chưa cộng nhu cầu sửa vào công đến.

## 2. Phát lại cùng hồ sơ

Baseline dùng lịch luân phiên và EDF. Reference dùng lịch tối ưu theo tải lịch sử và EDF. Adaptive_edf và candidate cùng cập nhật ca theo lượng đến đầu ngày. Candidate thêm ưu tiên người chờ lâu. Mỗi bảng dùng 750 hồ sơ gốc cho từng lịch. Cột Δ so với baseline cùng chế độ và luồng đến.

| Chế độ | Luồng | Lịch | Đúng hạn | Muộn | Tồn | SLA % | Δ hồ sơ | Δ điểm % | P95 chờ (phút) | Chờ >120 | Sửa xong / cần sửa | Công sửa (phút) |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| night | base | baseline | 472 | 90 | 188 | 62,93 | 0 | 0,00 | 157,00 | 72 | 89 / 100 | 1191 |
| night | base | reference | 664 | 13 | 73 | 88,53 | 192 | 25,60 | 97,55 | 1 | 108 / 120 | 1423 |
| night | base | adaptive_edf | 664 | 13 | 73 | 88,53 | 192 | 25,60 | 97,55 | 1 | 108 / 120 | 1423 |
| night | base | candidate | 667 | 12 | 71 | 88,93 | 195 | 26,00 | 92,00 | 1 | 109 / 119 | 1388 |
| night | shift | baseline | 656 | 86 | 8 | 87,47 | 0 | 0,00 | 145,00 | 75 | 124 / 130 | 1631 |
| night | shift | reference | 254 | 487 | 9 | 33,87 | -402 | -53,60 | 178,00 | 215 | 124 / 131 | 1631 |
| night | shift | adaptive_edf | 725 | 24 | 1 | 96,67 | 69 | 9,20 | 109,55 | 21 | 130 / 131 | 1738 |
| night | shift | candidate | 722 | 26 | 2 | 96,27 | 66 | 8,80 | 95,55 | 0 | 129 / 131 | 1723 |
| studio | base | baseline | 548 | 35 | 167 | 73,07 | 0 | 0,00 | 147,10 | 62 | 92 / 104 | 1234 |
| studio | base | reference | 700 | 7 | 43 | 93,33 | 152 | 20,27 | 72,55 | 0 | 117 / 126 | 1525 |
| studio | base | adaptive_edf | 700 | 7 | 43 | 93,33 | 152 | 20,27 | 72,55 | 0 | 117 / 126 | 1525 |
| studio | base | candidate | 700 | 6 | 44 | 93,33 | 152 | 20,27 | 85,00 | 1 | 118 / 122 | 1535 |
| studio | shift | baseline | 737 | 12 | 1 | 98,27 | 0 | 0,00 | 105,00 | 4 | 130 / 131 | 1738 |
| studio | shift | reference | 428 | 321 | 1 | 57,07 | -309 | -41,20 | 155,55 | 173 | 130 / 131 | 1738 |
| studio | shift | adaptive_edf | 742 | 8 | 0 | 98,93 | 5 | 0,67 | 83,00 | 0 | 131 / 131 | 1761 |
| studio | shift | candidate | 743 | 7 | 0 | 99,07 | 6 | 0,80 | 82,55 | 0 | 131 / 131 | 1761 |

Ở night, shift, candidate so với adaptive_edf chênh **-3 hồ sơ** và **-14,00 phút P95**. Giữ nguyên lịch điều động giúp tách tác động của thứ tự phục vụ. Số lượt sửa đã lộ có thể khác nhau khi một lịch còn nhiều hồ sơ chưa làm.

## 3. Định nghĩa nào làm thay đổi câu chuyện?

Định giá lại cùng sổ night, không xếp lại. Mọi tỷ lệ dưới đây tính theo %. Cột cuối cố ý thu nhỏ mẫu số, loại hết hồ sơ tồn.

| Luồng | Lịch | Chuẩn ≤ | Nghiêm < | Dừng 12 phút khi sửa | Chỉ lần đầu | Chỉ đã xong | Mẫu số cột trước |
|---|---|---:|---:|---:|---:|---:|---:|
| base | baseline | 62,93 | 62,13 | 64,13 | 66,53 | 83,99 | 562 |
| base | reference | 88,53 | 87,20 | 89,73 | 91,87 | 98,08 | 677 |
| base | adaptive_edf | 88,53 | 87,20 | 89,73 | 91,87 | 98,08 | 677 |
| base | candidate | 88,93 | 87,73 | 89,20 | 91,87 | 98,23 | 679 |
| shift | baseline | 87,47 | 86,67 | 90,27 | 91,47 | 88,41 | 742 |
| shift | reference | 33,87 | 33,07 | 35,87 | 39,07 | 34,28 | 741 |
| shift | adaptive_edf | 96,67 | 96,67 | 98,80 | 100,00 | 96,80 | 749 |
| shift | candidate | 96,27 | 96,00 | 96,40 | 98,53 | 96,52 | 748 |

Trong lô base, lịch gốc giữ nguyên 472 hồ sơ đúng hạn. Bỏ 188 hồ sơ tồn khỏi mẫu số làm tỷ lệ từ 62,93% thành 83,99%. Đó chỉ là thay mẫu số. Hãy chốt định nghĩa trước khi so lịch.

## 4. Đọc cùng bằng chứng Studio

Số trung bình đã công bố của [P09 trong Studio](../../evidence/REPORT.md) có đơn vị hồ sơ đúng hạn mỗi ngày. Đây là kết quả của mẫu khác, không ghép với lô 3401. Chế độ studio của bài này kiểm đối chiếu từng hành động trên đúng lô 3401, không gán điểm bình quân cũ cho lô mới.

| Luồng | Đối chứng | Candidate | Đối chứng | Hiệu |
|---|---|---:|---:|---:|
| Cơ sở | reference | 695,600 | 697,400 | -1,800 |
| Cơ sở | baseline | 695,600 | 554,740 | 140,860 |
| Cơ sở | adaptive_edf | 695,600 | 697,400 | -1,800 |
| Thay đổi | reference | 740,710 | 430,230 | 310,480 |
| Thay đổi | baseline | 740,710 | 735,290 | 5,420 |
| Thay đổi | adaptive_edf | 740,710 | 741,840 | -1,130 |

## 5. Trước một thử nghiệm riêng

Yêu cầu người duyệt chọn đồng hồ SLA, cách tính sửa và phạm vi ca. Đối chiếu một ngày khép kín, giờ nghỉ, nhân sự kỹ năng hẹp và quyền đổi ca. Nếu không phục dựng được lịch hiện tại, dừng trước so sánh. Chỉ đề xuất thử ngoại tuyến sau khi có thẩm quyền và quy trình độc lập. Không suy ra hiệu quả thật, thời gian tiết kiệm hay giá trị tài chính từ minh họa này.
