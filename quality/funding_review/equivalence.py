"""Independently verify public plans, exact resource use and path choices."""
from copy import copy
from hashlib import sha256
import json
import platform

import numpy as np
from scipy.special import ndtri
from threadpoolctl import threadpool_limits

from .inputs import check, fields, parse, NOTICE, SEEDS, LABELS, MONTHS, FIT, Profile, make_world
from .__main__ import HERE, files, check_versions
from .flows import observations
from .replay import compare, replay, validate
from .stats import statistics


def path_digest(profile, ids, truth):
    """Seal method, applied offers and realized binary choices before monetary scoring."""
    h = sha256()
    h.update(np.asarray(profile.ids, dtype="<i8").tobytes())
    for rho, (base, slope, normals, old) in observations(profile, truth):
        h.update(np.packbits(old).tobytes())
        for method, indices in sorted(ids.items()):
            if method.endswith("Full") and rho != .08:
                continue
            h.update(method.encode("ascii")+b"\0")
            rates = np.zeros((3,12), dtype="<i8")
            for j in indices:
                group, months, bp = LABELS[j]
                rates[MONTHS.index(months),group] = bp
            h.update(rates.tobytes())
            for t in range(3):
                active = np.flatnonzero(rates[t,profile.g])
                points = rates[t,profile.g[active]]
                prob = 1-(1-base[active])*np.exp(-points*FIT[t]*slope[active])
                accepted = normals[:,active] < ndtri(prob)
                check(np.all(accepted | ~old[:,active]), "nonmonotone response")
                h.update(np.packbits(accepted).tobytes())
    return h.hexdigest()


ORIGIN = "30564753dd79e0e619668d909d957b8af900a0a8110cdea184ef44b7b0d15bd4"
LINUX = "13e460eeae946dcc4c37344fe9e8c6630f59317d6faec27af29920f102191254"
WINDOWS_A = float.fromhex("0x1.7f4b198e9efebp-1")
LINUX_A = float.fromhex("0x1.7f4b198e9efeap-1")
WINDOWS_P = float.fromhex("0x1.325c173424fbep-1")
LINUX_P = float.fromhex("0x1.325c173424fbdp-1")
POS = 632
ID = 3225
SEED = 4525


def authenticate(seed, archive, world, profile, host):
    """Strict equality, or exactly one identified alternate byte pattern on Linux."""
    key = profile.signature()
    if key == archive:
        return key, None
    check(host == "Linux" and seed == SEED and archive == ORIGIN and key == LINUX, "unknown input")
    check(int(profile.ids[POS]) == ID and profile.p[POS] == LINUX_P and world["activity"][ID] == LINUX_A
          and world["digital"][ID] == float.fromhex("0x1.327f8ca0dcb48p-2")
          and profile.e[POS] == float.fromhex("0x1.0ad2cae62d7c2p-6"), "unexpected profile drift")
    # Reconstruct the archived byte sequence on a copy for authentication only.
    # All scoring and certification below still use unmodified local inputs.
    old_world = dict(world, activity=world["activity"].copy())
    old_world["activity"][ID] = WINDOWS_A
    prior = Profile(old_world)
    check(prior.p[POS] == WINDOWS_P and prior.signature() == archive, "archive reconstruction")
    twin = copy(profile)
    twin.p = profile.p.copy()
    twin.p[POS] = WINDOWS_P
    check(twin.signature() == archive, "other input changes")
    return key, dict(seed=seed, row=POS, id=ID, archived=archive, local=key,
                     activity_hex=[WINDOWS_A.hex(), LINUX_A.hex()], p0_hex=[WINDOWS_P.hex(), LINUX_P.hex()],
                     p0_abs=WINDOWS_P-LINUX_P, p0_ulp=1)


def identities(table, menu):
    from research.funding_stress.dates import prepare, signature
    local, changes = {}, []
    for seed, a, m in zip(SEEDS, table, menu, strict=True):
        w, _ = make_world(8000, seed)
        origin = a["input_sha256"]
        check(m["input_sha256"] == origin, "different archived inputs")
        key, delta = authenticate(seed, origin, w, Profile(w), platform.system())
        ids, q, due, _ = prepare(seed)
        check(signature(ids, q, due) == key, "constructors disagree")
        local[seed] = key
        if delta is not None:
            changes.append(delta)
    return local, changes



def pinned_json(name, pin):
    raw = (HERE/name).read_bytes().replace(b"\r\n", b"\n")
    check(sha256(raw).hexdigest() == pin, f"changed {name}")
    result = parse(raw)
    fields(result, ("notice","profiles"))
    check(result["notice"] == NOTICE, "missing simulation disclaimer")
    return result["profiles"]


def actions():
    return pinned_json("windows_actions.json", "593e3d2194662394dd89d39792bb57d735138fb675acdf8171e3afee27276117")


