from src.agent.openai.openai_client_agent import OpenAIClientAgent


def main() -> int:
    agent = OpenAIClientAgent()
    print(agent.generate("ping"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
