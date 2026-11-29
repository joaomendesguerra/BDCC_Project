"""Create a clean minimal source bundle."""

import csv
import json
import sys
from pathlib import Path


def main(root):
    headers = json.loads((Path(__file__).resolve().parents[2] / "validation" / "source_headers.json").read_text())
    headers = {Path(filename).stem: columns for filename, columns in headers.items()}
    day = "2026-01-31T00:00:00Z"
    delivery = "2026-02-01T06:00:00Z"
    records = {source: [] for source in headers}

    def add(source, **fields):
        records[source].append({
            "source_row_id": f"{source}:{len(records[source]) + 1}",
            "delivery_id": source,
            **fields,
        })

    add("gateway_requests", gateway_system="GW", gateway_reference="0001", request_timestamp=day,
        terminal_system="TERM", terminal_id="0001", currency_cd="EUR", requested_amount_minor="100")
    add("reference_mappings", mapping_system="MAP", mapping_id="M1", version="1", from_system="PROC",
        from_reference="0001", gateway_system="GW", gateway_reference="0001", effective_at=day)
    fact = dict(processor_system="PROC", processor_reference="0001", event_id="E1",
                event_type="CAPTURE", effective_at=day, version="1", amount_minor="100", currency_cd="EUR")
    add("processor_events", **fact)
    add("processor_events", **fact)  # replay
    for source, rows in records.items():
        if source != "delivery_manifests" and rows:
            records["delivery_manifests"].append(dict(
                source_table=source, delivery_id=source, delivered_at=delivery,
                declared_row_count=len(rows), source_file=f"{source}.csv", logical_batch=source,
            ))
    root.mkdir(parents=True)
    for source, columns in headers.items():
        with (root / f"{source}.csv").open("w", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=columns, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(records[source])


if __name__ == "__main__":
    main(Path(sys.argv[1]))
