#!/usr/bin/env bash
set -euo pipefail
cd /app

mkdir -p "$(dirname "src/__tests__/array_unique_by.test.ts")"
cp "/tests/array_unique_by.test.ts" "src/__tests__/array_unique_by.test.ts"

P2P_SUITES=$(python3 -c 'import json; print(" ".join(json.load(open("/tests/pass_to_pass.json"))["suites"]))')
set +e
pnpm vitest run $P2P_SUITES "src/__tests__/array_unique_by.test.ts" --reporter=json --outputFile=/tmp/vitest-report.json
set -e

python3 /tests/evaluate_results.py
