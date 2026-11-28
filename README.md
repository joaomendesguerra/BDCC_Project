# BDCC Project — Group F

## Q1 source validation

With Docker running, extract the development data and generate the Q1 evidence:

```bash
unzip -n development_F.zip 'development_F/*.csv'
bash validation/run_validation.sh development_F q1-output/development_F
```

For the full release, pass the local directory containing the nine CSV files:

```bash
bash validation/run_validation.sh "/path/to/full_F" q1-output/full_F
```

The validator mounts the input read-only and writes `validation_report.json` and `join_cardinality.csv` to the specified output directory. It uses temporary on-disk SQLite storage and keeps identifiers as text. See [Q1 findings](docs/q1.md) for the source roles, key definitions and interpretation.
