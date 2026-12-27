"""Cost-plus pilot estimates. Integer VND, decimal rates, no external services."""
from __future__ import annotations

import argparse
import csv
from decimal import Context, Decimal, DivisionByZero, InvalidOperation, Overflow, ROUND_HALF_EVEN, localcontext
from fractions import Fraction
from math import ceil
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
    # Exact integer division even if a caller changed decimal rounding, traps or exponent limits.
    return Decimal(ceil(int(base) * (1 + Fraction(reserve)) / (1 - Fraction(target))))


def estimates() -> list[dict]:
    # No inherited precision, overflow limits or traps. 64 digits cover a 16-digit
    # cost times a rate with up to 16 integral and 12 fractional digits.
    with localcontext(Context(prec=64, rounding=ROUND_HALF_EVEN, Emin=-999999, Emax=999999,
                              traps=[InvalidOperation, DivisionByZero, Overflow])):
        return _estimates()


def _whole(value, name):
    if type(value) is not int or not 0 <= value < 10**16:
        raise ValueError(f"{name} must be a nonnegative integer below 10**16")
    return value


def _estimates() -> list[dict]:
    if ROLES != ("product","data","optimization","engineering","qa") or len(RATES) != len(ROLES):
        raise ValueError("expected five role rates")
    if len(PLANS) != 3 or any(len(row)!=7 for row in PLANS) or tuple(plan[0] for plan in PLANS) != ("Thấp","Cơ sở","Cao"):
        raise ValueError("expected low, base and high cases")
    if set(PILOTS) != {"P01","P03","P07"}:
        raise ValueError("expected three pilots")
    entries = []
    rates = tuple(_whole(rate,"rate") for rate in RATES)
    for code, cases in PILOTS.items():
        for days, (label, hosting, licenses, testing, warranty, reserve, margin) in zip(cases, PLANS, strict=True):
            labor = sum(_whole(day, "days")*rate for day,rate in zip(days,rates,strict=True))
            for amount in (hosting, licenses, testing, warranty):
                _whole(amount, "expense")
            cost = labor + hosting + licenses + testing + warranty
            reserved = Decimal(_whole(cost, 'cost')) * (1 + _decimal(reserve, 'contingency'))
            # Preserve fractional intermediate costs. Only the sale price is rounded up.
            if reserved == reserved.to_integral_value():
                reserved = int(reserved)
            row = dict(project=code, scenario=label)
            for role, day, rate in zip(ROLES, days, rates, strict=True):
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
