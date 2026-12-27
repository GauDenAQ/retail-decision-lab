# Biên bản dừng vòng xác nhận thứ nhất

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

[Giao thức và cam kết hạt ban đầu](https://github.com/GauDenAQ/retail-decision-lab/commit/290944e088cce608e50ea8fca3fffd8d1b4f136d) đã được lưu trước [mốc khóa nguồn](https://github.com/GauDenAQ/retail-decision-lab/commit/918d0f4400f48bc2ebd9482b887276e45ca2fa9a). Vốn, danh mục, xếp ca, tác động hỗ trợ và tồn quỹ đã qua kiểm tra đủ 200 lượt mỗi nhóm. Giữ toàn bộ 1.000 lượt này.

Trong bài liên thông, 173 lượt đã qua trước khi bộ kiểm [dừng](failure.json) ở kịch bản thiếu người, cặp 87, hạt 1905665684. HiGHS trả trạng thái 0 và cận 1492,0211829787934. Nghiệm có giá trị dự báo 1492,021182277472. Chênh 7,0132 × 10⁻⁷ vượt mức đối chiếu 10⁻⁷. Mã kết thúc 1. Tái hiện bằng `python studio.py run coordination --scenario shift --seed 1905665684` tại mốc khóa. Sai lệch đủ nhỏ về kinh tế vẫn phải dừng theo quy tắc kiểm chứng.

Đặt thêm `mip_abs_gap=0` bên cạnh `mip_rel_gap=0`. Lần tái hiện sau sửa cho cận bằng giá trị dự báo, cùng toàn bộ lựa chọn, không nới điều kiện kiểm, không thay hàm mục tiêu hoặc dữ liệu. Ca lỗi nằm trong [kiểm thử](../../studies/coordination/test_coordination.py).

Không đưa 173 lượt dở dang vào kết luận xác nhận. Thay **toàn bộ** 100 hạt liên thông bằng tập mới tách rời mọi hạt cũ. Mã băm [kế hoạch mới](../../studies/plan-v2.sha256) được ghi trước khi mở tập thay thế. Trình kiểm đối chiếu hai kế hoạch, đòi năm danh sách còn lại giữ nguyên thứ tự và đối chiếu phiên bản từng mô hình. [Tệp kế hoạch cũ](confirmation-plan.json), [mã băm nguồn cũ](freeze.json) và [kiểm định trước sửa](api_checks.json) nằm tại đây để truy nguyên.
