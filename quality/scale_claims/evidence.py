"""Verify a pinned archive in memory, one ledger block at a time. No extraction."""
from collections import Counter
from gzip import GzipFile
from hashlib import sha256
from io import BytesIO
import json
from math import fsum
from pathlib import Path
from zipfile import ZipFile

from . import ARCHIVE_SHA, MIB, NOTICE, PHASES, REGISTRATION, SCALE, WIDTH, ZERO
from .proof import canonical, digest, hexid, match, natural, number, require
from .audit import first_pass, primary, tally

HEAD_1M = "6dc43d6c0fb53c06de203f209c139e2e3cf13bad4d07eb9ff613d6f8c0f945bb"
MAX_BYTES = 4*MIB


def file_info(path):
    size = Path(path).stat().st_size
    require(0 < size <= 192*MIB, "unexpected ZIP size")
    h = sha256()
    with open(path, "rb") as src:
        for part in iter(lambda: src.read(MIB), b""):
            h.update(part)
    return dict(bytes=size, sha256=h.hexdigest())


class Store:
    def __init__(self, z):
        members = z.infolist()
        require(len(members) <= 8000 and len(set(z.namelist())) == len(members)
                and sum(entry.file_size for entry in members) <= 192*MIB
                and all(0 < entry.file_size <= MAX_BYTES and not entry.is_dir() for entry in members),
                "ZIP count, duplicate names, directory or size")
        self.z = z
        self.members = {}
        self.records = {}
        self.stats = {}
        self.kinds = Counter()
        self.position = 0
        self.prev = ZERO
        self.ns = 0
        self.size = 0

    def read(self, name, kind):
        require(name not in self.members, "member visited twice")
        blob = self.z.read(name)
        size = len(blob)
        self.size += size
        self.members[name] = [size, sha256(blob).hexdigest()]
        if name.endswith(".json.gz"):
            with GzipFile(fileobj=BytesIO(blob)) as data:
                blob = data.read(MAX_BYTES + 1)
            require(len(blob) <= MAX_BYTES, "gzip expansion")
            self.records[name] = [size, len(blob)]
        row = json.loads(blob)
        require(blob == canonical(row), "non-canonical or duplicate key")
        info = self.stats.setdefault(kind, {"count": 0})
        info["count"] += 1
        for key, n in [("stored", size), ("json", len(blob))]:
            agg = info.setdefault(key, dict(bytes=0, max_bytes=0))
            agg["bytes"] += n
            if n > agg["max_bytes"]:
                agg.update(largest=name, max_bytes=n)
        return row

    def event(self, stage, index, kinds):
        row = self.read(f"{self.position:05d}.event", "event")
        key, date = row["kind"], row["time_ns"]
        require(key in kinds and natural(date) and date >= self.ns, "event order or clock")
        match({k: v for k, v in row.items() if k not in ("sha256", "data")},
              dict(kind=key, stage=stage, index=index, time_ns=date, seq=self.position,
                   prev=self.prev, registration=REGISTRATION, disclaimer=NOTICE), "event identity")
        stamp = row.pop("sha256")
        require(stamp == digest(row), "event digest")
        self.kinds[key] += 1
        self.prev, self.ns = stamp, date
        self.position += 1
        return key, row["data"]

    def inventory(self):
        require(len(self.z.infolist()) == len(self.members), "unknown member")
        return dict(events=dict(self.kinds), files=len(self.members), groups=self.stats,
                    max_record_gzip_bytes=max(x[0] for x in self.records.values()),
                    max_record_json_bytes=max(x[1] for x in self.records.values()),
                    record_bytes=self.records, records=len(self.records), stored_bytes=self.size,
                    tree_sha256=digest([[k, *self.members[k]] for k in sorted(self.members)]))


