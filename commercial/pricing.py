"""Cost-plus pilot estimates. Integer VND, decimal rates, no external services."""
from __future__ import annotations

import argparse
import csv
from decimal import Decimal, InvalidOperation, ROUND_CEILING, localcontext
from io import StringIO
from pathlib import Path

NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
ROLES = ("product", "data", "optimization", "engineering", "qa")
RATES = (2_200_000, 2_600_000, 3_100_000, 2_500_000, 2_100_000)
PILOTS = {
    "P01": ((3, 5, 5, 3, 3), (5, 8, 9, 6, 5), (7, 14, 13, 9, 8)),
    "P03": ((3, 6, 6, 4, 4), (6, 10, 10, 6, 6), (9, 15, 15, 10, 9)),
    "P07": ((2, 3, 4, 3, 3), (4, 6, 7, 5, 4), (6, 10, 11, 8, 7)),
}
# Scenario, hosting, licenses, extra acceptance facilities, warranty reserve, contingency, margin.
PLANS = (
    ("Thấp", 1_200_000, 0, 800_000, 1_500_000, ".08", ".20"),
    ("Cơ sở", 2_400_000, 0, 1_600_000, 3_000_000, ".12", ".25"),
    ("Cao", 5_000_000, 0, 3_000_000, 5_000_000, ".18", ".30"),
)


def _decimal(value, name: str) -> Decimal:
    if type(value) not in (int, str, Decimal):
        raise ValueError(f"{name}: use an integer, decimal string or Decimal")
    try:
        x = Decimal(value)
    except (InvalidOperation, ValueError) as exc:
        raise ValueError(name) from exc
    if not x.is_finite() or x < 0 or x >= 10**16 or x.as_tuple().exponent < -12:
        raise ValueError(f"invalid amount or precision in {name}")
    return x


def price(cost, contingency, margin) -> Decimal:
    """Minimum whole-VND pretax price, rounded up, margin as fraction of sales."""
    base = _decimal(cost, "cost")
    reserve = _decimal(contingency, "contingency")
    target = _decimal(margin, "margin")
    if target >= 1:
        raise ValueError("margin must be in [0, 1)")
    if base != base.to_integral_value():
        raise ValueError("cost must be in whole VND")
    with localcontext() as context:
        context.prec = 64
        return (base * (1+reserve) / (1-target)).to_integral_value(rounding=ROUND_CEILING)


def estimates() -> list[dict]:
    entries = []
    for code, cases in PILOTS.items():
        for days, (label, hosting, licenses, testing, warranty, reserve, margin) in zip(cases, PLANS):
            labor = sum(day*rate for day, rate in zip(days, RATES))
            cost = labor + hosting + licenses + testing + warranty
            with localcontext() as context:
                context.prec = 64
                reserved = Decimal(cost)*(1+_decimal(reserve, "contingency"))
            # Preserve fractional intermediate costs. Only the sale price is rounded up.
            if reserved == reserved.to_integral_value():
                reserved = int(reserved)
            row = dict(project=code, scenario=label)
            for role, day, rate in zip(ROLES, days, RATES):
                row[role+"_days"] = day
                row[role+"_vnd_per_day"] = rate
            row.update(person_days=sum(days), labor_vnd=labor, hosting_vnd=hosting,
                       licenses_vnd=licenses, extra_testing_vnd=testing, warranty_vnd=warranty,
                       base_cost_vnd=cost, contingency=Decimal(reserve),
                       reserved_cost_vnd=reserved, margin=Decimal(margin),
                       pretax_vnd=int(price(cost,reserve,margin)), note=NOTICE)
            entries.append(row)
    return entries


def render() -> str:
    rows = estimates()
    stream = StringIO(newline="")
    output = csv.DictWriter(stream, list(rows[0]), lineterminator="\n")
    output.writeheader()
    output.writerows(rows)
    return stream.getvalue()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write",action="store_true",help="Regenerate commercial/estimate.csv")
    args = parser.parse_args()
    path = Path(__file__).with_name("estimate.csv")
    if args.write:
        path.write_text(render(), encoding="utf-8-sig")
    if path.read_text(encoding="utf-8-sig") != render():
        raise SystemExit("Estimate drift. Review inputs before regenerating.")
    print(NOTICE)
    for row in estimates():
        print(row["project"], row["scenario"], row["person_days"], "ngày công",
              f"{row['pretax_vnd']:,} VND trước thuế")


if __name__ == "__main__":
    main()
