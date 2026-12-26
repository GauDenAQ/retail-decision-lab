# Phạm vi sử dụng

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Kho công khai phục vụ đánh giá kỹ thuật, học tập và tái lập thí nghiệm trên dữ liệu tổng hợp. Chủ dự án chưa chọn giấy phép phân phối lại hay thương mại hóa mã của dự án. Cần thống nhất điều kiện sử dụng với chủ kho trước khi phân phối lại, tích hợp thương mại hoặc sử dụng thương hiệu. Không đưa dữ liệu khách hàng, tài liệu nội bộ hay thông tin liên hệ vào issue, kiểm thử hay bản trình diễn.

- Không phân phối dữ liệu ngân hàng hoặc bản sao tài liệu nguồn. [Sổ nguồn](research/sources.csv) ghi xuất xứ và hạn chế riêng. Các công thức, tham số, lịch và điều kiện trong mô phỏng là giả định nghiên cứu.
- Các thư viện được cài từ [requirements.lock](requirements.lock), không đóng gói bản sao môi trường vào kho. Đọc LICENSE và thông báo thành phần đi kèm từng bản cài. NumPy và SciPy có tệp giấy phép gồm cả thành phần biên dịch đi kèm. Bài toán quy hoạch dùng HiGHS thông qua SciPy. Theo metadata môi trường kiểm tra, pytest dùng MIT, threadpoolctl và psutil dùng BSD-3-Clause, orjson dùng Apache-2.0 hoặc MIT.
- Trình soạn báo cáo dùng môi trường riêng. [Nguồn Word](reports/source/word/README.md) và [nguồn slide](reports/source/slides/README.md) ghi phụ thuộc. Không phân phối bộ công cụ biên tập, bộ phông hay Microsoft Office. Có thể mở các tệp thành phẩm bằng ứng dụng đọc DOCX và PPTX.
- Bản phát hành không kết nối dịch vụ ngân hàng, gửi thông điệp hay thực hiện nghiệp vụ. Mọi đề xuất thử nghiệm cần thẩm định lại dữ liệu, quy trình, an toàn, quyền sử dụng và trách nhiệm triển khai trong môi trường của đơn vị tiếp nhận.
