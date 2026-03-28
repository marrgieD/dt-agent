from pathlib import Path


def get_prompt_root() -> Path:
    return Path(__file__).resolve().parent


def get_ct_prompts_root() -> Path:
    return get_prompt_root()


def get_gen_test_case_prompt_md_path() -> Path:
    return get_prompt_root() / "gen_test_case_prompt" / "gen_test_case_prompt.md"


def get_amocker_md_path() -> Path:
    return get_prompt_root() / "amocker" / "amocker.md"
