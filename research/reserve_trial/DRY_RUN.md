# RDL-106 · Biên bản diễn tập trước khi mở danh sách

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Chỉ dữ liệu phát triển.** Hạt 4201–4210 liên tiếp, 3.000 hồ sơ mỗi hạt. Cả hai cổng trong [summary.json](dry/summary.json) đều ghi `DISABLED`. Không tạo, đọc hay tìm kiếm lịch hạt xác nhận. Không có FREEZE.json thật. Gói sẵn sàng để điều phối và reviewer xem xét.

## Tài nguyên đo trên máy

Windows AMD64, CPython 3.10.7, NumPy 2.2.6, SciPy 1.15.3, threadpoolctl 3.6.0, psutil 7.1.3. Một luồng. Đo bằng perf_counter, process_time và đỉnh working set của tiến trình Windows. Không cộng thời gian mở trình thông dịch và nhập mô đun vào cột thời gian. Lần chạy chính từ thư mục trống, sau đó mỗi phép kiểm chạy riêng.

| Phép đo | Thời gian thực, giây | CPU, giây | Đỉnh MiB | Mã thoát |
|---|---:|---:|---:|---:|
| Sinh, giải, hiệu chỉnh, chấm, kiểm sổ và ghi 10 bản | 43,229 | 41,953 | 337,30 | 0 |
| Kiểm số, không giải | 13,487 | 13,344 | 327,13 | 0 |
| Tái giải trọn bản RDL-106 | 46,708 | 45,594 | 337,04 | 0 |
| Kiểm số và giải lại bằng các hàm gốc qua provenance | 44,923 | 43,813 | 327,27 | 0 |

Thời gian từng vị trí trong lần sinh, theo thứ tự, là 4,125 · 4,168 · 4,517 · 4,580 · 4,352 · 4,195 · 4,155 · 4,381 · 4,317 · 4,387 giây. Tổng có thêm chi phí đóng lô. [Mười bản nén](dry/records/) chiếm 122.137 byte, [bảng CSV](dry/scores.csv) 103.159 byte, tổng hợp 22.418 byte và [manifest](dry/manifest.json) 498 byte chưa kể tệp khóa tiến trình. Trung vị đọc và kiểm tiền tố 10 bản là 0,0797 giây qua 5 lần trên bộ nhớ đệm.

**Ngoại suy để lập lịch, chưa đo lô lớn.** Nếu chi phí mỗi danh mục giữ nguyên, sinh 1.000 bản khoảng 72 phút. Với 40 lô, kích thước tiền tố đã kiểm lại bằng 25 × (0 + … + 39) = 19.500 lượt đọc, thêm khoảng 2,6 phút ở tốc độ trên và thời gian mở các tiến trình. Tái giải RDL-106 khoảng 78 phút, kiểm nguồn gốc gồm kiểm số khoảng 75 phút nữa. Hai phép này độc lập với lượt sinh. Tệp nén và CSV dự kiến khoảng 22,5 MB cộng chi phí hệ tệp. RAM có thể tăng do giữ bảng tổng hợp, chưa đo đỉnh ở 1.000 danh mục. Không suy ra bảo đảm thời gian hoặc không có trường hợp quá hạn ở lô khác.

## Dấu và phạm vi kiểm

| Đối tượng | SHA-256 |
|---|---|
| Khóa giả lập chỉ dành cho dry | `fa91bdbbfb68a2d367abf0f1ab22ac943d4936c122b40865f6d2d86f4bf583b3` |
| Đuôi chuỗi vị trí 10 | `cb975b5581168402d18f801ca402c35e03c3eed098a6b740eeec97c728c03a48` |
| Tệp tổng hợp bao gồm LF | `d7315b454c32fc6e43771e3c38aaebb7abdce65bae9922d34c19014c7f318dce` |
| [PIN kiểm nguồn gốc](provenance/PIN.json) bao gồm LF | `d73415c228332e70bfd3f99c7914f732992827d14b2072a241f3c70cf5d00fb5` |
| Dãy dấu kiểm đủ 48 danh sách mỗi hạt | `d4fc54e948ea6c1eeffa7a6fe708f1208cd67b0828f24863f2cc7a4aebeb40b3` |

Tái giải RDL-106 trùng toàn bộ bản ghi. Kiểm nguồn gốc ngoài bộ giải RDL-106 khớp **430/430** danh sách của hai dãy và saturation, **50/50** danh sách đối chứng. Kiểm lại cả các mức sau lần trượt. Cận trên và giá trị đối chiếu trong sai số tuyệt đối 10⁻⁷. Các mô đun cũ và mới vẫn chia sẻ thư viện tối ưu nền. Không tự công nhận đây là nghiệm thu của reviewer.

## Kiểm thử bổ sung và lỗi đã gặp

* Chạy [23 kiểm thử](test_reserve_trial.py) trên Windows 3.10.7 và 3.13.17, cùng đạt 23/23, mã 0. Thời gian pytest lần cuối lần lượt 21,83 và 20,28 giây. Python 3.13 kiểm bộ thử, chưa chạy lại toàn bộ lô bằng CLI trên bản này. Linux chưa đo.
* Lần thử tích hợp đầu có trường vốn ở kiểu NumPy và đã bị kiểm kiểu từ chối. Đã đổi trường tiền xuất ra số thực Python trước khi tạo lô khô. Khi thử lại trên 3.13, tiền tố gốc ghim môi trường 3.10 nên phép dùng tệp mẫu giả lập phục hồi phải nối lại dấu theo manifest của môi trường đang thử. Dấu lưu cũ vẫn được kiểm riêng. Sai số làm tròn cuối của SD hoặc SE giữa hai bản Python được phép nhỏ hơn 10⁻¹² khi so **bảng tổng hợp trong thử liên phiên bản**. Trong cùng môi trường yêu cầu cùng byte. Không nới phép kiểm lô thật.
* Kiểm ngưỡng nhị thức bằng tổng số nguyên, trường hợp 38 và 39 biến cố ở cổng chính bằng dãy nhị phân tính tay, phương sai bằng 0, hai cổng bị chặn, bỏ 1% cực trị, thứ tự truy cập dữ liệu, tất cả vị trí nóng của một lượt theo công thức vô hướng, các chẩn đoán trên sổ nhỏ và tác động của ngắt tiến trình. Thử sửa tiền, trạng thái, giá, đếm và lời giải sau khi tính lại dấu. Không dùng lịch thử mới cho các ca biên.
* Đã thử khóa ghi độc quyền và đối chiếu SHA với cam kết dry trong thư mục tạm của gói, kiểm lặp cờ và đầu vào sai cú pháp. Không diễn tập bằng danh sách 1.000 hạt thật hoặc nhân tạo. Các lệnh chính thức cho điều phối ở [README](README.md).
