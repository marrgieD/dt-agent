from dataclasses import dataclass


@dataclass(slots=True)
class OpenAIClientDeltaMessage:
    delta: str
