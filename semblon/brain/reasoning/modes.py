"""Intelligence operating modes."""

from __future__ import annotations

from enum import Enum


class IntelligenceMode(str, Enum):
    NATIVE = "native"
    LOCAL = "local"
    CONNECTED = "connected"


def parse_mode(value: str | IntelligenceMode | None) -> IntelligenceMode:
    if value is None or value == "":
        return IntelligenceMode.NATIVE
    if isinstance(value, IntelligenceMode):
        return value
    key = str(value).strip().lower()
    for mode in IntelligenceMode:
        if mode.value == key:
            return mode
    raise ValueError(f"unknown intelligence mode: {value!r}")
