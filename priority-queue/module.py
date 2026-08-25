"""Persistent, JSON file-backed priority queue implementation."""

from __future__ import annotations

import json
import math
import os
from pathlib import Path
from typing import Any, Optional, Union

PathLike = Union[str, Path]
_UNSET = object()


class PersistentPriorityQueue:
    """A FIFO-stable priority queue held in a binary min-heap and JSON file."""

    def __init__(self, file_path: PathLike = "priority_queue.json") -> None:
        self.file_path = Path(file_path)
        self._heap: list[dict[str, Any]] = []
        self._index_by_id: dict[int, int] = {}
        self._next_id = self._next_sequence = 1
        self._load()

    def close(self) -> None:
        """No-op: every modifying operation has already persisted its state."""

    def __enter__(self) -> "PersistentPriorityQueue":
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def insert(self, value: Any, priority: float) -> int:
        """Insert a JSON-serializable value and return its unique item ID."""
        item = {"id": self._next_id, "value": self._validate_value(value),
                "priority": self._validate_priority(priority), "sequence": self._next_sequence}
        self._next_id += 1
        self._next_sequence += 1
        self._heap.append(item)
        self._index_by_id[item["id"]] = len(self._heap) - 1
        self._sift_up(len(self._heap) - 1)
        self._save()
        return item["id"]

    def extract_min(self) -> Optional[dict[str, Any]]:
        """Remove and return the minimum-priority item, or ``None`` if empty."""
        if not self._heap:
            return None
        item = self._remove_at(0)
        self._save()
        return self._public_item(item)

    def extract_max(self) -> Optional[dict[str, Any]]:
        """Remove and return the maximum-priority item, or ``None`` if empty."""
        if not self._heap:
            return None
        index = max(range(len(self._heap)), key=lambda i: self._max_key(self._heap[i]))
        item = self._remove_at(index)
        self._save()
        return self._public_item(item)

    def peek(self, which: str = "min") -> Optional[dict[str, Any]]:
        """Return the minimum item, or the maximum when ``which='max'``."""
        if which not in {"min", "max"}:
            raise ValueError("which must be 'min' or 'max'")
        if not self._heap:
            return None
        item = self._heap[0] if which == "min" else max(self._heap, key=self._max_key)
        return self._public_item(item)

    def update(self, item_id: int, priority: Optional[float] = None, value: Any = _UNSET) -> dict[str, Any]:
        """Change an item's priority and/or value, then persist the queue."""
        if priority is None and value is _UNSET:
            raise ValueError("provide priority, value, or both")
        index = self._require_index(item_id)
        item = self._heap[index]
        if priority is not None:
            item["priority"] = self._validate_priority(priority)
        if value is not _UNSET:
            item["value"] = self._validate_value(value)
        self._sift_down(index)
        self._sift_up(self._index_by_id[item_id])
        self._save()
        return self._public_item(self._heap[self._index_by_id[item_id]])

    def delete(self, item_id: int) -> dict[str, Any]:
        """Remove an item by ID, persist the queue, and return the removed item."""
        item = self._remove_at(self._require_index(item_id))
        self._save()
        return self._public_item(item)

    def is_empty(self) -> bool:
        """Return whether the queue contains no items."""
        return not self._heap

    def _remove_at(self, index: int) -> dict[str, Any]:
        removed = self._heap[index]
        last = self._heap.pop()
        del self._index_by_id[removed["id"]]
        if index < len(self._heap):
            self._heap[index] = last
            self._index_by_id[last["id"]] = index
            self._sift_down(index)
            self._sift_up(self._index_by_id[last["id"]])
        return removed

    @staticmethod
    def _min_key(item: dict[str, Any]) -> tuple[float, int]:
        return item["priority"], item["sequence"]

    @staticmethod
    def _max_key(item: dict[str, Any]) -> tuple[float, int]:
        return item["priority"], -item["sequence"]

    def _sift_up(self, index: int) -> None:
        while index:
            parent = (index - 1) // 2
            if self._min_key(self._heap[parent]) <= self._min_key(self._heap[index]):
                return
            self._swap(parent, index)
            index = parent

    def _sift_down(self, index: int) -> None:
        while True:
            left, right, smallest = 2 * index + 1, 2 * index + 2, index
            for child in (left, right):
                if child < len(self._heap) and self._min_key(self._heap[child]) < self._min_key(self._heap[smallest]):
                    smallest = child
            if smallest == index:
                return
            self._swap(index, smallest)
            index = smallest

    def _swap(self, first: int, second: int) -> None:
        self._heap[first], self._heap[second] = self._heap[second], self._heap[first]
        self._index_by_id[self._heap[first]["id"]] = first
        self._index_by_id[self._heap[second]["id"]] = second

    def _require_index(self, item_id: int) -> int:
        if item_id not in self._index_by_id:
            raise KeyError(f"no item with id {item_id}")
        return self._index_by_id[item_id]

    def _load(self) -> None:
        if not self.file_path.exists():
            return
        try:
            with self.file_path.open(encoding="utf-8") as file:
                state = json.load(file)
            self._heap = state["items"]
            self._next_id = state["next_id"]
            self._next_sequence = state["next_sequence"]
            self._index_by_id = {item["id"]: index for index, item in enumerate(self._heap)}
            if len(self._index_by_id) != len(self._heap):
                raise ValueError("duplicate item IDs")
            for index in range(len(self._heap) // 2 - 1, -1, -1):
                self._sift_down(index)
        except (OSError, KeyError, TypeError, ValueError, json.JSONDecodeError) as error:
            raise ValueError(f"invalid priority queue file: {self.file_path}") from error

    def _save(self) -> None:
        state = {"next_id": self._next_id, "next_sequence": self._next_sequence, "items": self._heap}
        self.file_path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.file_path.with_name(self.file_path.name + ".tmp")
        with temporary.open("w", encoding="utf-8") as file:
            json.dump(state, file, ensure_ascii=False, indent=2, allow_nan=False)
            file.flush()
            os.fsync(file.fileno())
        os.replace(temporary, self.file_path)

    @staticmethod
    def _public_item(item: dict[str, Any]) -> dict[str, Any]:
        return {"id": item["id"], "value": item["value"], "priority": item["priority"]}

    @staticmethod
    def _validate_value(value: Any) -> Any:
        try:
            return json.loads(json.dumps(value, ensure_ascii=False, allow_nan=False))
        except (TypeError, ValueError) as error:
            raise TypeError("value must be JSON-serializable") from error

    @staticmethod
    def _validate_priority(priority: float) -> float:
        if isinstance(priority, bool) or not isinstance(priority, (int, float)):
            raise TypeError("priority must be a finite number")
        priority = float(priority)
        if not math.isfinite(priority):
            raise ValueError("priority must be finite")
        return priority
