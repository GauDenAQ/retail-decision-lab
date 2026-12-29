"""Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"""

import math
import re
import unicodedata
from collections import Counter
from functools import lru_cache

from .world import VOCAB


@lru_cache(maxsize=4096)
def words(text):
    return tuple(re.findall(r"\w+", unicodedata.normalize("NFC", text).casefold()))


def interpret(text, human):
    """A small phrase dictionary. The human also knows local nicknames."""
    tokens = words(text)
    for terms in VOCAB:
        for j, phrase in enumerate(terms[:4 if human else 3]):
            prefix = words(phrase)
            if tokens[:len(prefix)] == prefix:
                return " ".join((*words(terms[0]), *tokens[len(prefix):])), (100, 90, 80, 70)[j]
    return "", 0


def eligible(docs, query, now):
    """Filter before even counting document frequencies."""
    return [d for d in docs
            if d.publish <= now and d.group in ("*", query.group)
            and query.channel in d.channels and d.start <= query.event < d.end]


def bm25(pool, text):
    """Okapi BM25 over titles only. Positive matches, then stable source code."""
    if not pool:
        return []
    titles = [words(d.title) for d in pool]
    n = len(pool)
    average = sum(map(len, titles)) / n
    weights = {}
    for term in dict.fromkeys(words(text)):
        freq = sum(term in title for title in titles)
        if freq:
            weights[term] = math.log1p((n - freq + 0.5) / (freq + 0.5))
    hits = []
    for title, doc in zip(titles, pool):
        norm = 1.2 * (0.25 + 0.75 * len(title) / average)
        score = 0.0
        for term, weight in weights.items():
            tf = title.count(term)
            if tf:
                score += weight * tf * 2.2 / (tf + norm)
        if score > 0:
            hits.append((-round(score, 12), doc.code, doc))
    return [d for _, _, d in sorted(hits)]


def prepare(docs, query, now):
    if query.event is None or query.channel is None or query.weekend is None:
        return None
    pool = eligible(docs, query, now)
    ranked = bm25(pool, query.text)
    counts = Counter(doc.title for doc in pool)
    return pool, ranked, counts


def pick(prepared, query, method, threshold):
    """Return action, source or None, explanation, inspected titles (IDs only)."""
    if prepared is None:
        return "ask", None, "thiếu dữ kiện", ()
    pool, ranked, counts = prepared
    if method == "all" or method == "manual3":
        return "review", None, "kiểm tay", ()
    if method in ("review", "catalog"):
        # Human validates the requested topic before quoting anything.
        want, _ = interpret(query.text, True)
        options = ranked[:3] if method == "review" else pool
        inspected = tuple(d.code for d in options) if method == "review" else ()
        target = next((d for d in options if d.title == want), None)
        if target is None and method == "review":
            return "deep", None, "không khớp ba tiêu đề", inspected
        if target is None or counts[want] > 1:
            reason = "mâu thuẫn" if target else "không có nguồn phù hợp"
            return "hold", None, reason, inspected
        return "cite", target, "người kiểm đối chiếu", inspected
    if method not in ("bm25", "rerank", "first"):
        raise ValueError("Cách tra cứu không hợp lệ")
    if not ranked:
        return "review", None, "không khớp từ", ()
    target = ranked[0]
    if method != "bm25":
        want, strength = interpret(query.text, False)
        if method == "rerank":
            # Primary key is topic fit. Eligibility at both clocks and day section
            # are mandatory. Never break conflicts by score.
            target = next((d for d in ranked if d.title == want), target)
        strength = strength if target.title == want else 40
        if strength < threshold:
            return "review", None, "dưới ngưỡng", ()
    if counts[target.title] > 1:
        return "review", None, "mâu thuẫn", ()
    return "cite", target, "khớp từ" if method == "bm25" else "đủ điểm", ()


def show(action, doc, query):
    if action != "cite":
        return action, None, None
    return action, doc.code, doc.parts[int(query.weekend)]
