"""Second calculation of money and randomized-log contrasts, without fitting or DP."""

from math import fsum, isclose, isfinite


def verify_value(log, actions, nuisance, forecast, latent, shared_u, metrics):
    """Read the posted log one client at a time, including control residuals."""
    x = log.x
    if (
        not len(actions)
        == x.count
        == len(nuisance)
        == len(forecast)
        == len(latent)
        == len(shared_u)
    ):
        raise ValueError("Client dimension mismatch")
    spent, online, assisted, harmed, nonpositive, uncovered, helped, lost = [0] * 8
    values, predictions, dr, ipw, realized, changes = [], [], [], [], [], []
    for i, a in enumerate(actions):
        if log.y[i] != int(shared_u[i] < latent[i, log.arm[i]]):
            raise ValueError("Observed outcome contradicts assigned arm")
        if a not in (0, 1, 2):
            raise ValueError("Unexpected contact type")
        if a == 0:
            continue
        if not x.consent[i] or x.level[i] > 0.65 or x.decline[i] < 0.08 or x.recent[i] >= 2:
            raise ValueError("Contact outside eligible set")
        online += int(a == 1)
        assisted += int(a == 2)
        fee = 4 if a == 1 else 12
        spent += fee
        margin = min(270, 70 + x.spend[i] * 0.009)
        p, q, guess = latent[i], nuisance[i], forecast[i]
        delta = p[a] - p[0]
        money = margin * delta - fee
        values.append(money)
        changes.append(delta)
        predictions.append(margin * (guess[a] - guess[0]) - fee)
        harmed += int(delta < 0)
        nonpositive += int(delta <= 0)
        uncovered += int(money <= 0)
        improved = int(shared_u[i] < p[a]) - int(shared_u[i] < p[0])
        helped += int(improved > 0)
        lost += int(improved < 0)
        realized.append(margin * improved - fee)
        assigned = log.arm[i]
        sign = int(assigned == a) - int(assigned == 0)
        extra = sign / log.probability[i, assigned]
        dr.append(margin * (q[a] - q[0] + extra * (log.y[i] - q[assigned])) - fee)
        ipw.append(margin * extra * log.y[i] - fee)
    if spent > x.budget:
        raise ValueError("Over budget")
    expected = dict(
        contacts=online + assisted,
        online=online,
        assisted=assisted,
        cost_k=spent,
        nonpositive=nonpositive,
        harmed=harmed,
        uncovered=uncovered,
        helped=helped,
        lost=lost,
        score_k=fsum(values),
        realized_k=fsum(realized),
        forecast_k=fsum(predictions),
        aipw_k=fsum(dr),
        ipw_k=fsum(ipw),
        expected_durable=fsum(changes),
    )
    for field, value in expected.items():
        given = metrics.get(field)
        if (
            type(given) is not type(value)
            or not isfinite(given)
            or not isclose(value, given, rel_tol=1e-12, abs_tol=1e-7)
        ):
            raise ValueError(f"Scalar cross-check failed for {field}")
