# BDCC Project — Group F

## Repository structure

| Location | Contents |
| --- | --- |
| [`validation/`](validation/) | Dockerfile, validator and run script |
| [`docs/q1.md`](docs/q1.md) | Source inventory, scoped keys and Q1 findings |
| [`docs/q1-report-section.md`](docs/q1-report-section.md) | Q1 section for the group report |
| [`docs/evidence/`](docs/evidence/) | Committed validation reports and join counts for both datasets |
| [`DATA_DICT.xlsx`](DATA_DICT.xlsx) and [`development_F.zip`](development_F.zip) | Data dictionary and development extract |
| [Group F data release](https://github.com/joaomendesguerra/BDCC_Project/releases/tag/group-f-data) | Full dataset archive |

Keep downloaded and extracted data in `data/` and local validation runs in `q1-output/`. Git ignores both directories.

## Q1 source validation

With Docker running, extract the development data and generate the Q1 evidence:

```bash
unzip -n development_F.zip 'development_F/*.csv'
bash validation/run_validation.sh development_F q1-output/development_F
```

Download `full_F.zip` from the [private Group F data release](https://github.com/joaomendesguerra/BDCC_Project/releases/tag/group-f-data). With an authenticated GitHub CLI and repository access, you can download it from the terminal:

```bash
mkdir -p data
gh release download group-f-data --repo joaomendesguerra/BDCC_Project --pattern full_F.zip --dir data
unzip -n data/full_F.zip 'full_F/*.csv' -d data
bash validation/run_validation.sh data/full_F q1-output/full_F
```

If you download the archive in your browser, save it as `data/full_F.zip` and run the last two commands. If the CSV files are already extracted, pass their directory directly to the validation script.

The validator mounts the input read-only and writes `validation_report.json` and `join_cardinality.csv` to the specified output directory. It uses temporary on-disk SQLite storage and keeps identifiers as text. See [Q1 findings](docs/q1.md) for the source roles, key definitions and interpretation.
