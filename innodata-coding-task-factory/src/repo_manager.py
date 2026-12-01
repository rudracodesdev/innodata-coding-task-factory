from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Optional

from .models import RepoProfile


def load_repo_profile(config_path: Path, repo_key: str) -> RepoProfile:
    raw = json.loads(config_path.read_text(encoding="utf-8"))
    repos = raw.get("repositories", {})
    if repo_key not in repos:
        raise ValueError(f"Unknown repository key '{repo_key}'. Allowed: {list(repos.keys())}")
    data = dict(repos[repo_key])
    data["key"] = repo_key
    return RepoProfile(**data)


class RepoManager:
    """Clones the target starter repository, checks out a stable commit, and verifies baseline tests."""

    def __init__(self, profile: RepoProfile, workspace_dir: Path) -> None:
        self.profile = profile
        self.workspace_dir = workspace_dir
        self.repo_dir = workspace_dir / profile.key

    def _run(self, cmd: list[str], cwd: Optional[Path] = None) -> str:
        proc = subprocess.run(
            cmd,
            cwd=str(cwd or self.repo_dir),
            text=True,
            capture_output=True,
            check=True,
        )
        return proc.stdout.strip()

    def prepare_clean_checkout(self, ref: Optional[str] = None) -> str:
        """Clones if absent, resets hard, checks out `ref`, and returns the full 40-char commit hash."""
        self.workspace_dir.mkdir(parents=True, exist_ok=True)
        target_ref = ref or self.profile.default_ref

        if not (self.repo_dir / ".git").exists():
            subprocess.run(
                ["git", "clone", self.profile.git_url, str(self.repo_dir)],
                check=True,
            )

        self._run(["git", "fetch", "--all", "--tags"])
        self._run(["git", "reset", "--hard"])
        self._run(["git", "clean", "-fd"])
        self._run(["git", "checkout", target_ref])

        commit_sha = self._run(["git", "rev-parse", "HEAD"])
        if len(commit_sha) != 40:
            raise RuntimeError(f"Expected 40-character commit SHA, got: {commit_sha}")

        self.profile.base_commit = commit_sha
        return commit_sha

    def verify_baseline_suite(self) -> None:
        """Installs dependencies and verifies all existing upstream tests pass at base_commit."""
        subprocess.run(self.profile.install_cmd, cwd=str(self.repo_dir), shell=True, check=True)
        subprocess.run(self.profile.test_cmd, cwd=str(self.repo_dir), shell=True, check=True)
