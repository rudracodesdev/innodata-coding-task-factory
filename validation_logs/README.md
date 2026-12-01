# Validation Evidence Directory

Running:
```bash
python run_pipeline.py --repo zod --ref v3.23.8 --num-tasks 5 --validate --mutate
```
populates this directory with:
- `pipeline_validation_summary.json`: Consolidated `nop` (`0.0`), `oracle` (`1.0`), timing metrics, repair attempts, and mutation kill rates across all 5 Harbor task packages.
- `<task_id>/nop_attempt_1/`: Raw Harbor CLI artifacts, Docker build logs, and `/logs/verifier/reward.txt` (`0.0`).
- `<task_id>/oracle_attempt_1/`: Raw Harbor CLI artifacts, Docker build logs, and `/logs/verifier/reward.txt` (`1.0`).
- `<task_id>_<mutant_id>/oracle_attempt_1/`: Mutation testing proof showing `reward < 1.0` when deliberate defects are injected into `solution.patch`.
