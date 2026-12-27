"""Synthetic public instance and wire contract. No future generation in this module."""

from studies.inventory.spec import DISCLAIMER, N, DAYS, UNIT, digest, instance

STAGES = (0, 4, 7, 10, DAYS)
FIXED = ("baseline", "reference")
ADAPTIVE = ("simple", "state", "naive", "candidate")
METHODS = FIXED + ADAPTIVE
SCENARIOS = ("base", "shift", "reversal")
EXPLANATION = (
    "Điểm là âm tổng phí chuyến, giữ tồn, thiếu cầu và hụt tồn cuối kỳ. "
    "Hai lịch cố định đối chiếu với bốn lịch cập nhật trước ngày 4, 7 và 10. "
    "Chỉ lượng khả dụng và lượng đã phục vụ được dùng để cập nhật. "
    "Lịch đề xuất coi cạn máy là thông tin cận dưới của cầu."
)


def check(seed, scenario):
    if type(seed) is not int or not 0 <= seed < 2**63:
        raise ValueError("Expected a nonnegative 63-bit integer seed")
    if type(scenario) is not str or scenario not in SCENARIOS:
        raise ValueError("Expected base, shift or reversal")


def public(seed):
    data, truth = instance(seed)
    return data, truth["rng"]


def header(data, seed, scenario):
    return dict(seed=seed, scenario=scenario, n=N, unit=UNIT, disclaimer=DISCLAIMER,
                input_hash=digest(data, ordered=True), explanation=EXPLANATION)
