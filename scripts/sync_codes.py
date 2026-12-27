import argparse
import json
import os
import tempfile
from pathlib import Path

from code_merge import merge_codes

MAX_INPUT_BYTES = 2 * 1024 * 1024

def read_json(path):
    with Path(path).open("rb") as f:
        raw = f.read(MAX_INPUT_BYTES + 1)

    if len(raw) > MAX_INPUT_BYTES:
        raise ValueError("Input exceeds size limit")

    return json.loads(raw.decode("utf-8-sig"))

def write_json(path, value):
    path = Path(path)

    raw = (
        json.dumps(
            value,
            ensure_ascii=False,
            indent=2,
            allow_nan=False
        ) + "\n"
    ).encode("utf-8")

    if len(raw) > MAX_INPUT_BYTES:
        raise ValueError("Output exceeds size limit")

    temporary = None

    try:
        with tempfile.NamedTemporaryFile(
            dir=path.parent,
            delete=False
        ) as f:
            temporary = Path(f.name)
            f.write(raw)
            f.flush()
            os.fsync(f.fileno())

        os.replace(temporary, path)

    finally:
        if temporary and temporary.exists():
            temporary.unlink()

def simulate(database, fixture, output, now=None):
    database = Path(database).resolve()
    fixture = Path(fixture).resolve()
    output = Path(output).resolve()

    root = Path(__file__).resolve().parent.parent

    if output == root or root in output.parents:
        raise ValueError(
            "Simulation output must be outside repository"
        )

    if output.exists():
        raise ValueError("Output directory already exists")

    existing = read_json(database)
    payload = read_json(fixture)

    result = merge_codes(existing, payload, now)

    summary = {
        "original_count": len(existing),
        "proposed_count": len(result["codes"]),
        "new_ids": [
            item["id"]
            for item in result["changes"]
            if item["action"] == "added"
        ],
        "changes": result["changes"],
        "review": result["review"],
        "preserved_missing": result["preserved_missing"],
        "mode": "simulation",
        "published": False
    }

    output.mkdir(parents=True, exist_ok=False)

    write_json(
        output / "proposed_codes.json",
        result["codes"]
    )

    write_json(
        output / "sync_report.json",
        summary
    )

    return summary

def main():
    parser = argparse.ArgumentParser()

    parser.add_argument("--database", required=True)
    parser.add_argument("--fixture", required=True)
    parser.add_argument("--output", required=True)

    args = parser.parse_args()

    summary = simulate(
        args.database,
        args.fixture,
        args.output
    )

    print(json.dumps(
        summary,
        ensure_ascii=True,
        indent=2
    ))

if __name__ == "__main__":
    main()
