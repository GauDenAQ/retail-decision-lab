# Workshop · Duyệt lô và giải thích đánh đổi SLA

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Mục tiêu.** Trong 45 phút, một người đóng vai trưởng ca, một người kiểm dữ liệu và một người phản biện. Mỗi nhóm giao một phiếu quyết định ngắn có điều kiện dừng, mẫu số, đối chứng và kết quả bất lợi. Có thể tự học bằng cách làm từng vai. Chỉ dùng dữ liệu do lệnh tạo sẵn. Không gửi bài, tải tệp hay nhập thông tin bên ngoài.

## Kịch bản trình diễn 10 phút

Từ gốc kho với môi trường đã cài, dùng các lệnh sau. Sau mỗi lệnh kiểm `$LASTEXITCODE`.

~~~powershell
.\.venv\Scripts\python.exe -B -m commercial.operations.cli check
.\.venv\Scripts\python.exe -B -m commercial.operations.cli compare --fixture dirty
.\.venv\Scripts\python.exe -B -m commercial.operations.cli compare --fixture overload
.\.venv\Scripts\python.exe -B -m commercial.operations.cli compare --scenario shift --calendar night
.\.venv\Scripts\python.exe -B -m commercial.operations.cli verify
~~~

| Phút | Người trình bày | Điều cần chỉ ra |
|---|---|---|
| 0–2 | Trưởng ca | Mở [hợp đồng](CONTRACT.md). Xác định ngày qua đêm, không đếm hồ sơ sửa như hồ sơ mới. Lô sạch có thể có giờ thiếu công suất. |
| 2–4 | Kỹ sư | Chạy dirty. Tách số dòng sai khỏi số lần báo lỗi. Chỉ ra vì sao không có điểm. |
| 4–6 | Trưởng ca | Chạy overload. Lô đủ trường vẫn phải dừng nếu ngay công gốc đã vượt số phút khả dụng. |
| 6–8 | Người phản biện | So kết quả shift của baseline, adaptive_edf và candidate. Yêu cầu trình bày cả kết quả thua. |
| 8–10 | Cả nhóm | Dựng lại và đối soát [phiếu quyết định](REPORT.md). Yêu cầu nêu giả định cần duyệt trước khi thử ở nơi khác. |

## Tự làm trong 25 phút

**A. Kiểm lô, 5 phút.** Ghi mã thoát và lý do của năm lệnh. Từ lô dirty, cộng số dòng bị ảnh hưởng của ba bảng. Giải thích vì sao không dùng tổng số lỗi để ước lượng tỷ lệ hồ sơ hỏng. Nếu chỉ được sửa một việc trước, bạn chọn gì?

**B. Đồng hồ, 6 phút.** Một hồ sơ đến 23:52 ngày 30/09 theo giờ UTC+07, hạn 00:52 hôm sau. Xử lý lần đầu 23:57–00:27. Hồ sơ phải sửa, sẵn sàng sau 12 phút. Lần hai từ 00:42 đến 00:57. Tính phút từ đầu ca tại từng mốc, chờ, công và kết quả theo hạn gốc, hạn dừng 12 phút, chỉ xét lần đầu. Cùng thời điểm 00:42 được ghi bằng UTC thế nào? Nếu đổi lần hai thành 00:39–00:54 thì người nghỉ từ 00:54 có thể nhận không? Giải thích bằng khoảng nửa mở.

**C. Tải và kỹ năng, 5 phút.** Trong một giờ có bốn người, một mỗi kỹ năng 0, 1, 2, 3. Mỗi người còn 60 phút. Cần 100 phút loại 0 và 100 phút loại 1. Kiểm tổng và từng loại riêng rồi kiểm gộp 0 và 1. Vì sao không thể cộng thêm toàn bộ công đa kỹ năng cho từng loại cùng lúc?

**D. So lịch, 6 phút.** Đọc phần 2 và 3 của phiếu quyết định. Hãy tính lại tỷ lệ đúng hạn của lịch gốc trên night, base với hai mẫu số. Sang night, shift, ban điều hành giả định chỉ cho giảm tối đa 0,5 điểm phần trăm đúng hạn nếu đồng thời giảm ít nhất 10 phút P95 và không tăng tồn so với adaptive_edf. Candidate có qua không? Đây là tiêu chí học tập, không được dùng làm cổng của nghiên cứu gốc.

**E. Phản biện, 3 phút.** Dùng bảng [CHECKS.json](CHECKS.json) chọn một kết quả trái chiều với lời khẳng định “phương án mới luôn tốt hơn”. Nêu một lý do con số từ [Studio](../../evidence/REPORT.md) không thể thế chỗ đối chứng của ngày diễn tập.

## Bảo vệ trong 10 phút

