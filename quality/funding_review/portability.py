"""RDL-186. Diagnose input identity before comparing off-platform arithmetic."""
from hashlib import sha256
import json
import platform
import sys

import numpy as np
from threadpoolctl import threadpool_limits

from .__main__ import HERE, check_versions, files
from .inputs import SEEDS, NOTICE, Profile, make_world, check, parse

STEP = 32


def segments(profile):
    continuous = np.column_stack((profile.p, profile.e)).astype("<f8")
    integral = np.column_stack((profile.ids, profile.g, profile.A, profile.B, profile.d)).astype("<i8")
    return dict(discrete=sha256(integral.tobytes()).hexdigest(),
                chunks=[sha256(continuous[k:k+STEP].tobytes()).hexdigest()[:16]
                        for k in range(0,len(continuous),STEP)])


def diagnostic():
    from research.funding_stress.dates import prepare, signature
    table, menu, *_ = files()
    archive = parse((HERE/"windows_blocks.json").read_bytes())
    for seed, main, m in zip(SEEDS, table, menu, strict=True):
        w, _ = make_world(8000, seed)
        profile = Profile(w)
        local = profile.signature()
        origin = main["input_sha256"]
        ids, q, due, _ = prepare(seed)
        check(signature(ids, q, due) == local and origin == m["input_sha256"], "two constructors")
        ref = archive["profiles"][str(seed)]
        here = segments(profile)
        yield dict(seed=seed, platform=platform.system(), python=platform.python_version(),
                   numpy=np.__version__, archived=origin, local=local,
                   discrete_ok=here["discrete"] == ref["discrete"])
        for j, (a, b) in enumerate(zip(here["chunks"], ref["chunks"], strict=True)):
            if a != b:
                i = slice(j*STEP, (j+1)*STEP)
                v = profile.ids[i]
                values = np.column_stack((w["digital"][v], w["activity"][v],
                                          profile.p[i], profile.e[i])).astype("<f8")
                yield dict(seed=seed, start=j*STEP, little_endian=values.tobytes().hex())
    check_versions()


def differences(a, b, prefix=""):
    if type(a) is type(b) is dict and a.keys() == b.keys():
        for k, v in a.items():
            yield from differences(v, b[k], prefix+"/"+k)
    elif type(a) is type(b) is list and len(a) == len(b):
        for i, (v, u) in enumerate(zip(a, b)):
            yield from differences(v, u, prefix+f"/{i}")
    elif type(a) is not type(b) or a != b:
        yield [prefix, a, b]


def examine():
    from research.funding_stress.menu.batch import measure
    table, menu, *_ = files()
    for seed, main, m in zip(SEEDS, table, menu, strict=True):
        w, _ = make_world(8000, seed)
        key = Profile(w).signature()
        try:
            fresh = measure(dict(main, input_sha256=key), m["plans"])
            changes = list(differences(fresh, dict(m,input_sha256=key)))
            yield dict(seed=seed, menu_deltas=changes[:6], count=len(changes))
        except Exception as exc:
            yield dict(seed=seed, local_measure_error=str(exc)[:160])


if __name__ == "__main__":
    check(sys.argv[1:] == ["probe"], "use probe")
    with threadpool_limits(limits=1):
        for probe in (diagnostic, examine):
            for row in probe():
                print("RDL186:"+json.dumps(dict(notice=NOTICE, **row), ensure_ascii=False, separators=(",",":")),
                      flush=True)
