from abc import ABC, abstractmethod


class ChatStrategy(ABC):
    @abstractmethod
    def build_payload(self, prompt: str) -> dict:
        raise NotImplementedError
