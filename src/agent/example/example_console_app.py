from src.agent.example.example_agent import ExampleAgent


def main() -> int:
    agent = ExampleAgent()
    print(agent.run("hello"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
