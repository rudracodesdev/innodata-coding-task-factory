from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Literal, Optional


@dataclass
class RepoProfile:
    key: str
    name: str
    git_url: str
    license: str
    language: str
    default_ref: str
    base_commit: str
    docker_base_image: str
    install_cmd: str
    test_cmd: str
    source_root: str
    test_root: str
    pass_to_pass_suites: List[str]

    def __post_init__(self) -> None:
        if len(self.base_commit) != 40:
            raise ValueError(f"base_commit must be a 40-char SHA, got {self.base_commit!r}")


@dataclass
class ModuleSymbol:
    file_path: str
    symbol_name: str
    symbol_kind: Literal["class", "function", "const", "type"]
    line_start: int
    line_end: int
    methods: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class FeatureBlueprint:
    task_id: str
    slug: str
    title: str
    orthogonality_axis: str
    target_file: str
    target_symbol: str
    summary: str
    api_signature: str
    behavioral_rules: List[str]
    edge_cases: List[str]
    error_semantics: str


@dataclass
class SynthesizedTaskArtifacts:
    blueprint: FeatureBlueprint
    instruction_md: str
    solution_patch: str
    feature_test_relpath: str
    feature_test_code: str
    fail_to_pass_tests: List[str]
    pass_to_pass_tests: List[str]


@dataclass
class HarborRunResult:
    task_id: str
    agent: Literal["nop", "oracle"]
    reward: Optional[float]
    passed: bool
    duration_sec: float
    stdout: str = ""
    stderr: str = ""
    attempt: int = 1


@dataclass
class MutationResult:
    task_id: str
    mutant_id: str
    mutation_description: str
    killed: bool
    mutant_reward: Optional[float]


@dataclass
class TaskValidationReport:
    task_id: str
    base_commit: str
    nop_result: HarborRunResult
    oracle_result: HarborRunResult
    repair_attempts: int = 0
    mutation_results: List[MutationResult] = field(default_factory=list)
    valid_package: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)
