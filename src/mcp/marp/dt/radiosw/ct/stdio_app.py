from src.mcp.marp.dt.radiosw.ct.marp_radio_ct_mcp import MarpRadioCtMcp


def main() -> int:
    mcp = MarpRadioCtMcp()
    print(mcp.handle({"service": "marp_radio_ct"}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
