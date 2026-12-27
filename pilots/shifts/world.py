"""Exogenous P09 population and later observations. Never imported by the policy."""

from random import Random

from studies.queueing.inputs import day, fingerprint

NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
UNIT = "hồ sơ đúng hạn tương đương/ngày"
N = 750
EXPLANATION = (
    "Điểm bằng số đúng hạn trừ phí dự phòng và chuyển ca, chờ lâu, tồn, chi phí làm lại. "
    "Chỉ dùng số lượt đến trước phút 30 và 90 để điều động nhân viên đã đồng ý. "
    "Tỷ lệ đúng hạn tính trên toàn bộ hồ sơ, kể cả tồn. " + NOTICE
)


def generate(seed: int, scenario: str):
    if type(seed) is not int or seed < 0 or type(scenario) is not str or scenario not in (
            "base", "shift", "reversal"):
        raise ValueError("Expected a nonnegative integer seed and base, shift or reversal")
    data, repeat, _ = day(seed, "base")
    # The same latent day is used for all three counterfactual streams.
    prior = fingerprint([data, repeat])
    if scenario != "base":
        shifted, check, _ = day(seed, "shift")
        if check != repeat:
            raise ValueError("Inconsistent population")
        if scenario == "shift":
            data = shifted
        else:
            stop = Random(f"RDL40-{seed}").choice((30, 60, 90, 120))
            for q, early in zip(data["jobs"], shifted["jobs"], strict=True):
                if early["release"] < stop:
                    q.update(early)
                else:
                    delay = (600 - q["release"]) // 12
                    q["release"] += delay
                    q["due"] = min(600, q["due"] + delay)
    signature = fingerprint([data, repeat, "RDL-40.1"])
    return data, repeat, prior, signature
