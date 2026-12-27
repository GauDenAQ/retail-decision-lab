"""Fixed synthetic fixture generator. No customer data channel."""
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from dataclasses import dataclass
import re

from studies.queueing.inputs import day
from .engine import dispatch

NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
SCHEMA = "OPS-P09/1"
TZ = timezone(timedelta(hours=7))
OPEN = datetime(2026, 9, 30, 20, 0, tzinfo=TZ)
STAMP = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:00(?:Z|\+07:00)")


@dataclass(frozen=True)
class Request:
    seed: int = 3401
    scenario: str = "base"
    calendar: str = "night"
    fixture: str = "clean"

    def __post_init__(self):
        if type(self.seed) is not int or self.seed not in range(3401, 3431):
            raise ValueError("development seeds only")
        for name, allowed in (("scenario", ("base", "shift")), ("calendar", ("night", "studio")),
                              ("fixture", ("clean", "dirty", "overload"))):
            value = getattr(self, name)
            if type(value) is not str or value not in allowed:
                raise ValueError("unknown configuration")


def stamp(minute, utc=False):
    dt = OPEN + timedelta(minutes=minute)
    if utc:
        return dt.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
    return dt.isoformat()


def elapsed(value):
    if type(value) is not str or not STAMP.fullmatch(value):
        raise ValueError("timestamp format")
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return (dt.astimezone(timezone.utc) - OPEN.astimezone(timezone.utc)) // timedelta(minutes=1)


TIMES = {"jobs": ("release", "due"), "staff": ("start", "end", "pause", "resume"),
         "visits": ("ready", "start", "end")}


def generate(request):
    """Build an archived synthetic EDF day, keeping hidden rework out of its export."""
    if type(request) is not Request:
        raise ValueError("closed interface")
    data, flags, _ = day(request.seed, request.scenario)
    if request.fixture == "overload":
        data["staff"] = data["staff"][:34]
    shifts, visits, _ = dispatch(data, flags.__getitem__, request.calendar, "baseline")
    batch = dict(schema=SCHEMA, source="P09-SYNTHETIC", calendar=request.calendar,
                 opened=stamp(0), closed=stamp(600, True),
                 jobs=deepcopy(data["jobs"]), staff=shifts, visits=visits)
    for table, keys in TIMES.items():
        for n, row in enumerate(batch[table]):
            for k, key in enumerate(keys):
                if row[key] is not None:
                    row[key] = stamp(row[key], (n+k) % 2 == 0)
    return batch, data["history"], flags


def damage(batch):
    """Create deterministic training mistakes, never a real import."""
    jobs, people, visits = (batch[k] for k in ("jobs", "staff", "visits"))
    jobs[0]["release"] = stamp(0)[:19]
    jobs[1]["due"] = stamp(-1)
    jobs[2]["minutes"] = -1
    jobs[3]["skill"] = 5
    jobs[4]["id"] = jobs[5]["id"]
    jobs[6]["unsupported"] = True
    jobs.pop(7)
    people[0]["end"] = stamp(605)
    people[1]["pause"], people[1]["resume"] = stamp(560), stamp(590)
    people[2]["skill"] = False
    first = [v for v in visits if v["attempt"] == 0 and v["start"] is not None
             and v["id"] > 8 and v["worker"] >= 3]
    first[0]["worker"] = 99
    first[1]["end"] = first[1]["start"]
    first[2]["start"] = None
    first[3]["ready"] = stamp(-1)
    first[4]["worker"] = next(p["id"] for p in people[3:]
                              if p["skill"] not in (3, first_skill(batch, first[4])))
    # Duplicate a valid occupancy interval for another job of the same skill and duration.
    jobs_by_id = {q["id"]: q for q in jobs}
    a = first[5]
    b = next(v for v in first[6:] if jobs_by_id[v["id"]]["minutes"] ==
             jobs_by_id[a["id"]]["minutes"] and first_skill(batch, v) == first_skill(batch, a))
    b.update({key: a[key] for key in ("worker", "start", "end")})
    repairs = [v for v in visits if v["attempt"] == 1 and v["id"] > 8]
    repairs[0]["ready"] = stamp(0)
    visits.remove(repairs[1])
    visits.append(visits[-1].copy())


def first_skill(batch, visit):
    return next(q["skill"] for q in batch["jobs"] if q["id"] == visit["id"])
