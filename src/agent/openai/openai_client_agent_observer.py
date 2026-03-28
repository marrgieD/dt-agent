class OpenAIClientAgentObserver:
    def on_delta(self, delta: str) -> None:
        self.last_delta = delta
