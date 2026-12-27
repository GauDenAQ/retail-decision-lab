"""In-memory negative controls. Author imports appear only in probes and tests."""
import json
from copy import deepcopy
import numpy as np
from threadpoolctl import threadpool_limits
from pathlib import Path
from .inputs import SRC,NOTICE,parse,check
from .flows import liquidity,observations,settle
from .replay import validate,compare
from .pricing import books,certificate


def sample():
    main,menu = [parse((SRC/d/"development.jsonl").read_bytes().splitlines()[0])
                 for d in ("","menu")]
    bridge = parse((SRC/"bridge/development.json").read_bytes())["rows"][0]
    return main,menu,bridge


def rejected(fn):
    try:
        fn()
    except ValueError:
        return True
    return False


def probe():
    from research.funding_stress.menu import batch
    from research.funding_stress.bridge import cost
    from research.funding_stress import settle as booked

    a,m,b = sample()
    p,truth,ids = validate(4501,a,m,b)
    book = books(p)["dated"]
    state = next(observations(p,truth))[1]
    real = settle(p,ids["datedFull"],state,"base")[0]["score_k"]
    compare(m["base"]["dated"]["score_k"],real)
    forged = deepcopy(m)
    forged["base"]["dated"]["score_k"] = 1e8
    copied = cost.one(a,forged)["methods"]["dated"]["score_k"]
    check(rejected(lambda: compare(copied,real)),"copied score")
    altered = deepcopy(m)
    altered["plans"]["dated"]["rows"][0]["fee"] = -1
    row_passes = batch.measure(a,altered["plans"])==altered
    check(rejected(lambda: validate(4501,a,altered,b)),"extra row field")
    changed = deepcopy(m)
    plan = changed["plans"]["dated"]
    plan["price"]["unknown"] = 42
    price_passes = batch.measure(a,changed["plans"])==changed
    check(rejected(lambda: certificate(book,p,plan["price"],plan["objective"],ids["datedFull"])),
          "extra certificate field")
    # Use the exact no-offer demand and empty supply of the first published population.
    days = np.arange(398)
    need = p.P*(.018*((1<=days)&(days<92))+.030*((12<=days)&(days<194))
                +.022*((24<=days)&(days<389)))
    supply = np.zeros((256,398))
    before = booked.bridge(supply,need,p.P*.02)
    after = booked.bridge(supply,need,float("inf"))
    check(rejected(lambda: liquidity(need,supply,np.ones(398),float("inf"))),"infinite buffer")
    return dict(notice=NOTICE,seed=4501,reference_score_k=real,copied_score_k=copied,
                extra_fee_passes_measure=row_passes,extra_price_passes_measure=price_passes,
                keep_original_gap_k=before["gap_k"],keep_infinite_buffer_gap_k=after["gap_k"],
                reviewer_rejected_all=True)


if __name__=="__main__":
    with threadpool_limits(limits=1):
        result = probe()
        compare(parse(Path(__file__).with_suffix(".json").read_bytes()),result,"controls")
        print(json.dumps(result,indent=2,ensure_ascii=False,allow_nan=False))
