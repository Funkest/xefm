# Share — Implementation

From the follow-up of [#1155](https://github.com/crftwr/xefm/issues/1155)
(Android preview), made for every platform rather than Android alone.
User-facing behavior is in [`doc/SHARE_FEATURE.md`](../SHARE_FEATURE.md). The
OS side is PuiKit's `os_share` capability and `Panel.share_files`
(PuiKit `docs/drag_drop.md`, "The share sheet"; @preview there).

## Share is not Open With

Open With hands a file to the app that *opens* it (`ACTION_VIEW` on Android,
`open` / ShellExecute / `xdg-open` elsewhere). Share hands files to an app
that *sends* them somewhere - several at once, chosen in the platform's sheet.
On Android the opening half was already there (**Open With > Default App**,
through `PocketProvider`, #1059); what #1155 lacked was `ACTION_SEND`.

## The pieces

| Where | What |
|---|---|
| `XeFMApp.share_files` (`xefm/app.py`) | the action: local, non-directory files of `_selected_or_focused`, as Open With takes them; logs what it leaves out |
| `XeFMApp._can_share` | `os_share` on the backend's capabilities; gates the File menu item, the item context menu, `_BACKEND_GATED` (help + palette) |
| `FilePane.row_rect` (`xefm/file_pane.py`) | the cursor row's rect in screen base units, the anchor a popover points at; None when scrolled out of view |
| PuiKit `MacOSBackend.share_files` | `NSSharingServicePicker`, shown from the anchor rect below the row |
| PuiKit `WindowsBackend.share_files` | `_win32_share.share`: WinRT `DataTransferManager` via `IDataTransferManagerInterop` - `StorageFile`s handed over in the window's `DataRequested` handler |
| PuiKit `AndroidBackend.share_files` | a `share` bridge message with the paths |
| `MainActivity.share` (`android_app/.../MainActivity.kt`) | `ACTION_SEND` / `ACTION_SEND_MULTIPLE` chooser, `content://` URIs from `PocketProvider`, `ClipData` + `FLAG_GRANT_READ_URI_PERMISSION` |

## Decisions

- **No terminal or web backend support.** A share sheet needs a native window
  to belong to; a terminal has none, and the web backend's browser may be on
  another machine, so Web Share would have to ship each file's bytes there.
  `os_share` is off on both and the command is left out (not greyed) - the
  same rule as Reveal in File Manager on Android. This is the parity
  exception the core rules ask to write down (decided 2026-12-12).
- **Directories are skipped** everywhere, though AirDrop takes a folder:
  Windows and Android sheets take files only, and one rule for all reads
  better than a per-platform one.
- **Remote and in-archive files are skipped**, as in Open With. Fetching them
  to a temporary file first is possible later (the sheet is asynchronous, so
  the temporary copy would have to outlive the call with no signal for when
  the target app is done with it).
- **Windows: `DataTransferManager`, not Explorer's shell verb.** Invoking
  `Windows.ModernShare` on the files' `IContextMenu` was tried first and
  fails with "invalid window handle" (0x80070578) from any window that is
  not an Explorer view, foreground or not. The WinRT route is the one
  Microsoft documents for desktop apps; in raw ctypes (PuiKit's Windows
  backend takes no `comtypes` or `pywinrt`) it needs two hand-built objects,
  the `DataRequested` handler and an `IIterable<IStorageItem>`. It also
  takes files of several folders at once. Checked in qa-win (Windows 11 ARM):
  the system sheet shows "a.txt + 1 item" with its targets.
- **iOS is in view.** PuiKit's call takes an anchor *rect*, not a point,
  because `UIActivityViewController`'s iPad popover needs a source rect; an
  iOS backend can implement `share_files` without an API change. The
  XeFM side needs nothing further.
- **No default key.** Share is reached from the menu and the context menu,
  like Open With's Choose App.

## Tests

`test/test_share_files.py` (the action with a fake app and panel; the gate;
`row_rect`). PuiKit's `tests/test_share_files.py` covers the Panel call, the
base default, `MemoryBackend.shared` and Android's bridge message. The sheets
themselves are OS UI no test can drive: macOS, Windows (qa-win) and Android
are checked by hand.
