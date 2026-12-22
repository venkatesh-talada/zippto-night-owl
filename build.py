"""Rebuild the Night Owl v1.1 audit, answer table and local dashboard inputs."""

import json
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd

from experiment import readout

DATA = Path("..")
LAUNCH = pd.Timestamp("2026-09-28")
LAST_DATE = pd.Timestamp("2026-11-22")


def read(name):
    return pd.read_csv(DATA / (name + ".csv"))


def table(frame):
    lines = [list(frame.columns), ["---"] * len(frame.columns)]
    lines.extend(frame.itertuples(index=False, name=None))
    return "\n".join("| " + " | ".join(map(str, row)) + " |" for row in lines) + "\n"


def order_times(created_at, source_system):
    """Return the raw UTC flag for Q11 and the local IST clock for all date filters."""
    utc = created_at.str.endswith("Z", na=False)
    if (not source_system.isin(["app", "legacy_pos"]).all()
            or not utc.eq(source_system.eq("legacy_pos")).all()):
        raise ValueError("Timestamp zone does not match the order source")
    clock = pd.to_datetime(created_at.str.removesuffix("Z").str.replace("T", " "),
                           format="%Y-%m-%d %H:%M:%S")
    if clock.isna().any():
        raise ValueError("Missing order timestamp")
    # App timestamps already use IST. Shift only legacy UTC rows, including date rollovers.
    return utc, clock.where(~utc, clock + pd.Timedelta(hours=5, minutes=30))


def hour_band(ist_hour):
    """Classify local hours in [00:00, 04:00) as night."""
    return np.where(ist_hour < 4, "Night", "Day")


def clean_deliveries(raw, stores):
    """Normalize before deduplication, retaining the raw row count for the audit."""
    utc, ist = order_times(raw.created_at, raw.source_system)
    city = raw.store_id.map(stores.set_index("store_id").city)
    assert city.notna().all()
    ledger = raw.assign(utc=utc, ist=ist, city=city)

    # Repeats can come from different clocks. Check for financial conflicts
    # before taking the first representation of each transaction.
    normalized = ledger.drop(columns=["created_at", "source_system", "utc"])
    unique = ledger.drop_duplicates("order_id")
    if len(normalized.drop_duplicates()) != len(unique):
        raise ValueError("Conflicting rows for the same order ID after normalization")
    real = unique.loc[~unique.is_test]
    refunds = real.loc[real.status == "REFUNDED"]
    orders = real.loc[real.status == "DELIVERED"].copy()
    if not (refunds.order_id.str.endswith("-R").all() and (refunds.gmv < 0).all()):
        raise ValueError("Refunds require an -R suffix and negative GMV")
    by_parent = -refunds.groupby(refunds.order_id.str.removesuffix("-R")).gmv.sum()
    if not by_parent.index.isin(orders.order_id).all():
        raise ValueError("Refund without a delivered parent order")
    orders["refund"] = orders.order_id.map(by_parent).fillna(0)
    assert abs(orders.refund.sum() + refunds.gmv.sum()) < .01
    assert orders.delivered_minutes.notna().all()

    orders["hour"] = orders.ist.dt.hour
    orders["date"] = orders.ist.dt.normalize()
    orders["week"] = (orders.date - LAUNCH).dt.days // 7 + 1
    orders["band"] = hour_band(orders.hour)
    orders["timely"] = orders.delivered_minutes <= orders.promised_minutes

    audit = pd.Series({
        "Raw rows": len(raw),
        "Exact copies": raw.duplicated().sum(),
        "Duplicate IDs removed": len(raw) - len(unique),
        "Raw UTC rows": utc.sum(),
        "City fixes": (city != raw.city).sum(),
        "Raw test flags": raw.is_test.sum(),
        "Unique tests removed": unique.is_test.sum(),
        **real.status.value_counts().to_dict(),
    })
    return ledger, orders, audit


def price_deliveries(orders, assignment, cost):
    orders["revenue"] = (cost["gross_margin_on_goods"] * (orders.gmv - orders.discount)
                         + orders.delivery_fee)
    rates = read("cost_rider_by_hour").set_index("hour").rider_cost_per_order
    orders["rider"] = orders.hour.map(rates)
    orders["pack"] = cost["packaging_cost_per_order"]
    orders["variable"] = orders.revenue - orders.rider - orders.pack
    orders = orders.merge(assignment[["customer_id", "experiment_group"]],
                          validate="m:1", how="left", on="customer_id")
    assert orders.experiment_group.notna().all() and orders.variable.notna().all()
    assert orders.date.max() == LAST_DATE and orders.order_id.is_unique

    return orders


