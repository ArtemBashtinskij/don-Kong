"""Unit tests for finished session files."""

import json
import tempfile
import unittest
from pathlib import Path

from session_results import make_result, save_result


class SessionResultsTests(unittest.TestCase):
    def test_create_and_save(self):
        with tempfile.TemporaryDirectory() as temp:
            result = make_result(player=" Alex ", difficulty="hard", state="won",
                                 score=1200, elapsed=45.456, lives=2,
                                 destroyed=3, jumped=4, damage=1)
            path = save_result(result, Path(temp))
            self.assertTrue(path.exists())
            payload = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(payload["player"], "Alex")
            self.assertEqual(payload["elapsed_seconds"], 45.46)
            self.assertEqual(payload["score"], 1200)
            self.assertEqual(payload["outcome"], "won")
            self.assertIn("timestamp", payload)

    def test_preserves_multiple_sessions(self):
        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp)
            first = save_result({"score": 1}, directory)
            second = save_result({"score": 2}, directory)
            self.assertNotEqual(first, second)
            self.assertEqual(len(list(directory.glob("*.json"))), 2)

    def test_rejects_unfinished_game(self):
        with self.assertRaises(ValueError):
            make_result(player="A", difficulty="easy", state="playing",
                        score=0, elapsed=0, lives=3, destroyed=0, jumped=0, damage=0)


if __name__ == "__main__":
    unittest.main()
