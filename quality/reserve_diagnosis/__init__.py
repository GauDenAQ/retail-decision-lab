"""P04 arithmetic diagnosis on closed development cases only. No trial execution."""

from research.reserve_trial import NOTICE, require

CASES = {4206: ("d=0.24", "d=0.21", "d=0.18"), 4209: ("d=0.27", "d=0.12", "d=0.10")}

__all__ = ["CASES", "NOTICE", "require"]
