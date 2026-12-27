import argparse
import json
import tempfile
from pathlib import Path
from urllib.request import Request, urlopen

from sync_codes import MAX_INPUT_BYTES, simulate, write_json

SOURCE = (
    "https://api.miracleparade.com/v1/datasets/"
    "redeem-codes?langs=eng,por"
)

def fetch():
    request = Request(
        SOURCE,
        headers={
            "User-Agent": "PetitCompanion-Cloud/1.0",
            "Accept": "application/json",
        },
    )

    with urlopen(request, timeout=30) as response:
        raw = response.read(MAX_INPUT_BYTES + 1)

    if len(raw) > MAX_INPUT_BYTES:
        raise ValueError("Remote response exceeds size limit")

    payload = json.loads(raw.decode("utf-8-sig"))

    if not isinstance(payload, dict):
        raise ValueError("Invalid remote dataset")

    return payload

def run(database, output):
    payload = fetch()

    with tempfile.TemporaryDirectory(
        prefix="petit_codes_"
    ) as temp:
        fixture = Path(temp) / "source.json"
        write_json(fixture, payload)

        return simulate(database, fixture, output)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--database", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    summary = run(args.database, args.output)

    print(json.dumps(
        summary,
        ensure_ascii=True,
        indent=2,
    ))

if __name__ == "__main__":
    main()
