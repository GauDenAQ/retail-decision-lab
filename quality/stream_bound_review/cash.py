"""Independent exact cash relaxation. No LP solver or author imports."""
from fractions import Fraction
from . import need, D, ceil_div


def envelope(options):
    """Upper concave hull, one column per person. Row = (channel, committed VND, scaled value)."""
    points = [(0,0,None)]
    for channel,cash,gain in sorted(options,key=lambda r:(r[1],-r[2],r[0])):
        need(cash>0, "relaxation requires positive commitments")
        if gain <= points[-1][1]:
            continue
        while len(points)>1:
            x,y,_ = points[-2]
            u,v,_ = points[-1]
            if (v-y)*(cash-u) > (gain-v)*(u-x):
                break
            points.pop()
        points.append((cash,gain,channel))
    return points


def cash_lp(groups,limits,prefix):
    """Fill marginal segments under nested quotas. Verify by equality of primal and dual."""
    count = len(groups)
    need(len(limits) == count > 0, "dimensions")
    caps = limits if prefix else [limits[-1]]*count
    segments = []
    for b,block in enumerate(groups):
        for i,options in enumerate(block):
            curve = envelope(options)
            for j,((x,y,a),(u,v,c)) in enumerate(zip(curve,curve[1:])):
                segments.append((Fraction(v-y,u-x),b,i,j,u-x,a,c))
    left = [row[3] for row in caps]
    price = [0]*count
    loads = [[0,0,0] for _ in caps]
    primal = Fraction(0)
    full = {}
    partial = 0
    for slope,b,i,j,width,a,c in sorted(segments,key=lambda r:r[0],reverse=True):
        paid = min(width,min(left[b:]))
        if not paid:
            continue
        need(full.get((b,i),0)==j, "nonconsecutive segments")
        if paid==width:
            full[b,i] = j+1
        partial += paid < width
        primal += paid*slope
        weight = Fraction(paid,width)
        if a is not None:
            loads[b][a] -= weight
        loads[b][c] += weight
        for t in range(b,count):
            left[t] -= paid
            if left[t]==0:
                price[t] = slope
    need(all(x>=0 for x in left), "overspend")
    # Prefix multipliers reconstructed from saturation, not the author's prices.
    q = [max(price[t:]) for t in range(count)] if prefix else [price[-1]]*count
    dual = sum((p-next_p)*lim[3] for p,next_p,lim in zip(q,q[1:]+[0],caps))
    for p,block in zip(q,groups):
        for opts in block:
            z = max([0]+[v*p.denominator-p.numerator*c for _,c,v in opts])
            dual += Fraction(z,p.denominator)
    need(primal==dual, "cash primal/dual gap")
    resources = [0,0,0]
    channel_ok = True
    for row,ceiling in zip(loads,caps):
        need(min(row)>=0, "negative channel")
        resources = [a+b for a,b in zip(resources,row)]
        channel_ok &= all(v<=c for v,c in zip(resources,ceiling))
    value = primal/D
    return value, dict(ceil_vnd=ceil_div(value.numerator,value.denominator),fractional_people=partial,
                       fits_channels=channel_ok)
