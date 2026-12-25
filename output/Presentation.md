# Zippto Night Owl | Two-minute presentation

[Live dashboard](https://venkatesh-talada.github.io/zippto-night-owl/) · [Report and CFO memo](https://venkatesh-talada.github.io/zippto-night-owl/output/pdf/Zippto-Night-Owl-report.pdf) · [SQL and results](../Tables.md)

**Before starting the timer**, open the dashboard and wait for Operations to show 29,343 orders. The first visit downloads Python and the data. Keep the PDF open on page 1 as a backup.

## 0:00–0:20 | Open Operations

Zippto tested midnight delivery in four cities. Was it profitable, and did free delivery build a habit? My recommendation is to restore the fee and pause expansion. Over eight weeks, night deliveries lost about ₹6.32 lakh.

## 0:20–0:45 | Show the night orders

The analysis covers 316,981 delivered orders over 16 weeks. The key cleaning step was converting UTC timestamps to Indian time before assigning dates. An order recorded on Sunday evening in UTC could belong to Monday’s launch. After removing duplicates and matching refunds, the pilot had 29,343 night deliveries.

## 0:45–1:10 | Open Break-even and choose Try +45%

Each night order earned ₹48.71 after rider and packaging costs. Keeping stores open cost ₹70.23 per order, leaving a ₹21.52 loss. With 45% more orders at the same prices and costs, the network would just cover its costs. Hyderabad and Gurugram would still lose money.

## 1:10–1:40 | Open Fee experiment

All 42,000 assigned users counted, including people who never bought. Free delivery raised orders per user by about 15%, but the difference in conversion was uncertain. The extra orders faded by week eight, and contribution before fixed costs fell ₹12.48 per assigned user. The experiment tested pricing. Any store closures need their own trial.

## 1:40–2:00 | Explain the checks

AI helped draft the Python, SQL, dashboard and tests. One early suggestion replaced customer IDs but left purchases linkable. The public dashboard uses aggregates instead. The checks reconcile refunds, all 896 overnight shifts and all 12 answers with the report.

## Follow-up questions

**How did you avoid counting a refund twice?** Deduplicate using the entire transaction ID, including the refund suffix. Then link each negative refund to its parent. A ₹500 order recorded twice with one ₹75 refund contributes one delivery and ₹425 net GMV.

**What would change your decision?** A pilot showing positive contribution after actual staffing costs, with acceptable delivery times and refunds. The 45% scenario assumes capacity is available.

**Could the experiment be wrong?** The allocation was close to 50/50. Signup age differed slightly, but adjusting for it, city and prior orders barely changed the estimate. Shared riders could affect both groups. The weekly intervals are exploratory. The last week’s interval spans zero, so a small gain or loss remains possible.

**Why isn't an 85.72% repeat rate proof of habit?** It only describes customers who bought at night. Random assignment lets us estimate the effect of the fee waiver across everyone, including nonbuyers.

**What did you do yourself?** Describe the decisions and checks you personally performed. Distinguish them from work drafted or run with AI assistance.
