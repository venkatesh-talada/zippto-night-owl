"""Streamlit front end. All inputs are public aggregates."""

import pandas as pd
import streamlit as st

from explore import KEYS, LABELS, METRICS, ask, display, label, select

REPO = "https://github.com/venkatesh-talada/zippto-night-owl"
SITE = "https://venkatesh-talada.github.io/zippto-night-owl/"
st.set_page_config(page_title="Night Owl · Zippto", page_icon="🌙", layout="wide")


@st.cache_data
def load():
    data = pd.read_csv("summary.csv", dtype={"week": str, "hour": str})
    effects = pd.read_csv("experiment.csv").set_index("Measure")
    return data, effects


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
@media(max-width:960px){.statgrid{grid-template-columns:repeat(3,1fr)}}
@media(max-width:530px){.statgrid{grid-template-columns:repeat(2,1fr)}}
</style>
<div class="eyebrow">ZIPPTO　 /　 OPERATIONS　　 28 SEP – 22 NOV 2026</div>
""", unsafe_allow_html=True)
st.title("Night Owl")
st.markdown("Midnight delivery lost **₹21.52 per order** across the pilot. "
            "Explore the gaps by city, week and delivery fee.")
view, study, chat = st.tabs(["Operations", "Fee experiment", "Ask the data"])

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

with study:
    st.subheader("The waiver raised frequency, but the lift faded")
    st.caption("Full pilot · 21,098 assigned free delivery and 20,902 control. Includes nonbuyers. "
               "Operations filters do not apply.")
    st.markdown("**+14.855%** night orders per assigned user (95% CI +10.09% to +19.83%). "
                "Night contribution before fixed costs fell **₹12.48 per assigned user**.")
    weekly = effects.loc[[f"Week {i}" for i in range(1, 9)], ["Control", "Free"]] * 100
    st.markdown("**Night orders per 100 assigned users**")
    st.line_chart(weekly, color=["#7966c6", "#12837b"])
    st.caption("The weekly gap shrank by 1.19 orders per 100 users from the first four weeks "
               "to the last four (95% CI 0.79–1.59).")
    metrics = ["Night conversion %", "Night orders", "Orders / night buyer",
               "Night AOV", "Night CM / order", "Night variable CM", "Day orders"]
    readout = effects.loc[metrics].copy()
    readout["p"] = readout.p.map(lambda x: "<0.001" if x < .001 else f"{x:.3f}")
    st.dataframe(readout.round(4), use_container_width=True)
    st.caption("Differences are free minus control. Conversion differences are percentage points. "
               "Night variable CM is per assigned user. The experiment tested pricing only.")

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
