"""Materialize exact repeat rates and unit economics at each selectable grain."""

from itertools import combinations

import pandas as pd

KEYS = ["city", "band", "week", "experiment_group", "hour"]


def rollup(df, dims):
    group = df.groupby(dims)
    result = group.agg(Orders=("gmv", "size"), GMV=("gmv", "sum"), AOV=("gmv", "mean"),
                       CM=("cm", "mean"), Contribution=("cm", "sum"), Timely=("timely", "mean"),
                       Refunds=("refund", "sum"), Store=("rent", "mean"))
    counts = df.groupby(dims + ["customer_id"]).size()
    result["Repeat"] = counts.ge(2).groupby(level=dims).mean()
    result["Net"] = result.GMV - result.Refunds
    result["RefundRate"] = 100 * result.Refunds / result.GMV
    return result.reset_index()


def build_cube():
    frame = pd.read_csv("metrics.csv.gz")
    frame["all_data"] = 1
    rows = [rollup(frame, ["all_data"]).drop(columns="all_data")]
    for size in range(1, len(KEYS)+1):
        for dims in combinations(KEYS, size):
            rows.append(rollup(frame, list(dims)))
    cube = pd.concat(rows, ignore_index=True)
    cube = cube[cube.Orders >= 10].copy()
    cube[["Timely", "Repeat"]] *= 100
    for key in KEYS:
        if key in ["week", "hour"]:
            cube[key] = cube[key].astype("Int64")
        cube[key] = cube[key].astype("string").fillna("All")
    assert not cube.duplicated(KEYS).any()
    measures = [c for c in cube if c not in KEYS]
    cube[KEYS + measures].to_csv("summary.csv", index=False, float_format="%.8f")
    print(f"Saved {len(cube):,} rows. Smallest cell contains {cube.Orders.min()} orders.")


if __name__ == "__main__":
    build_cube()
