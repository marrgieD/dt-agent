from __future__ import annotations

import json
from dataclasses import asdict, is_dataclass
from pathlib import Path
from typing import Any


def get_fix_compile_error_prompt_template() -> str:
    md_path = Path(__file__).with_suffix(".md")
    return md_path.read_text(encoding="utf-8", errors="ignore") if md_path.exists() else ""


def _normalize_error_item(error: Any) -> dict[str, Any]:
    if error is None:
        return {}
    if isinstance(error, dict):
        return error
    if is_dataclass(error):
        return asdict(error)

    normalized: dict[str, Any] = {}
    for attr in (
        "error_type",
        "raw_message",
        "file_path",
        "error_symbol",
        "line_number",
        "fix_hint",
        "header_name",
        "symbol_name",
    ):
        if hasattr(error, attr):
            normalized[attr] = getattr(error, attr)
    return normalized


def _render_error_summary(errors: list[Any] | None) -> str:
    if not errors:
        return "// no structured compile errors"

    lines: list[str] = []
    for index, error in enumerate(errors, start=1):
        item = _normalize_error_item(error)
        if not item:
            continue
        lines.append(f"{index}. {json.dumps(item, ensure_ascii=False)}")
    return "\n".join(lines) if lines else "// no structured compile errors"


def _build_fix_guidance(errors: list[Any] | None) -> str:
    if not errors:
        return "- 仅根据 stderr 修复最直接的编译问题。"

    guidance: list[str] = []
    seen_error_types: set[str] = set()
    for error in errors:
        item = _normalize_error_item(error)
        error_type = str(item.get("error_type") or "").upper()
        if not error_type or error_type in seen_error_types:
            continue
        seen_error_types.add(error_type)

        if error_type == "HEAD_FILE_NOT_FOUND":
            guidance.append("- 缺失头文件: 优先修正 include 路径或删除错误 include，不要伪造头文件。")
        elif error_type == "REDEFINE":
            guidance.append("- 重定义: 优先删除生成代码中的重复定义或冲突 include，保留源代码侧定义。")
        elif error_type in {"TYPE_NOT_FOUND", "TYPE_MISMATCH"}:
            guidance.append("- 类型问题: 优先补正确的头文件、前置声明或 extern \"C\" 声明，不要虚构类型。")
        elif error_type == "UNDECLARED_IDENTIFIER":
            guidance.append("- 未声明符号: 优先补声明、include 或修正拼写，不要发明新符号。")
        elif error_type == "MOCK_RULE_VIOLATION":
            guidance.append("- Mock 违规: 去掉黑名单 AMOCKER 或 lambda invoke，改为符合规范的 mock 写法。")
        elif error_type == "ASSERTION_RISK":
            guidance.append("- 断言风险: 在无法确定精确错误码时，优先改成更稳妥的 ASSERT_NE(..., M_OK) 形式。")

    if not guidance:
        guidance.append("- 先修复最确定的语法和声明问题，再最小化调整测试逻辑。")
    return "\n".join(guidance)


def render_fix_compile_error_prompt(
    *,
    source_code: str,
    stderr_text: str,
    test_file_path: str = "",
    compile_errors: list[Any] | None = None,
    extra_guidance: str = "",
) -> str:
    template = get_fix_compile_error_prompt_template()
    if not template:
        raise FileNotFoundError("fix_compile_error_prompt.md not found")

    error_summary = _render_error_summary(compile_errors)
    guidance = _build_fix_guidance(compile_errors)
    if extra_guidance.strip():
        guidance = f"{guidance}\n{extra_guidance.strip()}" if guidance else extra_guidance.strip()

    return template % (
        error_summary,
        guidance,
        stderr_text.strip(),
        test_file_path,
        source_code.rstrip(),
    )
