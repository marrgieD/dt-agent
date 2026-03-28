class ExampleMessageObserver:
    def on_message(self, message: str) -> None:
        self.last_message = message
