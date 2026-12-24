"""Streamlit front end. All inputs are public aggregates."""

from html import escape

import pandas as pd
import streamlit as st

from explore import (KEYS, LABELS, METRICS, STORE_NIGHT_COST, STORE_NIGHTS_PER_CITY,
                     ask, break_even, display, label, select, weekly_fee_effects)

REPO = "https://github.com/venkatesh-talada/zippto-night-owl"
SITE = "https://venkatesh-talada.github.io/zippto-night-owl/"
MAX_GROWTH = 125
st.set_page_config(page_title="Night Owl · Zippto", page_icon="🌙", layout="wide")


@st.cache_data
def load():
    data = pd.read_csv("summary.csv", dtype={"week": str, "hour": str})
    effects = pd.read_csv("experiment.csv").set_index("Measure")
    return data, effects


def set_demand(value):
    st.session_state.demand_change = value


def city_comparison(cities):
    """One shared scale for all four bars. The marker is each city's own target."""
    max_orders = cities.Observed.max() * (1 + MAX_GROWTH / 100)
    scale = max(max_orders, cities.Target.fillna(0).max(), 1) * 1.04
    rows = []
    for city, row in cities.sort_values("GrowthPct").iterrows():
        marker, target, growth = "", "Never", "—"
        if pd.notna(row.Target):
            marker = f'<i style="left:{100 * row.Target / scale:.4f}%"></i>'
            target = f"{row.Target:.2f}"
            growth = f"{row.GrowthPct:+.1f}%"
        state = "covered" if row.ScenarioCM >= 0 else "short"
        rows.append(
            f'<tr class="{state}"><th scope="row">{escape(city)}</th>'
            f'<td>{display("CM", row.Unit)}</td>'
            f'<td aria-hidden="true"><div class="track"><b style="width:'
            f'{100 * row.Scenario / scale:.4f}%"></b>{marker}</div></td>'
            f'<td>{row.Observed:.2f}</td><td><b>{row.Scenario:.2f}</b></td>'
            f'<td>{target}</td><td>{growth}</td>'
            f'<td><b>{display("Contribution", row.ScenarioCM)}</b></td></tr>'
        )
    st.markdown(
        '<div class="cityplot"><table aria-label="Overnight break-even by city"><thead>'
        '<tr><th>City</th><th>Before store<br>cost / order</th>'
        '<th>Orders / store-night</th><th>Observed</th><th>Scenario</th><th>Target</th>'
        '<th>Growth<br>needed</th><th>8-week<br>contribution</th></tr></thead>'
        '<tbody>' + "".join(rows) + '</tbody></table></div>', unsafe_allow_html=True)


@st.fragment
def show_break_even(frame):
    st.subheader("Can more orders cover overnight costs?")
    st.caption("Full pilot · All four cities, eight weeks and both pricing groups. "
               "Operations filters do not apply.")
    control, demo, reset = st.columns([5, 1, 1], vertical_alignment="center")
    change = control.slider("Change in night orders", -100, MAX_GROWTH, 0, format="%d%%",
                            key="demand_change")
    demo.button("Try +45%", on_click=set_demand, args=(45,), use_container_width=True)
    reset.button("Reset", on_click=set_demand, args=(0,), use_container_width=True)
    result = break_even(frame, change)
    pilot = result.loc["Pilot"]
    cities = result.drop(index="Pilot")
    target = f"{pilot.Target:.2f}" if pd.notna(pilot.Target) else "Unreachable"
    cards = [
        ("Scenario orders / store-night", f"{pilot.Scenario:.2f}"),
        ("Before store cost / order", display("CM", pilot.Unit)),
        ("Break-even orders / store-night", target),
        ("8-week contribution", display("Contribution", pilot.ScenarioCM)),
    ]
    st.markdown('<div class="statgrid pilot">' + "".join(
        f'<div class="stat"><span>{name}</span><b>{value}</b></div>'
        for name, value in cards) + '</div>', unsafe_allow_html=True)
    covered = cities.ScenarioCM.ge(0).sum()
    if pd.notna(pilot.Target):
        demand = "At observed demand" if not change else (
            f"With {abs(change)}% {'more' if change > 0 else 'fewer'} orders")
        st.markdown(f"The pilot needs **{pilot.GrowthPct:.1f}% more orders** than the observed "
                    f"{pilot.Observed:.2f} per store-night to break even. "
                    f"{demand}, **{covered} of {len(cities)} cities** cover overnight costs.")
    if result.Target.isna().any():
        st.info("Where contribution before store cost is zero or negative, no order volume "
                "can cover the fixed overnight charge.")
    city_comparison(cities)
    st.caption("Bars show scenario orders per store-night. The vertical mark is the break-even "
               "target. Growth needed is relative to observed demand. Contribution covers "
               "all eight weeks at the selected volume.")
    with st.expander("Calculation and assumptions"):
        st.write(f"Each city paid for 4 stores × 56 nights = {STORE_NIGHTS_PER_CITY} store-nights. "
                 f"Across {pilot.StoreNights:,.0f} store-nights at ₹{STORE_NIGHT_COST:,} each, "
                 f"the pilot paid ₹{pilot.FixedCost:,.0f}, even if a shift had no orders.")
        st.write("Add the fixed store cost back to observed contribution and divide by deliveries. "
                 "This gives the amount each order earns after rider and packaging costs. "
                 "Divide the nightly store charge by that amount to find the break-even target.")
        st.write("The slider changes orders by the same percentage in every city. Multiply the "
                 "unrounded expected orders by contribution per order before store costs, then "
                 "subtract the full fixed charge. Pilot averages use total orders and costs.")
    st.caption("Scenario only. Prices, order mix, unit costs and store coverage stay fixed. "
               "Rider or store capacity may limit growth.")


