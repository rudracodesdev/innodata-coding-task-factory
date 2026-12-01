#!/usr/bin/env python3
import json
import sys
from pathlib import Path


def main() -> None:
    report_path = Path("/tmp/vitest-report.json")
    f2p_spec = json.loads(Path("/tests/fail_to_pass.json").read_text(encoding="utf-8", newline="
"))
    expected_f2p = set(f2p_spec["tests"])
    feature_test_file = f2p_spec["test_file"]

    if not report_path.exists():
        print("ERROR: Vitest JSON report missing", file=sys.stderr)
        sys.exit(1)

    report = json.loads(report_path.read_text(encoding="utf-8", newline="
"))
    regression_failed = False
    f2p_passed = 0

    for suite in report.get("testResults", []):
        suite_name = suite.get("name", "")
        is_feature_suite = suite_name.endswith(feature_test_file)
        if not is_feature_suite:
            if suite.get("status") != "passed":
                regression_failed = True
        else:
            for assertion in suite.get("assertionResults", []):
                title = assertion.get("title", "")
                if title in expected_f2p and assertion.get("status") == "passed":
                    f2p_passed += 1

    if regression_failed:
        reward = 0.0
    elif len(expected_f2p) == 0:
        reward = 1.0
    else:
        reward = round(f2p_passed / len(expected_f2p), 4)

    out_dir = Path("/logs/verifier")
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "reward.txt").write_text(f"{reward}\n", encoding="utf-8", newline="
")
    (out_dir / "metrics.json").write_text(
        json.dumps(
            {
                "reward": reward,
                "regression_failed": regression_failed,
                "f2p_passed": f2p_passed,
                "f2p_total": len(expected_f2p),
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print(f"Computed Harbor reward: {reward}")


if __name__ == "__main__":
    main()
