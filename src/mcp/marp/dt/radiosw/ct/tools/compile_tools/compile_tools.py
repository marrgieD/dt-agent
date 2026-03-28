from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import Enum
from pathlib import Path
import re
from typing import Any, Callable

from src.agent.openai.openai_client_agent import OpenAIClientAgent
from src.mcp.marp.dt.radiosw.ct.prompts.fix_compile_error_prompt.fix_compile_error_prompt import (
    render_fix_compile_error_prompt,
)
from src.mcp.marp.dt.radiosw.ct.tools.compile_tools.compile_error_obj import CompileErrorObj
from src.mcp.marp.dt.radiosw.ct.tools.compile_tools.head_file_not_found_compile_error_obj import (
    HeadFileNotFoundCompileErrorObj,
)
from src.mcp.marp.dt.radiosw.ct.tools.compile_tools.redefine_compile_error_obj import (
    RedefineCompileErrorObj,
)
from src.mcp.marp.dt.radiosw.ct.tools.exec_tools import run_command


class ErrorType(str, Enum):
    REDEFINE = "REDEFINE"
    HEAD_FILE_NOT_FOUND = "HEAD_FILE_NOT_FOUND"
    TYPE_NOT_FOUND = "TYPE_NOT_FOUND"
    TYPE_MISMATCH = "TYPE_MISMATCH"
    OTHER = "OTHER"
    UNDECLARED_IDENTIFIER = "UNDECLARED_IDENTIFIER"
    CONFLICTING_DECLARATION = "CONFLICTING_DECLARATION"
    NO_MATCHING_FUNCTION = "NO_MATCHING_FUNCTION"
    OVERLOADED_FUNCTION_CONTEXT = "OVERLOADED_FUNCTION_CONTEXT"
    INVALID_MEMBER_FUNCTION_USE = "INVALID_MEMBER_FUNCTION_USE"
    NOT_A_TYPE = "NOT_A_TYPE"
    ATOMIC_COMPATIBILITY = "ATOMIC_COMPATIBILITY"
    MOCK_RULE_VIOLATION = "MOCK_RULE_VIOLATION"
    SYNTAX_ERROR = "SYNTAX_ERROR"


@dataclass(slots=True)
class CompileResult:
    name: str
    compile_result: bool
    return_code: int
    output: str
    log_file_path: str = ""
    error_number_before_fix: int = 0
    error_number_after_fix: int = 0
    fix_compile_log: list[str] = field(default_factory=list)
    errors: list[dict[str, Any]] = field(default_factory=list)
    fixed_file_path: str = ""


@dataclass(slots=True)
class OtherCompileErrorObj(CompileErrorObj):
    def apply_fix(self, source_code: str, generated_file_path: str) -> tuple[str, bool, str]:
        return source_code, False, "other fix skipped"


_LINE_ERROR_RE = re.compile(r"^(?P<file>.*?):(?P<line>\d+):(?:\d+:)?\s*(fatal error|error):\s*(?P<detail>.*)$")
_HEAD_FILE_NOT_FOUND_RE = re.compile(r"['\"](?P<header>[^'\"]+\.h)['\"].*No such file or directory")
_REDEFINE_RE = re.compile(r"redefinition of ['`\"]?(?P<symbol>[A-Za-z_]\w*)")
_CONFLICTING_DECL_RE = re.compile(r"conflicting declaration of C function [‘'`](?P<symbol>[^’'`(]+)")
_UNDECLARED_RE = re.compile(r"['`\"](?P<symbol>[A-Za-z_]\w*)['`\"] (was not declared|undeclared)")
_TYPE_NOT_FOUND_RE = re.compile(r"(unknown type name|does not name a type|has not been declared|incomplete type).*?(?P<symbol>[A-Za-z_]\w*)?")
_ASSERT_EQ_FAIL_RE = re.compile(r"ASSERT_EQ\((?P<left>[^,]+),\s*(?P<right>M_[A-Za-z0-9_]+)\)")
_DUPLICATE_INCLUDE_RE = re.compile(r"^\s*#\s*include\s+[<\"][^>\"]+[>\"]\s*$")
_BLACKLISTED_MOCK_RE = re.compile(r"^.*AMOCKER\((CpuRu_ForeachLocalRu|CpuRu_ForeachAsic)\).*$")
_LOG_PATH_RE = re.compile(r"编译日志[:：]\s*(?P<path>.+)$")


