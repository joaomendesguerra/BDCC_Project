#!/usr/bin/env bash
set -euo pipefail
input="$(cd "${1:?Usage: run_validation.sh INPUT_DIRECTORY OUTPUT_DIRECTORY}" && pwd)"
mkdir -p "${2:?Supply an output directory}"
output="$(cd "$2" && pwd)"
docker build --tag bdcc-q1-validator "$(dirname "$0")"
docker run --rm --user "$(id -u):$(id -g)" \
    --mount "type=bind,source=$input,target=/input,readonly" \
    --mount "type=bind,source=$output,target=/output" bdcc-q1-validator
