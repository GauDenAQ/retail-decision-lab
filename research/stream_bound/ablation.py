"""Post-hoc removal of either the block reallocation or the cash polish."""
import json

from threadpoolctl import threadpool_limits
from . import NOTICE,HERE,SCALE,require
from .trial import observed,book,new,minus
from .audit import verify
from .integer import Block,prices
from .packing import solve,polish


def ablate(r):
    names = ("v0","pooled","free")
    ledgers = {k:new() for k in names}
    for row in r["blocks"]:
        d = observed(row["start"],row["size"],r["seed"])
        b = Block.load(d)
        for k in names:
            ledger = ledgers[k]
            target = row["targets"][k]
            available = minus(target,ledger["used"])
            ix,raw,_ = solve(d,b,available)
            if k=="v0":  # Original rolling cap plus polishing, without the master.
                ix = polish(b,ix,prices(raw),available)
            book(ledger,b,ix,target,row["start"]+row["size"])
    require(ledgers["v0"]["prefix_ok"] and ledgers["pooled"]["prefix_ok"],"prefix")
    base = r["schedules"]["v0"]["lower_vnd"]
    p,f = r["prefix"],r["final"]
    return dict(n=r["n"],seed=r["seed"],polish_only=ledgers["v0"]["ticks"]//SCALE-base,
                pooled_only=ledgers["pooled"]["ticks"]//SCALE-base,
                free_only=ledgers["free"]["ticks"]//SCALE-base,
                pooled_with_polish=r["schedules"]["pooled"]["lower_vnd"]-base,
                free_with_polish=r["schedules"]["free"]["lower_vnd"]-base,
                decomposition_low=max(0,f["lower_vnd"]-p["upper_vnd"]),
                decomposition_high=f["upper_vnd"]-p["lower_vnd"])


def report():
    with threadpool_limits(limits=1):
        return dict(disclaimer=NOTICE,unit="VND",post_hoc=True,rows=[
            ablate(r) for r in verify(HERE/"development.jsonl")])


if __name__=="__main__":
    print(json.dumps(report(),ensure_ascii=False))
