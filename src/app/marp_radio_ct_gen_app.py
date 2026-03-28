from src.mcp.marp.dt.radiosw.ct.prompts.gen_test_case_prompt.test_case_prompt import build_prompt_from_file


def run(source_file: str) -> str:
    return build_prompt_from_file(source_file)
