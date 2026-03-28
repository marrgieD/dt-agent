from dataclasses import dataclass


@dataclass(slots=True)
class AppRequest:
    payload: dict
