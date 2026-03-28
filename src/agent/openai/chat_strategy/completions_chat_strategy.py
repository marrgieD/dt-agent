from src.agent.openai.chat_strategy.chat_strategy import ChatStrategy


class CompletionsChatStrategy(ChatStrategy):
    def build_payload(self, prompt: str) -> dict:
        return {"prompt": prompt}
