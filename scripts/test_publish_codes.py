import copy
import unittest
from datetime import datetime, timezone

from publish_codes import validate, MAX_NEW_CODES


NOW = datetime(2026, 12, 27, tzinfo=timezone.utc)


def code(identifier):
    return {
        "id": identifier,
        "recompensas": "Dindim",
        "expira_em": None,
        "recompensas_i18n": {
            "pt": "Dindim",
            "en": "Dough",
            "es": "Monedas",
        },
    }


def report(old, new):
    a = {e["id"]: e for e in old}
    b = {e["id"]: e for e in new}

    return {
        "mode": "simulation",
        "published": False,
        "original_count": len(old),
        "proposed_count": len(new),
        "new_ids": sorted(set(b) - set(a)),
        "changes": [
            {"id": key, "action": "added" if key not in a else "localized"}
            for key in b
            if a.get(key) != b[key]
        ],
    }


class PublishTests(unittest.TestCase):
    def setUp(self):
        self.old = [code("BASE00001")]
        self.new = self.old + [code("GIFT00001")]

    def check(self, old, new, summary=None):
        return validate(
            old, new,
            report(old, new) if summary is None else summary,
            NOW,
        )

    def test_valid_publication(self):
        result = self.check(self.old, self.new)
        self.assertEqual(result["new_ids"], ["GIFT00001"])

    def test_no_changes(self):
        result = self.check(self.old, self.old)
        self.assertEqual(result["changed_count"], 0)

    def test_legacy_unchanged(self):
        legacy = copy.deepcopy(self.old)
        del legacy[0]["recompensas_i18n"]
        self.check(legacy, legacy + [code("GIFT00001")])

    def test_existing_code_deleted(self):
        with self.assertRaises(ValueError):
            self.check(self.old, [code("GIFT00001")])

    def test_duplicate_code(self):
        with self.assertRaises(ValueError):
            self.check(self.old, self.new + [self.new[-1]])

    def test_missing_translation(self):
        data = copy.deepcopy(self.new)
        del data[-1]["recompensas_i18n"]["es"]
        with self.assertRaises(ValueError):
            self.check(self.old, data)

    def test_empty_translation(self):
        data = copy.deepcopy(self.new)
        data[-1]["recompensas_i18n"]["pt"] = " "
        with self.assertRaises(ValueError):
            self.check(self.old, data)

    def test_expired_new_code(self):
        data = copy.deepcopy(self.new)
        data[-1]["expira_em"] = NOW.isoformat()
        with self.assertRaises(ValueError):
            self.check(self.old, data)

    def test_invalid_expiry(self):
        data = copy.deepcopy(self.new)
        data[-1]["expira_em"] = "invalid"
        with self.assertRaises(ValueError):
            self.check(self.old, data)

    def test_new_ids_mismatch(self):
        summary = report(self.old, self.new)
        summary["new_ids"] = []
        with self.assertRaises(ValueError):
            self.check(self.old, self.new, summary)

    def test_unreported_change(self):
        summary = report(self.old, self.new)
        summary["changes"] = []
        with self.assertRaises(ValueError):
            self.check(self.old, self.new, summary)

    def test_unexpected_count(self):
        data = self.old + [
            code(f"GIFT{i:05d}")
            for i in range(MAX_NEW_CODES + 1)
        ]
        with self.assertRaises(ValueError):
            self.check(self.old, data)

    def test_invalid_publication_state(self):
        summary = report(self.old, self.new)
        summary["published"] = True
        with self.assertRaises(ValueError):
            self.check(self.old, self.new, summary)


if __name__ == "__main__":
    unittest.main()
