# Tách tái lập số học và trùng từng byte

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

[Lần chạy trên Ubuntu](https://github.com/GauDenAQ/retail-decision-lab/actions/runs/52066501851) phát hiện dấu của đầu vào P05 và dòng nhiễu P12 khác bản gốc Windows. Các phép so khớp dưới đây là kiểm tra bổ sung sau phát hiện. Không thay đổi dữ liệu hoặc tiêu chí đạt của nghiên cứu đã khóa.

* **Trên Windows** vẫn đòi trùng từng byte với dấu gốc cho 448 bản ghi và 30 khối nhiễu. Mọi hệ thống kiểm lại dấu nguồn, dấu của tệp gốc và chạy lại bộ kiểm nghiệp vụ.
* **Trên mọi hệ thống** kiểm thêm dấu sau lượng tử hóa từng giá trị thực trên lưới bước 2⁻³². Không lượng tử hóa số nguyên, nhãn hay chỉ số quyết định. P05 dùng cả đầu vào công khai, thông tin ẩn và toàn bộ phương án. Ba dấu dẫn xuất của bản ghi kiểm riêng. Với 10.800.000 mẫu nhiễu P12, các giá trị cách biên làm tròn trong 2⁻⁴⁶ được lưu và so trực tiếp với sai số tối đa 2⁻⁴⁶. Bộ kiểm nhận dòng thô làm đầu vào để tính lại quyết định, không truyền giá trị làm tròn.
* **Ngoài Windows**, khác biệt dấu thô được đếm và báo bằng cảnh báo. Khi đó chỉ tuyên bố tái lập số học nếu vượt qua cả các kiểm tra còn lại. Dấu lượng tử hóa trùng không cho biết sai số chính xác trong một ô.

```powershell
python -m pytest -q quality/portability quality/customer_review quality/trial_review
python -m quality.portability.values runs/reference-copy.json
```

Lệnh cuối chỉ dựng bản tham chiếu từ môi trường Windows đã tái hiện dấu gốc. Dùng đích mới. Tệp [values.json](values.json) chứa mốc đối chiếu, không được thay khi thử nền tảng khác.
