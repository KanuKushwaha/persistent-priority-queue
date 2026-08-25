# Persistent Priority Queue

`module.py` provides `PersistentPriorityQueue`, a Python priority queue whose
state is persisted to a JSON file. It uses only the Python standard library.

## Run

Python 3.9+ is sufficient. Run the complete test suite with:

```bash
python -m unittest -v
```

## Usage

```python
from module import PersistentPriorityQueue

with PersistentPriorityQueue("queue.json") as queue:
    item_id = queue.insert({"job": "send invoice"}, priority=10)
    queue.update(item_id, priority=2)
    next_job = queue.peek()          # inspect the minimum without removing it
    completed = queue.extract_min()  # remove and return the minimum
```

The public operations are `insert(value, priority)`, `extract_min()`,
`extract_max()`, `peek(which="min")`, `update(item_id, priority=None,
value=...)`, `delete(item_id)`, and `is_empty()`.

Values must be JSON-serializable. Entries are returned as dictionaries with
`id`, `value`, and `priority`. `peek` and extraction return `None` for an empty
queue; `update` and `delete` raise `KeyError` for an unknown item ID.

## Design

The queue is an in-memory binary min-heap. Each item stores a priority and a
monotonic insertion sequence; comparison by `(priority, sequence)` preserves
first-in, first-out ordering for equal priorities. An item-ID-to-heap-index map
makes `update` and `delete` direct operations.

The JSON file stores every item plus the next item ID and sequence number. The
constructor loads the state and rebuilds the heap. Every modifying operation
writes all state to a temporary JSON file, then atomically replaces the old
file, preventing partially written queue files in normal interruption cases.

`insert`, `extract_min`, `update`, and `delete` are O(log n). `extract_max` and
`peek("max")` scan the min-heap and are O(n), keeping the solution simple while
still using a real heap data structure.

## Real-world uses

Priority queues can schedule urgent jobs before ordinary background work,
process simulation events, triage support tickets, prioritize network packets,
and support shortest-path algorithms such as Dijkstra's algorithm.
