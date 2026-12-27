"""旧版设置兼容与备份保护，只使用临时文件。"""

import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from hca import cli, config, ui


class ConfigRecoveryTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "hca.json"
        self.backup = self.path.with_name("hca.json.bad")

    def test_bom_preserves_old_favorites_hotkeys_and_library(self):
        saved = {"lib_dir": "我的曲库", "rate": 1.25, "hotkeys": False,
                 "favorites": [{"name": "练习", "songs": ["甲.mid"]}],
                 "hotkey_map": [{"key": "Ctrl+Alt+7", "song": "甲.mid"}]}
        self.path.write_text(json.dumps(saved, ensure_ascii=False), encoding="utf-8-sig")
        loaded = config.load(self.path)
        self.assertFalse(self.backup.exists())
        config.save(self.path, loaded)
        reloaded = config.load(self.path)
        for k, v in saved.items():
            self.assertEqual(reloaded[k], v)

    def test_broken_config_cannot_replace_an_older_backup(self):
        self.backup.write_bytes(b"first")
        raw = b'{"favorites":['
        self.path.write_bytes(raw)
        loaded = config.load(self.path)
        self.assertEqual(self.path.read_bytes(), raw)
        self.assertEqual(self.backup.read_bytes(), b"first")
        self.assertEqual(self.path.with_name("hca.json.bad.1").read_bytes(), raw)
        self.assertEqual(loaded["lib_dir"], config.DEFAULT["lib_dir"])

    def test_invalid_root_is_backed_up(self):
        self.path.write_bytes(b'[{"name":"kept"}]')
        config.load(self.path)
        self.assertEqual(self.backup.read_bytes(), self.path.read_bytes())

    def test_failed_backup_protects_original(self):
        self.path.write_bytes(b'{"favorites":')
        with patch.object(config, "_backup_invalid", side_effect=PermissionError):
            with self.assertRaises(OSError):
                config.load(self.path)
        self.assertEqual(self.path.read_bytes(), b'{"favorites":')

    def test_unreadable_settings_stop_both_entry_points(self):
        with patch.object(config, "load", side_effect=PermissionError):
            with patch.object(ui, "App") as app, patch("tkinter.messagebox.showerror") as report:
                self.assertEqual(ui.main([]), 1)
                app.assert_not_called()
                report.assert_called_once()
            with patch("sys.stderr", new_callable=io.StringIO) as errors:
                self.assertEqual(cli.main(["--list"]), 1)
                self.assertIn("无法读取或备份配置", errors.getvalue())
