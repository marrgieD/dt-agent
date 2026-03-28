from src.agent.openai.chat_strategy.completions_chat_strategy import CompletionsChatStrategy
from src.agent.openai.chat_strategy.responses_chat_strategy import ResponsesChatStrategy


def create_chat_strategy(mode: str = "responses"):
    if mode == "completions":
        return CompletionsChatStrategy()
    return ResponsesChatStrategy()
