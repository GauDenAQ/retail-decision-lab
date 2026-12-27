"""Independent witness for every node, including unrealised histories.

No production planner, API, policy or settlement calls. Reuse the RDL-72 oracle.
"""

from quality.cashback_review.belief import (NODES, follow, marginal, optimal,
                                            proxy_table, schedule)
from quality.cashback_review.cash import (CASES, FUND, N, NOTICE, UNIT, book, check, draw,
                                          legacy, menu, np, sample, tickets)
from quality.cashback_review.review import digest, equal, limits

BOUNDS = {"candidate":1000000, "strict":0, "loose":4000000, "split":None}
METHODS = ("none","baseline","reference","simple","legacy",*BOUNDS)


def gains(odd, even):
    return odd[:, :, None, None] + even


def witness(rules, ref, pair):
    """For each action pair, check nine regime inequalities; price by full path sums."""
    size = len(rules)
    margin = np.empty((size,size), dtype=object)
    for a in range(size):
        for b in range(size):
            margin[a,b] = min(pair[i,a,j,b]-pair[i,ref,j,ref] for i in range(3) for j in range(3))
    nodes = [h for h in NODES if len(h)%2 == 0]
    price = {}
    for h in nodes:
        for s in "012":
            w = marginal(h+s, True)
            price[h+s] = sum(w[i,j]*pair[i,:,j,:] for i in range(3) for j in range(3))
    return margin, price


def verify_block(tree, rules, evidence, limit):
    margin, price = evidence
    options = {}
    for a, first in enumerate(rules):
        options[a] = [b for b, second in enumerate(rules)
                      if first[2]+second[2] <= 70000
                      and (limit is None or margin[a,b] >= -2*limit)]
    floors = []
    for h in NODES:
        if len(h)%2:
            continue
        def responses(a):
            children = []
            total = 0
            for s in "012":
                row = price[h+s][a]
                largest, neg_index = max((row[b],-b) for b in options[a])
                children.append(-neg_index)
                total += largest
            return total, -a, children
        _, neg_a, expected = max(responses(a) for a in options if options[a])
        check(tree[h] == -neg_a, "wrong opening "+h)
        for s,b in zip("012",expected):
            check(tree[h+s] == b, "wrong response "+h+s)
            floors.append(margin[-neg_a,b])
    return dict(limit_vnd=limit, min_delta_x2_vnd=min(floors))


def parameters(seed):
    check(type(seed) is int and 0 <= seed < 2**31, "seed")
    inputs, cards, truth = sample(seed)
    anchors, _ = legacy(inputs,cards,truth)
    rules = menu(anchors)
    ref = rules.index(anchors["reference"])
    fixed = dict(none=0, baseline=rules.index(anchors["baseline"]), reference=ref)
    static = {k:dict.fromkeys(NODES,i) for k,i in fixed.items()}
    static["simple"] = {h:ref if not h or h[-1]=="0" else 0 for h in NODES}
    static["legacy"] = optimal(rules, proxy_table(cards,rules), "candidate")[0]
    proof = witness(rules, ref, gains(*proxy_table(cards,rules,True)))
    u, noise = draw(truth)
    return digest(inputs), rules, static, proof, u, cards, noise


def verify(record, seed, case, params):
    check(type(case) is str and case in CASES, "case")
    fingerprint, rules, expected, proof, u, cards, noise = params
    states, signals = follow(u,case)
    terms = list(map(list,rules))
    metadata = dict(seed=seed, scenario=case, n=N, disclaimer=NOTICE, unit=UNIT,
                    input_hash=fingerprint, menu=terms, signals=signals, budget_vnd=FUND,
                    explanation="Lãi sau điều chỉnh trễ trong năm mốc. Cận thiệt chỉ trên bảng đại diện.")
    groups = ("methods","decisions","statements","policies","recoveries","flows_vnd","policy_hashes")
    check(type(record) is dict and set(record) == set(metadata)|set(groups)|{"safeguards"}, "schema")
    for k,v in metadata.items():
        equal(record[k],v,k)
    for field in groups:
        check(type(record[field]) is dict and set(record[field]) == set(METHODS), field)
    cert = {}
    packs = [tickets(cards, x, z) for x,z in zip(noise,states,strict=True)]
    for k in METHODS:
        tree = record["policies"][k]
        check(type(tree) is dict and set(tree)==set(NODES), k+".nodes")
        limits(tree,rules)
        if k in expected:
            equal(tree,expected[k],k+".fixed")
        else:
            cert[k] = verify_block(tree,rules,proof,BOUNDS[k])
        equal(record["policy_hashes"][k], digest([fingerprint,k,terms,tree,cert.get(k)]), k+".hash")
        ids = record["decisions"][k]
        equal(ids,list(schedule(tree,signals)),k+".prefix")
        stats, rows, posts = book(packs,[rules[i] for i in ids])
        # Post each adjustment only once. Include lost margin and the fee per changed card.
        flows = [row["interim_profit_vnd"] for row in rows]+[0]
        for t,row in enumerate(rows):
            initial_margin = row["interim_profit_vnd"]
            initial_margin += row["paid_vnd"]+600*N*(rules[ids[t]][2]>0)+120*row["charged_count"]
            flows[t+1] += posts[t+1]-200*row["adjusted_count"]+row["margin_vnd"]-initial_margin
        check(sum(flows) == stats["score"], k+".balance")
        for field, wanted in (("statements",rows),("methods",stats),("recoveries",posts),("flows_vnd",flows)):
            equal(record[field][k],wanted,k+"."+field)
    equal(record["safeguards"],cert,"safeguards")


def audit(record: dict) -> list[str]:
    try:
        check(type(record) is dict, "record")
        seed = record["seed"]
        verify(record,seed,record["scenario"],parameters(seed))
        return []
    except (LookupError, ValueError, TypeError, ArithmeticError, RecursionError, AttributeError) as exc:
        return [str(exc)[:180] or "invalid record"]
