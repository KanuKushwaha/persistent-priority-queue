import tempfile
import unittest
from pathlib import Path

from module import PersistentPriorityQueue


class PersistentPriorityQueueTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.path = Path(self.temp_dir.name) / "queue.json"
        self.queue = PersistentPriorityQueue(self.path)

    def tearDown(self):
        self.queue.close()
        self.temp_dir.cleanup()

    def test_insert_peek_and_is_empty(self):
        self.assertTrue(self.queue.is_empty())
        first = self.queue.insert("ordinary", 5)
        urgent = self.queue.insert({"job": "urgent"}, 1)
        self.assertFalse(self.queue.is_empty())
        self.assertEqual(first, 1)
        self.assertEqual(self.queue.peek(), {"id": urgent, "value": {"job": "urgent"}, "priority": 1.0})
        self.assertEqual(self.queue.peek("max")["id"], first)

    def test_extract_min_max_and_stable_equal_priorities(self):
        first = self.queue.insert("first", 2)
        second = self.queue.insert("second", 1)
        third = self.queue.insert("third", 2)
        self.assertEqual(self.queue.extract_min()["id"], second)
        self.assertEqual(self.queue.extract_max()["id"], first)
        self.assertEqual(self.queue.extract_max()["id"], third)
        self.assertIsNone(self.queue.extract_min())
        self.assertIsNone(self.queue.extract_max())

    def test_update_and_delete(self):
        item_id = self.queue.insert("email", 5)
        updated = self.queue.update(item_id, priority=1, value={"task": "email"})
        self.assertEqual(updated, {"id": item_id, "value": {"task": "email"}, "priority": 1.0})
        self.assertEqual(self.queue.peek()["id"], item_id)
        self.assertEqual(self.queue.delete(item_id), updated)
        self.assertTrue(self.queue.is_empty())

    def test_persistence_after_reopening(self):
        item_id = self.queue.insert("saved", 4)
        self.queue.close()
        self.queue = PersistentPriorityQueue(self.path)
        self.assertEqual(self.queue.peek(), {"id": item_id, "value": "saved", "priority": 4.0})
        self.assertEqual(self.queue.extract_min()["id"], item_id)

    def test_empty_queue_and_invalid_inputs(self):
        self.assertIsNone(self.queue.peek())
        with self.assertRaises(KeyError):
            self.queue.update(999, priority=1)
        with self.assertRaises(KeyError):
            self.queue.delete(999)
        with self.assertRaises(ValueError):
            self.queue.peek("middle")
        with self.assertRaises(ValueError):
            self.queue.update(1)
        with self.assertRaises(TypeError):
            self.queue.insert({"not": {1, 2}}, 1)
        with self.assertRaises(ValueError):
            self.queue.insert("bad", float("inf"))


if __name__ == "__main__":
    unittest.main()
