from src.mcp.marp.dt.radiosw.ct.tools.compile_tools.compile_tools import compile_ct_source, self_heal_compile


def run(
    source_file: str,
    *,
    stderr_text: str = "",
    log_file_path: str = "",
    log_dir_path: str = "",
    console_output: str = "",
) -> dict:
    return compile_ct_source(
        source_file,
        stderr_text=stderr_text,
        log_file_path=log_file_path,
        log_dir_path=log_dir_path,
        console_output=console_output,
    )


def run_self_heal(
    source_file: str,
    *,
    log_file_path: str = "",
    log_dir_path: str = "",
    compile_command: list[str] | None = None,
    max_rounds: int = 2,
) -> dict:
    return self_heal_compile(
        source_file,
        log_file_path=log_file_path,
        log_dir_path=log_dir_path,
        compile_command=compile_command,
        max_rounds=max_rounds,
    )