def ledger(store, reg, stage, i, done, stops, order, seen):
    folder = f"{stage}_{i:02d}"
    cfg = reg["stages"][stage]
    B = cfg["n"] // WIDTH
    base = store.size
    heads = [ZERO]

    def read(role):
        step = len(heads)-1
        prefix = f"{folder}/{step:06d}"
        row = store.read(prefix+".json.gz", role)
        stamp = row.pop("sha256")
        require(digest(row) == stamp, "record digest")
        content = row.pop("data")
        match(row, dict(seq=step, stage=role, prev=heads[-1], plan_sha256=done["plan"],
                        disclaimer=NOTICE), "record binding")
        match(store.read(prefix+".anchor", "anchor"),
              dict(seq=step, head=stamp, plan=done["plan"], disclaimer=NOTICE), "anchor")
        heads.append(stamp)
        return content

    plan = read("plan")
    ticket = plan["seed"]
    require(type(ticket) is int and 2**62 <= ticket < 2**63, "position outside registered domain")
    if stage == PHASES[0]:
        order.append(ticket)
    else:
        require(order[i] == ticket, "position changed")
    match(plan, dict(**cfg, scale=SCALE, p01=reg["p01"], stage=stage, index=i, seed=ticket,
                     products=50, registration=REGISTRATION, threads=1, disclaimer=NOTICE), "plan")
    match([done["steps"], done["plan"]], [2*B+3, digest(plan)], "plan pin or count")
    first = [first_pass(read("first"), j) for j in range(B)]
    overlap = duplicate_edges = 0
    for j, entry in enumerate(first):
        index = i, j
        if index in seen:
            require(seen[index] == entry["signature"], "different nested first block")
            overlap += 1
            duplicate_edges += entry["edges"]
        else:
            seen[index] = entry["signature"]
    result, extra = tally(first, read("prices"), lambda j: read("second"), lambda: read("summary"))
    extra.update(repeated_blocks=overlap, repeated_edges=duplicate_edges)
    match(done["metrics"], result["metrics"], "recorded metrics")
    match([done["head"], done["bytes"]], [heads[-1], store.size-base], "ledger close")
    resume = [heads.index(s["head"]) for s in stops]
    require(resume == sorted(resume), "checkpoint rollback")
    return result, extra


