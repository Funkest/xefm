# Share

English \| [日本語](SHARE_FEATURE.ja.md)

**Share** sends files to another app through the system's share sheet, the
same one Finder's, Explorer's and the Android Files app's **Share** open:
mail, messages, AirDrop, Nearby Sharing, Quick Share, a cloud drive, or
whatever the apps you have installed offer. Where the files go is chosen in the
sheet, not in XeFM.

To open a file in another app instead, use **File → Open With ▸ Default App**
or [Open With](OPEN_WITH_FEATURE.md).

## Using it

Choose **File → Share…**, or **Share…** in the
[context menu](CONTEXT_MENU_FEATURE.md), or run `share_files` from the
[command palette](COMMAND_PALETTE_FEATURE.md). It has no key in any keymap
preset; give it one in `KEY_BINDINGS` if you use it often (see
[Key Bindings](KEY_BINDINGS_FEATURE.md)).

The selected files are shared, or the file under the cursor when nothing is
selected. Several files go in one share. On macOS the sheet hangs from the
cursor row; Windows and Android place it themselves.

Only files on disk can be shared. Directories are skipped, and so are files in
an archive or on a remote location (`ssh://`, `s3://`); the log names each one
left out. To share one of those, copy it to a local folder first.

## Where it is available

| | Share |
|---|---|
| Desktop app on macOS | yes |
| Desktop app on Windows | yes |
| XeFM Pocket (Android) | yes |
| Terminal app (any platform) | no |

The terminal app has no window to show a share sheet over, so **Share…** is
left out of its menus, the help and the command palette.
