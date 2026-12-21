"""Checks for the published v1.1 release. Raw customer data is not required."""

import sqlite3
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

from explore import ALL, KEYS, ask, select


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
