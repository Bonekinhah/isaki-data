import copy
import unittest
from datetime import datetime, timezone

from code_merge import merge_codes

NOW = datetime(
    2026, 12, 27, 12, 0,
    tzinfo=timezone.utc
)

def database():
    return [
        {
            "id": "MOCHIBASE001",
            "recompensas": "Dindim \u00d750",
            "expira_em": None
        },
        {
            "id": "MOCHIBASE002",
            "recompensas": "Recompensas a confirmar",
            "expira_em": None
        }
    ]

def row(code="MOCHIFUTURE001", **changes):
    result = {
        "code": code,
        "state": "reported",
        "verified": "2026-12-26",
        "status": {"eng": "Verified working"},
        "reward": {"eng": "Dough \u00d750"}
    }
    result.update(changes)
    return result

def payload(*rows):
    return {
        "sections": [{
            "id": "codes",
            "rows": list(rows)
        }]
    }

def merge(*rows, existing=None):
    return merge_codes(
        database() if existing is None else existing,
        payload(*rows),
        NOW
    )

class MergeTests(unittest.TestCase):

    def test_01_new_code(self):
        result = merge(row())
        self.assertEqual(len(result["codes"]), 3)
        self.assertEqual(
            result["changes"][0]["action"], "added"
        )

    def test_02_multiple_future_codes(self):
        result = merge(
            row("MOCHIFUTURE001"),
            row("MOCHIFUTURE002"),
            row("MOCHIFUTURE003")
        )
        self.assertEqual(len(result["codes"]), 5)
        self.assertEqual(len(result["changes"]), 3)

    def test_03_repeat_sync(self):
        first = merge(row())
        second = merge(
            row(), existing=first["codes"]
        )
        self.assertEqual(first["codes"], second["codes"])
        self.assertEqual(second["changes"], [])

    def test_04_unverified_code(self):
        result = merge(row(verified=None))
        self.assertEqual(len(result["codes"]), 2)
        self.assertEqual(
            result["review"][0]["reason"],
            "new_code_unverified"
        )

    def test_05_reported_is_not_verified(self):
        result = merge(row(
            status={"eng": "Reported, not yet verified"}
        ))
        self.assertEqual(len(result["changes"]), 0)

    def test_06_future_verification(self):
        result = merge(row(verified="2027-01-01"))
        self.assertEqual(len(result["changes"]), 0)

    def test_07_invalid_verification(self):
        result = merge(row(verified="invalid"))
        self.assertEqual(len(result["changes"]), 0)

    def test_08_expired_code(self):
        result = merge(row(
            until="2026-12-24T23:59:00+08:00"
        ))
        self.assertEqual(
            result["review"][0]["reason"],
            "new_code_already_expired"
        )

    def test_09_expiry_boundary(self):
        result = merge(row(until=NOW.isoformat()))
        self.assertEqual(len(result["changes"]), 0)

    def test_10_timezone_conversion(self):
        result = merge(row(
            until="2027-01-05T23:59:00+08:00"
        ))
        self.assertEqual(
            result["codes"][-1]["expira_em"],
            "2027-01-05T15:59:00+00:00"
        )

    def test_11_missing_timezone(self):
        result = merge(row(
            until="2027-01-05T23:59:00"
        ))
        self.assertEqual(len(result["changes"]), 0)
        self.assertTrue(result["review"])

    def test_12_complete_rewards(self):
        result = merge(row(
            "MOCHIBASE002",
            reward={"eng": "Quartz \u00d73"}
        ))
        self.assertEqual(
            result["codes"][1]["recompensas"],
            "Quartzo \u00d73"
        )
        self.assertEqual(
            result["changes"][0]["action"],
            "completed_rewards"
        )

    def test_13_unverified_completion(self):
        result = merge(row(
            "MOCHIBASE002",
            verified=None
        ))
        self.assertEqual(result["codes"], database())

    def test_14_reward_conflict(self):
        result = merge(row(
            "MOCHIBASE001",
            reward={"eng": "Dough \u00d799"}
        ))
        self.assertEqual(result["codes"], database())
        self.assertEqual(
            result["review"][0]["reason"],
            "reward_conflict"
        )

    def test_15_expiry_conflict(self):
        result = merge(row(
            "MOCHIBASE001",
            until="2027-01-05T15:59:00Z"
        ))
        self.assertEqual(result["codes"], database())
        self.assertEqual(
            result["review"][0]["reason"],
            "expiry_conflict"
        )

    def test_16_preserve_missing_codes(self):
        result = merge(row())
        self.assertEqual(
            result["preserved_missing"],
            ["MOCHIBASE001", "MOCHIBASE002"]
        )
        self.assertEqual(
            result["codes"][:2], database()
        )

    def test_17_duplicate_source_code(self):
        with self.assertRaises(ValueError):
            merge(row(), row())

    def test_18_duplicate_local_code(self):
        existing = database()
        existing.append(copy.deepcopy(existing[0]))

        with self.assertRaises(ValueError):
            merge(row(), existing=existing)

    def test_19_empty_source(self):
        with self.assertRaises(ValueError):
            merge()

    def test_20_invalid_source_id(self):
        with self.assertRaises(ValueError):
            merge(row("INVALID CODE!"))

    def test_21_missing_reward(self):
        result = merge(row(reward={}))
        self.assertEqual(len(result["changes"]), 0)
        self.assertTrue(result["review"])

    def test_22_invalid_quantity(self):
        result = merge(row(
            reward={"eng": "Dough \u00d7-50"}
        ))
        self.assertEqual(len(result["changes"]), 0)
        self.assertTrue(result["review"])

    def test_23_unknown_future_reward(self):
        result = merge(row(
            reward={"eng": "Future Test Item \u00d73"}
        ))
        item = result["codes"][-1]

        self.assertEqual(
            item["reward_items"][0]["quantity"], 3
        )
        self.assertEqual(
            len(item["translation_pending"]), 3
        )

    def test_24_partial_translation(self):
        result = merge(row(
            reward={
                "eng": "Lucasprout \u00d740, Green Sparkler"
            }
        ))
        item = result["codes"][-1]

        self.assertEqual(
            len(item["translation_pending"]), 2
        )
        self.assertIsNone(
            item["reward_items"][1]["quantity"]
        )

    def test_25_language_conflict(self):
        result = merge(row(reward={
            "eng": "Dough \u00d750",
            "por": "Dindim \u00d799"
        }))
        self.assertEqual(
            result["review"][0]["reason"],
            "source_language_conflict"
        )

    def test_26_language_agreement(self):
        result = merge(row(reward={
            "eng": "Dough \u00d750",
            "por": "Dindim \u00d750"
        }))
        self.assertEqual(len(result["changes"]), 1)

    def test_27_original_immutable(self):
        existing = database()
        original = copy.deepcopy(existing)

        merge(
            row("MOCHIBASE002"),
            row(),
            existing=existing
        )

        self.assertEqual(existing, original)

    def test_28_reward_order(self):
        existing = [{
            "id": "MOCHIBASE001",
            "recompensas": "Dindim \u00d750; Quartzo \u00d73",
            "expira_em": None
        }]

        result = merge(row(
            "MOCHIBASE001",
            reward={"eng": "Quartz \u00d73, Dough \u00d750"}
        ), existing=existing)

        self.assertEqual(result["review"], [])
        self.assertEqual(len(result["codes"]), 1)

    def test_29_legacy_compatibility(self):
        item = merge(row())["codes"][-1]

        self.assertIsInstance(item["id"], str)
        self.assertIsInstance(item["recompensas"], str)
        self.assertIsNone(item["expira_em"])

    def test_30_translation_not_new_code(self):
        result = merge(row("MOCHIBASE001"))

        self.assertEqual(len(result["codes"]), 2)
        self.assertFalse(any(
            change["action"] == "added"
            for change in result["changes"]
        ))

    def test_31_reward_completion_not_new_code(self):
        result = merge(row("MOCHIBASE002"))

        self.assertEqual(len(result["codes"]), 2)
        self.assertFalse(any(
            change["action"] == "added"
            for change in result["changes"]
        ))

if __name__ == "__main__":
    unittest.main(verbosity=2)
