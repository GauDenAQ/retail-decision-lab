"""Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Independent second check of reviewer title order, including deliberate swaps.
"""

import math
import re
from collections import Counter
from functools import lru_cache
from hashlib import sha256
from unicodedata import normalize

import orjson

from . import MODES, NOTICE, PROFILES
from .audit import make_checker, require, score
from .schedule import simulate
from .study import HERE, METHODS, digest, load_blocks, read_lock
from .world import generate


@lru_cache(maxsize=4096)
def tokens(s):
    return re.findall(r"\w+", normalize("NFC", s).casefold())


def make_inspector(shift):
    @lru_cache(None)
    def top(i, s):
        query, truth = shift.tickets[i].question, shift.hidden[i]
        role = truth.after if s >= 210 else query.group
        corpus = [(ref, tokens(name)) for name, begin, end, pub, chans, group, ref, _ in shift.book
                  if pub <= s and begin <= truth.event < end and
                  (group == "*" or group == role) and truth.channel in chans]
        if not corpus:
            return ()
        n = len(corpus)
        total = sum(len(ts) for _, ts in corpus)
        terms = dict.fromkeys(tokens(query.text))
        postings = {term: [] for term in terms}
        for ref, ts in corpus:
            for term in terms:
                count = ts.count(term)
                if count:
                    postings[term].append((ref, count, len(ts)))
        values = Counter()
        for hits in postings.values():
            df = len(hits)
            weight = math.log1p((n - df + 0.5) / (df + 0.5))
            for code, tf, size in hits:
                values[code] += (2.2 * tf * weight) / (tf + 0.3 + 0.9 * n * size / total)
        return tuple(sorted(values, key=lambda ref: (-round(values[ref], 12), ref))[:3])
    return top


def verify_titles(trace, top):
    count = 0
    for i, job, _, _, _, s, _, _, _, _, titles in trace:
        if job == "review":
            require(tuple(titles) == top(i, s), "Sai ba tiêu đề hoặc sai thứ tự")
            count += 1
    return count


def inspect_one(block, lock):
    shift = generate(block["seed"], block["mode"])
    require(digest(shift) == block["data_sha256"], "Sai dữ liệu ca")
    allowed, top = make_checker(shift), make_inspector(shift)
    count = 0
    cache = {}
    for profile in PROFILES:
        for method in METHODS:
            expected = block["runs"][profile][method]
            trace = simulate(shift, method, lock["threshold"], profile, allowed, cache)
            saved = orjson.dumps(trace)
            require(sha256(saved).hexdigest() == expected["trace_sha256"], "Sai vết quyết định")
            plain = orjson.loads(saved)
            measured = score(shift, plain, profile, allowed)
            require(measured["totals"] == expected["totals"]
                    and measured["waits"] == expected["waits"]
                    and [r[0] for r in measured["failures"]] == expected["failed_ids"],
                    "Lệch phút, hàng đợi hoặc sự cố")
            count += verify_titles(plain, top)
    return count


def main():
    print(NOTICE, flush=True)
    lock = read_lock()
    for mode in MODES:
        blocks = load_blocks(HERE / "evidence" / (mode + ".jsonl.gz"))
        require(len(blocks) == 600, "Thiếu ca")
        total = 0
        for i, block in enumerate(blocks):
            total += inspect_one(block, lock)
            if (i + 1) % 100 == 0:
                print(mode, i + 1, total, flush=True)
        del blocks


if __name__ == "__main__":
    main()
