from src.agent.openai.chat_strategy.chat_strategy import ChatStrategy


class ResponsesChatStrategy(ChatStrategy):
    def build_payload(self, prompt: str) -> dict:
        return {"input": prompt}
