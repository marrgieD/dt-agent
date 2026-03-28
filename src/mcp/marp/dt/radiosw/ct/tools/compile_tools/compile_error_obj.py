from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path


@dataclass(slots=True)
class CompileErrorObj(ABC):
    error_type: str
    raw_message: str
    file_path: str = ""
    error_symbol: str = ""
    line_number: int = 0
    fix_hint: str = ""

    def resolve_target_file_path(self, default_file_path: str) -> Path:
        if self.file_path:
            candidate = Path(self.file_path)
            if candidate.exists():
                return candidate
        return Path(default_file_path)

    @abstractmethod
    def apply_fix(self, source_code: str, generated_file_path: str) -> tuple[str, bool, str]:
        raise NotImplementedError
