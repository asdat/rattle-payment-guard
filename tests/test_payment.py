from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import tempfile
import unittest
from guard import handle, init, MAX


class Payments(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.db = Path(work.name) / "ledger.db"
        self.policy = json.loads(Path("demo.json").read_text())
        init(self.db, self.policy)

    def votes(self, n):
        for who in [101, 102]:
            handle(self.db, "vote", n, who)

    def test_limit_and_race(self):
        self.votes(1)
        self.assertEqual(handle(self.db, "decide", 1)["debit"], 0)
        handle(self.db, "vote", 1, 103)
        with ThreadPoolExecutor(12) as pool:
            outcomes = list(pool.map(lambda _: handle(self.db, "decide", 1), range(12)))
        self.assertEqual(sum(r["debit"] for r in outcomes), 10000)
        self.assertEqual(handle(self.db, "status")["remaining"], 10000)
        self.assertEqual(handle(self.db, "decide", 1)["event"], "deny")

    def test_flag_and_payee(self):
        self.votes(2)
        handle(self.db, "vote", 1, 103)
        self.assertEqual(handle(self.db, "decide", 2)["event"], "deny")
        handle(self.db, "vote", 2, 103)
        self.assertEqual(handle(self.db, "decide", 2)["event"], "allow")
        self.votes(3)
        handle(self.db, "vote", 3, 103)
        self.assertEqual(handle(self.db, "decide", 3)["event"], "deny")

    def test_votes(self):
        handle(self.db, "vote", 1, 101)
        for actor in [101, 99, True]:
            self.assertRaises(ValueError, handle, self.db, "vote", 1, actor)
        self.assertEqual(handle(self.db, "decide", 1)["debit"], 0)
        self.policy["approvers"]["second"] = 101
        self.assertRaises(ValueError, init, self.db.with_suffix(".bad"), self.policy)

    def test_ordinary_stale(self):
        self.votes(1)
        self.votes(4)
        self.assertEqual(handle(self.db, "decide", 4)["debit"], 9800)
        self.assertEqual(handle(self.db, "decide", 1)["debit"], 0)
        self.assertRaises(ValueError, handle, self.db, "vote", 1, 103)

    def test_boundaries(self):
        for k in ("balance", "allowance", "threshold", "ceiling"):
            self.policy[k] = MAX
        self.policy["requests"] = [
            dict(ticket=MAX, beneficiary=71, amount=MAX, flagged=0)
        ]
        self.db = self.db.with_suffix(".max")
        init(self.db, self.policy)
        self.votes(MAX)
        handle(self.db, "vote", MAX, 103)
        self.assertEqual(handle(self.db, "decide", MAX)["debit"], MAX)
        self.assertEqual(handle(self.db, "status")["balance"], 0)
