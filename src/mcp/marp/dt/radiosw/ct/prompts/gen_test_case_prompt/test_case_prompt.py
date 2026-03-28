from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from src.infrastructure.config.path import REPO_ROOT
from src.mcp.marp.dt.radiosw.ct.prompts.amocker.amocker import get_amocker_description
from src.mcp.marp.dt.radiosw.ct.prompts.case_file_path import get_gen_test_case_prompt_md_path
from src.mcp.marp.dt.radiosw.ct.prompts.head_file.head_file import (
    DEFAULT_COMMON_INCLUDES,
    get_ct_include_description,
    get_service_func_ct_root_dir_abs_path,
)
from src.mcp.marp.dt.radiosw.ct.prompts.macro.macro import get_service_func_used_macro_define
from src.mcp.marp.dt.radiosw.ct.prompts.shot.shot import get_service_func_ct_shot


DEFAULT_COMMON_MACROS = {
    "M_OK": "0",
    "M_FAIL": "-1",
    "M_NULL_PTR": "-2",
    "M_TRUE": "1",
    "M_FALSE": "0",
}


@dataclass(slots=True)
class PromptAssets:
    prompt_template_path: Path
    amocker_description: str = ""
    common_macros: dict[str, str] = field(default_factory=lambda: dict(DEFAULT_COMMON_MACROS))
    common_includes: tuple[str, ...] = DEFAULT_COMMON_INCLUDES


def _read_text(file_path: Path, *, default: str = "") -> str:
    if not file_path.exists():
        return default
    return file_path.read_text(encoding="utf-8", errors="ignore")


def load_prompt_assets(
    *,
    base_dir: str | None = None,
    prompt_filename: str = "gen_test_case_prompt.md",
    macro_json_filename: str = "macros.json",
) -> PromptAssets:
    macros_base_path = Path(base_dir) if base_dir else REPO_ROOT
    prompt_template_path = get_gen_test_case_prompt_md_path()

    common_macros = dict(DEFAULT_COMMON_MACROS)
    macro_json_path = macros_base_path / macro_json_filename
    if macro_json_path.exists():
        loaded = json.loads(_read_text(macro_json_path, default="{}") or "{}")
        if isinstance(loaded, dict):
            common_macros.update({str(k): str(v) for k, v in loaded.items()})

    return PromptAssets(
        prompt_template_path=prompt_template_path,
        amocker_description=get_amocker_description(),
        common_macros=common_macros,
    )


def get_gen_test_case_prompt(
    target_service_func_content: str,
    target_service_func_file_abs_path: str,
    *,
    assets: PromptAssets | None = None,
) -> str:
    active_assets = assets or load_prompt_assets()
    prompt_template_content = _read_text(active_assets.prompt_template_path)
    if not prompt_template_content:
        raise FileNotFoundError(f"Prompt template not found: {active_assets.prompt_template_path}")

    ct_include_description = get_ct_include_description(
        target_service_func_file_abs_path,
        active_assets.common_includes,
    )
    service_func_used_macro_define = get_service_func_used_macro_define(
        target_service_func_content,
        active_assets.common_macros,
    )
    service_func_ct_root_dir_abs_path = get_service_func_ct_root_dir_abs_path(
        target_service_func_file_abs_path
    )
    service_func_ct_shot = get_service_func_ct_shot(service_func_ct_root_dir_abs_path)

    return prompt_template_content % (
        active_assets.amocker_description,
        ct_include_description,
        service_func_used_macro_define,
        service_func_ct_shot,
        target_service_func_file_abs_path,
        target_service_func_content,
    )


def build_prompt_from_file(source_file: str, *, assets: PromptAssets | None = None) -> str:
    source_path = Path(source_file).resolve()
    source_content = _read_text(source_path)
    if not source_content:
        raise FileNotFoundError(f"Source file is empty or missing: {source_path}")
    return get_gen_test_case_prompt(source_content, str(source_path), assets=assets)