def fee_chart(weekly):
    """Plot the effect and its interval on one common orders-per-100 scale."""
    data = weekly.reset_index()
    data["Estimate"] = data.Difference.map(lambda x: "≈0" if abs(x) < .005 else f"{x:+.2f}")
    x = {"field": "Week", "type": "ordinal", "sort": None,
         "axis": {"title": None, "labelAngle": 0, "labelPadding": 9}}
    y = {"field": "Difference", "type": "quantitative",
         "axis": {"title": None, "tickMinStep": 1}}
    low, high = [dict(y, field=f"95% {end}") for end in ("low", "high")]
    color = {"condition": {"test": "datum['95% low'] <= 0 && datum['95% high'] >= 0",
                           "value": "#9282ce"}, "value": "#15978b"}
    tip = [{"field": "Week", "type": "ordinal"}] + [
        {"field": field, "type": "quantitative", "format": ".4f" if field == "Difference" else ".2f"}
        for field in ["Free", "Control", "Difference", "95% low", "95% high"]]
    interval = {"x": x, "color": color, "tooltip": tip}
    layers = [
        {"mark": {"type": "rule", "strokeDash": [5, 4], "color": "#8796a6", "strokeWidth": 2},
         "encoding": {"y": {"datum": 0, "type": "quantitative", "title": None}}},
        {"mark": {"type": "line", "color": "#8493a6", "opacity": .55, "strokeWidth": 1.5},
         "encoding": {"x": x, "y": y}},
        {"mark": {"type": "rule", "strokeWidth": 2.5},
         "encoding": {**interval, "y": low, "y2": {"field": "95% high"}}},
        *[{"mark": {"type": "tick", "orient": "horizontal", "size": 14, "thickness": 2},
           "encoding": {**interval, "y": endpoint}} for endpoint in (low, high)],
        {"mark": {"type": "point", "filled": True, "size": 105, "opacity": 1},
         "encoding": {**interval, "y": y}},
        {"mark": {"type": "text", "dy": -13, "fontWeight": "bold", "fontSize": 12},
         "encoding": {**interval, "y": high, "text": {"field": "Estimate"}}},
    ]
    st.vega_lite_chart(data, {"height": 240, "layer": layers}, use_container_width=True)


