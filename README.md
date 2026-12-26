# Retail Decision Lab

Chạy thử từ thư mục gốc trên Windows với Python 3.10. Mở `metrics.json` trong đường dẫn được in ra, đối chiếu với `validator.json` và `solve.json`.

```powershell
py -3.10 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.lock
.\.venv\Scripts\python.exe lab.py doctor
.\.venv\Scripts\python.exe lab.py run P01 --profile small --seed 42
.\.venv\Scripts\python.exe -m pytest -q
```

**Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận**

An independent research and engineering portfolio for retail banking. Compare feasible decisions on synthetic customers, audit saved outputs and measure out-of-sample value. No bank data, live actions or external services are used by the simulator.

## Một bài toán có thể kiểm tra bằng tay

Ba khách có giá trị ròng khi gọi hoặc nhắn lần lượt (100, 95), (90, 10) và (65, 40) nghìn đồng. Chỉ được gọi một người và nhắn hai người. Chọn giá trị cao nhất trước thu được 150. Dành cuộc gọi cho người thứ hai và nhắn hai người còn lại thu được 225. Khi giá trị chỉ là dự báo, tối ưu trên dự báo vẫn có thể thua ngoài mẫu.

Xem [bộ giải P01](projects/P01/model.py), [bộ kiểm tra tệp](projects/P01/audit.py) và [ca đối chứng độc lập](tests/independent/test_p01.py). Mọi ngưỡng nghiệp vụ đều là giả định. Dự án đang phát triển. Không áp dụng kết quả cho cá nhân hoặc tổ chức thật.
