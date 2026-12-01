from __future__ import annotations

import json
import stat
from pathlib import Path

from .models import RepoProfile, SynthesizedTaskArtifacts


EVALUATE_RESULTS_PY = '#!/usr/bin/env python3\nimport json\nimport sys\nfrom pathlib import Path\n\n\ndef main() -> None:\n    report_path = Path("/tmp/vitest-report.json")\n    f2p_spec = json.loads(Path("/tests/fail_to_pass.json").read_text(encoding="utf-8", newline="\n"))\n    expected_f2p = set(f2p_spec["tests"])\n    feature_test_file = f2p_spec["test_file"]\n\n    if not report_path.exists():\n        print("ERROR: Vitest JSON report missing", file=sys.stderr)\n        sys.exit(1)\n\n    report = json.loads(report_path.read_text(encoding="utf-8", newline="\n"))\n    regression_failed = False\n    f2p_passed = 0\n\n    for suite in report.get("testResults", []):\n        suite_name = suite.get("name", "")\n        is_feature_suite = suite_name.endswith(feature_test_file)\n        if not is_feature_suite:\n            if suite.get("status") != "passed":\n                regression_failed = True\n        else:\n            for assertion in suite.get("assertionResults", []):\n                title = assertion.get("title", "")\n                if title in expected_f2p and assertion.get("status") == "passed":\n                    f2p_passed += 1\n\n    if regression_failed:\n        reward = 0.0\n    elif len(expected_f2p) == 0:\n        reward = 1.0\n    else:\n        reward = round(f2p_passed / len(expected_f2p), 4)\n\n    out_dir = Path("/logs/verifier")\n    out_dir.mkdir(parents=True, exist_ok=True)\n    (out_dir / "reward.txt").write_text(f"{reward}\\n", encoding="utf-8", newline="\n")\n    (out_dir / "metrics.json").write_text(\n        json.dumps(\n            {\n                "reward": reward,\n                "regression_failed": regression_failed,\n                "f2p_passed": f2p_passed,\n                "f2p_total": len(expected_f2p),\n            },\n            indent=2,\n        )\n        + "\\n",\n        encoding="utf-8",\n    )\n    print(f"Computed Harbor reward: {reward}")\n\n\nif __name__ == "__main__":\n    main()\n'


class HarborPackager:
    """Emits Harbor 0.25.x compliant task directories."""

    def __init__(self, output_root: Path, profile: RepoProfile) -> None:
        self.output_root = output_root
        self.profile = profile

    def package_task(self, artifacts: SynthesizedTaskArtifacts) -> Path:
        task_dir = self.output_root / artifacts.blueprint.slug
        sol_dir = task_dir / "solution"
        tests_dir = task_dir / "tests"
        env_dir = task_dir / "environment"

        for d in (task_dir, sol_dir, tests_dir, env_dir):
            d.mkdir(parents=True, exist_ok=True)

        # 1. instruction.md (sole file visible to evaluated agent)
        (task_dir / "instruction.md").write_text(artifacts.instruction_md, encoding="utf-8", newline="\n")

        # 2. solution/ (patch + executable solve.sh)
        (sol_dir / "solution.patch").write_text(artifacts.solution_patch, encoding="utf-8", newline="\n")
        solve_sh = sol_dir / "solve.sh"
        solve_sh.write_text(
            "#!/usr/bin/env bash\nset -euo pipefail\ncd /app\ngit apply /solution/solution.patch\npnpm build\n",
            encoding="utf-8",
        )
        solve_sh.chmod(solve_sh.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)

        # 3. tests/ (feature test file, fail_to_pass.json, pass_to_pass.json, evaluate_results.py, test.sh)
        feature_test_filename = Path(artifacts.feature_test_relpath).name
        (tests_dir / feature_test_filename).write_text(artifacts.feature_test_code, encoding="utf-8", newline="\n")

        (tests_dir / "fail_to_pass.json").write_text(
            json.dumps(
                {
                    "test_file": artifacts.feature_test_relpath,
                    "tests": artifacts.fail_to_pass_tests,
                },
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )

        (tests_dir / "pass_to_pass.json").write_text(
            json.dumps(
                {
                    "suites": artifacts.pass_to_pass_tests,
                },
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )

        (tests_dir / "evaluate_results.py").write_text(EVALUATE_RESULTS_PY, encoding="utf-8", newline="\n")

        test_sh = tests_dir / "test.sh"
        test_sh.write_text(
            f"""#!/usr/bin/env bash
set -euo pipefail
cd /app

mkdir -p "$(dirname "{artifacts.feature_test_relpath}")"
cp "/tests/{feature_test_filename}" "{artifacts.feature_test_relpath}"

P2P_SUITES=$(python3 -c 'import json; print(" ".join(json.load(open("/tests/pass_to_pass.json"))["suites"]))')
set +e
pnpm vitest run $P2P_SUITES "{artifacts.feature_test_relpath}" --reporter=json --outputFile=/tmp/vitest-report.json
set -e

python3 /tests/evaluate_results.py
""",
            encoding="utf-8",
        )
        test_sh.chmod(test_sh.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)

        # 4. environment/Dockerfile
        (env_dir / "Dockerfile").write_text(
            f"""FROM {self.profile.docker_base_image}

RUN apt-get update && apt-get install -y --no-install-recommends \
    git ca-certificates python3 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
RUN git clone {self.profile.git_url} /app \
    && git checkout {self.profile.base_commit}

RUN {self.profile.install_cmd}

# Prevent git history leakage of any future commits while keeping working tree intact for git apply
RUN git remote remove origin || true
""",
            encoding="utf-8",
        )

        # 5. task.toml
        toml_text = (
            'version = "1.0"\n\n'
            "[metadata]\n"
            f'task_id = "{artifacts.blueprint.task_id}"\n'
            f'slug = "{artifacts.blueprint.slug}"\n'
            f'title = "{artifacts.blueprint.title.replace(chr(34), chr(39))}"\n'
            f'orthogonality_axis = "{artifacts.blueprint.orthogonality_axis}"\n'
            f'repository = "{self.profile.name}"\n'
            f'git_url = "{self.profile.git_url}"\n'
            f'base_commit = "{self.profile.base_commit}"\n'
            f'license = "{self.profile.license}"\n'
            f'language = "{self.profile.language}"\n\n'
            "[verifier]\n"
            "timeout_sec = 300.0\n\n"
            "[agent]\n"
            "timeout_sec = 600.0\n\n"
            "[environment]\n"
            "build_timeout_sec = 600.0\n"
            "cpus = 2\n"
            "memory_mb = 4096\n"
            "storage_mb = 10240\n"
        )
        (task_dir / "task.toml").write_text(toml_text, encoding="utf-8", newline="\n")
        return task_dir
