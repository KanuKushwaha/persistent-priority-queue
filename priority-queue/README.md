# Persistent Priority Queue

This project implements a persistent priority queue in Python.

The queue supports the following operations:

- Insert an item
- Get the item with the highest priority
- Get the item with the lowest priority
- Update an existing item
- Delete an item
- Check whether the queue is empty

The queue uses a binary min-heap to manage priorities. Its data is stored in a JSON file, so the queue keeps its state even after the program is closed and started again.

## Requirements

- Python 3.9 or above

## Running the Tests

To run all tests:

```bash
python -m unittest -v

## Example

from module import PersistentPriorityQueue

queue = PersistentPriorityQueue("queue.json")

item_id = queue.insert(
    {"job": "send invoice"},
    priority=10
)

queue.update(item_id, priority=2)

print(queue.peek())

print(queue.extract_min())

print(queue.is_empty())
```

## How It Works

The queue keeps the items in a binary min-heap, where the item with the smallest priority is available at the top.

Each item has an ID, value, and priority. The queue also keeps track of the insertion order so that items with the same priority are handled in the order they were added.

Whenever the queue is changed, its current state is saved to the JSON file. When the queue is created again, the saved data is loaded back.

This allows the queue to continue from where it left off, even after restarting the program.
