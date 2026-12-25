"""Checks for the published v1.1 release. Raw customer data is not required."""

import importlib.util
import sqlite3
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

from build import LAUNCH, clean_deliveries
from explore import ALL, KEYS, ask, break_even, select, weekly_fee_effects


class OrderCleaning(unittest.TestCase):
    """Use synthetic orders to exercise the same cleaning steps as the full build."""

    def setUp(self):
        self.stores = pd.DataFrame([{"store_id": "S1", "city": "Bengaluru"}])
        self.app = dict(order_id="A1", store_id="S1", city="Bengaluru",
                        created_at="2026-09-28 00:02:52", source_system="app",
                        status="DELIVERED", gmv=500.0, is_test=False,
                        promised_minutes=10, delivered_minutes=10)
        self.utc = dict(self.app, city="BLR", source_system="legacy_pos",
                        created_at="2026-09-27T18:32:52Z")
        self.refund = dict(self.app, order_id="A1-R", status="REFUNDED",
                           gmv=-75.0, delivered_minutes=None)

    def clean(self, *rows):
        return clean_deliveries(pd.DataFrame(rows), self.stores)

    def test_launch_and_four_am_boundaries(self):
        _, orders, _ = self.clean(
            dict(self.utc, order_id="before", created_at="2026-09-27T18:29:59Z"),
            dict(self.utc, order_id="launch", created_at="2026-09-27T18:30:00Z"),
            self.utc,
            dict(self.app, order_id="last", created_at="2026-09-28 03:59:59"),
            dict(self.app, order_id="first", created_at="2026-09-28 04:00:00"),
            dict(self.utc, order_id="same", created_at="2026-09-27T22:30:00Z"),
        )
        self.assertEqual(orders.ist.tolist(), list(pd.to_datetime([
            "2026-09-27 23:59:59", "2026-09-28 00:00:00", "2026-09-28 00:02:52",
            "2026-09-28 03:59:59", "2026-09-28 04:00:00", "2026-09-28 04:00:00",
        ])))
        self.assertEqual(orders.week.tolist(), [0, 1, 1, 1, 1, 1])
        self.assertEqual(orders.band.tolist(), ["Day", "Night", "Night", "Night", "Day", "Day"])
        night = orders.loc[(orders.date >= LAUNCH) & (orders.band == "Night")]
        self.assertEqual(night.order_id.tolist(), ["launch", "A1", "last"])

    def test_mixed_clock_duplicate_and_refund(self):
        for rows in [(self.utc, self.app, self.refund), (self.refund, self.app, self.utc)]:
            with self.subTest(first=rows[0]["source_system"]):
                ledger, orders, audit = self.clean(*rows)
                self.assertEqual(len(ledger), 3)
                self.assertEqual(audit["Raw UTC rows"], 1)
                self.assertEqual(audit["City fixes"], 1)
                self.assertEqual(audit["Duplicate IDs removed"], 1)
                self.assertEqual(audit["REFUNDED"], 1)
                self.assertEqual(orders.order_id.tolist(), ["A1"])
                self.assertEqual(orders.city.tolist(), ["Bengaluru"])
                self.assertEqual(orders.gmv.sum(), 500)
                self.assertEqual(orders.refund.sum(), 75)
                self.assertEqual((orders.gmv - orders.refund).sum(), 425)

    def test_exact_refund_duplicate_is_applied_once(self):
        _, orders, audit = self.clean(self.app, self.refund, self.refund)
        self.assertEqual(audit["Exact copies"], 1)
        self.assertEqual(audit["REFUNDED"], 1)
        self.assertEqual(orders.refund.tolist(), [75])

    def test_exclude_test_and_cancelled_orders_after_deduplication(self):
        test = dict(self.app, order_id="test", is_test=True)
        cancelled = dict(self.app, order_id="cancel", status="CANCELLED", delivered_minutes=None)
        _, orders, audit = self.clean(test, self.app, test, cancelled)
        self.assertEqual(audit["Raw test flags"], 2)
        self.assertEqual(audit["Unique tests removed"], 1)
        self.assertEqual(audit["CANCELLED"], 1)
        self.assertEqual(orders.order_id.tolist(), ["A1"])
        self.assertTrue(orders.timely.item())  # Exactly on the promised minute.

    def test_reject_conflicting_amounts(self):
        with self.assertRaisesRegex(ValueError, "Conflicting rows"):
            self.clean(self.app, dict(self.utc, gmv=600))

    def test_reject_invalid_refunds(self):
        with self.assertRaisesRegex(ValueError, "negative GMV"):
            self.clean(self.app, dict(self.refund, gmv=75))
        with self.assertRaisesRegex(ValueError, "suffix"):
            self.clean(self.app, dict(self.refund, order_id="A1-refund"))
        with self.assertRaisesRegex(ValueError, "without a delivered parent"):
            self.clean(self.app, dict(self.refund, order_id="other-R"))

    def test_reject_ambiguous_clocks(self):
        for row in [dict(self.utc, source_system="app"), dict(self.app, source_system="legacy_pos"),
                    dict(self.app, source_system="unknown"), dict(self.app, created_at=None)]:
            with self.subTest(row=row), self.assertRaises(ValueError):
                self.clean(self.app, dict(row, order_id="bad"))


