"""All fields strict by default. Any permitted float difference is disclosed."""
from fractions import Fraction
import math
import re
import struct

from . import need

# Only these leaves have a numerical transport budget (post-hoc, not historical).
REAL = re.compile(r"(?:first\[\d+\]\.(?:objective_k|columns\[\d+\]\[1\])|"
                  r"second\[\d+\]\.old_terms_k|final\.v0_float_k\.(?:objective|bound))")
PRICE = re.compile(r"(?:first\[\d+\]\.raw|final\.v0_float_k\.prices)\[([0-3])\]")


def rank(x):
    code = struct.unpack(">Q", struct.pack(">d", abs(x)))[0]
    return -code if x < 0 else code


def diff(old, new, path, changes, errors):
    """Traverse canonical JSON. Never compare booleans and integers by Python ==."""
    if type(old) is not type(new):
        errors.append(path + ": type")
    elif type(old) is dict:
        if old.keys() != new.keys():
            errors.append(path + ": keys")
        for k in sorted(old.keys() & new.keys()):
            diff(old[k], new[k], path + "." + k, changes, errors)
    elif type(old) is list:
        if len(old) != len(new):
            errors.append(path + ": length")
        for i, (a, b) in enumerate(zip(old, new)):
            diff(a, b, f"{path}[{i}]", changes, errors)
    elif type(old) is float:
        need(math.isfinite(old) and math.isfinite(new), "nonfinite " + path)
        if old.hex() == new.hex():
            return
        p = PRICE.fullmatch(path)
        distance, delta = abs(rank(old) - rank(new)), abs(old - new)
        unit = "kVND"
        if p:
            scale = 10**6 if p[1] == "3" else 10**9
            unit = "ratio" if p[1] == "3" else "kVND/contact"
            ok = (min(old, new) >= 0 and distance <= 64 and delta <= 1e-12
                  and math.ceil(Fraction(old) * scale) == math.ceil(Fraction(new) * scale))
        else:
            ok = bool(REAL.fullmatch(path)) and distance <= 8 and delta <= 1e-7
        changes.append(dict(path=path, saved=old, live=new, abs_delta=delta,
                            ulp=distance, unit=unit, within_budget=ok))
        if not ok:
            errors.append(path + ": unexplained float")
    elif old != new:
        errors.append(f"{path}: {old!r} -> {new!r}")


def journals(saved, live, fingerprints, changes, errors):
    """Compare RDL-134 rows after the full fingerprints were verified separately."""
    count = len(fingerprints)
    need(len(saved) == len(live) == 2 * count + 3, "journal count")
    diff(saved[0], live[0], "identity", changes, errors)
    diff(saved[count+1], live[count+1], "settings", changes, errors)
    for i, pin in enumerate(fingerprints):
        a, b = saved[1+i].copy(), live[1+i].copy()
        need(a.pop("fingerprint") == pin["saved"] and b.pop("fingerprint") == pin["live"],
             "observation evidence mismatch")
        diff(a, b, f"first[{i}]", changes, errors)
        diff(saved[count+2+i], live[count+2+i], f"second[{i}]", changes, errors)
    diff(saved[-1], live[-1], "final", changes, errors)
