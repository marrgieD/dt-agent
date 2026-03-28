from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re

from src.mcp.marp.dt.radiosw.ct.tools.compile_tools.compile_error_obj import CompileErrorObj


_PATH_RE = re.compile(r'(/[A-Za-z0-9_./-]+)')
_INCLUDE_LINE_RE = re.compile(r'^\s*#\s*include\s+[<\"](?P<header>[^>\"]+)[>\"]')


@dataclass(slots=True)
class RedefineCompileErrorObj(CompileErrorObj):
    symbol_name: str = ""

    def __init__(
        self,
        raw_message: str,
        *,
        file_path: str = "",
        line_number: int = 0,
        fix_hint: str = "",
        symbol_name: str = "",
    ) -> None:
        super().__init__(
            error_type="REDEFINE",
            raw_message=raw_message,
            file_path=file_path,
            line_number=line_number,
            fix_hint=fix_hint,
            error_symbol=symbol_name,
        )
        self.symbol_name = symbol_name

    def _extract_defined_paths(self) -> list[str]:
        text = f"{self.fix_hint}\n{self.raw_message}"
        return list(dict.fromkeys(_PATH_RE.findall(text)))

    def apply_fix(self, source_code: str, generated_file_path: str) -> tuple[str, bool, str]:
        defined_paths = self._extract_defined_paths()
        if not defined_paths:
            return source_code, False, "redefine fix skipped: no candidate paths"

        keep_path = next((path for path in defined_paths if "dt_new" not in path.lower()), defined_paths[0])
        removable_headers = {
            Path(path).name
            for path in defined_paths
            if path != keep_path
        }
        if not removable_headers:
            return source_code, False, "redefine fix skipped: no removable headers"

        lines = source_code.splitlines()
        changed = False
        kept: list[str] = []
        for line in lines:
            match = _INCLUDE_LINE_RE.match(line)
            if match and match.group("header") in removable_headers:
                changed = True
                continue
            kept.append(line)

        updated = "\n".join(kept) + ("\n" if source_code.endswith("\n") else "")
        log = f"removed redefine includes, kept: {Path(keep_path).name}" if changed else "redefine fix skipped"
        return updated, changed, log