def independent(table, menu, summary, wide, bridge, local_keys):
    """Authenticate the original files before binding a copy to a local identity."""
    paths = actions()
    rows = []
    for i, seed in enumerate(SEEDS):
        a = dict(table[i], input_sha256=local_keys[seed])
        m = dict(menu[i], input_sha256=local_keys[seed])
        b = bridge["rows"][i]
        p, truth, choices = validate(seed, a, m, b)
        check(path_digest(p, choices, truth) == paths[str(seed)], f"different decisions or renewals {seed}")
        rows.append(replay(seed, a, m, b))
    result = statistics(rows, summary, wide, bridge)
    return dict(fixed_feasible=sum(r["valid"] for r in rows),
                fixed_rows=sum(len(methods) for r in rows for methods in r["scenes"].values()),
                max_abs_error_fixed=max(r["max_error"] for r in rows), **result)


def application(main, menu, ledger, key):
    """Local counterpart to RDL-141 with separately checked provenance and no submitted score."""
    from research.funding_stress.dates import prepare, p, signature
    from research.funding_stress.menu.batch import measure
    from research.funding_stress.verified.api import _rebuild
    from research.funding_stress.verified.contract import exact
    ids, q, due, truth = prepare(main["seed"])
    check(signature(ids, q, due) == key, "second construction")
    fresh = measure(dict(main, input_sha256=key), menu["plans"])
    exact(fresh, dict(menu, input_sha256=key), "local menu")
    f = p.future(truth, ids, q)
    methods = {}
    keep = _rebuild(q, due, f, [])
    check(keep["score_k"] == 0 and abs(keep["shortage_k_days"]-ledger["keep_k_days"]) < 4e-6,
          "keep identity")
    for name in ("bucket", "dated", "bucket20", "dated20"):
        plan = main["decisions"][name[:-2]] if name.endswith("20") else menu["plans"][name]
        actual = _rebuild(q, due, f, plan["rows"])
        booked = ledger["methods"][name]
        for field, value in actual.items():
            if field != "shortage_k_days":
                check(abs(value-fresh["base"][name][field]) < 1e-7, f"menu.{name}.{field}")
            if field in booked:
                tol = 1e-6 if field == "shortage_k_days" else 1e-7
                check(abs(value-booked[field]) < tol, f"ledger.{name}.{field}")
        methods[name] = {k: actual[k] for k in booked}
        methods[name]["score_k"] = round(actual["score_k"], 8)
    return dict(seed=main["seed"], methods=methods, keep_k_days=keep["shortage_k_days"], notice=NOTICE)


def reject_foreign(call):
    try:
        call()
    except ValueError as failure:
        check(str(failure) == "Different profile", "unexplained rejection")
        return
    raise ValueError("strict application accepted a different input")


def local_panel(cases, expected, local_keys):
    from research.funding_stress.bridge.cost import analyze
    from research.funding_stress.verified.api import _checked, check_all, verify_case
    from research.funding_stress.study import clean
    reject_foreign(check_all)
    rows = []
    for seed in SEEDS:
        case = cases[seed]
        key = local_keys[seed]
        if key == case["main"]["input_sha256"]:
            rows.append(_checked(case))
        else:
            reject_foreign(lambda: verify_case(case))
            rows.append(application(case["main"], case["menu"], case["bridge"], key))
    paired = {label: analyze(rows, "dated"+suffix, "bucket"+suffix)
              for label, suffix in (("fixed","20"),("full",""))}
    compare(paired, expected, "paired", 1e-6)
    return clean(dict(notice=NOTICE, scenario="base", cohorts=len(rows),
                      unit="nghìn đồng trên toàn kỳ", plans_checked=4*len(rows), paired=paired))


def verify():
    from research.funding_stress.verified.contract import pinned, exact
    from research.funding_stress.verified.api import check_all
    with threadpool_limits(limits=1):
        table, menu, summary, wide, bridge = files()
        cases, expected = pinned()
        for i, seed in enumerate(SEEDS):
            exact(cases[seed], dict(main=table[i], menu=menu[i], bridge=bridge["rows"][i]), "archive")
        local, changes = identities(table, menu)
        app = local_panel(cases, expected, local) if changes else check_all()
        reviewed = independent(table, menu, summary, wide, bridge, local)
        evidence = parse((HERE/"evidence.json").read_bytes())
        compare({k: evidence[k] for k in reviewed}, reviewed, "RDL133", 1e-6)
        check_versions()
        return dict(notice=NOTICE, platform=platform.system(), native_check_all=not changes, drifts=changes,
                    reconstructed=reviewed, **{k:v for k,v in app.items() if k != "notice"})


if __name__ == "__main__":
    print(json.dumps(verify(), ensure_ascii=False, allow_nan=False))
