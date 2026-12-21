"""Assignment-level inference. One observation per randomized user, including zeros."""

import math

import numpy as np
import pandas as pd


def readout(assignment, orders, post, table):
    users = assignment.set_index("customer_id")
    treated = users.experiment_group == "free_delivery"
    night = post[post.band == "Night"]
    day = post[post.band == "Day"]
    pre = orders[orders.week <= 0]
    assert (night.delivery_fee == np.where(night.experiment_group == "control", 25, 0)).all()
    stats = []

    def totals(frame, col=None):
        group = frame.groupby("customer_id")
        result = group[col].sum() if col else group.size()
        return result.reindex(users.index, fill_value=0)

    def test(label, y, x=None):
        if x is None:
            x = pd.Series(1., index=users.index)

        def arm(mask):
            v, w = y[mask], x[mask]
            mean = v.sum() / w.sum()
            influence = (v - mean * w) / w.mean()
            return mean, influence.var() / len(v)

        c, vc = arm(~treated)
        t, vt = arm(treated)
        se = math.sqrt(vc + vt)
        diff = t - c
        p = math.erfc(abs(diff) / se / math.sqrt(2))
        stats.append([label, c, t, diff, diff-1.96*se, diff+1.96*se, p])
        return c, t, vc, vt

    age = (pd.Timestamp("2026-09-28") - pd.to_datetime(users.signup_date)).dt.days
    for city in sorted(users.city.unique()):
        test(city + " %", 100 * (users.city == city))
    test("Signup age, days", age)
    test("Pre orders", totals(pre))
    test("Pre GMV", totals(pre, "gmv"))
    k = totals(night)
    test("Night conversion %", 100 * (k > 0))
    c, t, vc, vt = test("Night orders", k)
    lift = 100 * (t / c - 1)
    log_se = math.sqrt(vc / c**2 + vt / t**2)
    low, high = 100 * ((t / c) * np.exp(np.array([-1, 1])*1.96*log_se) - 1)
    test("Orders / night buyer", k, (k > 0) * 1)
    test("Night AOV", totals(night, "gmv"), k)
    test("Night CM / order", totals(night, "cm"), k)
    test("Night allocated CM", totals(night, "cm"))
    test("Night variable CM", totals(night, "variable"))
    test("All hours variable CM", totals(post, "variable"))
    test("Day orders", totals(day))
    for week in range(1, 9):
        test("Week " + str(week), totals(night[night.week == week]))
    gap = (totals(night[night.week > 4]) - totals(night[night.week <= 4])) / 4
    test("Late minus early, weekly", gap)

    # Sensitivity only. OLS with baseline controls and HC1 sandwich covariance.
    city = pd.get_dummies(users.city, drop_first=True, dtype=float)
    X = np.column_stack([np.ones(len(k)), treated, age, totals(pre), city])
    beta = np.linalg.lstsq(X, k, rcond=None)[0]
    residual = k.to_numpy() - X @ beta
    n, p = X.shape
    weights = X @ np.linalg.inv(X.T @ X)[:, 1]
    se = np.sqrt(n/(n-p) * np.sum((weights*residual)**2))
    srm = math.erfc(abs(2*treated.sum() - n) / math.sqrt(2*n))
    text = "\n## Assignment effects\n\n"
    text += "Per assigned user unless specified. Percentage differences in points. "
    text += "Two-sided normal tests with independent users and delta-method errors for ratios.\n\n"
    text += f"50/50 split check p = {srm:.3f}. Relative lift {lift:.3f}% "
    text += f"(95% log-ratio interval {low:.2f}% to {high:.2f}%). "
    text += f"Controlling for signup age, city and pre-launch orders gives {beta[1]:.5f} "
    text += f"extra orders per user (95% HC1 interval {beta[1]-1.96*se:.5f} to {beta[1]+1.96*se:.5f}).\n\n"
    effects = pd.DataFrame(stats, columns=["Measure", "Control", "Free", "Difference",
                                            "95% low", "95% high", "p"])
    effects.to_csv("experiment.csv", index=False, float_format="%.9g")
    effects["p"] = effects.p.map(lambda p: f"{p:.3g}")
    text += table(effects.round(5))
    text += "\n## Day activity by observed night adoption\n\n"
    activity = pd.DataFrame({"before": totals(pre), "after": totals(day)})
    text += table(activity.groupby(k.gt(0).rename("Night buyer")).mean().round(3).reset_index())

    weekly = night.groupby("week").size()
    forecast = weekly.tail(4).mean()
    errors = weekly - weekly.shift(1).rolling(4).mean()
    text += "\n## Four-week night forecast\n\n"
    text += f"Weekly observations in order are {weekly.tolist()}. "
    text += f"The trailing four-week average predicts {forecast:,.0f} orders per week "
    text += f"and {4*forecast:,.0f} over the next month. Rolling one-step mean absolute "
    text += f"error over weeks 5–8 was {errors.abs().mean():.1f} orders, compared with "
    text += f"{weekly.diff().tail(4).abs().mean():.1f} using the previous week alone. "
    text += f"Using the latest week gives the lower-error baseline of {weekly.iloc[-1]:,} "
    text += f"per week, or {4*weekly.iloc[-1]:,} for four weeks. Only four holdouts are available. "
    text += "A fee or coverage change invalidates this baseline.\n"
    return text