def timing(done, checked, stops, cfg):
    require(set(done) == set("attempts bytes check_s cpu_s elapsed_s head last_build_s lp_s metrics "
                             "peak_mib plan steps v0_build_s v0_check_s v0_s v0_temp_bytes".split())
            and set(checked) == set("cpu_s elapsed_s lp_s peak_mib recheck_s replay_s".split()),
            "resources schema")
    match(done["attempts"], 1+len(stops), "attempt counter")
    spent = 0.
    for stop in stops:
        require(stop["reason"] == "checkpoint" and hexid(stop["head"]) and number(stop["spent"])
                and stop["spent"] >= spent, "incomplete attempt or lost process")
        spent = stop["spent"]
    logs = [*stops, done, checked]
    for log in logs:
        require(all(number(v) for k, v in log.items() if k.endswith(("_s", "_mib")))
                and 0 < log["peak_mib"] <= cfg["memory_mib"], "bad timing or peak")
    charged = checked["elapsed_s"]
    require(0 < charged <= cfg["seconds"] and
            checked["recheck_s"] == charged-done["elapsed_s"] and
            checked["replay_s"] <= checked["recheck_s"]+1e-4 and
            done["v0_build_s"] + done["v0_check_s"] <= done["v0_s"]+1e-6 and
            spent+done["check_s"]+done["last_build_s"]+done["v0_s"] <= done["elapsed_s"]+1e-6,
            "charged seconds")
    require(all(natural(done[k]) and done[k] for k in ("bytes","v0_temp_bytes")), "size")
    disk = done["bytes"] + done["v0_temp_bytes"]
    require(disk <= cfg["disk_mib"]*MIB, "disk with temporary files")
    return dict(done={k: v for k,v in done.items() if k != "metrics"}, checked=checked,
                pauses=stops, charged_s=charged, charged_s_per_block=charged/(cfg["n"]//WIDTH),
                seconds_remaining=cfg["seconds"]-charged, disk_bytes=disk,
                disk_bytes_remaining=cfg["disk_mib"]*MIB-disk, coverage="recorded",
                recorded_cpu_s=fsum(log["cpu_s"] for log in logs),
                recorded_lp_s=fsum(log["lp_s"] for log in logs),
                recorded_peak_mib=max(log["peak_mib"] for log in logs),
                lost_attempts=0, recorded_overruns=0)


def reconstruct(path, extended_sha256=None):
    """Default is pinned to the approved two-stage campaign. No autodiscovery."""
    if extended_sha256 is not None:
        require(hexid(extended_sha256) and extended_sha256 != ARCHIVE_SHA,
                "separate trusted digest required")
    tag = file_info(path)
    require(tag["sha256"] == (extended_sha256 or ARCHIVE_SHA), "archive pin mismatch")
    with ZipFile(path) as archive:
        return inspect_archive(Store(archive), tag, PHASES if extended_sha256 else PHASES[:2])


def inspect_archive(store, tag, stages):
    reg = store.read("registration.json", "registration")
    require(digest(reg) == REGISTRATION and reg["order"] == list(PHASES)
            and reg["dry"] is False and reg["disclaimer"] == NOTICE, "registration pin")
    order, cases, reviews, aux = [], [], [], []
    seen, stats = {}, {}
    commit = decision = None
    for stage in stages:
        begin = store.position
        cfg = reg["stages"][stage]
        n = cfg["count"]
        gate = store.event(stage, 0, ("GATE",))[1]
        commit = commit or gate["commit"]
        reviews.append(gate["review"])
        match(gate, dict(commit=commit, review=reviews[-1]), "gate commit")
        require(hexid(commit, 40) and hexid(reviews[-1]), "gate format")
        batch = []
        for i in range(n):
            stops = []
            while True:
                opened = store.event(stage, i, ("OPEN",))[1]
                match(opened, dict(attempt=1+len(stops), checkpoint=stops[-1]["head"] if stops else ZERO),
                      "open or resume")
                action, done = store.event(stage, i, ("PAUSE", "DONE"))
                if action == "DONE":
                    break
                stops.append(done)
            batch.append((store.position-1, done, stops))
        match(store.event(stage, n, ("VERIFY_OPEN",))[1], {}, "verification open")
        receipt = store.event(stage, n, ("CHECKED",))[1]
        require(set(receipt) == {"timing", "primary"} and len(receipt["timing"]) == n, "receipt")
        for i, (at, done, stops) in enumerate(batch):
            measurement = timing(done, receipt["timing"][i], stops, cfg)
            result, extra = ledger(store, reg, stage, i, done, stops, order, seen)
            cases.append(dict(stage=stage, index=i, n=cfg["n"], done_event=at,
                              checked_event=store.position-1, resources=measurement, **result))
            aux.append(extra)
        current = cases[-n:]
        if stage == PHASES[0]:
            require(len(set(order)) == n and digest(order) == reg["seeds_sha256"], "order commitment")
            decision = primary([row["metrics"] for row in current])
        if stage == "1m":
            require(store.prev == HEAD_1M, "previous two stages changed")
        match(receipt["primary"], decision, "hypothesis test")
        resources = [row["resources"] for row in current]
        stats[stage] = dict(config=cfg, events=store.position-begin,
                            charged_s=fsum(r["charged_s"] for r in resources),
                            recorded_peak_mib=max(r["recorded_peak_mib"] for r in resources),
                            recorded_lp_s=fsum(r["recorded_lp_s"] for r in resources),
                            recorded_cpu_s=fsum(r["recorded_cpu_s"] for r in resources),
                            lost_attempts=0, required_limit_violations=0,
                            blocks=sum(r["blocks"] for r in current),
                            free_over_prefix_blocks=sum(r["metrics"]["free_blocks"] for r in current),
                            records_bytes=sum(r["done"]["bytes"] for r in resources))
    report = dict(schema="P01-delivery-1", disclaimer=NOTICE, registration=REGISTRATION, dry=False,
                  published_review_run=False, review="structure_and_recorded_arithmetic_only",
                  unit="VND", resource_order=["channel_0","channel_1","channel_2","VND"],
                  zip=tag, head=store.prev, commit=commit, reviews=reviews, stage=stages[-1],
                  cases=cases, stages=stats, primary=decision, inventory=store.inventory())
    return report, aux


def compare(reference, rebuilt):
    """Exact nested equality except restricted LP diagnostics recalculated with fsum."""
    def visit(a, b, path):
        require(type(a) is type(b), "type mismatch "+path)
        if type(a) is dict:
            require(a.keys() == b.keys(), "keys mismatch "+path)
            for k, value in a.items():
                visit(value, b[k], path+"/"+str(k))
        elif type(a) is list:
            require(len(a) == len(b), "count mismatch "+path)
            for i, value in enumerate(a):
                visit(value, b[i], path+"/"+str(i))
        elif type(a) is float and "/lp/" in path:
            # Computational decimals only. Int prices, rounded targets and final claims are exact.
            epsilon = 1e-3 if path.endswith("/3") and ("margin" in path or "excess" in path) else 1e-6
            require(number(abs(a)) and abs(a-b) <= epsilon, "LP mismatch "+path)
        else:
            require(a == b, "field differs "+path)
    visit(reference, rebuilt, "")
