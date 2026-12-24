"""Dashboard lookups, overnight economics and a deterministic question parser."""

import math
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

# v1.1 cost sheet and pilot calendar. Every enabled shift is paid, even if idle.
STORE_NIGHT_COST = 2300
STORE_NIGHTS_PER_CITY = 4 * 56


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


def break_even(frame, change_pct=0):
    """Scale each city's night orders by the same percentage, holding coverage fixed.

    Keep fractional demand as an expectation. Only round for presentation.
    The Pilot row pools money and orders before calculating per-order amounts.
    """
    if not math.isfinite(change_pct) or change_pct < -100:
        raise ValueError("Demand change must be finite and at least -100%")
    cities = select(frame, {"band": "Night"}, "city")
    if len(cities) != 4 or not cities.index.is_unique or not cities.Orders.gt(0).all():
        raise ValueError("Use all four cities with observed night deliveries")
    result = cities[["Orders", "Contribution"]].copy()
    result["StoreNights"] = STORE_NIGHTS_PER_CITY
    result["FixedCost"] = result.StoreNights * STORE_NIGHT_COST
    # Check the published cost allocation before adding it back exactly once.
    allocated = cities.Store * cities.Orders
    if not (allocated - result.FixedCost).abs().lt(.01).all():
        raise ValueError("Night store costs do not match the full pilot calendar")
    result.loc["Pilot"] = result.sum()
    before_store = result.Contribution + result.FixedCost
    result["Unit"] = before_store / result.Orders
    result["Observed"] = result.Orders / result.StoreNights
    result["Target"] = STORE_NIGHT_COST / result.Unit.where(result.Unit > 0)
    result["GrowthPct"] = 100 * (result.Target / result.Observed - 1)
    factor = 1 + change_pct / 100
    result["Scenario"] = result.Observed * factor
    result["ScenarioCM"] = before_store * factor - result.FixedCost
    return result


def weekly_fee_effects(effects):
    """Use the full assignment-level experiment, with all rates per 100 users."""
    weeks = [f"Week {i}" for i in range(1, 9)]
    fields = ["Control", "Free", "Difference", "95% low", "95% high"]
    # The interval is for free minus control. Copy both endpoints from the
    # user-level test, before rounding or scaling any values for display.
    weekly = effects.loc[weeks, fields] * 100
    weekly.index.name = "Week"
    return weekly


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
    cities = sorted(set(frame.city) - {"All"})
    aliases = {"bangalore": "bengaluru", "bombay": "mumbai", "gurgaon": "gurugram",
               "blr": "bengaluru", "hyd": "hyderabad"}
    for alias, city in aliases.items():
        q = re.sub(r"\b" + alias + r"\b", city, q)
    if re.search(r"\b(today|yesterday|tomorrow|last|next|monday|tuesday|wednesday|"
                 r"thursday|friday|saturday|sunday|jan\w*|feb\w*|march|apr\w*|may|"
                 r"jun\w*|jul\w*|aug\w*|sep\w*|oct\w*|nov\w*|dec\w*|20\d{2}|am|pm)\b"
                 r"|\d+:\d+|\d+[-/]\d+|\d+\s*(am|pm)\b", q):
        return "For time filters, use week 1 to 8 or hour 0 to 23 in IST."
    if re.search(r"\b(lift|conversion|forecast|predict|why|users?|significance|causal)\b", q):
        return "For forecasts or assignment effects, see the report."
    if re.search(r"\d", re.sub(r"\b(?:hour|week)\s*\d+\b", "", q)):
        return "Use one week number or one hour at a time, for example “AOV in week 1”."
    allowed = set(
        "what was were is are the a an and of for in at on during with by per from how many "
        "much show me give tell list please did have has had placed delivered there do does "
        "all which city cities each week weeks weekly hour hours hourly ist band group assignment "
        "arm day days daytime night nights nighttime vs compare versus free delivery control "
        "highest lowest smallest largest biggest best worst most least negative losing positive "
        "order orders deliveries volume demand value average basket size total profit cm margin "
        "contribution loss gross merchandise gmv net aov repeat refund refunds refunded rate "
        "timely time percentage percent store cost rent".split()
    )
    allowed.update(city.lower() for city in cities)
    if set(re.findall(r"[a-z]+", q)) - allowed:
        return ("I can look up one metric at a time for Bengaluru, Gurugram, Hyderabad or Mumbai. "
                "Try “Night orders by city” or “AOV in week 2”.")
    metric = next((m for m, pattern in PHRASES.items() if re.search(pattern, q)), None)
    if not metric:
        return "Ask about a dashboard metric. For forecasts or assignment effects, see the report."
    filters = current.copy()
    cuts = {
        "city": [city for city in cities if city.lower() in q],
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
        return f"{scope}  ·  {METRICS[metric]}  **{value}**"
    series = result[metric]
    if re.search(r"worst|lowest|most negative|least|smallest|losing", q):
        series = series.nsmallest(1)
    elif re.search(r"highest|best|largest|biggest|most", q):
        series = series.nlargest(1)
    lines = [f"- {label(split, k)}  **{display(metric, v)}**" for k, v in series.items()]
    return f"{scope} — {METRICS[metric]}\n\n" + "\n".join(lines)
