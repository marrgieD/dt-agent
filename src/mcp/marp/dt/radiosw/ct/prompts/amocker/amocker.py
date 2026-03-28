from pathlib import Path

from src.mcp.marp.dt.radiosw.ct.prompts.case_file_path import get_amocker_md_path


def get_amocker_description() -> str:
    md_path = get_amocker_md_path()
    return md_path.read_text(encoding="utf-8", errors="ignore") if md_path.exists() else ""