def show_experiment(effects):
    st.subheader("Free delivery increased orders but reduced contribution")
    st.caption("All 42,000 assigned users, including nonbuyers · 21,098 free delivery · "
               "20,902 control · Independent of Operations filters")
    orders = effects.loc["Night orders"]
    conversion = effects.loc["Night conversion %"]
    margin = effects.loc["Night variable CM"]
    lift = 100 * (orders.Free / orders.Control - 1)
    cards = [
        ("Night orders per assigned user", f"{lift:+.3f}%",
         f"{orders.Control:.4f} control → {orders.Free:.4f} free"),
        ("Night conversion", f"{conversion.Difference:+.2f} pp",
         f"{conversion.Control:.2f}% control → {conversion.Free:.2f}% free"),
        ("Night contribution per user before store costs", display("CM", margin.Difference),
         f"₹{margin.Control:.2f} control → ₹{margin.Free:.2f} free"),
    ]
    st.markdown('<div class="statgrid study">' + "".join(
        f'<div class="stat"><span>{name}</span><b>{value}</b><span>{detail}</span></div>'
        for name, value, detail in cards) + '</div>', unsafe_allow_html=True)
    st.write("Order frequency includes every night delivery. Conversion is the share of assigned "
             "users who ordered at night at least once. The order lift was clear "
             "(95% CI +10.09% to +19.83%). "
             f"The conversion difference was uncertain (95% CI {conversion['95% low']:.2f} "
             f"to {conversion['95% high']:+.2f} percentage points).")

    weekly = weekly_fee_effects(effects)
    chart, notes = st.columns([2.2, 1])
    with chart:
        st.markdown("**Extra night orders per 100 assigned users** · Free minus control")
        fee_chart(weekly)
        st.caption("Dots show weekly differences. Bars show exploratory 95% confidence "
                   "intervals, without adjustment for multiple comparisons. The dashed "
                   "line marks zero. Purple intervals include zero.")
    with notes:
        st.markdown("**Did the effect last?**")
        first, last = weekly.loc["Week 1"], weekly.loc["Week 8"]
        st.markdown(f"**Week 1** brought {first.Difference:.2f} extra orders per 100 users "
                    f"(95% CI {first['95% low']:.2f} to {first['95% high']:.2f}).")
        st.markdown(f"**Week 8** was close to zero (95% CI {last['95% low']:.2f} to "
                    f"{last['95% high']:+.2f}). A small gain or loss is still plausible.")
        # The paired user-level contrast is stored as late minus early.
        gap = effects.loc["Late minus early, weekly"]
        st.markdown(f"The weekly gap shrank by **{-100 * gap.Difference:.2f} orders per 100** from "
                    f"weeks 1–4 to weeks 5–8 (95% CI {-100 * gap['95% high']:.2f} to "
                    f"{-100 * gap['95% low']:.2f}). That fits a novelty effect. Eight weeks cannot "
                    "establish a lasting habit.")
    st.markdown(f"**Fee decision** · The extra orders did not cover the lost fees. "
                f"Night contribution fell **₹{-margin.Difference:.2f} per assigned user** "
                f"before fixed store costs (95% CI for the loss ₹{-margin['95% high']:.2f} "
                f"to ₹{-margin['95% low']:.2f}). The experiment tested fee waivers. "
                "Closing stores would need a separate test.")
    with st.expander("Weekly rates by group and confidence intervals"):
        st.caption("Night orders per 100 assigned users in each group. The interval is for "
                   "the difference between groups. Values are shown to four decimal places.")
        st.line_chart(weekly[["Control", "Free"]], color=["#7966c6", "#12837b"])
        st.dataframe(weekly.round(4), use_container_width=True)
    st.markdown("**Eight-week results**")
    metrics = ["Night conversion %", "Night orders", "Orders / night buyer",
               "Night AOV", "Night CM / order", "Night variable CM", "Day orders"]
    readout = effects.loc[metrics].copy()
    readout["p"] = readout.p.map(lambda x: "<0.001" if x < .001 else f"{x:.3f}")
    st.dataframe(readout.round(4), use_container_width=True)
    st.caption("Differences are free minus control. Conversion uses percentage points (pp). "
               "Night and day orders and variable contribution use all assigned users. "
               "Buyer-only comparisons can reflect who chose to order.")


df, effects = load()
st.markdown("""
<style>
.block-container {padding-top:3.7rem;max-width:1390px;padding-bottom:2rem}
.eyebrow {color:#16877e;letter-spacing:2px;font-size:12px;font-weight:750}
.stat {padding:12px 0 12px;border-top:2px solid #89a3b64d;}
.stat b {display:block;font-variant-numeric:tabular-nums;font-size:clamp(16px,1.65vw,27px);
line-height:1.45;letter-spacing:-.035em}
.stat span {font-size:14px;opacity:.78}
.statgrid {display:grid;grid-template-columns:repeat(6,1fr);gap:1rem}
.statgrid.pilot {grid-template-columns:repeat(4,1fr)}
.statgrid.study {grid-template-columns:repeat(3,1fr)}
.cityplot {overflow-x:auto;font-variant-numeric:tabular-nums}
.cityplot table {width:100%;white-space:nowrap}
.cityplot table :is(td,th) {border:0;border-bottom:1px solid #89a3b64d;
padding:12px 9px;text-align:right;font-size:14px}
.cityplot thead th {font-size:13px;opacity:.78;line-height:1.25}
.cityplot table :is(td,th):is(:first-child,:nth-child(3)) {text-align:left}
.cityplot .track {min-width:136px;background:#89a3b633;height:10px;position:relative;border-radius:3px}
.cityplot .track b {display:block;height:100%;border-radius:3px;background:var(--bar)}
.cityplot .track i {position:absolute;top:-5px;width:2px;height:20px;background:currentColor}
.cityplot .covered {--bar:#16877e}
.cityplot .short {--bar:#df694d}
@media(max-width:960px){.statgrid{grid-template-columns:repeat(3,1fr)}
.statgrid.pilot{grid-template-columns:repeat(2,1fr)}}
@media(max-width:530px){.statgrid{grid-template-columns:repeat(2,1fr)}
.statgrid.study{grid-template-columns:1fr;gap:0}}
</style>
<div class="eyebrow">ZIPPTO　 /　 OPERATIONS　　 28 SEP – 22 NOV 2026</div>
""", unsafe_allow_html=True)
st.title("Night Owl")
st.markdown("Midnight delivery lost **₹21.52 per order** across the pilot. "
            "Explore the gaps by city, week and delivery fee.")
