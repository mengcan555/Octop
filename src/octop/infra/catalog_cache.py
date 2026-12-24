"""Lookup for a directory catalog kept in memory.

Experts use this. Skills and teams use the same function when they cache a
directory: a missing key re-reads the directory once, so a mount that changes
while the process stays up is visible on the next lookup.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import TypeVar

T = TypeVar("T")


def lookup_cached(
    index: Callable[[], Mapping[str, T]],
    key: str,
    refresh: Callable[[], None],
) -> T | None:
    """Return the cached item, refreshing once when the key is absent."""
    if not key:
        return None
    found = index().get(key)
    if found is not None:
        return found
    refresh()
    return index().get(key)
