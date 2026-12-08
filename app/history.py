"""In-memory calculation history store."""

from __future__ import annotations

import threading
from collections import deque
from datetime import datetime, timezone
from typing import Dict, List, Union

Number = Union[int, float]

HISTORY_LIMIT = 20


class HistoryStore:
    """Thread-safe, fixed-capacity history of successful calculations.

    Keeps the most recent ``HISTORY_LIMIT`` entries and returns them
    newest first.
    """

    def __init__(self, limit: int = HISTORY_LIMIT) -> None:
        self._lock = threading.Lock()
        self._entries: deque = deque(maxlen=limit)

    def add(self, operation: str, expression: str, result: Number) -> None:
        """Record one successful calculation."""
        entry = {
            "operation": operation,
            "expression": expression,
            "result": result,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        with self._lock:
            self._entries.appendleft(entry)

    def list(self) -> List[Dict[str, object]]:
        """Return recorded entries, newest first."""
        with self._lock:
            return list(self._entries)

    def clear(self) -> None:
        """Remove all recorded entries."""
        with self._lock:
            self._entries.clear()


history_store = HistoryStore()