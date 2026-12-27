"""Interpret the original denominator. Later studies never replace the original observations."""

NOTE = {
    "P01": ("khách đầu vào", "Lịch khả thi có cận. Giá trị ròng dự báo và điểm chấm trên thế giới ẩn là hai đại lượng khác nhau.", "projects/P01/README.md"),
    "P02": ("hồ sơ đầu vào", "Đề xuất hòa coordinate. Trong đợt Adaptive, câu hỏi và đối chứng đã thay đổi.", "adaptive/REPORT.md"),
    "P03": ("hồ sơ đầu vào", "Đợt Adaptive về sau loại lượt xác nhận P03 đầu tiên sau khi phát hiện đối chứng bị chấm thấp. Không dùng phần chạy dở để tính trung bình.", "pilots/round1/README.md"),
    "P04": ("hồ sơ đầu vào", "", "research/p04_audit/README.md"),
    "P05": ("hồ sơ đầu vào", "Hậu kiểm lịch hai lần liên hệ sửa cách đếm liên hệ mới khi lịch trước rỗng. Điểm và lựa chọn của ca sửa giữ nguyên.", "research/customer_revision/README.md"),
    "P06": ("hồ sơ đầu vào", "Hòa biểu hoàn tiền phẳng tốt nhất. Hậu kiểm cho thấy giảm mức hụt ở đuôi phân phối vẫn có thể thua phần lớn lượt.", "research/cashback_revision/README.md"),
    "P07": ("việc cần giao", "Nghiệm khả thi có thể để việc ở hàng chờ. Đã trừ chi phí đổi người phụ trách.", "projects/P07/README.md"),
    "P08": ("kịch bản huấn luyện", "Phạt CVaR biểu diễn mức ngại rủi ro. Cách giải tối ưu trên tập huấn luyện vẫn có thể kém chia đều khi chấm.", "research/p08_followup/README.md"),
    "P09": ("hồ sơ đầu vào", "Đề xuất thua roster_edf ở mọi hạt. Cần kiểm riêng thời điểm đến, đổi ca và quy tắc ưu tiên.", "commercial/operations/REPORT.md"),
    "P10": ("hồ sơ hiện tại", "Đợt thử hai kênh về sau so hai chính sách khác. Chênh lệch dưới xác suất ẩn và ước lượng từ nhật ký có độ bất định khác nhau.", "research/uplift/README.md"),

    "P11": ("hồ sơ, hai hồ sơ mỗi hộ", "Hậu kiểm riêng trên các danh mục 320 hộ loại các ô hộ–ngày bị ghép sai. Kết luận thua ở phép so đó giữ nguyên. Bảng gốc ở đây dùng 5.000 hộ mỗi hạt.", "research/customer_revision/rdl94/README.md"),
    "P12": ("hồ sơ ước lượng lưu lượng", "Cỡ mẫu thử do chính sách chọn. Hậu kiểm về sau sửa sai số chuẩn bằng 0 và bỏ khoảng suy biến của các chỉ số hằng.", "research/trial_revision/README.md"),
    "P13": ("máy", "Điểm bằng âm tổng chi phí nên điểm ít âm hơn tốt hơn. Đề xuất thắng lịch cơ sở nhưng thua lịch dự phòng ở cả năm hạt.", "reports/extended/README.md"),
    "P14": ("khách tiềm năng", "Giữ chỗ cho vùng xa chưa bảo đảm người có nhu cầu sẽ tới. Đọc thêm số khách vùng xa chưa được phục vụ.", "projects/P14/README.md"),
    "P15": ("tài khoản", "Điểm đã tính chi phí làm phiền. Cần đọc cả cảnh báo nhầm và bỏ sót, gồm trường hợp không đủ điều kiện cảnh báo.", "projects/P15/README.md"),
    "P16": ("sáng kiến", "Thắng cả năm hạt nhưng khoảng t của chênh lệch vẫn chứa 0. Lợi ích trì hoãn đã phản ánh qua số quý còn được hưởng.", "reports/extended/README.md"),
}


def notes(pid, runs):
    unit, text, path = NOTE[pid]
    if pid == "P04":
        exceeded = sum(r["excess_capital"] > 0 for r in runs)
        text = (f"Vượt vốn ở {exceeded}/{len(runs)} lượt sau khi chấm. "
                "Đếm vi phạm lúc lập phương án không phát hiện rủi ro sau quyết định.")
    return unit, text, path
