"""Input and output paths shared by the standalone and combined checks."""

import os
from pathlib import Path


INPUT = Path(os.environ.get("BDCC_INPUT", "/input"))
OUTPUT = Path(os.environ.get("BDCC_OUTPUT", "/output"))


def csv_relation(source):
    path = str(INPUT / f"{source}.csv").replace("'", "''")
    return f"read_csv('{path}', all_varchar=true)"


def sql_path(path):
    return "'" + str(path).replace("'", "''") + "'"
