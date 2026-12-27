"""A hand-sized comparison. The clairvoyant schedule is NEVER a policy input."""
from itertools import product

from .world import Case, Latent, NOTICE


def toy():
    cases = tuple(Case(i, 3, 4, True, 0, .5, (.8, .7, .8, .4), ((a, .40), (b, .45)))
                  for i, (a, b) in enumerate(((.25, .50), (.40, .20), (.30, .30))))
    hidden = tuple(Latent(1., 1., (.1, .1, .1, u), True) for u in (.65, .25, .52))
    return cases, hidden


def clairvoyant():
    # At stage 3 each message costs 3 minutes. Each day has 3 minutes.
    # All U exceed the spontaneous first-day threshold .21. Calls cost 6.
    u = (.65, .25, .52)
    now = (.55, .64, .58)
    later = (.70, .52, .58)
    rows = []
    for i, j in product((None, 0, 1, 2), repeat=2):
        if i == j and i is not None:
            continue
        delta = sum(int(x < (now[k] if i == k else later[k] if j == k else .4))
                    - int(x < .4) for k, x in enumerate(u))
        rows.append([i, j, delta])
    return dict(disclaimer=NOTICE, schedules=rows, upper=max(row[-1] for row in rows))
