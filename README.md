# Zippto Night Owl | Investment review
[Live Streamlit dashboard](https://venkatesh-talada.github.io/zippto-night-owl/) · [Complete report (PDF)](https://venkatesh-talada.github.io/zippto-night-owl/output/pdf/Zippto-Night-Owl-report.pdf) · [CFO memo (PDF)](output/pdf/CFO-memo.pdf) · [12 answers with SQL](Tables.md) · [Queries](answers.sql) · [All documents](output/README.md)

**The overnight service lost ₹21.52 per order.** The delivery fee waiver drove more orders but reduced contribution per assigned user. This Python and SQLite analysis covers 16 weeks of delivered orders, including the eight-week randomized pricing trial.

## Two-minute dashboard walkthrough

1. **Operations** opens on 29,343 night deliveries. Select Mumbai and keep Week and Assignment at All. The city had 8,973 night orders and lost ₹9.41 per delivery. Choose **Hour IST** under **Drill down by** and download the breakdown. The four hours should add up to 8,973.
2. **Break-even** uses all 896 store-nights. Select **Try +45%**. The pilot turns positive by ₹11,666, but only Bengaluru and Mumbai cover costs. Select **Reset** to return to actual demand. This scenario holds prices, coverage and unit costs constant.
3. **Fee experiment** retains all 42,000 assigned users, even if they never ordered. Compare the first and last dots and expand the weekly data. The week-eight interval spans zero. The fee waiver raised order frequency over eight weeks while reducing contribution per user.
4. **Ask the data** uses local keyword matching and the current Operations filters. Choose **Worst city by night margin** with Week and Assignment at All. Hyderabad lost ₹52.14 per night order. The tool cannot explain causality or predict demand.

[Two-minute speaking notes and interview questions](output/Presentation.md) · [Verify the report offline](#verify-the-report-offline)

## CFO memo | 28 September – 22 November 2026

**End the blanket fee waiver and freeze expansion.** Keep paid nights on trial in Bengaluru and Mumbai for four weeks. Consolidate coverage in Hyderabad and Gurugram where the overnight expense can actually be avoided. Require positive contribution after all store costs before expanding again.

1. **Night deliveries lost ₹631,513.** Each of 29,343 night deliveries earned ₹48.71 after rider and packaging costs. Store coverage consumed ₹70.23 per order, leaving **−₹21.52** against daytime **+₹97.17**.
2. **Density determines where to intervene.** Hyderabad and Gurugram together accounted for 84% of the loss. Bengaluru was within ₹1.77 per order of breaking even. At the pilot mix, each store needs about 47.2 orders per night to cover ₹2,300. The network averaged 32.7.
3. **Free delivery bought a temporary increase in frequency.** Night orders rose 14.855% per assigned user (95% CI 10.09% to 19.83%), but the week-eight gap was essentially zero. The waiver cost ₹12.48 in night contribution per assigned user even before fixed costs. The 95% interval for that loss is ₹10.80–₹14.16.

**Risks and safeguards.** Closing stores could lengthen routes and displace profitable orders. Check avoidable staffing costs first. Randomize coverage by comparable store catchments and monitor all-day contribution, refunds and on-time delivery. Eight weeks cannot establish lifetime value. The experiment randomized fees alone, so it cannot tell us what would happen if nights closed.

---

## How the numbers reconcile

| Step | Affected | Remaining rows |
|---|---:|---:|
| Raw ledger, 3 Aug – 22 Nov | — | 340,249 |
| Convert Z-marked legacy UTC by adding 330 minutes, leave 238,025 app timestamps in IST | 102,224 | 340,249 |
| Replace city variants using store ID | 102,359 | 340,249 |
| Keep first occurrence of each full transaction ID | 3,702 | 336,547 |
| Exclude test flags | 900 | 335,647 |
| Exclude cancellations | 8,661 | 326,986 |
| Set aside negative refunds and join their amounts to parent deliveries | 10,005 | 316,981 |
| Restrict to launch onward in IST | 143,255 pre-launch | 173,726 |

Only 1,133 raw rows were exact copies. The other 2,569 repeats differed in city or timestamp representation. After normalization there were zero conflicting transactions. Removing the -R suffix **after** deduplication preserved refunds. All matched, with no change to delivery count. All deliveries had assignment and delivery time. Blank promo codes require no inference because discounts are recorded directly. Night includes midnight and excludes 04:00. An order on the promised minute qualifies as on time.

### Check the midnight cutoff

An order recorded at 18:32:52 UTC on 27 September becomes 00:02:52 IST on 28 September. Converting before filtering puts it in the first night of the pilot. An app record showing that same local time needs no adjustment.

Run `python -m unittest -v test_project.OrderCleaning` after installing the requirements. These tests use synthetic rows and the same cleaning code as the full analysis. One case sends a ₹500 delivery through both clocks and adds a ₹75 refund. The expected result is one delivery, one refund and ₹425 net GMV, regardless of which copy appears first. The full suite (`python -m unittest -v`) also runs with just the files in this repository.

## Where the margin goes

| Per order, ₹ | Day | Night |
|---|---:|---:|
| GMV |575.30|475.08|
| Discount |11.73|10.84|
| Fee collected |15.00|11.58|
| Revenue, 22% × (GMV − discount) + fee |138.99|113.71|
| Rider by IST hour |34.81|58.00|
| Packaging |7.00|7.00|
| Store |0|70.23|
| **Contribution** |**97.17**|**−21.52**|

The cost sheet defines revenue on discounted GMV. Refunds reduce net GMV in Q2 and enter Q9 separately. Reversing 22% of refunded GMV as a sensitivity lowers night CM to −₹24.36 and day CM to ₹94.88. The conclusion holds.

| City | Night deliveries | Store cost/order | CM/order |
|---|---:|---:|---:|
| Bengaluru |10,070|₹51.16|−₹1.77|
| Mumbai |8,973|₹57.42|−₹9.41|
| Gurugram |5,239|₹98.34|−₹50.65|
| Hyderabad |5,061|₹101.80|−₹52.14|

The full calendar covers 16 enabled stores × 56 nights = 896 charges totaling ₹2,060,800. Zero were empty. Each store-night shares its own charge equally across deliveries before any filters. Q6–7 subtract any idle costs separately. For the dashboard, idle costs would be spread across night deliveries in the same city and week. See [city and hour detail](Tables.md).

### Try the break-even scenario

Open **Break-even** on the [dashboard](https://venkatesh-talada.github.io/zippto-night-owl/) and choose **Try +45%**. With 45% more night orders in each city, the eight-week loss of ₹631,513 turns into a ₹11,666 gain. Only Bengaluru and Mumbai cover their costs. Move the slider back to +44% and the network loses ₹2,627. **Reset** restores observed demand.

| City | Observed orders per store-night | Break-even orders per store-night | Growth needed |
|---|---:|---:|---:|
| Bengaluru | 44.96 | 46.57 | 3.6% |
| Mumbai | 40.06 | 47.91 | 19.6% |
| Hyderabad | 22.59 | 46.32 | 105.0% |
| Gurugram | 23.39 | 48.23 | 106.2% |
| **Pilot** | **32.75** | **47.22** | **44.2%** |

Each night order contributed ₹48.71 on average before store costs. Dividing ₹2,300 by the unrounded contribution per order gives the break-even average of 47.22 deliveries per store-night. The pilot calculation pools all orders and costs across both pricing groups and all eight weeks. Operations filters do not change the scenario.

The slider varies demand from −100% to +125% while holding prices, order mix, unit costs and store coverage fixed. Even with no deliveries the stores cost ₹2,060,800. This scenario assumes enough capacity to serve extra orders. It does not predict demand.

## Did the waiver build a habit?

All 42,000 assignments enter the analysis including zero-order users. The 21,098 free and 20,902 control split is consistent with 50/50 (two-sided normal approximation p=.339). City mix, pre-period orders and GMV show little imbalance. Free users had signed up 2.95 days more recently on average (p=.009). Adjusting for signup age, city and pre-launch order count gives +0.09683 night orders per user (95% CI 0.06721 to 0.12646 using HC1 robust errors), close to the raw +0.09658. All observed night fees matched the assignment, ₹0 versus ₹25.

| Outcome | Control | Free | Free minus control, 95% CI | p |
|---|---:|---:|---:|---:|
| Any night delivery |21.18%|21.53%|+0.35 pp [−0.43, 1.14]|.377|
| Night orders/user |0.650|0.747|+0.097 [0.067, 0.126]|<.001|
| Orders/night buyer |3.07|3.47|+0.40 [0.33, 0.47]|<.001|
| Night AOV |₹474.54|₹475.54|+₹0.99 [−4.21, 6.19]|.708|
| Allocated night CM/order |−₹8.31|−₹32.91|−₹24.60 [−26.17, −23.03]|<.001|
| Night variable CM/user |₹40.30|₹27.82|−₹12.48 [−14.16, −10.80]|<.001|

Orders per assigned user is the primary measure. Independent user totals retain repeated orders together. Ratio intervals use user-level delta-method errors. Buyer-only comparisons condition on adoption and can reflect changes in buyer mix. Allocated margin intervals treat shared costs as fixed at observed allocations. Variable margin better measures pricing effects when opening costs stay fixed. Shared capacity could create spillovers. Secondary tests are exploratory without multiple-testing correction.

### Read the weekly confidence intervals

Open **Fee experiment** on the [dashboard](https://venkatesh-talada.github.io/zippto-night-owl/). Each dot shows extra night orders per 100 assigned users, calculated as the free group’s rate minus the control group’s rate. Vertical bars show exploratory 95% confidence intervals. The dashed line marks zero. Hover over a point or expand **Weekly rates by group and confidence intervals** for the underlying numbers.

Week 1 showed **2.90 extra orders per 100 users** (95% CI 2.22 to 3.58). The intervals for weeks 7 and 8 include zero. Week 8’s estimate was **−0.0024** (95% CI −0.63 to +0.63), consistent with a small gain or loss. The eight weekly intervals have no multiple-comparison adjustment.

Comparing weeks 5–8 with weeks 1–4 within each assigned user, the weekly gap shrank by **1.19 orders per 100** (95% CI 0.79 to 1.59, p<.001). This supports a novelty effect. The 85.72% repeat rate describes people who already bought at night. It cannot establish whether the fee waiver built a lasting habit. The experiment tested the fee, so a decision to close stores needs separate evidence.

## Daytime spillover and four-week forecast

Night buyers averaged 3.439 daytime orders after launch versus 3.437 for other users. Before launch the same groups averaged 3.454 and 3.399. Whether someone orders at night is self-selected. The randomized waiver added an estimated 0.033 day orders/user (95% CI −0.026 to 0.091). Across all hours, variable contribution fell ₹7.47/user (95% CI −13.77 to −1.16).

With coverage and fees unchanged, forecast **3,538 night orders** each for weeks starting 23 Nov, 30 Nov, 7 Dec and 14 Dec, or **14,152 total**. For weeks 5–8, using the preceding week missed by 55 orders on average in absolute terms. A trailing four-week average missed by 89.1 and would predict 14,280 total. This small backtest favors the simpler baseline. Even a 10% upside scenario (15,567 orders) falls short of the 21,154 needed at current unit economics. Eight weeks cannot establish festive seasonality or predict the proposed policy change.

## Verify the report offline

With Python 3.11 or newer, install the optional PDF reader once. These checks use only the published repository files and run without internet access after installation.

```sh
python -m pip install "pypdf>=5"
python verify_submission.py
python -m unittest -v test_submission
```

The [verifier](verify_submission.py) checks that the one-page memo text matches page 1 of the report, compares every result on page 2 with [Tables.md](Tables.md), and checks the 12 internal links to the SQL appendix. It compares each query in both documents with [answers.sql](answers.sql) after normalizing whitespace. A mismatch produces a nonzero exit code. The [tests](test_submission.py) change temporary copies, including a reversed margin sign, swapped experiment groups and an incorrect join.

This checks consistency across the v1.1 documents. To recompute the answers from the source orders, follow the replication steps below. The dashboard runs without pypdf.

## AI judgment and replication

AI drafted the SQL, statistical tests and dashboard. Its first dashboard design incorrectly assumed replacing customer IDs was enough for public release. The review caught that individual purchase histories remained linkable. The published version contains only aggregate cells with at least ten orders. Repeat rates are recomputed for each combination locally. Checks included comparing exact duplicates to repeated IDs, reconciling refunds to parent orders and tying allocated costs to the full calendar.

Download [v1.1](https://d2ufls9ug2ki79.cloudfront.net/uploaded/1797833337810-zippto_night_owl_v1.1.zip) and place the extracted CSVs, cost sheet and questions.md one directory above this repository. From the repo with Python 3.11+ run

```sh
python -m pip install -r requirements.txt
python build.py
python aggregate.py
python -m unittest -v
streamlit run app.py
```

To run the dashboard without the original dataset, install the requirements and run `streamlit run app.py`. SQLite runs in memory. Keep the local staging file `metrics.csv.gz` out of Git. Public dashboard inputs are `summary.csv` and `experiment.csv`. The [Stlite](https://github.com/whitphx/stlite) version on GitHub Pages downloads the Python runtime on first visit.

After `python -m pip install reportlab`, the optional `python memo.py` command renders the one-page brief using ReportLab and Segoe UI on Windows or DejaVu Sans on Linux. The memo contains editorial text specific to the v1.1 release.
