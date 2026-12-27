"""python -m unittest verify.test_library_path  （无窗口、不联网、不注册热键）"""

import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from hca import ui


class LibraryPathTest(unittest.TestCase):
    def setUp(self):
        self.app = SimpleNamespace(var_lib=Mock(), _modal=Mock())
        self.app.lib_path = lambda: ui.App.lib_path(self.app)

    def test_relative_path_uses_program_directory(self):
        root = Path.cwd() / "程序目录"
        self.app.var_lib.get.return_value = " 我的曲库 "
        with patch.object(ui, "ROOT", root):
            self.assertEqual(Path(self.app.lib_path()), root / "我的曲库")

    def test_absolute_path_kept(self):
        folder = Path.cwd() / "外部 曲库"
        self.app.var_lib.get.return_value = str(folder)
        self.assertEqual(Path(self.app.lib_path()), folder)

    def test_empty_path_cannot_scan_working_directory(self):
        self.app.var_lib.get.return_value = "   "
        self.app.player = SimpleNamespace(is_running=False)
        with patch.object(ui.library, "list_library_all") as scan:
            ui.App.refresh_library(self.app)
            scan.assert_not_called()
        self.app._modal.assert_called_once()

    def test_empty_path_cannot_queue_download(self):
        self.app.var_lib.get.return_value = ""
        self.app.on_tree = Mock()
        self.app.on_tree.selection.return_value = ["test"]
        self.app._net_run = Mock()
        ui.App.on_download(self.app)
        self.app._net_run.assert_not_called()
        self.app._modal.assert_called_once()

    def test_empty_path_does_not_overwrite_previous_setting(self):
        app = self.app
        app.var_lib.get.return_value = "   "
        app.cfg = {"lib_dir": "旧曲库"}
        app.cfg_path = Path("unused.json")
        app.var_map = app.var_hotkeys = app.var_park = Mock()
        app.glass_info, app.lbl_glass = {}, Mock()
        with patch.object(ui.cfgmod, "save") as save:
            ui.App._sync_settings(app)
            save.assert_called_once_with(app.cfg_path, app.cfg)
        self.assertEqual(app.cfg["lib_dir"], "旧曲库")
