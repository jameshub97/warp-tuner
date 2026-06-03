"""Shared utility helpers."""

from typing import Optional


def clamp(value: float, min_val: float, max_val: float) -> float:
    """Clamp ``value`` into ``[min_val, max_val]``."""
    return max(min_val, min(value, max_val))


def input_float(prompt: str, default: Optional[float] = None) -> float:
    """Prompt the user for a float with an optional default."""
    while True:
        try:
            raw = input(prompt).strip()
            if raw == "" and default is not None:
                return default
            return float(raw)
        except ValueError:
            print("Please enter a valid number.")


def input_int(
    prompt: str,
    default: Optional[int] = None,
    min_val: int = 1,
    max_val: int = 3,
) -> int:
    """Prompt the user for an int in ``[min_val, max_val]`` with optional default."""
    while True:
        try:
            raw = input(prompt).strip()
            if raw == "" and default is not None:
                return default
            val = int(raw)
            if not (min_val <= val <= max_val):
                print(f"Value must be between {min_val} and {max_val}.")
                continue
            return val
        except ValueError:
            print("Please enter a valid integer.")