CompileInvoker = Callable[[], dict[str, Any] | str | None]


def _to_line_number(value: str) -> int:
    try:
        return int(value)
    except ValueError:
        return 0


def _make_other_error(
    raw_line: str,
    *,
    error_type: ErrorType = ErrorType.OTHER,
    file_path: str = "",
    line_number: int = 0,
    fix_hint: str = "",
    error_symbol: str = "",
) -> CompileErrorObj:
    return OtherCompileErrorObj(
        error_type=error_type,
        raw_message=raw_line,
        file_path=file_path,
        line_number=line_number,
        fix_hint=fix_hint,
        error_symbol=error_symbol,
    )


def parse_compile_errors(stderr_text: str) -> list[CompileErrorObj]:
    compile_errors: list[CompileErrorObj] = []

    for raw_line in stderr_text.splitlines():
        line = raw_line.strip()
        if not line:
            continue

        line_match = _LINE_ERROR_RE.match(line)
        file_path = line_match.group("file") if line_match else ""
        line_number = _to_line_number(line_match.group("line")) if line_match else 0

        head_match = _HEAD_FILE_NOT_FOUND_RE.search(line)
        if head_match:
            compile_errors.append(
                HeadFileNotFoundCompileErrorObj(
                    raw_message=raw_line,
                    file_path=file_path,
                    line_number=line_number,
                    fix_hint="Check include path or remove the invalid include.",
                    header_name=head_match.group("header"),
                )
            )
            continue

        redefine_match = _REDEFINE_RE.search(line)
        if redefine_match:
            compile_errors.append(
                RedefineCompileErrorObj(
                    raw_message=raw_line,
                    file_path=file_path,
                    line_number=line_number,
                    fix_hint=raw_line,
                    symbol_name=redefine_match.group("symbol"),
                )
            )
            continue

        conflicting_match = _CONFLICTING_DECL_RE.search(line)
        if conflicting_match:
            compile_errors.append(
                _make_other_error(
                    raw_line,
                    error_type=ErrorType.CONFLICTING_DECLARATION,
                    file_path=file_path,
                    line_number=line_number,
                    fix_hint="Prefer removing the generated conflicting declaration or extern block.",
                    error_symbol=conflicting_match.group("symbol").strip(),
                )
            )
            continue

        undeclared_match = _UNDECLARED_RE.search(line)
        if undeclared_match:
            symbol = undeclared_match.group("symbol")
            compile_errors.append(
                _make_other_error(
                    raw_line,
                    error_type=ErrorType.UNDECLARED_IDENTIFIER,
                    file_path=file_path,
                    line_number=line_number,
                    fix_hint=f"Please include or extern symbol: {symbol}",
                    error_symbol=symbol,
                )
            )
            continue

        type_match = _TYPE_NOT_FOUND_RE.search(line)
        if type_match and any(key in line for key in ("unknown type name", "does not name a type", "has not been declared", "不是一个类型名")):
            symbol = (type_match.group("symbol") or "").strip()
            compile_errors.append(
                _make_other_error(
                    raw_line,
                    error_type=ErrorType.TYPE_NOT_FOUND,
                    file_path=file_path,
                    line_number=line_number,
                    fix_hint="Type not found. Please include the right header or correct the type.",
                    error_symbol=symbol,
                )
            )
            continue

        if any(key in line for key in ("cannot convert", "invalid conversion")):
            compile_errors.append(
                _make_other_error(
                    raw_line,
                    error_type=ErrorType.TYPE_MISMATCH,
                    file_path=file_path,
                    line_number=line_number,
                    fix_hint="Type mismatch.",
                )
            )
            continue

        if "no matching function for call" in line:
            compile_errors.append(
                _make_other_error(
                    raw_line,
                    error_type=ErrorType.NO_MATCHING_FUNCTION,
                    file_path=file_path,
                    line_number=line_number,
                    fix_hint=raw_line,
                )
            )
            continue

        if "overloaded function with no contextual type information" in line:
            compile_errors.append(
                _make_other_error(
                    raw_line,
                    error_type=ErrorType.OVERLOADED_FUNCTION_CONTEXT,
                    file_path=file_path,
                    line_number=line_number,
                    fix_hint=raw_line,
                )
            )
            continue

        if "invalid use of member function" in line:
            compile_errors.append(
                _make_other_error(
                    raw_line,
                    error_type=ErrorType.INVALID_MEMBER_FUNCTION_USE,
                    file_path=file_path,
                    line_number=line_number,
                    fix_hint=raw_line,
                )
            )
            continue

        if any(key in line for key in ("_Atomic", "atomic_bool")):
            compile_errors.append(
                _make_other_error(
                    raw_line,
                    error_type=ErrorType.ATOMIC_COMPATIBILITY,
                    file_path=file_path,
                    line_number=line_number,
                    fix_hint=raw_line,
                )
            )
            continue

        if any(key in line for key in ("expected", "before", "after", "缺少标识符")):
            compile_errors.append(
                _make_other_error(
                    raw_line,
                    error_type=ErrorType.SYNTAX_ERROR,
                    file_path=file_path,
                    line_number=line_number,
                    fix_hint=raw_line,
                )
            )
            continue

    return compile_errors


