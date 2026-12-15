import tempfile
import unittest
from argparse import Namespace
from pathlib import Path

from extensions.budget import check
from extensions.handoff import exchange
from relayctl import run


class ExtensionTests(unittest.TestCase):
    def test_budget(self):
        policy = dict(limit=500, approval_above=50)
        for estimate, expected in [(50, "within_budget"), (51, "request_approval"), (101, "blocked")]:
            self.assertEqual(check(policy, estimate, 400)["decision"], expected)
        with self.assertRaises(ValueError):
            check(policy, -1, 0)

    def test_profile(self):
        for modules in ({}, {"unknown": {}}):
            with self.assertRaises(ValueError):
                run({"extensions": modules}, Namespace(command="budget"))

    def test_persistence(self):
        with tempfile.TemporaryDirectory() as directory:
            db = Path(directory) / "state"
            note = dict(source="a", destination="b", evidence="test", next_action="review")
            exchange(db, "p", "1", note)
            exchange(db, "p", "1", note)
            self.assertEqual(len(exchange(db, "p", "1")), 1)
            self.assertEqual(exchange(db, "other", "1"), [])
            self.assertEqual(exchange(db, "p", "2"), [])
            with self.assertRaises(ValueError):
                exchange(db, "p", "1", dict(note, approved=True))
