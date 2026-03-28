from dataclasses import dataclass

from src.infrastructure.config.cfg_define import DEFAULT_MODEL, DEFAULT_TIMEOUT_SECONDS


@dataclass(slots=True)
class Config:
    model: str = DEFAULT_MODEL
    timeout_seconds: int = DEFAULT_TIMEOUT_SECONDS
