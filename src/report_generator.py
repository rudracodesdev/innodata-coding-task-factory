from __future__ import annotations

import json
from pathlib import Path
from typing import List

from .models import TaskValidationReport


def write_validation_reports(reports: List[TaskValidationReport], logs_dir: Path) -> None:
    logs_dir.mkdir(parents=True, exist_ok=True)
    summary = {
        "total_tasks": len(reports),
        "valid_tasks": sum(1 for r in reports if r.valid_package),
        "all_nop_zero": all(r.nop_result.passed for r in reports),
        "all_oracle_one": all(r.oracle_result.passed for r in reports),
        "tasks": [r.to_dict() for r in reports],
    }
    (logs_dir / "pipeline_validation_summary.json").write_text(
        json.dumps(summary, indent=2) + "\n",
        encoding="utf-8",
    )
