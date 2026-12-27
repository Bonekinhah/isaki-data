import json
import re
import unicodedata
from pathlib import Path

DICTIONARY = Path(__file__).with_name("reward_dictionary.json")

LANGUAGES = ("pt", "en", "es")

PENDING = {
    "pt": "Recompensa a confirmar",
    "en": "Reward to be confirmed",
    "es": "Recompensa por confirmar",
}

def normalize(value):
    return " ".join(
        unicodedata.normalize("NFKC", value)
        .casefold().split()
    )

def load_dictionary(path=DICTIONARY):
    data = json.loads(
        Path(path).read_text(encoding="utf-8")
    )

    if data.get("version") != 1:
        raise ValueError("Invalid dictionary version")

    if data.get("required_languages") != list(LANGUAGES):
        raise ValueError("Invalid required languages")

    items = data.get("items")

    if not isinstance(items, dict) or not items:
        raise ValueError("Invalid dictionary items")

    index = {}

    for item_id, item in items.items():
        names = item["names"]
        aliases = item["aliases"]

        if not isinstance(names, dict):
            raise ValueError("Invalid names")

        if not isinstance(aliases, list):
            raise ValueError("Invalid aliases")

        if not names.get("en"):
            raise ValueError("Missing English name")

        for value in [*names.values(), *aliases]:
            if value is None:
                continue

            if not isinstance(value, str) or not value.strip():
                raise ValueError("Invalid item name")

            key = normalize(value)

            if key in index and index[key] != item_id:
                raise ValueError("Conflicting alias: " + value)

            index[key] = item_id

    return items, index

def localize_rewards(raw, dictionary=None):
    if not isinstance(raw, str) or not raw.strip():
        raise ValueError("Empty reward text")

    if len(raw) > 10000:
        raise ValueError("Reward text too large")

    items, index = (
        dictionary if dictionary is not None
        else load_dictionary()
    )

    parts = re.split(r"[,;\n]", raw)

    if any(not part.strip() for part in parts):
        raise ValueError("Empty reward entry")

    records = []
    rendered = {lang: [] for lang in LANGUAGES}
    pending = []
    seen = set()

    for part in parts:
        original = part.strip()

        match = re.fullmatch(
            r"(.+?)\s*(?:\u00d7|\s[xX])\s*([0-9]+)",
            original
        )

        if match:
            name = match.group(1).strip()
            quantity = int(match.group(2))

            if not name or not 1 <= quantity <= 1000000000:
                raise ValueError("Invalid reward quantity")
        else:
            name = original
            quantity = None

            if "\u00d7" in name or re.search(
                r"\s[xX]\s*[-+0-9]", name
            ):
                raise ValueError("Malformed reward quantity")

        item_id = index.get(normalize(name))
        identity = item_id or normalize(name)

        if identity in seen:
            raise ValueError("Duplicate reward")

        seen.add(identity)

        names = (
            dict(items[item_id]["names"])
            if item_id else
            {"pt": None, "en": None, "es": None}
        )

        records.append({
            "item_id": item_id,
            "original_name": name,
            "quantity": quantity,
            "names": names,
        })

        for lang in LANGUAGES:
            label = names.get(lang)

            if not label:
                label = PENDING[lang]

                pending.append({
                    "item_id": item_id,
                    "original_name": name,
                    "language": lang,
                })

            suffix = (
                " \u00d7" + str(quantity)
                if quantity is not None else ""
            )

            rendered[lang].append(label + suffix)

    return {
        "recompensas": "; ".join(rendered["pt"]),
        "recompensas_i18n": {
            lang: "; ".join(rendered[lang])
            for lang in LANGUAGES
        },
        "reward_items": records,
        "translation_pending": pending,
        "reward_original": raw,
    }
