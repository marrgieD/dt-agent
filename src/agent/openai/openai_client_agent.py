from src.agent.openai.client.huawei_openai_client import HuaweiOpenAIClient
from src.agent.openai.message.openai_client_message import OpenAIClientMessage


class OpenAIClientAgent:
    def __init__(self, client: HuaweiOpenAIClient | None = None) -> None:
        self.client = client or HuaweiOpenAIClient()

    def generate(self, content: str) -> str:
        return self.client.complete(OpenAIClientMessage(role="user", content=content))
