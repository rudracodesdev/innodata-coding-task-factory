from __future__ import annotations

import json
import subprocess
import time
from pathlib import Path
from typing import Literal, Optional

from .models import HarborRunResult


class HarborValidator:
    """Executes Harbor 0.25.x nop and oracle validation passes inside isolated Docker containers."""

    def __init__(self, logs_root: Path) -> None:
        self.logs_root = logs_root
        self.logs_root.mkdir(parents=True, exist_ok=True)

    def _extract_reward(self, out_dir: Path) -> Optional[float]:
        for reward_file in out_dir.rglob("reward.txt"):
            raw = reward_file.read_text(encoding="utf-8").strip()
            try:
                return float(raw)
            except ValueError:
                return None
        for result_json in out_dir.rglob("result.json"):
            try:
                data = json.loads(result_json.read_text(encoding="utf-8"))
                if "reward" in data and data["reward"] is not None:
                    return float(data["reward"])
            except Exception:
                continue
        return None

    def run_pass(
        self,
        task_dir: Path,
        task_id: str,
        agent: Literal["nop", "oracle"],
        attempt: int = 1,
    ) -> HarborRunResult:
        out_dir = self.logs_root / task_id / f"{agent}_attempt_{attempt}"
        out_dir.mkdir(parents=True, exist_ok=True)

        cmd = [
            "harbor",
            "run",
            "-p",
            str(task_dir),
            "-a",
            agent,
            "-k",
            "1",
            "-o",
            str(out_dir),
            "--no-delete",
            "-y",
        ]

        t0 = time.perf_counter()
        proc = subprocess.run(cmd, text=True, capture_output=True)
        elapsed = round(time.perf_counter() - t0, 2)

        reward = self._extract_reward(out_dir)
        expected = 0.0 if agent == "nop" else 1.0
        passed = reward is not None and abs(reward - expected) < 1e-6

        return HarborRunResult(
            task_id=task_id,
            agent=agent,
            reward=reward,
            passed=passed,
            duration_sec=elapsed,
            stdout=proc.stdout[-4000:],
            stderr=proc.stderr[-4000:],
            attempt=attempt,
        )
