from dataclasses import dataclass


@dataclass(slots=True)
class AppResponse:
    ok: bool
    data: dict
