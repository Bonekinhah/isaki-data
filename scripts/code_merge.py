import re
import copy
from datetime import date, datetime, timezone

from reward_localizer import (
    localize_rewards,
    load_dictionary,
    normalize,
)

MAX_CODES = 5000

PLACEHOLDER = "Recompensas a confirmar"

def code_id(value):
    if not isinstance(value, str):
        raise ValueError("Invalid code type")

    value = value.strip().upper()

    if not re.fullmatch(r"[A-Z0-9]{8,30}", value):
        raise ValueError("Invalid code: " + value)

    return value

def expiry(value):
    if value is None:
        return None

    if not isinstance(value, str):
        raise ValueError("Invalid expiry type")

    parsed = datetime.fromisoformat(
        value.replace("Z", "+00:00")
    )

    if parsed.tzinfo is None:
        raise ValueError("Expiry without timezone")

    return parsed.astimezone(timezone.utc).isoformat()

def signature(localized):
    return {
        (
            item["item_id"] or normalize(item["original_name"]),
            item["quantity"]
        )
        for item in localized["reward_items"]
    }

def legacy_text(value):
    return re.sub(
        r"\s*\(nome PT-BR a confirmar\)",
        "",
        value
    ).strip()

def verified_by_source(row, today):
    status = row.get("status")
    verified = row.get("verified")

    if not isinstance(status, dict):
        return False

    if status.get("eng") != "Verified working":
        return False

    if row.get("state") != "reported":
        return False

    if not isinstance(verified, str):
        return False

    try:
        parsed = date.fromisoformat(verified)
    except ValueError:
        return False

    return parsed <= today

def merge_codes(existing, payload, now=None):
    now = now or datetime.now(timezone.utc)

    if now.tzinfo is None:
        raise ValueError("Clock without timezone")

    today = now.astimezone(timezone.utc).date()

    if not isinstance(existing, list):
        raise ValueError("Invalid local database")

    if not 1 <= len(existing) <= MAX_CODES:
        raise ValueError("Invalid local database size")

    dictionary = load_dictionary()

    merged = copy.deepcopy(existing)
    known = {}

    for item in merged:
        key = code_id(item["id"])

        if key in known:
            raise ValueError("Duplicate local code")

        if not isinstance(item["recompensas"], str):
            raise ValueError("Invalid local rewards")

        if not item["recompensas"].strip():
            raise ValueError("Empty local rewards")

        expiry(item["expira_em"])
        known[key] = item

    if not isinstance(payload, dict):
        raise ValueError("Invalid source payload")

    sections = [
        section for section in payload["sections"]
        if section["id"] == "codes"
    ]

    if len(sections) != 1:
        raise ValueError("Invalid codes section")

    rows = sections[0]["rows"]

    if not isinstance(rows, list):
        raise ValueError("Invalid source rows")

    if not 1 <= len(rows) <= MAX_CODES:
        raise ValueError("Invalid source size")

    seen = set()
    review = []
    changes = []

    def flag(key, reason, row):
        review.append({
            "id": key,
            "reason": reason,
            "source_record": copy.deepcopy(row)
        })

    for row in rows:
        key = code_id(row["code"])

        if key in seen:
            raise ValueError("Duplicate source code: " + key)

        seen.add(key)

        old = known.get(key)
        verified = verified_by_source(row, today)

        try:
            end = expiry(row.get("until"))
            reward = row.get("reward")

            if not isinstance(reward, dict):
                raise ValueError("Missing reward map")

            raw = reward.get("eng")

            localized = localize_rewards(raw, dictionary)

            if reward.get("por"):
                portuguese = localize_rewards(
                    reward["por"], dictionary
                )

                if signature(portuguese) != signature(localized):
                    flag(key, "source_language_conflict", row)
                    continue

        except (ValueError, TypeError) as error:
            flag(key, "invalid_source_data: " + str(error), row)
            continue

        if old is None:
            if not verified:
                flag(key, "new_code_unverified", row)
                continue

            if end and datetime.fromisoformat(end) <= now:
                flag(key, "new_code_already_expired", row)
                continue

            new = {
                "id": key,
                "expira_em": end,
                **localized,
                "source_verified_on": row["verified"],
            }

            merged.append(new)
            known[key] = new

            changes.append({
                "id": key,
                "action": "added"
            })

            continue

        old_end = expiry(old["expira_em"])

        if old_end != end:
            flag(key, "expiry_conflict", row)
            continue

        old_raw = old.get(
            "reward_original",
            legacy_text(old["recompensas"])
        )

        missing = old["recompensas"] == PLACEHOLDER

        if missing:
            if not verified:
                flag(key, "missing_rewards_unverified", row)
                continue

        else:
            try:
                previous = localize_rewards(
                    old_raw, dictionary
                )
            except (ValueError, TypeError):
                flag(key, "invalid_local_rewards", row)
                continue

            if signature(previous) != signature(localized):
                flag(key, "reward_conflict", row)
                continue

        before = copy.deepcopy(old)

        if missing or verified:
            old.update(localized)

            if verified:
                old["source_verified_on"] = row["verified"]

        else:
            # Translate existing information without
            # trusting an unverified source to replace it.
            old.update(previous)

        if old != before:
            changes.append({
                "id": key,
                "action": (
                    "completed_rewards" if missing
                    else "localized"
                )
            })

    if len(merged) > MAX_CODES:
        raise ValueError("Merged database too large")

    return {
        "codes": merged,
        "changes": changes,
        "review": review,
        "preserved_missing": sorted(set(known) - seen)
    }
