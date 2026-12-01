from __future__ import annotations

import shutil
import tempfile
from pathlib import Path
from typing import List, Tuple

from .harbor_runner import HarborValidator
from .models import MutationResult


MUTATION_OPERATORS: List[Tuple[str, str, str]] = [
    ("invert_lt_to_gte", " < check.bits", " >= check.bits"),
    ("corrupt_clamp_bound", "clamped = check.min;", "clamped = check.max + 999;"),
    ("invert_seen_has", "if (seen.has(key))", "if (!seen.has(key))"),
    ("skip_mask_assignment", "copy[key] = replacement;", 'copy[key] = "UNMASKED_LEAK";'),
    ("corrupt_duration_multiplier", "s: 1000,", "s: 1,"),
]


class MutationTester:
    """Injects deliberate defects into solution.patch and verifies Harbor oracle reward drops below 1.0."""

    def __init__(self, validator: HarborValidator) -> None:
        self.validator = validator

    def run_mutation_suite(self, task_dir: Path, task_id: str) -> List[MutationResult]:
        patch_path = task_dir / "solution" / "solution.patch"
        original_patch = patch_path.read_text(encoding="utf-8")
        results: List[MutationResult] = []

        for mut_id, target, replacement in MUTATION_OPERATORS:
            if target not in original_patch:
                continue

            mutated_patch = original_patch.replace(target, replacement, 1)
            with tempfile.TemporaryDirectory(prefix=f"mut_{task_id}_") as tmp:
                mut_task_dir = Path(tmp) / task_dir.name
                shutil.copytree(task_dir, mut_task_dir)
                (mut_task_dir / "solution" / "solution.patch").write_text(mutated_patch, encoding="utf-8")

                run_res = self.validator.run_pass(
                    task_dir=mut_task_dir,
                    task_id=f"{task_id}_{mut_id}",
                    agent="oracle",
                    attempt=1,
                )
                killed = run_res.reward is None or run_res.reward < 1.0
                results.append(
                    MutationResult(
                        task_id=task_id,
                        mutant_id=mut_id,
                        mutation_description=f"Replaced `{target}` with `{replacement}`",
                        killed=killed,
                        mutant_reward=run_res.reward,
                    )
                )

        return results
