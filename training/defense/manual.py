"""Read exercises without evaluating document content. Verify keyed arithmetic."""

from __future__ import annotations

from collections import Counter
from fractions import Fraction as F
from pathlib import Path
import re

from .proofs import CASES

HERE = Path(__file__).resolve().parent
NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
REVEAL = ("P08", "P09", "P10", "P13")


def sections(filename, root=HERE):
    document = (root / filename).read_text(encoding="utf-8-sig")
    if NOTICE not in document.split("## ")[0]:
        raise ValueError(f"Thiếu ghi chú mô phỏng ở {filename}")
    chunks = re.split(r"^## (P\d\d)\s*$", document, flags=re.M)
    keys = tuple(chunks[1::2])
    if keys != (REVEAL if filename == "reveal.md" else tuple(CASES)):
        raise ValueError(f"Thiếu, trùng hoặc đảo thứ tự đề trong {filename}")
    return {name: block.strip() for name, block in zip(keys, chunks[2::2], strict=True)}


def matrix(block, names, width):
    lines = [s.strip().strip("|") for s in block.splitlines() if s.startswith("|")]
    identifiers = names.split()
    if len(lines) != len(identifiers) + 2:
        raise ValueError("Sai số hàng của bảng dữ liệu")
    if any(len(s.split("|")) != 1 + width for s in lines[:2]):
        raise ValueError("Tiêu đề và dữ liệu không cùng số cột")
    records = {}
    for line, name in zip(lines[2:], identifiers, strict=True):
        label, *raw = [v.strip() for v in line.split("|")]
        if name != label or len(raw) != width or any(not re.fullmatch(r"-?[0-9]+", v) for v in raw):
            raise ValueError(f"Sai nhãn hoặc số trong hàng {name}")
        records[name] = tuple(map(int, raw))
    return records


def inputs(code, root=HERE):
    names, width, _ = CASES[code]
    if code == "P09":
        at_start = matrix(sections("questions.md", root)[code], "A", width)
        arrival = matrix(sections("reveal.md", root)[code], "B", width)
        return at_start | arrival
    return matrix(sections("questions.md", root)[code], names, width)


def results(code, root=HERE):
    *_, calculate = CASES[code]
    rows = inputs(code, root)
    followup = sections("reveal.md", root)
    extra = {"P10": ("A B", 3), "P13": ("D0 D1", 1)}
    hidden = matrix(followup[code], *extra[code]) if code in extra else {}
    return calculate(rows, hidden)


def display(number):
    """Show short, exact decimals or a reduced fraction. Do not round."""
    value = F(number)
    for digits in range(5):
        scaled = value * 10**digits
        if scaled.denominator == 1:
            if not digits:
                return str(int(scaled))
            s = str(abs(int(scaled))).zfill(digits + 1)
            return ("-" if scaled < 0 else "") + s[:-digits] + "," + s[-digits:]
    return str(value)


def check(code, root=HERE):
    block = sections("answers.md", root)[code]
    fields = [f"{label} = {display(v)}" for label, v in results(code, root).items()]
    reported = re.findall(r"`([^`\n]+ = [^`\n]+)`", block)
    if Counter(reported) != Counter(fields):
        missing = list((Counter(fields) - Counter(reported)).elements())
        extra = list((Counter(reported) - Counter(fields)).elements())
        raise ValueError(f"{code} · cần {missing}, ghi khác hoặc trùng {extra}")
    if any(f"**{role}" not in block for role in ("Sản phẩm", "Kỹ thuật", "Tài chính", "Rủi ro")):
        raise ValueError(f"{code} · thiếu góc phản biện")
    return fields
