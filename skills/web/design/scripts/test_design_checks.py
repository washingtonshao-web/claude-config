"""page_check.py verdicts. No browser: pages and videos are small fakes.

    python -B skills/shared/design/scripts/test_design_checks.py
"""
import json
import sys
import types
import unittest
from io import StringIO
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import page_check as pc


class Video:
    """Answers film_sound's two questions. sound_from: seconds into the film where sound data starts, None for never."""
    def __init__(self, sound_from=0, duration=100, plays=True, counts=True, off=False, silent=False, seeks=True):
        self.__dict__.update(locals())
        self.t, self.bytes = 0.0, 0

    def evaluate(self, js, arg=None, timeout=None):
        if js == pc.PLAY_FROM:
            if arg is not None:
                self.t = self.duration * arg if self.seeks else 0
            return self.t
        if self.plays:
            self.t += .3
            if self.sound_from is not None and self.t >= self.sound_from:
                self.bytes += 900
        return {"file": "https://x/film.mp4", "t": self.t, "duration": self.duration, "bytes": self.bytes if self.counts else None,
                "off": self.off, "silent": self.silent}


def fake_page(evaluate, video=None):
    page = mock.MagicMock(url="http://x/index.html")
    page.evaluate.side_effect = evaluate
    page.locator.return_value.count.return_value = 0
    page.locator.return_value.nth.return_value = video
    return page


class Sound(unittest.TestCase):
    def film(self, **video):
        """check_film on a phone view, for a page with its own (not K.theater) player."""
        shown = {"i": 0, "w": 440, "h": 760, "playing": True, "t": 1, "bg": False}
        answers = {pc.PLAYER: {"x": 1, "y": 1}, pc.VIDEO: {"videos": [shown], "vw": 440, "vh": 760, "scrollY": 0}, "scrollY": 0}
        rep, out = pc.Report(), {}
        pc.check_film(fake_page(lambda js, *a: answers[js], Video(**video)), "phone", types.SimpleNamespace(open=None, views="phone"), rep, out)
        return rep, out

    def test_a_film_that_lost_its_sound_fails(self):
        rep, out = self.film(sound_from=None)
        self.assertEqual([f["id"] for f in rep.fails], ["film-sound-main"])
        self.assertEqual(out["film"]["sound"], {"file": "https://x/film.mp4", "sound": "none"})

    def test_sound_from_the_start_or_only_later_passes(self):
        for start in (0, 40):
            with self.subTest(start):
                rep, out = self.film(sound_from=start)
                self.assertEqual((rep.fails, rep.unfinished, out["film"]["sound"]["sound"]), ([], [], "yes"))

    def test_a_film_declared_silent_passes(self):
        rep, _ = self.film(sound_from=None, silent=True)
        self.assertEqual((rep.fails, rep.unfinished), ([], []))

    def test_what_could_not_be_measured_is_unfinished_not_passed(self):
        for case in ({"plays": False}, {"counts": False}, {"sound_from": None, "duration": None}, {"sound_from": None, "seeks": False}):
            with self.subTest(case):
                rep, out = self.film(**case)
                self.assertEqual((rep.fails, len(rep.unfinished), out["film"]["sound"]["sound"]), ([], 1, "未核"))

    def test_a_player_that_opens_muted_warns(self):
        self.assertEqual([w["id"] for w in self.film(off=True)[0].warns], ["film-sound-main"])


class Unfinished(unittest.TestCase):
    """A check that stops halfway is never a pass, and is kept apart from faults of the page."""
    def run_page(self, kind, main=False, **broken):
        page = fake_page(lambda js, *a: {"type": kind, "look": None, "why": None} if js == pc.META else 0)
        play = mock.MagicMock()
        play.return_value.__enter__.return_value.chromium.launch.return_value.new_context.return_value.new_page.return_value = page
        api = types.ModuleType("playwright.sync_api")
        api.sync_playwright, api.TimeoutError = play, TimeoutError
        board = types.ModuleType("board_check")
        board.run = mock.Mock(side_effect=broken.pop("board", None), return_value={"views": {}, "issues": []})
        checks = {name: mock.Mock(side_effect=broken.get(name)) for name in ("check_map", "check_film", "check_sheet", "probe_films", "items")}
        out = StringIO()
        with mock.patch.dict(sys.modules, {"playwright": types.ModuleType("playwright"), "playwright.sync_api": api, "board_check": board}), \
                mock.patch.multiple(pc, **checks), mock.patch.object(sys, "argv", ["page_check.py", "http://x/index.html"]), \
                mock.patch.object(sys, "stdout", out), self.assertRaises(SystemExit) as end:
            out.reconfigure = lambda **k: None
            pc.main()
        return json.loads(out.getvalue()), end.exception.code

    def test_every_check_that_stops_blocks_the_pass(self):
        for kind, name, where in (("map", "check_map", "desktop"), ("map", "check_sheet", "sheet"), ("report", "items", "desktop"),
                                  ("film", "check_film", "desktop"), ("canvas", "board", "board")):
            with self.subTest(name):
                got, code = self.run_page(kind, **{name: RuntimeError("lost the page")})
                self.assertFalse(got["pass"])
                self.assertEqual((got["fails"], code), ([], 3))
                self.assertEqual(got["unfinished"][0]["id"], where)
                self.assertIn("lost the page", got["unfinished"][0]["what"])

    def test_an_error_without_a_message_is_still_reported(self):
        got, _ = self.run_page("report", items=AssertionError())
        self.assertIn("AssertionError", got["unfinished"][0]["what"])

    def test_a_page_checked_to_the_end_passes(self):
        got, code = self.run_page("canvas")
        self.assertEqual((got["pass"], got["unfinished"], code), (True, [], 0))


if __name__ == "__main__":
    unittest.main()
