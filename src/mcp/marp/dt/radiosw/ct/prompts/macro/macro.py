from __future__ import annotations

import re

from src.mcp.marp.dt.radiosw.ct.prompts.macro.freq_macros_dict import FREQ_MACROS_DICT


def get_service_func_used_macro_define(
    service_func_content: str,
    common_macro_dict: dict[str, str] | None = None,
) -> str:
    macro_dict = common_macro_dict or FREQ_MACROS_DICT
    macro_prompt_lines: list[str] = []

    for macro_name, macro_value in macro_dict.items():
        pattern = r"\b" + re.escape(macro_name) + r"\b"
        if re.search(pattern, service_func_content):
            macro_prompt_lines.append(f"#define {macro_name:<25} {macro_value}")

    return "\n".join(macro_prompt_lines) or "// no matched macro definitions"
