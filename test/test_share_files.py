"""File > Share... (share_files): the selection goes to the platform's share
sheet (PuiKit's ``os_share``), left out where there is none (a terminal)."""

from puikit import PROFILE_TUI
from puikit.capability import CapabilityProfile

from xefm.app import XeFMApp


class FakeEntry:
    def __init__(self, path, *, directory=False):
        self._path = path
        self.name = path.rsplit("/", 1)[-1]
        self._directory = directory

    def is_dir(self):
        return self._directory

    def __str__(self):
        return self._path


class FakePanel:
    def __init__(self, shows=True):
        self.shares = []
        self.shows = shows

    def share_files(self, paths, anchor=None):
        self.shares.append((paths, anchor))
        return self.shows

    def render(self):
        pass


class FakeBackend:
    def __init__(self, share):
        self.capabilities = CapabilityProfile({**PROFILE_TUI, "os_share": share})


class FakeView:
    def row_rect(self, index):
        return (0.0, 3.0 + index, 40.0, 1.0)


class FakeApp:
    def __init__(self, targets, *, share=True, shows=True):
        self.targets = targets
        self.backend = FakeBackend(share)
        self.panel = FakePanel(shows)
        self.pane = {"path": "/x", "files": targets, "focused_index": 1}
        self.info, self.warned = [], []

    def active_pane(self):
        return self.pane

    def _selected_or_focused(self, pane):
        return self.targets

    def _active_view(self):
        return FakeView()

    def log_info(self, message):
        self.info.append(str(message))

    def log_warning(self, message):
        self.warned.append(str(message))

    _is_local = XeFMApp._is_local
    _files_label = staticmethod(XeFMApp._files_label)
    _can_share = XeFMApp._can_share
    share_files = XeFMApp.share_files


def test_the_files_go_to_the_sheet_hanging_from_the_cursor_row():
    app = FakeApp([FakeEntry("/x/a.jpg"), FakeEntry("/x/b.pdf")])
    app.share_files()
    assert app.panel.shares == [(["/x/a.jpg", "/x/b.pdf"], (0.0, 4.0, 40.0, 1.0))]
    assert app.info and not app.warned


def test_directories_and_remote_files_are_left_out():
    app = FakeApp([FakeEntry("/x/dir", directory=True), FakeEntry("ssh://host/a.txt"),
                   FakeEntry("/x/c.txt")])
    app.share_files()
    assert app.panel.shares[0][0] == ["/x/c.txt"]
    assert len(app.warned) == 2


def test_nothing_shareable_opens_no_sheet():
    app = FakeApp([FakeEntry("/x/dir", directory=True)])
    app.share_files()
    assert app.panel.shares == []


def test_a_sheet_the_platform_refused_is_logged():
    app = FakeApp([FakeEntry("/x/a.txt"), FakeEntry("/y/b.txt")], shows=False)
    app.share_files()
    assert app.warned and not app.info


def test_without_a_share_sheet_nothing_happens():
    app = FakeApp([FakeEntry("/x/a.txt")], share=False)
    app.share_files()
    assert app.panel.shares == []


def test_the_help_and_the_palette_leave_it_out_without_a_sheet():
    gate = XeFMApp._BACKEND_GATED["share_files"]
    assert gate(FakeApp([], share=True)) is True
    assert gate(FakeApp([], share=False)) is False


def test_an_app_without_a_backend_yet_has_no_sheet():
    assert XeFMApp._can_share(object()) is False


def test_the_row_rect_is_none_for_a_row_out_of_view():
    from xefm.file_pane import FilePane

    view = FilePane.__new__(FilePane)
    view._abs = (10.0, 2.0, 40.0, 10.0)
    view._margin_y = 0.0
    view._pitch = 1.0
    view.offset = 5
    assert view.row_rect(7) == (10.0, 4.0, 40.0, 1.0)
    assert view.row_rect(2) is None
    assert view.row_rect(20) is None


def test_it_is_a_built_in_action_with_a_description():
    from xefm import actions

    action = next(a for a in actions._FILER_ACTIONS if a.name == "share_files")
    assert action.description
