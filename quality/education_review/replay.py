"""Replay small teaching examples only, without writing experiment outputs."""
from copy import deepcopy
import importlib
import statistics

import lab  # noqa: F401  # set the project's import path and one-thread environment
from retail_lab.engine import config, make_world

from .review import NOTICE, compare, profile, read, rows


def replay(code, seed, **changes):
    module=importlib.import_module(f"projects.{code}.model")
    size="standard" if code in ("P07","P14","P15") else "small"
    cfg=config(module,size,changes)
    world,hidden=make_world(cfg["n"],seed)
    data=module.generate(world,cfg)
    results=[]
    for name,policy in {"baseline":module.baseline,**module.EXTRA,"solve":module.solve}.items():
        decision=policy(data,cfg)
        issues=importlib.import_module(f"projects.{code}.audit").check(data,decision,cfg)
        if issues:
            raise ValueError((code, name, issues))
        scores=module.evaluate(data, decision, deepcopy(hidden), cfg)
        results.append((decision,scores))
    return results


def strict(name, cells, values):
    issues=list(compare(name,cells,values))
    if issues:
        raise ValueError(issues)


def main():
    print(NOTICE)
    scores=replay("P05",473)
    for (_,result),token in zip(scores,("18,175","29,595","29,566"),strict=True):
        if token not in read(profile("P05")):
            raise ValueError("P05 review printed figures")
        strict("P05",[token],[result["kpi"]])
    metrics={
        "P06": ("actual_cost_k","commitment_k","kpi"),
        "P07": ("served","queued","switches","late_count","kpi"),
        "P14": ("reservations","kpi","unserved","mean_km"),
        "P15": ("alerts","true_alerts","false_alerts","missed","lead_days","kpi"),
    }
    for code,fields in metrics.items():
        answers=replay(code,473 if code in ("P06","P07") else 42)
        for row,(plan,scores) in zip(rows(profile(code))[-3:],answers,strict=True):
            if code=="P14" and row[1]!=", ".join(map(str,plan["opened"])):
                raise ValueError("P14 selected stations")
            strict(code,row[-len(fields):],[scores[k] for k in fields])
    for i,shift in enumerate((0,-2)):
        answers=replay("P09",473,peak_shift=shift)
        strict("P09",[row[i+1] for row in rows(profile("P09"))[-4:]],
               [r["kpi"] for _,r in answers])

    for code,ref,printed in [("P14",0,["4","3,39"]),("P15",1,["17,56","14,02"])]:
        v=[]
        for seed in range(42,47):
            sample=replay(code,seed)
            v.append(sample[-1][1]["kpi"]-sample[ref][1]["kpi"])
        strict(code,printed,[statistics.mean(v),statistics.stdev(v)])
        print(code, "paired deltas", [round(x,3) for x in v])
    print("P05/P06/P07/P09/P14/P15 selected examples replayed successfully")


if __name__=="__main__":
    main()