def allocate(orders, stores, fixed):
    post = orders.loc[orders.date >= LAUNCH].copy()
    night = post.loc[post.band == "Night"]
    enabled = stores.loc[stores.night_enabled]
    calendar = pd.MultiIndex.from_product(
        [enabled.store_id, pd.date_range(LAUNCH, LAST_DATE)], names=["store_id", "date"]
    )
    actual = night.groupby(["store_id", "date"])
    counts = actual.size().reindex(calendar, fill_value=0)
    assert counts.sum() == len(night)
    post["rent"] = 0.0
    post.loc[night.index, "rent"] = fixed / actual.gmv.transform("size")
    post["cm"] = post.variable - post.rent

    # Keep empty shifts as a separate ledger in SQLite. No fictitious deliveries.
    idle = counts[counts == 0].reset_index()[["store_id", "date"]].merge(enabled)
    idle["week"] = (idle.date - LAUNCH).dt.days // 7 + 1
    idle["rent"] = fixed
    assert abs(post.rent.sum() + idle.rent.sum() - fixed * len(calendar)) < .01
    print(f"{len(calendar)} store-nights including {len(idle)} idle, INR {len(calendar)*fixed:,.0f}")
    return post, idle


def answers(tables):
    prompts = (DATA / "questions.md").read_text(encoding="utf8").splitlines()
    questions = [line for line in prompts if line[:1].isdigit()]
    statements = Path("answers.sql").read_text().strip().split(";")
    queries = [s.strip() + ";" for s in statements if s.strip()]
    assert len(questions) == len(queries) == 12
    rows = []
    db = sqlite3.connect(":memory:")
    try:
        for name, frame in tables.items():
            frame.to_sql(name, db, index=False)
        for question, sql in zip(questions, queries, strict=True):
            results = pd.read_sql_query(sql, db)
            value = "<br>".join(", ".join(f"{k}={v}" for k, v in record.items())
                                 for record in results.to_dict("records"))
            rows.append((question, value, "`" + " ".join(sql.split()) + "`"))
    finally:
        db.close()
    return table(pd.DataFrame(rows, columns=["Question", "Result", "SQL"]))


def build():
    cost = json.loads((DATA / "cost_sheet.json").read_text())
    users = read("experiment_assignment")
    users = users.merge(read("customers"), on="customer_id", how="left", validate="1:1")
    assert users.city.notna().all() and users.assigned_at.eq(str(LAUNCH.date())).all()
    stores = read("stores")
    raw, orders, audit = clean_deliveries(read("orders"), stores)
    print(audit.to_string())
    orders = price_deliveries(orders, users, cost)
    post, idle = allocate(orders, stores, cost["night_store_cost_per_store_per_night_inr"])
    print(f"{len(post):,} post-launch deliveries, {post.band.eq('Night').sum():,} at night")
    report = "# Night Owl · Analysis tables\n\n"
    report += "All amounts in INR. Week 1 starts 28 September 2026. Queries run in SQLite.\n\n"
    report += answers(dict(raw=raw, delivered=orders, post=post, idle=idle, assignment=users))

    # SQL subtracts idle amounts directly. For the hourly tables distribute any
    # unallocated cost over night orders of that city and week only.
    if len(idle):
        pool = idle.groupby(["city", "week"]).rent.sum()
        night = post.loc[post.band == "Night"]
        groups = night.groupby(["city", "week"])
        if not pool.index.isin(groups.size().index).all():
            raise ValueError("A city-week had no orders. Report its loss separately.")
        keys = pd.MultiIndex.from_frame(night[["city", "week"]])
        extra = pool.reindex(keys, fill_value=0).to_numpy() / groups.gmv.transform("size")
        post.loc[night.index, "rent"] += extra
        post["cm"] = post.variable - post.rent
    for levels in [["band"], ["band", "city"], ["city", "hour"]]:
        g = post.groupby(levels)
        means = g[["gmv", "discount", "delivery_fee", "revenue", "rider", "pack", "rent", "cm"]].mean()
        means.insert(0, "orders", g.size())
        means["total CM"] = g.cm.sum()
        report += "\n## Economics by " + " and ".join(levels) + "\n\n"
        report += "Per order except counts and totals. Rent is the allocated overnight store expense.\n\n"
        report += table(means.round(2).reset_index())
    report += readout(users, orders, post, table)
    Path("Tables.md").write_text(report, encoding="utf8")

    # Local staging only. aggregate.py publishes cells, never these records.
    metrics = post[["city", "week", "hour", "band", "experiment_group", "gmv",
                    "cm", "timely", "customer_id", "refund", "rent"]].copy()
    metrics["customer_id"] = pd.factorize(metrics.customer_id)[0]
    metrics.to_csv("metrics.csv.gz", index=False, float_format="%.9f",
                   compression={"method": "gzip", "mtime": 0})


if __name__ == "__main__":
    build()
