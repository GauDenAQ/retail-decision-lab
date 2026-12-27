"""Hand checks with small amounts, not a separate population or a fitted rule."""
import numpy as np

from . import NOTICE
from .dates import require
from .objective import match


def inversion():
    # The same price and holding cost in both alternatives. Three-day illustration.
    need = np.array([10.,10.,10.,0.,0.,0.])
    options = dict(late=np.array([0.,0.,0.,10.,10.,10.]),
                   ready=np.array([8.,8.,8.,0.,0.,0.]))
    # Units of the numerators are kVND-days * annual basis points.
    values = {}
    for name,stock in options.items():
        a,b = match(stock,need)
        values[name] = tuple(float(200*m-25*(stock.sum()-m)) for m in (a,b))
    require(values=={"late":(6000.,-750.),"ready":(4800.,4800.)}, "Counterexample arithmetic")
    return values


def intraday():
    early = np.cumsum([-100,100])
    late = np.cumsum([100,-100])
    require(early[-1]==late[-1]==0 and early.min()==-100 and late.min()==0, "Within-day timing")
    return [early.tolist(),late.tolist()]


if __name__=="__main__":
    print(NOTICE)
    print("Aggregate vs dated numerators, divide by 3,650,000:",inversion())
    print("Intraday balances in two orders:",intraday())