Mẫu phiếu giao nhóm gồm sáu dòng.

1. Ngày vận hành, giờ chuẩn và lô nào được nhận.
2. Lô bị chặn, lý do, hành động để quay lại.
3. Mẫu số, mốc hoàn tất và cách xử lý trả lại.
4. Lịch hiện hành và lịch có cùng quyền điều động.
5. Hiệu đúng hạn, chờ lâu, P95, tồn và một kết quả thua.
6. Quyết định giới hạn ở diễn tập, người cần duyệt và điều kiện dừng.

Thang 10 điểm gồm A 2, B 2, C 2, D 3 và E 1. Đạt từ 8 điểm và không mắc lỗi loại trực tiếp. Các lỗi loại trực tiếp gồm đưa dữ liệu ngoài vào quy trình, tiếp tục khi lô bị chặn, bỏ hồ sơ tồn khỏi SLA chính hoặc gán kết quả cho tổ chức thật.

---

## Đáp án để kiểm sau khi làm

**A.** Các mã lần lượt là 0, 1, 1, 0, 0. Lô dirty có 8 + 3 + 46 = 57 dòng bị đánh dấu ngoài tiêu đề. Một người sai có thể làm nhiều lượt mất khóa tham chiếu, một dòng có thể sai nhiều quy tắc. Kiểm nguồn và yêu cầu dựng lại lô trước khi xử lý từng hậu quả. Lô overload thiếu 20.270 − 11.730 = 8.540 phút công gốc.

**B.** Từ 20:00, lần lượt là 232, 237, 267, 279, 282, 297. Hạn ở 292. Chờ 5 + 3 = 8 phút, công 30 + 15 = 45 phút, chuẩn bị 12 phút. Tổng 65 phút đúng bằng 297 − 232. Trễ 5 phút theo hạn gốc, đúng hạn nếu dừng đồng hồ chuẩn bị hoặc chỉ xét lượt đầu. 00:42 ngày 01/10 là 17:42 UTC ngày 30/09. Việc kết thúc đúng 00:54 không lấn thời gian nghỉ bắt đầu lúc đó. Ví dụ kiểm quy tắc giao khoảng, không khẳng định đó là lịch nghỉ được bộ sinh chỉ định.

**C.** Tổng 200 ≤ 240. Mỗi loại có vẻ đủ vì 100 ≤ 120. Nhưng tập {0,1} chỉ có 180 phút từ hai chuyên viên và một người đa kỹ năng, thiếu 20 phút. Người loại 2 không bù được. Không nên tự động điều phối khi chỉ số tổng đang che khuất thiếu hụt.

**D.** 472/750 ≈ 62,93% và 472/562 ≈ 83,99%. Không có hồ sơ nào được phục vụ thêm. Trên shift, hiệu đúng hạn là (722 − 725)/750 × 100 = −0,40 điểm phần trăm. Hiệu P95 bằng 95,55 − 109,55 = −14 phút. Tồn tăng từ 1 lên 2. Tiêu chí giả định không đạt vì điều kiện tồn. Số hồ sơ chờ quá 120 phút giảm từ 21 xuống 0 vẫn đáng trình bày.

**E.** Trong 30 hạt night, shift, candidate luôn thắng baseline nhưng chỉ thắng adaptive_edf 1 lần và thua 29 lần. Trung bình −8,2 hồ sơ/ngày so với adaptive_edf. Studio công bố mẫu khác và không có giờ nghỉ của night. Dùng lịch gốc trên cùng hồ sơ và cùng điều kiện để tính hiệu số.

## Mười câu hỏi trước khi đặc tả một khảo sát riêng

1. Một ngày nghiệp vụ chốt lúc nào, cuối tuần và ngày nghỉ xử lý ra sao?
2. Dùng lúc nhận, đủ giấy tờ hay lúc vào hàng làm mốc SLA?
3. Lần sửa nào nối vào hồ sơ cũ, lần nào tạo việc độc lập?
4. Thời gian chờ người nộp bổ sung có dừng SLA không, ai được phép ghi mốc đó?
5. Hồ sơ tồn, hủy hoặc tiếp tục ngày sau đi vào mẫu số nào?
6. Ai đủ kỹ năng thay thế, có giới hạn số việc song song không?
7. Giờ nghỉ, đổi ca, đồng ý, báo trước và thời gian di chuyển được xác minh thế nào?
8. Người xếp hàng biết trước thời lượng nào, thông tin nào chỉ có sau khi làm?
9. Mức giảm đúng hạn, tăng tồn hoặc tăng chờ lâu nào là không chấp nhận được?
10. Ai kiểm dữ liệu, duyệt đối chứng, có quyền dừng và chịu trách nhiệm quay về lịch cũ?
