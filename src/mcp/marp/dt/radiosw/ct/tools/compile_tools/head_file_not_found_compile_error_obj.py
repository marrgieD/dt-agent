from __future__ import annotations

from dataclasses import dataclass
import re

from src.mcp.marp.dt.radiosw.ct.tools.compile_tools.compile_error_obj import CompileErrorObj


_INCLUDE_LINE_RE = re.compile(r'^\s*#\s*include\s+[<\"](?P<header>[^>\"]+)[>\"]')


@dataclass(slots=True)
class HeadFileNotFoundCompileErrorObj(CompileErrorObj):
    header_name: str = ""

    def __init__(
        self,
        raw_message: str,
        *,
        file_path: str = "",
        line_number: int = 0,
        fix_hint: str = "",
        header_name: str = "",
    ) -> None:
        super().__init__(
            error_type="HEAD_FILE_NOT_FOUND",
            raw_message=raw_message,
            file_path=file_path,
            line_number=line_number,
            fix_hint=fix_hint,
            error_symbol=header_name,
        )
        self.header_name = header_name

    def apply_fix(self, source_code: str, generated_file_path: str) -> tuple[str, bool, str]:
        lines = source_code.splitlines()
        kept: list[str] = []
        changed = False
        for line in lines:
            match = _INCLUDE_LINE_RE.match(line)
            if match and match.group("header") == self.header_name:
                changed = True
                continue
            kept.append(line)
        updated = "\n".join(kept) + ("\n" if source_code.endswith("\n") else "")
        log = f"removed include for missing header: {self.header_name}" if changed else "head file fix skipped"
        return updated, changed, log
