"""Vietnamese presentation with no monetary total across independent decisions."""

import re

from .commands import relative

LABELS = {
    "P07": {"baseline": "cân số hồ sơ", "greedy": "giá trị/phút", "solve": "phân công có ràng buộc"},
    "P01": {"baseline": "xác suất phản hồi", "greedy": "giá trị từng đề xuất", "solve": "phân bổ chung"},
    "P03": {"baseline": "ưu đãi đồng loạt", "large_balance": "gốc lớn trước",
            "marginal": "giá trị biên trên quỹ", "solve": "chọn kỳ hạn và mức cộng"},
}


def number(x, signed=False):
    if not x:
        return "0"
    lead = "+" if signed and x > 0 else ""
    value = format(x, ",.3f").rstrip("0").rstrip(".") if abs(x) >= .0005 else format(x, ".3g")
    return (lead + value).translate(str.maketrans(",.", ".,"))


def example(sentence):
    # Keep the original explanation in JSON. Use Vietnamese separators on screen.
    return re.sub(r"(?<!\d)-?\d+\.\d+", lambda m: number(float(m.group())), sentence)


def standalone(pid, out):
    print(out["title"], "·", out["kpi"])
    solved = out["methods"]["solve"]
    for key, values in out["methods"].items():
        suffix = (f" · solve trừ {key} {number(out['solve_minus'][key], True)}"
                  if key != "solve" else f" · trạng thái {values['status']}")
        print(f"  {key} ({LABELS[pid][key]}) · dự báo {number(values['objective'])} · "
              f"chấm mô phỏng {number(values['kpi'])}" + suffix)
    if pid == "P07":
        print(f"  Phục vụ {solved['served']} · chờ {solved['queued']} · đổi người {solved['switches']}"
              f" · tải cao nhất {number(solved['peak_load_pct'])}%")
        pair = out["two_skills"]
        if pair:
            jobs = ", ".join(f"hồ sơ {j['id']} dùng kỹ năng {j['skill']}" for j in pair["jobs"])
            print(f"  Người {pair['employee']}, vùng {pair['region']}, có kỹ năng {pair['qualified']} · {jobs}")
    elif pid == "P01":
        print(f"  {out['days']} ngày · quỹ {number(out['cash_per_client_k'])} nghìn đồng/hồ sơ"
              f" · cam kết {number(solved['committed_k'])} / {number(out['budget_k'])} nghìn đồng")
        print(f"  Tải gọi, SMS, ứng dụng {solved['loads']} / {out['capacity']}")
    else:
        print(f"  Dự phòng {number(solved['reserved_k'])} / {number(out['budget_k'])} nghìn đồng"
              f" · chi kỳ vọng {number(solved['expected_cost_k'])}")
        print(f"  Chi kỳ vọng cho phần tự tái tục {number(solved['already_renewing_cost_k'])} nghìn đồng"
              f" · trong đó {out['guaranteed_auto_count']} hồ sơ chắc chắn tự tái tục theo mô hình"
              f" chiếm {number(out['guaranteed_auto_cost_k'])}.")
    print("  " + example(out["example"]["selected"]))
    print("  " + example(out["example"]["rejected"]))


def campaign(tag, out):
    figures = out["figures"]
    raw = figures["independent"]
    print(f"Chiến dịch · {out['staff']} chuyên viên · {raw['duplicates']} khách trùng trước xử lý.")
    print("  Chỉ đối chiếu hai lịch đã qua kiểm tra. Chọn theo net trước khi biết simulated_net.")
    for key in ("repaired", "joint"):
        row = figures[key]
        print(f"  {key} · net {number(row['net'])} · simulated_net {number(row['simulated_net'])}"
              f" · dự phòng {number(row['reserve'])} / {number(out['budget_k'])}"
              f" · tải gọi, SMS, ứng dụng {row['channel_load']}")
    print(f"  joint trừ repaired · dự báo {number(figures['delta'], True)}"
          f" · mô phỏng {number(out['simulated_delta'], True)} · chọn {figures['preferred']}.")
    if tag == "no_staff":
        print("  Cả hai lịch có 0 cuộc gọi. Cỡ mẫu khác lượt trước, không ước tính tác động bằng cách trừ tiền.")


def show(path, checksum, result):
    print(f"\nHạt {result['seed']}. Đọc riêng từng lượt. Không cộng tiền giữa các câu chuyện.")
    print("Các chênh lệch dùng điểm trước khi làm tròn. Trạng thái bộ giải chỉ nói về mục tiêu dự báo.")
    for index, story in enumerate(result["stories"], 1):
        out = story["outcome"]
        print(f"\n{index}/5 · {story['tag']} · {story['profile']} · n={out['n']} · {out['unit']}"
              f" · vi phạm {out['violations']}")
        print(story["folder"] + "/metrics.json")
        if story["project"] == "integrated":
            campaign(story["tag"], out)
        else:
            standalone(story["project"], out)
    case = result["archived_example"]
    print(f"\nPhản ví dụ lưu riêng · {case['file']}")
    print(f"  Sau {case['rounds']} vòng, joint đạt {case['joint']:g} và repaired đạt "
          f"{case['repaired']:g} {case['unit']}. Chọn {case['preferred']}.")
    print("  Trước khi thử cần có đồng ý còn hiệu lực, lịch trực và quỹ cam kết."
          " Dừng nếu có khách trùng, cuộc gọi thiếu người hoặc vượt quỹ.")
    print("\nĐÃ KIỂM 5/5 · dữ liệu giả lập, không gửi liên hệ thật.")
    print("Biên nhận", relative(path))
    print(f"python -B -X utf8 -m commercial.demo_run --verify {relative(path)} --sha256 {checksum}")
