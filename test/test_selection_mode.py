"""Selection mode: marking by touch (#1155). While a pane's mode is on, a tap
(a plain click) toggles a row's mark instead of moving the cursor, the range
button arms the next tap to mark a span, and the touch bar holds the
selection's buttons. The mode ends with done, Back, leaving the directory, or
the last mark going.

Run with: python -m pytest test/test_selection_mode.py -v
"""

import os

import pytest
from puikit.backends import create_backend

from xefm import app as xefm_app
from xefm import hint_bar
from xefm.state_manager import XeFMStateManager
from test_control_panel import _touch_app  # noqa: F401


@pytest.fixture
def app(tmp_path):
    root = os.path.realpath(str(tmp_path / "root"))
    os.mkdir(root)
    os.mkdir(os.path.join(root, "sub"))
    for name in ("a.txt", "b.txt", "c.txt", "d.txt"):
        with open(os.path.join(root, name), "w") as f:
            f.write(name)
    sm = XeFMStateManager(db_path=str(tmp_path / "state.db"))
    backend = create_backend("memory")
    backend.open()
    a = xefm_app.XeFMApp(backend, root, root, left_provided=True, right_provided=True,
                         state_manager=sm)
    a.file_monitor.stop_monitoring()
    a.file_monitor.enabled = False
    a._settle_listings()
    yield a
    a._settle_listings()
    backend.close()


def _idx(app, name):
    return [f.name for f in app.pane("left")["files"]].index(name)


def _marked(app):
    return sorted(os.path.basename(p) for p in app.pane("left")["selected_files"])


def _tap(app, name, clicks=1):
    app._on_click("left", _idx(app, name), frozenset(), clicks)


def test_a_tap_marks_in_selection_mode(app):
    app.dispatch("selection_mode")
    assert app.selecting(app.pane("left"))
    _tap(app, "a.txt")
    _tap(app, "c.txt")
    assert _marked(app) == ["a.txt", "c.txt"]
    assert app.pane("left")["focused_index"] == _idx(app, "c.txt")
    _tap(app, "c.txt", clicks=2)    # the second tap of a double tap unmarks
    assert _marked(app) == ["a.txt"]


def test_a_tap_on_a_directory_marks_it_rather_than_opening_it(app):
    root = str(app.pane("left")["path"])
    app.dispatch("selection_mode")
    _tap(app, "sub", clicks=2)
    app._settle_listings()
    assert str(app.pane("left")["path"]) == root


def test_without_the_mode_a_tap_only_moves_the_cursor(app):
    _tap(app, "a.txt")
    assert _marked(app) == []


def test_the_range_marks_from_the_last_marked_row_to_the_tap(app):
    app.dispatch("selection_mode")
    _tap(app, "a.txt")
    app.dispatch("selection_range")
    _tap(app, "d.txt")
    assert _marked(app) == ["a.txt", "b.txt", "c.txt", "d.txt"]
    # Armed once: the next tap toggles again.
    _tap(app, "b.txt")
    assert _marked(app) == ["a.txt", "c.txt", "d.txt"]


def test_the_range_button_turns_the_mode_on_and_starts_at_the_cursor(app):
    app.pane("left")["focused_index"] = _idx(app, "b.txt")
    app.dispatch("selection_range")
    assert app.selecting(app.pane("left"))
    _tap(app, "d.txt")
    assert _marked(app) == ["b.txt", "c.txt", "d.txt"]


def test_done_keeps_the_marks(app):
    app.dispatch("selection_mode")
    _tap(app, "a.txt")
    app.dispatch("selection_mode")
    assert not app.selecting(app.pane("left"))
    assert _marked(app) == ["a.txt"]
    _tap(app, "b.txt")
    assert _marked(app) == ["a.txt"], "a tap moves the cursor again"


def test_the_mode_ends_when_the_last_mark_goes(app):
    app.dispatch("selection_mode")
    _tap(app, "a.txt")
    app.dispatch("unselect_all")     # as a copy, move or delete does
    assert not app.selecting(app.pane("left"))


def test_the_mode_stays_on_before_anything_is_marked(app):
    app.dispatch("selection_mode")
    assert app.selecting(app.pane("left"))
    assert app.selecting(app.pane("left"))


def test_leaving_the_directory_ends_the_mode(app):
    app.dispatch("selection_mode")
    app._go_to_dir(app.pane("left"), app.pane("left")["files"][_idx(app, "sub")], None)
    app._settle_listings()
    assert not app.selecting(app.pane("left"))


def test_the_mode_is_the_panes_own(app):
    app.dispatch("selection_mode")
    assert not app.selecting(app.pane("right"))


def test_back_ends_the_mode_before_leaving(app, monkeypatch):
    hidden = []
    monkeypatch.setattr(app.backend.main_window, "hide", lambda: hidden.append(True),
                        raising=False)
    app.dispatch("selection_mode")
    _tap(app, "a.txt")
    app._on_back()
    assert not app.selecting(app.pane("left")) and not hidden
    assert _marked(app) == ["a.txt"]
    app._on_back()
    assert hidden


def test_the_footer_says_the_mode_is_on(app):
    def text():
        app.panel.render()
        return "\n".join(app.backend.snapshot())
    assert "Selecting" not in text()
    app.dispatch("selection_mode")
    assert "Selecting: a tap marks" in text()
    app.dispatch("selection_range")
    assert "Selecting: tap the range's end" in text()


# --- the touch bar ------------------------------------------------------------


@pytest.fixture
def touch(tmp_path):
    a = _touch_app(tmp_path)
    a.panel.render()
    yield a
    a._settle_listings()
    a.backend.close()
    hint_bar.set_touch(None)


def test_the_touch_bar_offers_the_mode(touch):
    actions = [row[0] for row in touch.status._TOUCH_HINTS]
    assert "selection_mode" in actions


def test_the_touch_bar_holds_the_selections_buttons_in_the_mode(touch):
    touch.dispatch("selection_mode")
    parts = touch.status._parts()
    labels = [h.label for h in parts]
    assert labels[:4] == ["done", "range", "all", "none"]
    assert parts[0].icon == "done"
    touch.dispatch("selection_mode")
    assert "done" not in [h.label for h in touch.status._parts()]
