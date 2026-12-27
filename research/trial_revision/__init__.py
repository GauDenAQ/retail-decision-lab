"""RDL-78: additive P12 checks. No changes to the frozen project."""

import lab  # noqa: F401  Set the original one-thread runtime before NumPy.
from quality.trial_review.p12 import NOTICE, check, inspect

__all__ = ("check", "inspect", "NOTICE")