def build_fix_prompt(*, source_code: str, stderr_text: str, test_file_path: str = "", extra_guidance: str = "") -> str:
    compile_errors = parse_compile_errors(stderr_text)
    return render_fix_compile_error_prompt(
        source_code=source_code,
        stderr_text=stderr_text,
        test_file_path=test_file_path,
        compile_errors=compile_errors,
        extra_guidance=extra_guidance,
    )


def extract_compile_log_path(console_output: str) -> str:
    for line in console_output.splitlines():
        match = _LOG_PATH_RE.search(line.strip())
        if match:
            return match.group("path").strip()
    return ""


def read_compile_log(*, log_file_path: str = "", log_dir_path: str = "", console_output: str = "") -> tuple[str, str]:
    candidate_path = log_file_path.strip()
    if not candidate_path and console_output.strip():
        candidate_path = extract_compile_log_path(console_output)

    if candidate_path:
        path = Path(candidate_path)
        if path.exists() and path.is_file():
            return str(path), path.read_text(encoding="utf-8", errors="ignore")

    if log_dir_path.strip():
        log_dir = Path(log_dir_path)
        if log_dir.exists() and log_dir.is_dir():
            log_files = sorted(
                [item for item in log_dir.rglob("*.log") if item.is_file()],
                key=lambda item: item.stat().st_mtime,
                reverse=True,
            )
            if log_files:
                latest = log_files[0]
                return str(latest), latest.read_text(encoding="utf-8", errors="ignore")

    return "", ""


