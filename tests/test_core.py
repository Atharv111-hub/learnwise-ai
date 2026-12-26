import unittest, joblib, pandas as pd
from src.recommendation import rank
from src.roadmap import schedule, plans
from src.database import connect, marked, update


class Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = pd.read_csv("data/processed/catalog.csv")
        cls.model = joblib.load("models/content.joblib")

    def test_alignment(self):
        self.assertEqual(len(self.d), self.model[1].shape[0])
        self.assertTrue(self.d.id.is_unique)
        self.assertTrue(self.d.rating.dropna().between(1, 5).all())

    def test_filters(self):
        a = rank(self.d, self.model, "Web Development", budget=0, limit=10, strict=True)
        self.assertTrue(len(a) > 0 and a.price.eq(0).all() and a.hours.le(10).all())
        self.assertTrue(rank(self.d, self.model, budget=0, cert=True).empty)
        with self.assertRaises(ValueError):
            rank(self.d, self.model, budget=-1)

    def test_cold(self):
        a = rank(self.d, self.model)
        self.assertTrue(a.popularity.is_monotonic_decreasing)

    def test_capacity(self):
        row = self.d.query("hours>0 and hours<=10").iloc[0]
        for n in plans.values():
            b = schedule(row, n, 5, "Python", "Build", "")
            self.assertAlmostEqual(b.lesson_hours.sum(), row.hours, places=2)
            self.assertTrue((b.lesson_hours + b.practice_hours).le(5).all())
            self.assertTrue(b.milestone.iloc[-1])
        with self.assertRaises(ValueError):
            schedule(row, 1, 0.1, "", "", "")

    def test_private(self):
        a, b = connect(), connect()
        update(a, "fav", 1, True)
        self.assertEqual(marked(a, "fav"), {"1"})
        self.assertFalse(marked(b, "fav"))
        update(a, "fav", 1, False)
        self.assertFalse(marked(a, "fav"))
