"""Optional exact reference. The grader never imports this module."""


def solve(case, menu):
    """Depth-first branch and bound with an optimistic unconstrained suffix."""
    limits = case["limits"]
    profiles = case["profiles"]
    options = [sorted(menu(p, case["terms"]).items(), key=lambda item: -item[1].value)
               for p in profiles]
    suffix = [0]*(len(profiles)+1)
    for j in reversed(range(len(profiles))):
        suffix[j] = suffix[j+1] + options[j][0][1].value

    best = -1
    chosen, best_actions, regional = {}, {}, {}

    def visit(j, k, loss, count, net):
        nonlocal best, best_actions
        if net + suffix[j] <= best:
            return
        if j == len(profiles):
            best, best_actions = net, chosen.copy()
            return
        ident, region = profiles[j]["id"], profiles[j]["region"]
        before = regional.get(region, 0)
        for action, f in options[j]:
            if (k + f.capital > limits["capital_k"] or loss + f.loss > limits["loss_k"]
                    or count + f.reviews > limits["reviews"]
                    or before + f.capital > limits["region_k"]):
                continue
            chosen[ident] = action
            regional[region] = before + f.capital
            visit(j+1, k+f.capital, loss+f.loss, count+f.reviews, net+f.value)
            regional[region] = before

    visit(0, 0, 0, 0, 0)
    return best_actions