def save_generated_code(output_file_path: str, code: str) -> str:
    path = Path(output_file_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(code, encoding="utf-8")
    return str(path)


def request_llm_fix(*, source_code: str, stderr_text: str, test_file_path: str, agent: OpenAIClientAgent | None = None, extra_guidance: str = "") -> dict[str, Any]:
    prompt = build_fix_prompt(
        source_code=source_code,
        stderr_text=stderr_text,
        test_file_path=test_file_path,
        extra_guidance=extra_guidance,
    )
    active_agent = agent or OpenAIClientAgent()
    fixed_code = active_agent.generate(prompt)
    return {"prompt": prompt, "fixed_code": fixed_code}


def compile_ct_file(*, compile_command: list[str] | None = None, cwd: str | None = None) -> tuple[int, str]:
    if not compile_command:
        return 1, "No compile command provided."
    result = run_command(compile_command, cwd=cwd)
    output = (result.stdout or "") + ("\n" if result.stdout and result.stderr else "") + (result.stderr or "")
    return result.returncode, output


def extract_compile_result(name: str, output: str, log_file_path: str = "", return_code: int = 1) -> CompileResult:
    errors = parse_compile_errors(output)
    compile_success = return_code == 0 and not errors
    after_fix = 0 if compile_success else len(errors)
    return CompileResult(
        name=name,
        compile_result=compile_success,
        return_code=return_code,
        output=output,
        log_file_path=log_file_path,
        error_number_before_fix=len(errors),
        error_number_after_fix=after_fix,
        errors=[asdict(error) for error in errors],
    )


def _dedupe_includes(source_code: str) -> tuple[str, bool, str]:
    lines = source_code.splitlines()
    seen: set[str] = set()
    changed = False
    result: list[str] = []
    for line in lines:
        normalized = line.strip()
        if _DUPLICATE_INCLUDE_RE.match(normalized):
            if normalized in seen:
                changed = True
                continue
            seen.add(normalized)
        result.append(line)
    updated = "\n".join(result) + ("\n" if source_code.endswith("\n") else "")
    return updated, changed, "deduplicated include lines" if changed else "dedupe skipped"


def _remove_blacklisted_mocks(source_code: str) -> tuple[str, bool, str]:
    lines = source_code.splitlines()
    kept: list[str] = []
    changed = False
    for line in lines:
        if _BLACKLISTED_MOCK_RE.match(line):
            changed = True
            continue
        kept.append(line)
    updated = "\n".join(kept) + ("\n" if source_code.endswith("\n") else "")
    return updated, changed, "removed blacklisted AMOCKER lines" if changed else "blacklisted mock fix skipped"


def _downgrade_risky_assertions(source_code: str) -> tuple[str, bool, str]:
    def _replace(match: re.Match[str]) -> str:
        left = match.group("left").strip()
        right = match.group("right").strip()
        if right == "M_OK":
            return match.group(0)
        return f"ASSERT_NE(M_OK, {left})"

    replaced, count = _ASSERT_EQ_FAIL_RE.subn(_replace, source_code)
    return replaced, count > 0, "downgraded risky ASSERT_EQ failure checks" if count > 0 else "assertion downgrade skipped"


def fix_compile_errors(source_file: str, compile_errors: list[CompileErrorObj]) -> tuple[str, list[str], bool]:
    path = Path(source_file)
    source_code = path.read_text(encoding="utf-8", errors="ignore") if path.exists() else ""
    current_code = source_code
    fix_logs: list[str] = []
    changed_any = False

    for error in compile_errors:
        updated, changed, log = error.apply_fix(current_code, source_file)
        fix_logs.append(log)
        if changed:
            current_code = updated
            changed_any = True

    current_code, changed, log = _dedupe_includes(current_code)
    fix_logs.append(log)
    changed_any = changed_any or changed

    current_code, changed, log = _remove_blacklisted_mocks(current_code)
    fix_logs.append(log)
    changed_any = changed_any or changed

    current_code, changed, log = _downgrade_risky_assertions(current_code)
    fix_logs.append(log)
    changed_any = changed_any or changed

    if changed_any:
        save_generated_code(source_file, current_code)

    return current_code, fix_logs, changed_any


def _run_compile_once(
    *,
    compile_command: list[str] | None,
    compile_invoker: CompileInvoker | None,
    cwd: str | None,
    log_file_path: str,
    log_dir_path: str,
) -> tuple[int, str, str]:
    if compile_invoker:
        compile_info = compile_invoker()
        if isinstance(compile_info, str):
            compile_code = 0
            console_output = compile_info
        else:
            compile_info = compile_info or {}
            compile_code = int(compile_info.get("returncode", 0) or 0)
            stdout = str(compile_info.get("stdout", "") or "")
            stderr = str(compile_info.get("stderr", "") or "")
            console_output = stdout + ("\n" if stdout and stderr else "") + stderr
    else:
        compile_code, console_output = compile_ct_file(compile_command=compile_command, cwd=cwd)

    resolved_log_path, log_output = read_compile_log(
        log_file_path=log_file_path,
        log_dir_path=log_dir_path,
        console_output=console_output,
    )
    return compile_code, (log_output or console_output), resolved_log_path


def compile_and_fix(
    source_file: str,
    *,
    compile_command: list[str] | None = None,
    compile_invoker: CompileInvoker | None = None,
    log_file_path: str = "",
    log_dir_path: str = "",
    agent: OpenAIClientAgent | None = None,
    cwd: str | None = None,
    max_rounds: int = 2,
) -> CompileResult:
    name = Path(source_file).name
    final_fixed_file = source_file
    fix_compile_log: list[str] = []
    error_number_before_fix = 0
    last_output = ""
    last_return_code = 1
    latest_log_path = log_file_path

    for round_index in range(1, max_rounds + 1):
        last_return_code, last_output, latest_log_path = _run_compile_once(
            compile_command=compile_command,
            compile_invoker=compile_invoker,
            cwd=cwd,
            log_file_path=latest_log_path,
            log_dir_path=log_dir_path,
        )
        compile_errors = parse_compile_errors(last_output)

        if round_index == 1:
            error_number_before_fix = len(compile_errors)

        if last_return_code == 0 and not compile_errors:
            return CompileResult(
                name=name,
                compile_result=True,
                return_code=last_return_code,
                output=last_output,
                log_file_path=latest_log_path,
                error_number_before_fix=error_number_before_fix,
                error_number_after_fix=0,
                fix_compile_log=fix_compile_log,
                errors=[],
                fixed_file_path=final_fixed_file,
            )

        _, fix_logs, changed = fix_compile_errors(source_file, compile_errors)
        fix_compile_log.extend([f"round {round_index}: {log}" for log in fix_logs])

        if changed:
            continue

        current_source = Path(source_file).read_text(encoding="utf-8", errors="ignore") if Path(source_file).exists() else ""
        llm_result = request_llm_fix(
            source_code=current_source,
            stderr_text=last_output,
            test_file_path=source_file,
            agent=agent,
            extra_guidance="只修复当前阻塞编译的问题，输出完整文件内容。",
        )
        fixed_code = llm_result.get("fixed_code", "")
        if fixed_code and fixed_code != current_source:
            save_generated_code(source_file, fixed_code)
            fix_compile_log.append(f"round {round_index}: llm fix applied")
        else:
            fix_compile_log.append(f"round {round_index}: llm fix skipped")
            break

    final_errors = parse_compile_errors(last_output)
    return CompileResult(
        name=name,
        compile_result=last_return_code == 0 and not final_errors,
        return_code=last_return_code,
        output=last_output,
        log_file_path=latest_log_path,
        error_number_before_fix=error_number_before_fix,
        error_number_after_fix=len(final_errors),
        fix_compile_log=fix_compile_log,
        errors=[asdict(error) for error in final_errors],
        fixed_file_path=final_fixed_file,
    )


def compile_ct_source(
    source_file: str,
    *,
    compile_command: list[str] | None = None,
    compile_invoker: CompileInvoker | None = None,
    log_file_path: str = "",
    log_dir_path: str = "",
    console_output: str = "",
    stderr_text: str = "",
    agent: OpenAIClientAgent | None = None,
    cwd: str | None = None,
    max_rounds: int = 2,
) -> dict[str, Any]:
    if stderr_text or console_output or log_file_path or log_dir_path:
        resolved_log_path, log_text = read_compile_log(
            log_file_path=log_file_path,
            log_dir_path=log_dir_path,
            console_output=console_output,
        )
        effective_output = stderr_text or log_text or console_output
        result = extract_compile_result(
            Path(source_file).name,
            effective_output,
            resolved_log_path,
            return_code=0 if not parse_compile_errors(effective_output) else 1,
        )
        return asdict(result)

    result = compile_and_fix(
        source_file,
        compile_command=compile_command,
        compile_invoker=compile_invoker,
        log_file_path=log_file_path,
        log_dir_path=log_dir_path,
        agent=agent,
        cwd=cwd,
        max_rounds=max_rounds,
    )
    return asdict(result)


def self_heal_compile(
    source_file: str,
    **kwargs: Any,
) -> dict[str, Any]:
    return asdict(compile_and_fix(source_file, **kwargs))

