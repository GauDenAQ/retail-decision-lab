"""Reference evaluation by rational, signed residuals. Never imports the solution."""

from fractions import Fraction
import math

from . import DESIGN, FEES, NOTICE, T975
from .data import blank, validate


def probe(row):
    if row["observed"] not in range(90, 96):
        return "date"
    if row["arm"] not in (0, 1, 2):
        return "arm"
    if row["y"] not in (0, 1):
        return "label"
    if row["e_pct"] != DESIGN[row["group"]]:
        return "design"
    if any(v < 0 or v > 100 for v in row["q_pct"]):
        return "forecast"
    return "ok"


def signed(row):
    """R minus T in kVND. Indicators cancel on every shared decision."""
    a, y, r, t = (row[k] for k in ("arm", "y", "R", "T"))
    m, e, q = (row[k] for k in ("margin_k", "e_pct", "q_pct"))
    weight = Fraction(m * ((a == r) - (a == t)), e[a])
    fee = FEES[r] - FEES[t]
    ipw = weight * 100 * y - fee
    aipw = Fraction(m * (q[r] - q[t]), 100) + weight * (100 * y - q[a]) - fee
    return ipw, aipw


def expected(case):
    answer = blank(case)
    answer["checks"] = list(map(probe, case["probes"]))
    ip, aug = [], []
    for lot, out in zip(case["lots"], answer["lots"], strict=True):
        rows = lot["rows"]
        x, y = zip(*(signed(row) for row in rows))
        ip.append(sum(x))
        aug.append(sum(y))
        out.update(changed=sum(v["R"] != v["T"] for v in rows),
                   cost_R_k=sum(FEES[v["R"]] for v in rows),
                   cost_T_k=sum(FEES[v["T"]] for v in rows),
                   ipw_k=float(ip[-1]), aipw_k=float(aug[-1]))
    n = len(aug)
    avg = sum(aug) / n
    se = math.sqrt(sum((v - avg)**2 for v in aug) / (n * (n - 1)))
    lo, hi = float(avg) - T975 * se, float(avg) + T975 * se
    answer["summary"].update(mean_ipw_k=float(sum(ip) / n), mean_aipw_k=float(avg),
                             se_k=se, low_k=lo, high_k=hi,
                             verdict="R" if lo > 0 else "T" if hi < 0 else "unclear")
    return answer


def failure(reason):
    return dict(disclaimer=NOTICE, passed=False, score=0, feedback=[reason], blocking=["format"])


def _same_shape(actual, ref):
    if type(ref) is dict:
        return (type(actual) is dict and actual.keys() == ref.keys()
                and all(_same_shape(actual[k], v) for k, v in ref.items()))
    if type(ref) is list:
        return (type(actual) is list and len(actual) == len(ref)
                and all(_same_shape(a, b) for a, b in zip(actual, ref, strict=True)))
    if actual is None:
        return True  # An unanswered item has no credit.
    if type(ref) is float:
        return type(actual) in (int, float) and abs(actual) <= 1e12
    return type(actual) is type(ref)


def grade(case, submission):
    try:
        case = validate(case)
    except (ValueError, TypeError, OverflowError, RecursionError):
        return failure("Đề sai định dạng, sai hạt hoặc bị thay đổi.")
    key = expected(case)
    if not _same_shape(submission, key):
        return failure("Giữ nguyên cấu trúc mẫu, loại dữ liệu, số lô và số câu kiểm.")
    if submission["case_id"] != key["case_id"] or submission["disclaimer"] != NOTICE:
        return failure("Sai mã đề hoặc thiếu dòng lưu ý mô phỏng.")
    if [lot["lot"] for lot in submission["lots"]] != list(range(1, 9)):
        return failure("Thiếu, lặp hoặc sai thứ tự mã lô.")
    points = {}
    feedback, blocks = [], []

    def mark(name, pairs, worth, hint, required=True):
        wrong = []
        points[name] = 0
        for i, (got, want) in enumerate(pairs, 1):
            if type(want) is float:
                correct = got is not None and abs(got - want) <= 1e-6
            else:
                correct = got == want
            if correct:
                points[name] += worth
            else:
                wrong.append(i)
        if wrong:
            if required:
                blocks.append(name)
            at = " " + str(wrong) if name not in key["summary"] else ""
            feedback.append(f"{name}{at} — {hint}")

    mark("checks", zip(submission["checks"], key["checks"], strict=True), 2,
         "Kiểm xác suất theo tầng, kiểu nhãn, mã nhánh, thời điểm và miền dự báo.")
    for field, value, hint in (
        ("changed", 1, "Đếm người có hai lựa chọn khác nhau, kể cả mã 0."),
        ("cost_R_k", 1, "Cộng phí theo R, bất kể nhánh quan sát hay thành công."),
        ("cost_T_k", 1, "Cộng phí theo T, kể cả người có nhãn bằng 0."),
        ("ipw_k", 2, "Dùng xác suất của nhánh ghi nhận. Trừ chênh phí R trừ T một lần."),
        ("aipw_k", 3, "Cộng hiệu dự báo và hiệu chỉnh phần dư theo nhánh thực nhận."),
    ):
        pairs = ((a[field], b[field]) for a, b in zip(submission["lots"], key["lots"], strict=True))
        mark(field, pairs, value, hint, field in ("ipw_k", "aipw_k"))
    for field, value, hint in (
        ("mean_ipw_k", 2, "Trung bình tám tổng IPW theo lô."),
        ("mean_aipw_k", 2, "Lấy trung bình tám tổng AIPW theo lô."),
        ("se_k", 4, "Dùng độ lệch chuẩn mẫu của tám hiệu rồi chia căn tám."),
        ("low_k", 3, "Cận dưới dùng phân vị t với bảy bậc tự do."),
        ("high_k", 3, "Cận trên dùng cùng sai số chuẩn với cận dưới."),
        ("verdict", 6, "Chỉ chọn R hoặc T khi toàn khoảng AIPW nằm cùng phía của 0."),
    ):
        mark(field, [(submission["summary"][field], key["summary"][field])], value, hint)
    score = sum(points.values())
    passed = score >= 80 and not blocks
    if not feedback:
        feedback.append("Đúng toàn bộ. Hãy bảo vệ giả định ngẫu nhiên hóa và đơn vị suy luận.")
    return dict(disclaimer=NOTICE, case_id=key["case_id"], passed=passed, score=score,
                points=points, blocking=blocks, feedback=feedback)
