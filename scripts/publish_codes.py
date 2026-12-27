import argparse
import re
import json
from datetime import datetime, timezone
from pathlib import Path

from sync_codes import read_json, write_json

ROOT = Path(__file__).resolve().parent.parent
LANGUAGES = ('pt', 'en', 'es')
MAX_NEW_CODES = 50


def index_codes(records):
    if not isinstance(records, list) or not 1 <= len(records) <= 5000:
        raise ValueError("Invalid database size")

    result = {}

    for record in records:
        if not isinstance(record, dict):
            raise ValueError("Invalid record")

        code = record.get("id")

        if not isinstance(code, str) or not re.fullmatch(
            r"[A-Z0-9]{8,30}", code
        ):
            raise ValueError("Invalid code ID")

        if code in result:
            raise ValueError("Duplicate code: " + code)

        reward = record.get("recompensas")

        if not isinstance(reward, str) or not reward.strip():
            raise ValueError("Invalid reward: " + code)

        expiry = record.get("expira_em")

        if expiry is not None:
            if not isinstance(expiry, str):
                raise ValueError("Invalid expiry: " + code)

            date = datetime.fromisoformat(
                expiry.replace("Z", "+00:00")
            )

            if date.utcoffset() is None:
                raise ValueError("Missing expiry timezone: " + code)

        result[code] = record

    return result


def validate(existing, proposed, report, now=None):
    now = now or datetime.now(timezone.utc)

    old = index_codes(existing)
    new = index_codes(proposed)

    deleted = set(old) - set(new)

    if deleted:
        raise ValueError(
            "Existing codes would be deleted: " +
            ", ".join(sorted(deleted))
        )

    added = set(new) - set(old)

    if len(added) > MAX_NEW_CODES:
        raise ValueError("Unexpected number of new codes")

    changed = {
        code for code, record in new.items()
        if old.get(code) != record
    }

    if report.get("mode") != "simulation":
        raise ValueError("Invalid report mode")

    if report.get("published") is not False:
        raise ValueError("Invalid publication state")

    if report.get("original_count") != len(old):
        raise ValueError("Original count mismatch")

    if report.get("proposed_count") != len(new):
        raise ValueError("Proposed count mismatch")

    reported_new = report.get("new_ids", [])

    if len(reported_new) != len(added) or set(reported_new) != added:
        raise ValueError("New code mismatch")

    reported_changes = {
        item["id"] for item in report.get("changes", [])
    }

    if reported_changes != changed:
        raise ValueError("Changed record mismatch")

    for code in changed:
        localized = new[code].get("recompensas_i18n")

        if not isinstance(localized, dict):
            raise ValueError("Missing translations: " + code)

        for language in LANGUAGES:
            value = localized.get(language)

            if not isinstance(value, str) or not value.strip():
                raise ValueError(
                    "Missing language: " + code + "/" + language
                )

        # A new code may expire between fetching and publishing.
        expiry = new[code].get("expira_em")

        if code in added and expiry is not None:
            end = datetime.fromisoformat(
                expiry.replace("Z", "+00:00")
            )

            if end <= now:
                raise ValueError("New code expired: " + code)

    return {
        "original_count": len(old),
        "proposed_count": len(new),
        "new_ids": sorted(added),
        "changed_count": len(changed),
        "deleted_count": 0,
        "validation": "passed",
    }


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument("--database", required=True)
    parser.add_argument("--proposal", required=True)
    parser.add_argument("--report", required=True)
    parser.add_argument("--apply", action="store_true")

    args = parser.parse_args()

    database = Path(args.database).resolve()

    existing = read_json(database)
    proposed = read_json(args.proposal)
    report = read_json(args.report)

    summary = validate(existing, proposed, report)

    summary["applied"] = False

    if args.apply:
        if database != (ROOT / "codes.json").resolve():
            raise ValueError("Unauthorized publication path")

        if summary["changed_count"] > 0:
            write_json(database, proposed)
            summary["applied"] = True

    print(json.dumps(summary, indent=2, ensure_ascii=True))


if __name__ == "__main__":
    main()
