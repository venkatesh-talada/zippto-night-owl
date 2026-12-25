# Zippto Night Owl | Four days of improvements

**Target** — meaningful work pushed to `main` on five distinct dates, 21–25 December 2026, in India. The submission deadline is Sunday 27 December at 11:59 PM IST. Aim to submit on Saturday 26 December, after reviewing the five dates and testing the public links.

**Starting point** — all work on 21 December counts as one date. The next four sessions are proposals. Complete and verify each change before committing it on the day you do it.

[Repository](https://github.com/venkatesh-talada/zippto-night-owl) · [Commit history](https://github.com/venkatesh-talada/zippto-night-owl/commits/main/) · [Dashboard](https://venkatesh-talada.github.io/zippto-night-owl/) · [Full report](https://venkatesh-talada.github.io/zippto-night-owl/output/pdf/Zippto-Night-Owl-report.pdf)

## Tuesday 22 December | Day 2 | Clean the data correctly at midnight

**Time budget** — 60 minutes. Work in `build.py` and `test_project.py`.

- [x] Extract the time conversion and day/night classification into small functions used by the actual pipeline.
- [x] Test the UTC launch crossing. A timestamp of 27 September at 18:32:52 UTC should become 28 September at 00:02:52 IST and qualify as a launch-night order.
- [x] Test 03:59:59 IST as night and 04:00:00 as day. Confirm a local timestamp stays unchanged.
- [x] Add a synthetic duplicate pair in UTC and IST plus one negative refund. Confirm one delivery, one refund and no duplicate money.
- [x] Run the analysis and confirm 316,981 deliveries overall, 173,726 since launch and 29,343 at night. Keep source data and staging files local.

**Commit** — `Test IST launch boundaries, duplicate orders and refund matching`

**Practice** — Explain why an evening UTC timestamp can count as a night order on the following day.

## Wednesday 23 December | Day 3 | Show what it takes to break even

**Time budget** — 75 minutes. Work in `app.py`, `explore.py` and `test_project.py`.

- [x] Add a city comparison for overnight break-even. Use all eight weeks and both pricing groups, labelled clearly. Keep the control separate from the Operations filters to avoid attributing an entire store shift to a single pricing group.
- [x] Calculate observed orders per store-night, contribution before store cost and the number of orders required to cover ₹2,300. Use 224 store-nights per city and 896 across the pilot.
- [x] Show a demand-change slider with a 0% default. Hold pricing, order mix, store coverage and unit costs fixed. Explain that this is a scenario and capacity may limit it.
- [x] Verify the default gives 32.75 deliveries per store-night approximately, ₹48.71 contribution before store cost, 47.22 orders to break even and −₹631,513 total contribution. If unit contribution is zero or negative, explain why no volume can cover the cost.

**Commit** — `Add city break-even scenarios and validate overnight costs`

**Practice** — Explain why a store can lose money overnight even when an extra delivery helps cover costs.

## Thursday 24 December | Day 4 | Make the experiment easier to defend

**Time budget** — 60 minutes. Work in `app.py`, `test_project.py` and the existing `experiment.csv` input.

- [x] Add an eight-week chart of free minus control orders per 100 assigned users, with the 95% interval and a zero reference line. Use the existing Difference, 95% low and 95% high columns multiplied by 100.
- [x] Show the distinction between orders per assigned user and conversion. Keep all 42,000 users in the experiment and label the weekly intervals as exploratory.
- [x] Check that week 1 is about +2.90 extra orders per 100 and week 8 is near zero with an interval spanning zero. Test that the Operations filters do not alter the experiment results.
- [x] Keep the existing 14.855% overall lift and ₹12.48 reduction in night contribution per assigned user before store costs. Distinguish the randomized fee decision from the untested decision to close stores.

**Commit** — `Show weekly fee effects with 95% confidence intervals`

**Practice** — Explain how free delivery can generate more orders and still reduce contribution.

## Friday 25 December | Day 5 | Verify the submission from end to end

**Time budget** — 60–90 minutes. Add `verify_submission.py` and document it in `README.md`.

- [x] Build an [offline check](../verify_submission.py) that reads the report with pypdf, matches all 12 answers to `Tables.md`, confirms the SQL appendix matches `answers.sql` after whitespace normalization, and checks that page 1 matches the one-page CFO memo. Document the optional pypdf dependency.
- [x] [Test the checker](../test_submission.py) against temporary changes to results, SQL and the memo. The published report stays unchanged.
- [x] Update the README walkthrough for the two new visuals. A full rebuild reproduced the published answer table and both aggregate CSV files.
- [x] Add a dashboard test covering all four filters and the hourly breakdown. Prepare [timed speaking notes and practice questions](Presentation.md).

### After deployment

- [x] Open the [deployed version](https://github.com/venkatesh-talada/zippto-night-owl/actions/runs/51740820061) in Chrome Incognito. The public repository, dashboard and eight-page report opened without login. Mumbai showed 8,973 night orders at −₹9.41 per order.
- [x] Check the live dashboard. The hourly CSV contained 3,807, 2,706, 1,597 and 863 orders. Mumbai, Day, Week 5 and Control together returned 2,651 deliveries. “AOV by city” matched Mumbai’s ₹578.04. The +45% scenario returned ₹11,666 and Reset restored −₹631,513. The fee experiment still used all 42,000 users.
- [x] Verify that the published PDFs match the local files and that the public commit history covers 21–25 December 2026.
- [ ] Rehearse the two-minute pitch and describe your own work and AI assistance accurately.

**Suggested commit** — `Verify report answers and SQL and document the dashboard walkthrough`

## Daily publishing routine

1. Work from `zippto-night-owl`. Check the current branch, the destination and your author identity. Before publishing, confirm that the signed-in GitHub account is **venkatesh-talada**.
2. Run `python -m unittest -v`. If you changed the analysis, run `python build.py` and `python aggregate.py` first. For dashboard edits, also run `streamlit run app.py` and try the changed feature.
3. Review `git status --short` and `git diff`. Stage only the intended source, tests and public outputs. Review `git diff --cached --stat` and `git diff --cached --check`. Never stage original order data or `metrics.csv.gz`.
4. Commit the work you completed and push to `main` the same day. Aim for early evening IST to leave time for deployment checks. Verify the new commit in the public history.

To check the distinct author dates on your local copy of the remote branch, run this in PowerShell from the project folder.

```powershell
git fetch origin
git log origin/main --format="%as" | Sort-Object -Unique
```

## Saturday 26 December | Buffer and submission

If you missed a session, finish a meaningful outstanding change and push it on this date. Check the organizers' wording if they require specific days. Keep the actual commit dates. Once the links and personal declaration are accurate, submit ahead of the Sunday deadline. The links lock on submission.
