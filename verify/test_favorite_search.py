"""Exercise the favorites panel without starting the player or opening any files."""

import copy
import tkinter as tk
import unittest
from unittest.mock import Mock, patch

from hca import ui


class FavoriteSearchTests(unittest.TestCase):
    def setUp(self):
        # Build only the isolated panel. App.__init__ would also start global hotkeys.
        app = self.app = ui.App.__new__(ui.App)
        tk.Tk.__init__(app)
        app.withdraw()
        self.addCleanup(app.destroy)
        app.canvas = tk.Canvas(app)
        app._frames = {}
        app.cfg = {"favorites": [
            {"name": "练习", "songs": ["Alpha.txt", "缺失.txt"]},
            {"name": "周末", "songs": ["BETA.txt", "缺失.txt"]},
        ]}
        app.files = ["A/Alpha.txt", "B/BETA.txt", "C/未分组.txt"]
        app.fav_view = ""
        app._build_page_manage()
        app._fav_reload_right()
        app.update_idletasks()
        self.tree = app.fav_songs

    def test_search_by_name_folder_and_missing_record(self):
        app = self.app
        before = copy.deepcopy(app.cfg)
        self.assertEqual(len(self.tree.get_children()), 4)
        app.fav_query.set("  ALPhA  ")
        self.assertEqual(self.tree.get_children(), ("A/Alpha.txt",))
        app.fav_query.set("周末")
        self.assertEqual(self.tree.get_children(), ("B/BETA.txt", "miss::缺失.txt"))
        app.fav_missing.set(True)
        app._filter_favorites()
        self.assertEqual(self.tree.get_children(), ("miss::缺失.txt",))
        app.fav_query.set("不存在")
        self.assertEqual(self.tree.get_children(), ())
        self.assertEqual(app.fav_count.cget("text"), "没有匹配项")
        app._clear_fav_filter()
        self.assertEqual(len(self.tree.get_children()), 4)
        self.assertEqual(before, app.cfg)

    def test_hidden_selection_cannot_be_used_by_batch_actions(self):
        app = self.app
        self.tree.selection_set(*self.tree.get_children())
        self.tree.focus("A/Alpha.txt")
        app.fav_query.set("beta")
        self.assertEqual(app._fav_sel_paths(), ["B/BETA.txt"])
        self.assertEqual(app._fav_sel_basenames(), ["BETA.txt"])
        self.assertNotEqual(self.tree.focus(), "A/Alpha.txt")
        app._clear_fav_filter()
        self.assertEqual(self.tree.selection(), ("B/BETA.txt",))

    def test_filter_controls_do_not_trigger_player_shortcuts(self):
        app = self.app
        handlers = {}
        with patch.object(app, "bind_all", side_effect=lambda key, callback: handlers.update({key: callback})):
            app.bind_shortcuts()
        app.toggle_play = Mock()
        app.step_song = Mock()
        app.nudge_rate = Mock()
        for field in (app.fav_search, app.fav_missing_check):
            with patch.object(app, "focus_get", return_value=field):
                for key in ("<space>", "<Left>", "<Right>", "<Up>", "<Down>"):
                    self.assertIsNone(handlers[key](None))
        app.toggle_play.assert_not_called()
        app.step_song.assert_not_called()
        app.nudge_rate.assert_not_called()
        app.fav_missing_check.invoke()
        self.assertEqual(self.tree.get_children(), ("miss::缺失.txt",))

    def test_refresh_and_switch_folder_keep_filter_and_drop_detached_rows(self):
        app = self.app
        app.fav_query.set("缺失")
        app.fav_view = "练习"
        app._fav_reload_right()
        self.assertEqual(self.tree.get_children(), ("miss::缺失.txt",))
        self.assertFalse(self.tree.exists("B/BETA.txt"))
        app.files.append("A/缺失.txt")
        app._fav_reload_right()
        self.assertEqual(self.tree.get_children(), ("A/缺失.txt",))
        self.assertFalse(self.tree.exists("miss::缺失.txt"))
        app._clear_fav_filter()
        self.assertEqual(self.tree.get_children(), ("A/Alpha.txt", "A/缺失.txt"))
