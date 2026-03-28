from __future__ import annotations

from pathlib import Path
from typing import Iterable


DEFAULT_COMMON_INCLUDES = (
    '#include "gtest/gtest.h"',
    '#include "amocker.h"',
)


def get_service_func_ct_root_dir_abs_path(target_service_func_file_abs_path: str) -> str:
    source_path = Path(target_service_func_file_abs_path).resolve()
    candidates = [
        source_path.parent / "ct",
        source_path.parent / "test",
        source_path.parent / "tests",
    ]
    candidates.extend(parent / "ct" for parent in source_path.parents)
    candidates.extend(parent / "tests" for parent in source_path.parents)

    for candidate in candidates:
        if candidate.exists() and candidate.is_dir():
            return str(candidate)
    return str(source_path.parent)


def get_ct_common_include(common_includes: Iterable[str] | None = None) -> str:
    return "\n".join(list(common_includes or DEFAULT_COMMON_INCLUDES))


def get_ct_include_from_service_func_file(target_service_func_file_abs_path: str) -> str:
    return f'#include "{Path(target_service_func_file_abs_path).name}"'


def get_ct_include_from_service_func_ct_root_dir(service_func_ct_root_dir_abs_path: str) -> str:
    root_path = Path(service_func_ct_root_dir_abs_path)
    if not root_path.exists():
        return ""

    include_files = [f'#include "{header_path.name}"' for header_path in root_path.rglob("*.h")]
    return "\n".join(sorted(dict.fromkeys(include_files)))


def get_ct_include_description(
    target_service_func_file_abs_path: str,
    common_includes: Iterable[str] | None = None,
) -> str:
    ct_common_include = get_ct_common_include(common_includes)
    src_include = get_ct_include_from_service_func_file(target_service_func_file_abs_path)
    service_func_ct_root_dir_abs_path = get_service_func_ct_root_dir_abs_path(
        target_service_func_file_abs_path
    )
    mock_include = get_ct_include_from_service_func_ct_root_dir(service_func_ct_root_dir_abs_path)

    include_parts = [ct_common_include, "", mock_include, "", src_include]
    include_str = "\n".join(part for part in include_parts if part is not None).strip()
    return f"```c\n{include_str}\n```"
