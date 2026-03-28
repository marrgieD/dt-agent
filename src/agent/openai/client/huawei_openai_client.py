from src.agent.openai.message.openai_client_message import OpenAIClientMessage


class HuaweiOpenAIClient:
    def complete(self, message: OpenAIClientMessage) -> str:
        return message.content
