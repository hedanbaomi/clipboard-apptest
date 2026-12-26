import sys
import unittest
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

with patch.dict(sys.modules, {"pyperclip": Mock()}), patch("utils.logger.setup_logger"):
    from core.storage import Storage


class StorageTest(unittest.TestCase):
    def test_pin_order_is_immediate_and_persisted(self):
        with TemporaryDirectory() as directory:
            storage = Storage(directory)
            older = storage.add("item one")
            newer = storage.add("item two")
            latest = storage.add("item three")

            self.assertTrue(storage.toggle_pin(older["id"]))
            expected = [older, latest, newer]
            self.assertEqual(storage.get_all(), expected)
            self.assertEqual(storage.search("item"), expected)
            self.assertEqual(Storage(directory).get_all(), expected)

            storage.toggle_pin(newer["id"])
            self.assertFalse(storage.toggle_pin(older["id"]))
            self.assertEqual(storage.get_all(), [newer, older, latest])
