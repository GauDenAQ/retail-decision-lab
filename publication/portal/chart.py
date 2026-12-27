"""Render the P13 comparator example in the repository overview from actual scores."""
from __future__ import annotations

from html import escape


def vietnamese(x):
    return f"{x:+,.0f}".replace(",", ".").replace("-", "−")


def render(payload):
    case = next(p for p in payload["projects"] if p["project"] == "P13")
    if case["unit"] != "nghìn đồng / kỳ" or len(case["runs"]) != 5:
        raise ValueError("P13 figure scope")
    rows = [(r["seed"], *(r["scores"]["solve"] - r["scores"][k]
                         for k in ("buffered", "baseline"))) for r in case["runs"]]
    if any(not (-3000 < a < 0 < b < 6000) for _, a, b in rows):
        raise ValueError("Revisit chart domain and caption")
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1080 432" width="1080" height="432" role="img" aria-labelledby="title descr">',
        '<title id="title">P13 · Hiệu điểm theo đối chứng trên 180 máy ATM mô phỏng</title>',
        '<desc id="descr">Thuật toán thắng lịch định kỳ, thua lịch dự phòng ở cả năm hạt. Nghìn đồng mỗi kỳ.</desc>',
        '<rect x="0" y="0" width="1080" height="432" rx="18" fill="#0a3034"/>',
        '<g font-family="Segoe UI,Arial,sans-serif" fill="#ffffff">',
        '<text x="42" y="44" fill="#8ee0c7" font-size="18" font-weight="700" letter-spacing="1.5">P13  /  TIẾP QUỸ ATM</text>',
        '<text x="1036" y="44" font-size="17" text-anchor="end" fill="#c6dedc">180 máy mỗi lượt · nghìn đồng / kỳ</text>',
        '<text x="42" y="88" font-size="33" font-weight="700">Cùng một phương án, hai kết luận</text>',
        '<g font-size="18" fill="#c6dedc"><text x="42" y="138">Hạt</text>',
        '<text x="430" y="138" text-anchor="end" fill="#ffc792">So với lịch dự phòng</text>',
        '<text x="472" y="138" fill="#88eacc">So với lịch định kỳ</text></g>',
        '<path d="M42 154H1036M42 361H1036" stroke="#396166"/>',
        '<path d="M451 154V361" stroke="#9dbbbb" stroke-width="2"/>']
    for j,(seed,left,right) in enumerate(rows):
        y = 179+39*j
        parts.append(f'<text x="42" y="{y+6}" font-size="19">{seed}</text>')
        for val, color, negative in ((left, "#ffc792", True), (right, "#88eacc", False)):
            w = round(abs(val)*.085, 3)
            x = 451-w if negative else 451
            anchor = "end" if negative else "start"
            label = x-13 if negative else x+w+13
            parts += [
                f'<rect x="{x}" y="{y-10}" width="{w}" height="20" rx="3" fill="{color}"/>',
                f'<text x="{label}" y="{y+6}" font-size="18" fill="{color}" text-anchor="{anchor}">{vietnamese(val)}</text>']
    parts.append(f'<text x="42" y="403" font-size="17" fill="#c6dedc">{escape(payload["notice"])}</text></g></svg>')
    return "\n".join(parts)+"\n"
