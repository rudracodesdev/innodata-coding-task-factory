# Technical Report: Automated Coding Task Factory

## 1. Starter Repository Selection (`colinhacks/zod`)
We selected **`colinhacks/zod`** (TypeScript + `pnpm` + `vitest`) pinned at release tag **`v3.23.8`** (full 40-character SHA recorded in every `task.toml` under `base_commit`) for three engineering reasons:
1. **Zero Native Runtime Dependencies**: Builds and executes cleanly inside `node:20-bookworm-slim` without external databases, OS daemons, or network calls.
2. **Sub-Second Vitest Execution**: Running targeted regression suites alongside new feature tests takes < 2 seconds per container pass, enabling full `nop`, `oracle`, and mutation verification across all 5 tasks within minutes.
3. **Composable Schema Architecture**: `ZodString`, `ZodNumber`, `ZodArray`, `ZodObject`, and `z.coerce` expose clean, self-contained extension seams for realistic feature additions.

## 2. Meaningful Task Variation Strategy (5-Axis Orthogonality)
To prevent superficial prompt rewording or parameter renaming, `TaskPlanner` enforces strict **5-axis behavioral orthogonality** across distinct Zod primitives:

| Task ID | Target Primitive | Orthogonality Axis | New Public API & Behavioral Contract |
| :--- | :--- | :--- | :--- |
| `zod_task_01` | `ZodString` | Validation Constraint | `.minEntropy(bits, message?)` — Shannon entropy calculation over Unicode code points (`Array.from`) with `ZodIssueCode.custom` reporting. |
| `zod_task_02` | `ZodNumber` | Value Normalization | `.clamp(min, max)` — Synchronous bound validation (`min <= max`) plus deterministic clamping and `-0` normalization during parsing. |
| `zod_task_03` | `ZodArray` | Collection Uniqueness | `.uniqueBy(selector, message?)` — Selector-based uniqueness check over transformed outputs with per-duplicate index error paths (`path: [i]`). |
| `zod_task_04` | `ZodObject` | Output Redaction | `.mask(maskMap, replacement?)` — Post-validation non-destructive redaction of sensitive keys without mutating inputs or injecting omitted optional keys. |
| `zod_task_05` | `z.coerce` | Coercion Pipeline | `z.coerce.durationMs(params?)` — Domain DSL parser converting single/compound duration strings (`"1h 30m"`, `"2.5s"`) and finite numbers into `ZodNumber` milliseconds. |

## 3. Harbor `0.25.x` Packaging & Exact Reward Evaluation
Every emitted folder in `generated_tasks/` contains the five required Harbor `0.25.x` artifacts:
- `instruction.md`: Self-contained specification (the sole file exposed to evaluated agents).
- `solution/solution.patch` & `solution/solve.sh`: Clean unified diff applied at `/app` followed by `pnpm build`.
- `tests/fail_to_pass.json`, `tests/pass_to_pass.json`, `tests/test.sh`, and `tests/evaluate_results.py`: Executes upstream regression suites alongside the new Vitest feature suite, parses `/tmp/vitest-report.json`, and enforces the exact competition reward formula (`0.0` if any regression test fails; otherwise `passed_f2p / total_f2p`) written to `/logs/verifier/reward.txt`.
- `environment/Dockerfile`: Reproducible image pinned to `base_commit` with `origin` removed so future upstream commits cannot leak into the container.
- `task.toml`: Complete metadata including `base_commit`, MIT license, and resource limits.

## 4. Closed-Loop Repair & Mutation Testing
- **Harbor Validation Gate (`src/harbor_runner.py`)**: Automatically runs both `nop` (`reward == 0.0`) and `oracle` (`reward == 1.0`) passes via `harbor run`. In LLM mode, any patch application error or test failure is fed back into `TaskSynthesizer` for automated repair.
- **Mutation Testing (`src/mutation_tester.py`)**: Injects targeted code mutations into `solution.patch` (inverting `<` to `>=`, corrupting clamp bounds, inverting `Set.has`, leaking unmasked strings, and altering duration multipliers) and verifies that the Harbor `oracle` reward drops strictly below `1.0`.

## 5. Declared Models & Tooling
- **Orchestration & Verification**: Python 3.10+, Harbor CLI (`harbor==0.25.*`), Docker Engine, Git CLI.
- **Target Runtime**: Node.js 20, `pnpm`, TypeScript, Vitest (`colinhacks/zod`).
- **AI Models**: Google Gemini (`gemini-2.5-pro` via `google-genai` SDK with structured JSON outputs) for dynamic blueprint planning, patch/test synthesis, and closed-loop Harbor error repair.

## 6. Failure Cases & Documented Fixes
- **Windows CRLF Line-Ending Mismatch in Docker Verifiers**: Generating `solve.sh` and `test.sh` on a Windows host initially wrote `\r\n` line endings, causing `/usr/bin/env: bash\r` errors inside `node:20-bookworm-slim`. Fixed by enforcing `newline="\n"` across all emitted Harbor task files.
- **UTF-16 Surrogate Pair Splitting in `minEntropy`**: Standard `.length` indexing split multi-byte emojis into surrogate halves, inflating character counts and skewing Shannon entropy. Fixed by counting Unicode code points via `Array.from(value)`.
- **Negative Zero (`-0`) Preservation in `clamp(0, 10)`**: JavaScript treats `-0 < 0` as `false`, allowing `-0` to bypass lower-bound clamping. Fixed with an explicit `Object.is(clamped, -0)` normalization check.