class NightOwl(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.df = pd.read_csv("summary.csv", dtype={"hour": str, "week": str})
        cls.effects = pd.read_csv("experiment.csv").set_index("Measure")
        cls.night = {**ALL, "band": "Night"}

    def test_grains(self):
        d = self.df
        self.assertFalse(d.duplicated(KEYS).any())
        self.assertFalse(d.isna().any().any())
        self.assertGreaterEqual(d.Orders.min(), 10)
        self.assertTrue(set(d).isdisjoint(["order_id", "customer_id", "rider_id", "store_id"]))
        self.assertTrue(np.allclose(d.AOV * d.Orders, d.GMV, atol=.01, rtol=0))
        self.assertTrue(np.allclose(d.CM * d.Orders, d.Contribution, atol=.01, rtol=0))
        self.assertTrue(np.allclose(d.Net + d.Refunds, d.GMV, atol=.01, rtol=0))
        for col in ("Timely", "Repeat", "RefundRate"):
            self.assertTrue(d[col].between(0, 100).all())

    def test_economics(self):
        by_band = select(self.df, ALL, "band")
        night = by_band.loc["Night"]
        self.assertEqual(by_band.Orders.sum(), 173726)
        self.assertEqual(night.Orders, 29343)
        self.assertAlmostEqual(night.Contribution, -631513.43, places=2)
        self.assertAlmostEqual(night.Store * night.Orders, 16 * 56 * 2300, places=2)
        self.assertAlmostEqual(night.Repeat, 85.7159, places=4)
        self.assertAlmostEqual(by_band.loc["Day", "CM"], 97.174, places=3)
        self.assertEqual(list(select(self.df, self.night, "hour").index), [0, 1, 2, 3])
        by_city = select(self.df, self.night, "city")
        self.assertEqual(by_city.CM.idxmin(), "Hyderabad")
        self.assertAlmostEqual(by_city.Contribution.sum(), night.Contribution, places=2)

    def test_all_filters_have_detailed_cells(self):
        dims = KEYS[:-1]
        parents = self.df[self.df.hour == "All"].set_index(dims)
        hours = self.df[self.df.hour != "All"].groupby(dims).Orders.sum()
        self.assertEqual(len(parents), 5 * 3 * 9 * 3)
        self.assertTrue(hours.reindex(parents.index).eq(parents.Orders).all())

    def test_break_even_reconciles_to_observed_pilot(self):
        baseline = break_even(self.df)
        cities = baseline.drop(index="Pilot")
        self.assertTrue(cities.StoreNights.eq(224).all())
        self.assertTrue(cities.FixedCost.eq(224 * 2300).all())
        self.assertTrue(np.allclose(cities.ScenarioCM, cities.Contribution, atol=.01, rtol=0))
        self.assertTrue(np.allclose(cities.Unit * cities.Target, 2300))
        self.assertAlmostEqual(cities.loc["Bengaluru", "GrowthPct"], 3.58, places=2)
        self.assertAlmostEqual(cities.loc["Mumbai", "GrowthPct"], 19.60, places=2)
        pilot = baseline.loc["Pilot"]
        self.assertEqual(pilot.Orders, 29343)
        self.assertEqual(pilot.StoreNights, 896)
        self.assertEqual(pilot.FixedCost, 2060800)
        self.assertAlmostEqual(pilot.Observed, 32.75, places=2)
        self.assertAlmostEqual(pilot.Unit, 48.71, places=2)
        self.assertAlmostEqual(pilot.Target, 47.22, places=2)
        self.assertAlmostEqual(pilot.GrowthPct, 44.18, places=2)
        self.assertAlmostEqual(pilot.ScenarioCM, -631513.43, places=2)
        self.assertAlmostEqual(pilot.ScenarioCM, select(self.df, self.night).iloc[0].Contribution,
                               places=2)

    def test_demand_changes_orders_but_never_fixed_costs(self):
        base = break_even(self.df)
        empty = break_even(self.df, -100)
        self.assertTrue(empty.Scenario.eq(0).all())
        self.assertTrue(empty.ScenarioCM.eq(-base.FixedCost).all())
        for change in (-50, 45, 125):
            with self.subTest(change=change):
                result = break_even(self.df, change)
                self.assertTrue(result.FixedCost.equals(base.FixedCost))
                self.assertTrue(result.Target.equals(base.Target))
                self.assertTrue(np.allclose(result.Scenario, base.Observed * (1 + change / 100)))
                self.assertAlmostEqual(result.loc["Pilot", "ScenarioCM"],
                                       result.drop(index="Pilot").ScenarioCM.sum(), places=2)

    def test_city_and_pilot_thresholds(self):
        for city, growth in break_even(self.df).GrowthPct.items():
            with self.subTest(city=city):
                self.assertAlmostEqual(break_even(self.df, growth).loc[city, "ScenarioCM"], 0,
                                       places=5)
        self.assertLess(break_even(self.df, 44).loc["Pilot", "ScenarioCM"], 0)
        demo = break_even(self.df, 45)
        self.assertAlmostEqual(demo.loc["Pilot", "ScenarioCM"], 11665.53, places=2)
        self.assertEqual(set(demo.index[demo.ScenarioCM >= 0]), {"Pilot", "Bengaluru", "Mumbai"})
        self.assertTrue(break_even(self.df, 125).ScenarioCM.gt(0).all())

    def test_nonpositive_unit_contribution_cannot_cover_store(self):
        data = self.df.copy()
        for extra_loss in (0, 100):
            with self.subTest(extra_loss=extra_loss):
                data.loc[data.city == "Mumbai", "Contribution"] = -224 * 2300 - extra_loss
                row = break_even(data, 125).loc["Mumbai"]
                self.assertTrue(pd.isna(row.Target) and pd.isna(row.GrowthPct))
                self.assertLessEqual(row.ScenarioCM, -224 * 2300)

    def test_break_even_uses_only_full_pilot_nights(self):
        mask = (self.df.band.eq("Night") & self.df.city.ne("All") & self.df.week.eq("All")
                & self.df.hour.eq("All") & self.df.experiment_group.eq("All"))
        full = self.df.loc[mask]
        pd.testing.assert_frame_equal(break_even(self.df), break_even(full))
        with self.assertRaisesRegex(ValueError, "four cities"):
            break_even(self.df[self.df.experiment_group == "control"])
        with self.assertRaisesRegex(ValueError, "calendar"):
            break_even(full.assign(Store=full.Store / 2))
        for bad in [-101, float("nan"), float("inf")]:
            with self.assertRaises(ValueError):
                break_even(self.df, bad)

    def test_idle_shift_is_charged_once(self):
        sql = Path("answers.sql").read_text().split(";")
        with sqlite3.connect(":memory:") as db:
            db.executescript("""
                CREATE TABLE post(band TEXT, city TEXT, cm REAL);
                INSERT INTO post VALUES ('Night','A',10),('Night','A',20),
                                        ('Night','B',-100),('Day','A',50);
                CREATE TABLE idle(city TEXT, rent REAL);
                INSERT INTO idle VALUES ('A',2300);
            """)
            by_band = dict(db.execute(sql[5]).fetchall())
            self.assertEqual(by_band, {"Day": 50, "Night": -790})
            self.assertEqual(db.execute(sql[6]).fetchone(), ("A", -1135))

    def test_assignment_denominator(self):
        arms = select(self.df, self.night, "experiment_group")
        t = arms.loc["free_delivery", "Orders"] / 21098
        c = arms.loc["control", "Orders"] / 20902
        self.assertAlmostEqual((t/c-1)*100, 14.855, places=4)
        self.assertAlmostEqual(t-c, self.effects.loc["Night orders", "Difference"])
        self.assertLess(self.effects.loc["Night variable CM", "95% high"], 0)
        self.assertGreater(self.effects.loc["Week 8", "p"], .9)

    def test_weekly_rates_include_nonbuyers(self):
        weekly = weekly_fee_effects(self.effects)
        self.assertEqual(weekly.index.tolist(), [f"Week {i}" for i in range(1, 9)])
        for group, column, assigned in [("free_delivery", "Free", 21098),
                                        ("control", "Control", 20902)]:
            totals = select(self.df, dict(self.night, experiment_group=group), "week").Orders
            np.testing.assert_allclose(weekly[column], 100 * totals.to_numpy() / assigned)
        np.testing.assert_allclose(weekly.Difference, weekly.Free - weekly.Control, atol=1e-7)
        self.assertAlmostEqual(weekly.Difference.sum() / 100,
                               self.effects.loc["Night orders", "Difference"])

    def test_weekly_intervals_and_fading_effect(self):
        weekly = weekly_fee_effects(self.effects)
        for end in ("95% low", "95% high"):
            np.testing.assert_allclose(weekly[end], 100 * self.effects.loc[weekly.index, end])
        self.assertTrue(weekly.Difference.between(weekly["95% low"], weekly["95% high"]).all())
        first, last = weekly.loc["Week 1"], weekly.loc["Week 8"]
        self.assertAlmostEqual(first.Difference, 2.90, places=2)
        self.assertAlmostEqual(first["95% low"], 2.22, places=2)
        self.assertAlmostEqual(first["95% high"], 3.58, places=2)
        self.assertAlmostEqual(last.Difference, 0, places=2)
        self.assertLess(last["95% low"], 0)
        self.assertGreater(last["95% high"], 0)
        gap = self.effects.loc["Late minus early, weekly"]
        early, late = weekly.Difference.iloc[:4], weekly.Difference.iloc[4:]
        self.assertAlmostEqual(late.mean() - early.mean(), gap.Difference * 100)
        self.assertLess(gap["95% high"], 0)

    def test_conversion_and_margin_use_different_units(self):
        conversion = self.effects.loc["Night conversion %"]
        self.assertAlmostEqual(conversion.Difference, .35, places=2)
        self.assertLess(conversion["95% low"], 0)
        self.assertGreater(conversion["95% high"], 0)
        self.assertGreater(self.effects.loc["Night orders", "95% low"], 0)
        self.assertAlmostEqual(self.effects.loc["Night variable CM", "Difference"], -12.48,
                               places=2)

    @unittest.skipUnless(importlib.util.find_spec("streamlit"), "Requires Streamlit for UI testing")
    def test_experiment_is_independent_of_operations_filters(self):
        from streamlit.testing.v1 import AppTest

        app = AppTest.from_file(str(Path("app.py").resolve()), default_timeout=45).run()

        def study_view():
            self.assertFalse(app.exception)
            tab = next(tab for tab in app.tabs if tab.label == "Fee experiment")
            text = " ".join(item.value for item in tab.markdown)
            self.assertIn("+14.855%", text)
            self.assertIn("+0.35 pp", text)
            self.assertIn("₹12.48", text)
            self.assertIn("42,000", tab.caption[0].value)
            return text, [table.value.copy() for table in tab.dataframe]

        before, tables = study_view()
        pd.testing.assert_frame_equal(tables[0], weekly_fee_effects(self.effects).round(4))
        filters = {"City": "Mumbai", "Hour band": "Day", "Week": "5", "Assignment": "control"}
        for widget in app.selectbox:
            widget.select(filters[widget.label])
        app.run()
        self.assertEqual({widget.label: widget.value for widget in app.selectbox}, filters)
        after, filtered = study_view()
        self.assertEqual(before, after)
        for expected, actual in zip(tables, filtered, strict=True):
            pd.testing.assert_frame_equal(expected, actual)

    @unittest.skipUnless(importlib.util.find_spec("streamlit"), "Requires Streamlit for UI testing")
    def test_walkthrough_filters_and_hourly_drilldown(self):
        from streamlit.testing.v1 import AppTest

        app = AppTest.from_file(str(Path("app.py").resolve()), default_timeout=45).run()
        app.selectbox[0].select("Mumbai").run()
        app.radio[0].set_value("hour").run()
        self.assertFalse(app.exception)
        detail = app.tabs[0].dataframe[0].value
        self.assertEqual(detail.index.tolist(), ["00:00", "01:00", "02:00", "03:00"])
        self.assertEqual(detail.Orders.tolist(), [3807, 2706, 1597, 863])
        totals = " ".join(item.value for item in app.tabs[0].markdown)
        self.assertIn("8,973", totals)
        self.assertIn("−₹9.41", totals)
        for widget, value in zip(app.selectbox, ["Mumbai", "Day", "5", "control"], strict=True):
            widget.select(value)
        app.run()
        self.assertFalse(app.exception)
        self.assertEqual(app.tabs[0].dataframe[0].value.Orders.sum(), 2651)

    def test_questions(self):
        for question, expected in [
            ("Worst city by night margin", "Hyderabad"),
            ("What is night AOV in Mumbai?", "472.94"),
            ("How many night orders in week 1?", "3,946"),
            ("Night orders in week 9", "1 to 8"),
            ("Net GMV by city", "Bengaluru"),
            ("Night margin per order", "21.52"),
            ("What is the refund rate?", "2.72%"),
            ("Day orders", "144,383"),
            ("Night orders hour 5", "No matching"),
            ("GMV in Delhi", "I can look up"),
            ("Orders yesterday", "time filters"),
            ("Orders at 3pm", "time filters"),
            ("Which city had the worst night margin?", "Hyderabad"),
            ("Why did demand fall?", "see the report")
        ]:
            with self.subTest(question=question):
                self.assertIn(expected, ask(self.df, question, self.night))


if __name__ == "__main__":
    unittest.main()
