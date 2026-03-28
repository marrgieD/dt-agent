from src.mcp.example.example_mcp import ExampleMcp


def main() -> int:
    mcp = ExampleMcp()
    print(mcp.handle({"hello": "world"}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
