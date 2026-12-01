from __future__ import annotations

import re
from pathlib import Path
from typing import List
from .models import ModuleSymbol


CLASS_RE = re.compile(r"^export\s+class\s+([A-Za-z0-9_]+)", re.MULTILINE)
CONST_RE = re.compile(r"^export\s+const\s+([A-Za-z0-9_]+)", re.MULTILINE)
FUNC_RE = re.compile(r"^export\s+function\s+([A-Za-z0-9_]+)", re.MULTILINE)
METHOD_RE = re.compile(r"^\s{2}([a-zA-Z0-9_]+)\s*(?:<[^>]+>)?\s*\(", re.MULTILINE)


class TypeScriptASTAnalyzer:
    """Extracts exported classes, functions, and methods from TypeScript source files."""

    def __init__(self, repo_dir: Path, source_root: str = "src") -> None:
        self.repo_dir = repo_dir
        self.source_dir = repo_dir / source_root

    def scan_symbols(self) -> List[ModuleSymbol]:
        symbols: List[ModuleSymbol] = []
        if not self.source_dir.exists():
            return symbols

        for ts_file in sorted(self.source_dir.rglob("*.ts")):
            if "__tests__" in ts_file.parts:
                continue
            rel_path = ts_file.relative_to(self.repo_dir).as_posix()
            content = ts_file.read_text(encoding="utf-8", errors="ignore")
            lines = content.splitlines()

            for match in CLASS_RE.finditer(content):
                name = match.group(1)
                start_line = content[: match.start()].count("\n") + 1
                end_line = min(len(lines), start_line + 180)
                snippet = "\n".join(lines[start_line - 1 : end_line])
                methods = [
                    m.group(1)
                    for m in METHOD_RE.finditer(snippet)
                    if not m.group(1).startswith("_")
                    and m.group(1) not in {"if", "for", "while", "switch", "return"}
                ]
                symbols.append(
                    ModuleSymbol(
                        file_path=rel_path,
                        symbol_name=name,
                        symbol_kind="class",
                        line_start=start_line,
                        line_end=end_line,
                        methods=sorted(set(methods))[:25],
                    )
                )

            for match in CONST_RE.finditer(content):
                name = match.group(1)
                start_line = content[: match.start()].count("\n") + 1
                symbols.append(
                    ModuleSymbol(
                        file_path=rel_path,
                        symbol_name=name,
                        symbol_kind="const",
                        line_start=start_line,
                        line_end=min(len(lines), start_line + 40),
                    )
                )

            for match in FUNC_RE.finditer(content):
                name = match.group(1)
                start_line = content[: match.start()].count("\n") + 1
                symbols.append(
                    ModuleSymbol(
                        file_path=rel_path,
                        symbol_name=name,
                        symbol_kind="function",
                        line_start=start_line,
                        line_end=min(len(lines), start_line + 40),
                    )
                )

        return symbols
