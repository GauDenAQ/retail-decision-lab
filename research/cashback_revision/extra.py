"""Exploratory follow-up only. Read two frozen archives and reprice static comparators."""

import gzip
import json
from pathlib import Path
import sys

import lab
from quality.cashback_review.belief import follow, optimal, proxy_table, schedule
from quality.cashback_review.cash import book, check, draw, sample, tickets
from quality.cashback_review.review import decode, equal
from .cli import HERE, OLD, file_id, pins
from .study import CASES, DISCLAIMER, SEEDS, UNIT, distribution, original_match


def analysis():
    folder = HERE/"development"
    equal(decode((folder/"source.json").read_bytes()),pins(),"version")
    manifest = decode((folder/"manifest.json").read_bytes())
    equal(file_id(folder/"records.jsonl.gz"), manifest["files"]["records.jsonl.gz"],"decisions")
    comparisons = {c:{"one_million":[],"static":[]} for c in CASES}
    count = 0
    one = [1000000,25,35000]
    with gzip.open(OLD,"rb") as before, gzip.open(folder/"records.jsonl.gz","rb") as after:
        for seed in SEEDS:
            _, cards, hidden = sample(seed)
            u, draws = draw(hidden)
            for c in CASES:
                r, old = decode(after.readline()),decode(before.readline())
                equal([r["scenario"],r["seed"]],[c,seed],"identity")
                original_match(r,old)
                terms = r["menu"]
                if c == "base":
                    rules = list(map(tuple,terms))
                    static, _ = optimal(rules,proxy_table(cards,rules),"static")
                    tr = r["policies"]["candidate"]
                    check({tuple(terms[j]) for j in tr.values()} <= {(0,25,35000),tuple(one)},
                          "unexpected candidate action")
                    count += int(any(len({a for h,a in tr.items() if len(h)==t})>1 for t in (1,2,3)))
                equal(old["policies"]["static"],static,"static policy")
                equal(r["policies"]["candidate"],tr,"candidate")
                states, signals = follow(u,c)
                pack = [tickets(cards,q,z) for q,z in zip(draws,states)]
                candidate = book(pack,[terms[i] for i in schedule(tr,signals)])[0]["score"]
                equal(candidate,r["methods"]["candidate"]["score"],"candidate replay")
                best = book(pack,[terms[i] for i in schedule(static,signals)])[0]
                equal(best,old["methods"]["static"],"static replay")
                comparisons[c]["one_million"].append(candidate-book(pack,[one]*4)[0]["score"])
                comparisons[c]["static"].append(candidate-best["score"])
        check(not before.read(1) and not after.read(1),"trailing data")
    return dict(disclaimer=DISCLAIMER,unit=UNIT,profiles_using_signal=count,
                candidate_minus={c:{k:distribution(d) for k,d in row.items()}
                                 for c,row in comparisons.items()})


def main():
    try:
        output = analysis()
        equal(decode(Path(__file__).with_name("extra.json").read_bytes()),output,"extra",approx=True)
        print(json.dumps(output,ensure_ascii=False))
        return 0
    except (ValueError,TypeError,ArithmeticError,LookupError,OSError,EOFError) as exc:
        print(DISCLAIMER,str(exc),file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