view, scenario, study, chat = st.tabs(["Operations", "Break-even", "Fee experiment", "Ask the data"])

with view:
    filters = {}
    for col, key in zip(st.columns(4), KEYS[:4]):
        options = ["All"] + sorted(set(df[key])-{"All"})
        filters[key] = col.selectbox(
            LABELS[key], options, index=options.index("Night") if key == "band" else 0,
            format_func=lambda v, k=key: label(k, v) if v != "All" else "All",
        )
    filters["hour"] = "All"
    current = select(df, filters)
    if current.empty:
        st.info("No publishable cell for this combination. Broaden a filter.")
        st.stop()
    row = current.iloc[0]
    cards = []
    for key in list(METRICS)[:6]:
        color = ' style="color:#d75545"' if row[key] < 0 else ""
        cards.append(f'<div class="stat"><span>{METRICS[key]}</span>'
                     f'<b{color}>{display(key, row[key])}</b></div>')
    st.markdown('<div class="statgrid">' + "".join(cards) + '</div>', unsafe_allow_html=True)
    st.markdown(f"**{display('Contribution', row.Contribution)}** total contribution　 ·　"
                f"**{display('Net', row.Net)}** net GMV　 ·　"
                f"**{display('RefundRate', row.RefundRate)}** refund rate")
    st.caption("Night is 00:00–03:59 IST. Week 1 starts 28 September. Repeat is the share of "
               "buyers with two or more deliveries within this selection.")

    col1, col2 = st.columns(2)
    by_hour = select(df, filters, "hour").reset_index()
    for col, name, metric in [(col1, "Orders by hour", "Orders"),
                              (col2, "Contribution per order · ₹", "CM")]:
        col.subheader(name)
        color = {"value": "#18867e"}
        if metric == "CM":
            color["condition"] = {"test": "datum.CM < 0", "value": "#d95645"}
        col.vega_lite_chart(by_hour, {
            "height": 212,
            "mark": {"type": "bar", "cornerRadiusEnd": 3},
            "encoding": {
                "x": {"field": "hour", "type": "ordinal", "title": "Hour IST",
                      "axis": {"labelAngle": 0}},
                "y": {"field": metric, "type": "quantitative", "title": None},
                "color": color,
                "tooltip": [{"field": "hour", "title": "Hour IST"},
                            {"field": metric, "type": "quantitative",
                             "format": ",.0f" if metric == "Orders" else ".2f"}]
            },
        }, use_container_width=True)
    split = st.radio("Drill down by", [k for k in KEYS if filters[k] == "All"],
                     horizontal=True, format_func=LABELS.get)
    detail = select(df, filters, split)
    detail.index = [label(split, v) for v in detail.index]
    detail.index.name = LABELS[split]
    detail = detail.rename(columns=METRICS)
    st.dataframe(detail.round(2), use_container_width=True)
    st.download_button("Download breakdown", detail.to_csv(), "night-owl.csv", "text/csv")
    st.caption("Overnight store costs are allocated before filtering. Assignment filters show "
               "delivered orders. See Fee experiment for results per assigned user.")

with scenario:
    show_break_even(df)

with study:
    show_experiment(effects)

with chat:
    st.subheader("Ask about delivered orders")
    st.write("Choose a metric and optionally a city, band, week, hour or group. "
             "I use the Operations filters unless you specify another value.")
    st.caption("Local keyword lookup on the dashboard aggregates. No external AI service.")
    question = st.text_input("Question", placeholder="Which city had the worst night margin?")
    examples = ["Worst city by night margin", "AOV by city", "Night orders by week"]
    chosen = None
    for col, example in zip(st.columns(3), examples):
        if col.button(example):
            chosen = example
    if st.button("Ask", type="primary"):
        chosen = question.strip()
    if "history" not in st.session_state:
        st.session_state.history = []
    if chosen:
        st.session_state.history.insert(0, (chosen, ask(df, chosen, filters)))
        st.session_state.history = st.session_state.history[:5]
    for prompt, reply in st.session_state.history:
        with st.chat_message("user"):
            st.text(prompt)
        with st.chat_message("assistant"):
            st.markdown(reply)

st.divider()
st.markdown(f"[CFO memo · PDF]({SITE}output/pdf/CFO-memo.pdf)　 /　 "
            f"[Full report · PDF]({SITE}output/pdf/Zippto-Night-Owl-report.pdf)　 /　 "
            f"[12 answers and SQL]({REPO}/blob/main/Tables.md)")
