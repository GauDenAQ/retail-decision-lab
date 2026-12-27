"""Exploratory appointment costs on four fixed, synthetic P07 schedules."""
from pathlib import Path

from quality.shift_review import NOTICE, UNIT

HERE = Path(__file__).resolve().parent
PROTOCOL_SHA256 = "05235345e3eb0866554d561e2656ea4ac0795fd90bddc73abe26b48e1d1f729a"
DELAYS = (0, 15, 30, 45, 60)
FEES = (0, 6000, 14000)
LAWS = ("I", "C")
RULES = (*LAWS, "R")
ORDER = ("reference", "candidate", "p07", "baseline")

