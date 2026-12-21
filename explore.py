"""Shared dashboard lookups and a small, deterministic question parser."""

import re

KEYS = ["city", "band", "week", "experiment_group", "hour"]
LABELS = dict(zip(KEYS, ["City", "Hour band", "Week", "Assignment", "Hour IST"]))
METRICS = {
    "Orders": "Orders", "GMV": "GMV", "AOV": "AOV", "CM": "CM / order",
    "Repeat": "Repeat %", "Timely": "On time %", "Contribution": "Total CM",
    "Net": "Net GMV", "RefundRate": "Refund %", "Refunds": "Refunds",
    "Store": "Store cost / order",
}
ALL = dict.fromkeys(KEYS, "All")


def select(frame, filters, split=None):
    """Read one precomputed grain. Never combine already aggregated repeat rates."""
    subset = frame
    for key in KEYS:
        value = filters.get(key, "All")
        if key == split:
            subset = subset[subset[key] != "All"]
        else:
            subset = subset[subset[key] == value]
    if split:
        subset = subset.set_index(split)
        if split in ("week", "hour"):
            subset.index = subset.index.astype(int)
        subset = subset.sort_index()
    return subset[list(METRICS)]


def display(key, value):
    if key == "Orders":
        return f"{value:,.0f}"
    if key in ("Repeat", "Timely", "RefundRate"):
        return f"{value:.2f}%"
    places = 0 if key in ("GMV", "Contribution", "Net", "Refunds") else 2
    sign = "−" if value < 0 else ""
    return f"{sign}₹{abs(value):,.{places}f}"


def label(key, value):
    if key == "hour":
        return f"{int(value):02d}:00"
    if key == "week":
        return f"Week {value}"
    return str(value).replace("_", " ").title()


# More specific phrases precede overlapping ones.
PHRASES = {
    "Net": r"net gmv",
    "RefundRate": r"refund (rate|percent|%)",
    "Refunds": r"refund",
    "Store": r"store cost|rent",
    "Contribution": r"total (profit|cm|margin|contribution|loss)",
    "CM": r"\bcm\b|profit|margin|contribution|loss|losing",
    "Repeat": r"repeat",
    "Timely": r"on.time|on time|punctual",
    "AOV": r"\baov\b|average (order|basket)",
    "GMV": r"\bgmv\b|gross merchandise",
    "Orders": r"orders?\b|deliveries|volume|demand",
}


def ask(frame, prompt, current):
    """Use the active filters unless a question explicitly overrides a dimension."""
    q = " ".join(prompt.lower().strip(" ?!.").split())
    metric = next((m for m, pattern in PHRASES.items() if re.search(pattern, q)), None)
    if not metric or re.search(r"\b(lift|conversion|forecast|predict|why|user|significance|causal)\b", q):
        return "Ask about a dashboard metric. For forecasts or assignment effects, see the report."
    filters = current.copy()
    cuts = {
        "city": [city for city in sorted(set(frame.city)-{"All"}) if city.lower() in q],
        "band": [b for b in ["Night", "Day"] if re.search(r"\b" + b.lower() + r"(?:time|s)?\b", q)],
        "experiment_group": [a for a in ["control", "free_delivery"]
                             if a.split("_")[0] in q],
    }
    for key, options in cuts.items():
        if len(options) > 1:
            if key == "city":
                return "Specify one city or ask for a metric by city."
            filters[key] = "All"
        elif options:
            filters[key] = options[0]
    for key, lo, hi in [("week", 1, 8), ("hour", 0, 23)]:
        match = re.search(r"\b" + key + r"\s*(\d+)\b", q)
        if match:
            number = int(match[1])
            if not lo <= number <= hi:
                return f"Choose a {key} from {lo} to {hi}."
            filters[key] = str(number)
    if filters["hour"] != "All" and not cuts["band"]:
        filters["band"] = "All"
    split = next((k for k, pattern in [
        ("city", r"by city|cities|each city|which city|best city|worst city|all city"),
        ("week", r"by week|weekly|each week|which week|weeks"),
        ("band", r"by band|day vs|night vs"),
        ("hour", r"by hour|hourly|which hour|each hour"),
        ("experiment_group", r"by group|by assignment|each arm"),
    ] if re.search(pattern, q)), None)
    for key, options in cuts.items():
        if len(options) > 1:
            split = key
    if split:
        filters[split] = "All"
    scope = " · ".join(label(k, v) for k, v in filters.items() if v != "All") or "Whole pilot"
    result = select(frame, filters, split)
    if result.empty:
        return f"No matching aggregate for {scope}. Try another band or hour."
    if not split:
        value = display(metric, result.iloc[0][metric])
        return f"{scope} — {METRICS[metric]} is **{value}**."
    series = result[metric]
    if re.search(r"worst|lowest|most negative|least|smallest|losing", q):
        series = series.nsmallest(1)
    elif re.search(r"highest|best|largest|most", q):
        series = series.nlargest(1)
    lines = [f"- {label(split, k)}  **{display(metric, v)}**" for k, v in series.items()]
    return f"{scope} — {METRICS[metric]}\n\n" + "\n".join(lines)
