# Duyệt P01 tại 10.000.000 hồ sơ

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

## Phạm vi

Một ca tải duy nhất gồm 1.000 khối, mỗi khối 10.000 hồ sơ và 50 sản phẩm. Chỉ dùng vị trí thứ nhất của danh sách đã cam kết. Đây là mẫu lồng. Phép kiểm xác nhận vẫn chỉ có 30 vị trí ở 100k. Phê duyệt kỹ thuật và phản biện đều trong nội bộ dự án.

- [Mã đăng ký](https://github.com/GauDenAQ/retail-decision-lab/commit/838fee25b028da2401bdb67d2d3e9080fae37543) `838fee25b028da2401bdb67d2d3e9080fae37543`.
- Khóa `6550cb38d5cc9834dfb4cb7fb7bfcce5ce3191145d666f03a96dbfede608b3f1`, cam kết thứ tự `2df1f103d93d40e4ca3b5986ec754c005d72191bc0576681b233474cbc5cb56c`.
- [Biên bản một triệu](https://github.com/GauDenAQ/retail-decision-lab/issues/21#issuecomment-8118302767) `57ddb848f1e3127650a0b509e5e199d2603f571fede1e7a8739d90f88b360ee0`.
- Sổ tại sự kiện 72 `6dc43d6c0fb53c06de203f209c139e2e3cf13bad4d07eb9ff613d6f8c0f945bb`. Tệp status `a697a926a55d6d815090644b359d940215eabe218dc59d84563b6427400f331c`.
- ZIP 2.671 tệp `ab1ba8846c8cead555b37a4f4a9c1f8b0ee41c9f90ae52c7cc17ae3a8a2d7256`, báo cáo cấu trúc `3855d4fd13771bfa79e6a95f7690d48ad9866bf06c12b4e15fefc307aabd97c9`. Dấu tệp dùng SHA-256.

## Kiểm trước khi mở

Ba ca 1m đều qua lượt kiểm đã đăng ký. Không có dừng kỹ thuật hoặc phục hồi. Phản biện đọc lại toàn bộ 107.252.494 đề xuất ở hai mốc, gồm 53.612.144 tại mốc 1m. Phần mềm đóng gói soát lại cấu trúc và phép tính đã ghi.

Khoảng cận g0 và g1 trước dự phòng lần lượt là 84.811 → 5.394, 256.307 → 3.482 và 101.977 → 7.081 đồng. Mức giảm trung vị 93,64%. Phương án chỉ giữ trần cuối kỳ vượt giới hạn tích lũy ở 178/300 khối, cao nhất 4.050.300 đồng. Phương án có trần theo tiền tố không vượt. Số lần dừng tìm giá cục bộ với mã 2 theo thứ tự v0, pooled, free là 47, 3, 2. Mức tăng cận dưới pooled chỉ khoảng 0,00423% đến 0,00585% cận dưới v0. Không suy ra hội tụ hoặc lợi nhuận.

## Chi phí và rủi ro

Thời gian từng ca gồm cả lượt soát cuối là 314,855 đến 326,350 giây. Tốc độ chậm nhất theo khối cho ngoại suy tuyến tính khoảng 3.264 giây. Nếu cộng cả lượt phản biện bổ sung trên toàn bộ 1.600 khối theo tốc độ bình quân 561,802 giây trên 600 khối cũ thì tổng dự kiến khoảng 4.762 giây. Phép ngoại suy chưa phản ánh phần LP phi tuyến. Tại 1m, LP lâu nhất khoảng 0,57 giây. Đỉnh bộ nhớ quan sát 127,723 MiB. Dung lượng tính hạn tối đa 3.593.914 byte. Bản ghi giá lớn nhất 61.807 byte trước nén. Ngoại suy gấp 10 cho hai đại lượng lưu trữ là 34,3 MiB và khoảng 618 kB.

Sai số vượt ràng buộc tiền trong LP tại ba ca không quá 0,000025750 đồng. Có ca 100k lên tới 0,000689716 đồng. Giữ nguyên ngưỡng 0,001 và kiểm riêng tiền nguyên. Phản biện RDL198 tái tính chuỗi 72 sự kiện và đối chiếu số liệu trước khi khuyến nghị mở có điều kiện.

## Quyết định

Cho phép một lần trên cùng môi trường có khóa, một luồng. Giữ nguyên trần 7.200 giây, 1.024 MiB, 128 MiB trên ca và 2 MiB cho mỗi bản ghi cả trước và sau nén. Theo dõi chi phí tại các ranh giới đã định, không cam kết ngắt bên trong thư viện. Nếu xảy ra sự cố thì ghi nhận, dừng và áp dụng đúng giao thức phục hồi trên chuỗi đã kiểm. Giữ thời gian đã tiêu tốn kể cả lúc gián đoạn. Mất tiến trình kiểm cuối thì dừng. Không thay hạt, sửa thuật toán, tăng giới hạn hoặc dừng theo điểm.
