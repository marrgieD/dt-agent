from dataclasses import dataclass


@dataclass(slots=True)
class OpenAIClientMessage:
    role: str
    content: str
