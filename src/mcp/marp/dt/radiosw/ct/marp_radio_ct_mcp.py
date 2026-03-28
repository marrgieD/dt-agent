from src.mcp.domain_mcp import DomainMcp
from src.app.marp_radio_ct_gen_app import run as run_gen


class MarpRadioCtMcp(DomainMcp):
    def generate_prompt(self, source_file: str) -> str:
        return run_gen(source_file)
