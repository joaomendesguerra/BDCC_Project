"""Run the existing Q1 checks and write a run record."""

import argparse
import csv
import hashlib
import json
import os
import subprocess
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path


HERE = Path(__file__).resolve().parent
QUALITY_RULES = ("invalid_", "nonpositive_", "orphan_", "blank_bank_id")
PROFILE_RULES = ("conflicting_payload_keys", "rows_without_source_manifest", "rows_with_blank_key")


def inspect_inputs(directory):
    schema = json.loads((HERE / "source_headers.json").read_text())
    hashes = {}
    problems = []
    for filename, expected in schema.items():
        path = directory / filename
        if not path.is_file():
            problems.append(f"Missing CSV: {filename}")
            continue
        with path.open("rb") as file:
            hashes[filename] = hashlib.file_digest(file, "sha256").hexdigest()
        try:
            with path.open(encoding="utf-8-sig", newline="") as file:
                header = next(csv.reader(file, strict=True), [])
            if sorted(header) != sorted(expected):
                problems.append(f"Invalid header: {filename}")
        except (csv.Error, UnicodeError):
            problems.append(f"Invalid header: {filename}")
    return hashes, problems


def summaries(output):
    profile = json.loads((output / "validation_report.json").read_text())
    violations = Counter()
    for source, result in profile.items():
        for rule in PROFILE_RULES:
            if rule in result:
                violations[f"{source}.{rule}"] = result[rule]
    with (output / "data_quality_checks.csv").open(newline="") as file:
        for row in csv.DictReader(file):
            rule = row["check"]
            if row["scope"] == "full_release" and rule.startswith(QUALITY_RULES):
                # The CAPTURE-only count is a subset of the general timestamp check.
                if rule != "invalid_effective_timestamp_capture_rows" and not rule.endswith("_events"):
                    violations[f"{row['source']}.{rule}"] = int(row["count"])
    with (output / "delivery_counts.csv").open(newline="") as file:
        for row in csv.DictReader(file):
            if row["status"] != "MATCH":
                violations[f"delivery_manifests.{row['status']}"] += 1
    violations.setdefault("delivery_manifests.COUNT_MISMATCH", 0)
    return {source: entry["rows"] for source, entry in profile.items()}, dict(sorted(violations.items()))


def git_commit():
    try:
        commit = subprocess.check_output(
            ["git", "-C", str(HERE), "rev-parse", "HEAD"],
            text=True, stderr=subprocess.DEVNULL,
        ).strip()
        if commit:
            return commit
    except (OSError, subprocess.CalledProcessError):
        pass
    return os.environ.get("GIT_COMMIT") or "unknown"


def run(args, output):
    timestamp = datetime.now(timezone.utc).isoformat()
    hashes, problems = inspect_inputs(args.input)
    record = {
        "run_name": output.name,
        "status": "INPUT_ERROR",
        "timestamp_utc": timestamp,
        "git_commit": git_commit(),
        "source_row_counts": {},
        "violation_counts": {},
        "input_sha256": hashes,
    }
    if problems:
        record["input_errors"] = problems
        for error in problems:
            print(error, file=sys.stderr)
        code = 2
    else:
        env = dict(os.environ, BDCC_INPUT=str(args.input.resolve()), BDCC_OUTPUT=str(output))
        checks = (
            ("profile.py", [env["BDCC_INPUT"], env["BDCC_OUTPUT"]]),
            ("delivery_quality.py", []),
            ("cutoff_linkage.py", [str(output / "cutoff_linkage.csv")]),
            ("data_quality.py", ["--day", "2026-01-31", "--c1", "2026-02-01T08:00:00Z", "--c2", "2026-02-02T08:00:00Z"]),
        )
        for name, argv in checks:
            print(f"Running {name}", flush=True)
            subprocess.run([sys.executable, str(HERE / name), *argv], env=env, check=True)
        record["source_row_counts"], record["violation_counts"] = summaries(output)
        code = int(any(record["violation_counts"].values()))
        record["status"] = "VIOLATIONS" if code else "OK"
    (output / "run_record.json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    print(f"{record['status']}: {output / 'run_record.json'}")
    return code


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    output = args.output.resolve()
    if output.exists() and (not output.is_dir() or any(output.iterdir())):
        print(f"Output is not an empty directory: {output}", file=sys.stderr)
        return 3
    output.mkdir(parents=True, exist_ok=True)
    lock = output / ".run.lock"
    try:
        lock.touch(exist_ok=False)
    except FileExistsError:
        print(f"Run already active: {output}", file=sys.stderr)
        return 3
    try:
        if any(path != lock for path in output.iterdir()):
            print(f"Output is not empty: {output}", file=sys.stderr)
            return 3
        try:
            return run(args, output)
        except (OSError, subprocess.CalledProcessError, ValueError) as error:
            print(f"Validation did not complete: {error}", file=sys.stderr)
            return 4
    finally:
        lock.unlink()


if __name__ == "__main__":
    sys.exit(main())
