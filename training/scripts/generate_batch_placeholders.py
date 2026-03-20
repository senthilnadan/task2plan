#!/usr/bin/env python3
import argparse
import json
from pathlib import Path
from typing import Any

import httpx


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate draft expected_abstract_dstt values for a training batch."
    )
    parser.add_argument(
        "--input",
        required=True,
        help="Path to the input JSONL batch file.",
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Path to the output JSONL file containing draft expected_abstract_dstt values.",
    )
    parser.add_argument(
        "--api-url",
        default="http://127.0.0.1:8000/task2plan",
        help="task2plan API endpoint URL.",
    )
    parser.add_argument(
        "--prompt-file",
        default="training/prompts/bootstrap_expected_abstract_dstt.md",
        help="Reference prompt file used for this draft-generation process.",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Allow overwriting the output file if it already exists.",
    )
    return parser.parse_args()


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    with path.open() as handle:
        for line_number, line in enumerate(handle, start=1):
            stripped = line.strip()
            if not stripped:
                continue
            try:
                records.append(json.loads(stripped))
            except json.JSONDecodeError as exc:
                raise ValueError(f"Invalid JSONL at line {line_number} in {path}: {exc}") from exc
    return records


def generate_draft(
    client: httpx.Client,
    api_url: str,
    record: dict[str, Any],
) -> dict[str, Any]:
    payload = {
        "task": record["task"],
        "context": record.get("context"),
        "constraints": record.get("constraints", {}),
    }
    response = client.post(api_url, json=payload)
    response.raise_for_status()
    body = response.json()

    output_record = dict(record)
    output_record["expected_abstract_dstt"] = body["abstract_dstt"]
    output_record["notes"] = (
        f"{record.get('notes', '').strip()} Draft generated via task2plan API."
    ).strip()
    return output_record


def main() -> int:
    args = parse_args()
    input_path = Path(args.input)
    output_path = Path(args.output)
    prompt_path = Path(args.prompt_file)

    if not input_path.exists():
        raise FileNotFoundError(f"Input batch not found: {input_path}")
    if not prompt_path.exists():
        raise FileNotFoundError(f"Prompt file not found: {prompt_path}")
    if output_path.exists() and not args.overwrite:
        raise FileExistsError(f"Output file already exists: {output_path}")

    records = load_jsonl(input_path)
    with httpx.Client(timeout=60.0) as client:
        drafted_records = [generate_draft(client, args.api_url, record) for record in records]

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w") as handle:
        for record in drafted_records:
            handle.write(json.dumps(record, ensure_ascii=True) + "\n")

    print(f"Wrote {len(drafted_records)} draft records to {output_path}")
    print(f"Prompt reference: {prompt_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
