"""Run with python -m unittest discover -s tests. No desktop or clipboard required."""
import importlib.util
from pathlib import Path
import sys
import threading
import unittest
from unittest.mock import Mock, patch

from utils.text_cleanup import clean_lines


class CleanupTests(unittest.TestCase):
    def test_lines(self):
        cases = [
            ("", True, True, True, ""),
            ("a\r\n b  \r\n\t\nC\r", False, False, False, "a\r\n b  \r\n\t\nC\r"),
            ("  甲 \r\n甲\n　\r\n🎵", True, True, True, "甲\r\n🎵"),
            ("x\nx\nX\r\nx", False, False, True, "x\nX\r\n"),
            ("  a\n  b\n\n", False, True, False, "  a\n  b\n"),
            ("\n\r\n\t", False, True, True, ""),
            ("a\r\nb\rc", False, True, True, "a\r\nb\rc"),
        ]
        for text, trim, blank, dedup, expected in cases:
            with self.subTest(text=text):
                result = clean_lines(text, trim=trim, remove_blank=blank, deduplicate=dedup)
                self.assertEqual(result, expected)


class MonitorTests(unittest.TestCase):
    def setUp(self):
        # Import this file alone to avoid core's eager hotkey imports and log files.
        path = Path(__file__).resolve().parents[1] / "core" / "clipboard_monitor.py"
        spec = importlib.util.spec_from_file_location("fake_monitor", path)
        self.module = importlib.util.module_from_spec(spec)
        with patch.dict(sys.modules, {"pyperclip": Mock(), "utils.logger": Mock()}):
            spec.loader.exec_module(self.module)
        self.module.WindowsClipboardBackend = self.module.MacOSClipboardBackend = Mock()
        self.monitor = self.module.ClipboardMonitor(Mock())
        self.monitor._last_content = "old"
        self.backend = self.monitor._backend

    def test_copy_during_read(self):
        cleaned = "A\r\nB\r"

        def read():
            pending = self.module.ClipboardData(text="external")
            self.assertTrue(self.monitor.set_clipboard(cleaned, plain_text=True))
            return pending

        self.backend.get_content.side_effect = read
        content, changed = self.monitor._read_content()
        self.assertTrue(changed)
        self.assertEqual(content.text, "external")
        self.assertEqual(self.monitor._last_content, cleaned)
        self.module.pyperclip.copy.assert_called_once_with(cleaned)
        self.backend.get_content.side_effect = None
        self.backend.get_content.return_value = self.module.ClipboardData(text=cleaned)
        self.assertFalse(self.monitor._read_content()[1])

    def test_failed_copy_does_not_suppress_external_change(self):
        self.backend.set_content.return_value = False
        value = self.module.ClipboardData(text="external")
        self.assertFalse(self.monitor.set_clipboard(value))
        self.assertEqual(self.monitor._last_content, "old")
        self.backend.get_content.return_value = value
        self.assertTrue(self.monitor._read_content()[1])

    def test_callback_can_copy_and_stop(self):
        # One synchronous iteration with no OS access, real monitor threads or sleeps.
        monitor = self.monitor
        monitor._get_change_count = Mock(return_value=1)
        self.backend.get_content.return_value = self.module.ClipboardData(text="external")
        self.module.time = Mock()
        self.module.time.time.return_value = 1
        self.module.time.sleep.side_effect = lambda _: setattr(monitor, "_running", False)
        monitor._thread = threading.current_thread()
        monitor._running = True
        results = []

        def callback(content):
            if monitor._cache_lock.locked():
                return
            results.append(monitor.set_clipboard("clean", plain_text=True))
            monitor.stop()

        monitor.on_change = callback
        monitor._monitor_loop()
        self.assertEqual(results, [True])
        self.assertIsNone(monitor._thread)
        self.assertEqual(monitor._last_content, "clean")
        self.module.logger.error.assert_not_called()
