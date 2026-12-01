#!/usr/bin/env python3
from __future__ import annotations

import argparse
from pathlib import Path

from src.ast_analyzer import TypeScriptASTAnalyzer
from src.harbor_packager import HarborPackager
from src.harbor_runner import HarborValidator
from src.models import TaskValidationReport
from src.mutation_tester import MutationTester
from src.repo_manager import RepoManager, load_repo_profile
from src.report_generator import write_validation_reports
from src.task_planner import TaskPlanner
from src.task_synthesizer import TaskSynthesizer


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Innodata AI Hackathon - Track 1: Automated Coding Task Factory (Harbor 0.25.x)"
    )
    parser.add_argument("--repo", default="zod", choices=["zod", "click", "jsoncpp"])
    parser.add_argument("--ref", default=None, help="Git release tag or commit SHA to pin")
    parser.add_argument("--num-tasks", type=int, default=5, help="Number of distinct tasks to generate")
    parser.add_argument("--workspace", default=".workspace", help="Directory for clean starter repo clone")
    parser.add_argument("--output-dir", default="generated_tasks", help="Output folder for Harbor task packages")
    parser.add_argument("--logs-dir", default="validation_logs", help="Output folder for Harbor & mutation logs")
    parser.add_argument("--use-llm", action="store_true", help="Use Gemini APIs for dynamic planning/synthesis")
    parser.add_argument("--skip-clone", action="store_true", help="Skip cloning upstream repo when packaging offline")
    parser.add_argument("--validate", action="store_true", help="Run Harbor nop (0.0) and oracle (1.0) Docker checks")
    parser.add_argument("--mutate", action="store_true", help="Run mutation testing against generated task suites")
    parser.add_argument("--max-repairs", type=int, default=2, help="Max LLM self-healing iterations per failed task")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    root = Path(__file__).resolve().parent
    profile = load_repo_profile(root / "config" / "repo_profiles.json", args.repo)

    repo_mgr = RepoManager(profile, root / args.workspace)
    if not args.skip_clone:
        print(f"[1/4] Cloning & checking out {profile.name} @ {args.ref or profile.default_ref}...")
        commit_sha = repo_mgr.prepare_clean_checkout(args.ref)
        print(f"      Pinned base_commit: {commit_sha}")
    else:
        print(f"[1/4] Using configured base_commit: {profile.base_commit}")

    analyzer = TypeScriptASTAnalyzer(repo_mgr.repo_dir, profile.source_root)
    symbols = analyzer.scan_symbols()
    print(f"[2/4] AST Scan complete: {len(symbols)} exported symbols discovered.")

    planner = TaskPlanner(use_llm=args.use_llm)
    blueprints = planner.generate_blueprints(symbols, num_tasks=args.num_tasks)
    print(f"[3/4] Planned {len(blueprints)} orthogonal feature tasks.")

    synthesizer = TaskSynthesizer(use_llm=args.use_llm)
    packager = HarborPackager(root / args.output_dir, profile)
    validator = HarborValidator(root / args.logs_dir)
    mutator = MutationTester(validator)

    reports: list[TaskValidationReport] = []

    for bp in blueprints:
        print(f"\n>>> Building {bp.slug} [{bp.orthogonality_axis}]")
        artifacts = synthesizer.synthesize(bp)
        task_dir = packager.package_task(artifacts)
        print(f"    Packaged Harbor 0.25.x task at: {task_dir}")

        if args.validate:
            repair_attempts = 0
            nop_res = validator.run_pass(task_dir, bp.task_id, "nop", attempt=1)
            oracle_res = validator.run_pass(task_dir, bp.task_id, "oracle", attempt=1)

            while (not nop_res.passed or not oracle_res.passed) and repair_attempts < args.max_repairs and args.use_llm:
                repair_attempts += 1
                feedback = f"nop reward={nop_res.reward}, oracle reward={oracle_res.reward}\n{oracle_res.stderr}"
                print(f"    [REPAIR] Attempt {repair_attempts} triggered...")
                artifacts = synthesizer.synthesize(bp, repair_feedback=feedback)
                task_dir = packager.package_task(artifacts)
                nop_res = validator.run_pass(task_dir, bp.task_id, "nop", attempt=repair_attempts + 1)
                oracle_res = validator.run_pass(task_dir, bp.task_id, "oracle", attempt=repair_attempts + 1)

            mut_results = mutator.run_mutation_suite(task_dir, bp.task_id) if args.mutate else []
            valid = nop_res.passed and oracle_res.passed and all(m.killed for m in mut_results)
            reports.append(
                TaskValidationReport(
                    task_id=bp.task_id,
                    base_commit=profile.base_commit,
                    nop_result=nop_res,
                    oracle_result=oracle_res,
                    repair_attempts=repair_attempts,
                    mutation_results=mut_results,
                    valid_package=valid,
                )
            )

    if reports:
        write_validation_reports(reports, root / args.logs_dir)
        print("\n=== Harbor 0.25.x Validation Matrix Summary ===")
        for r in reports:
            killed = sum(1 for m in r.mutation_results if m.killed)
            total_m = len(r.mutation_results)
            mut_str = f"{killed}/{total_m}" if total_m else "N/A"
            status = "PASS" if r.valid_package else "FAIL"
            print(f"{r.task_id:12s} | nop={r.nop_result.reward} | oracle={r.oracle_result.reward} | mutants={mut_str} | {status}")


if __name__ == "__main__":
    main()
