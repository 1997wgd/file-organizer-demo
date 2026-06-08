# File Organizer

A Python command-line tool that sorts files in a directory into categorized subdirectories, with full undo support.

## Requirements

Python 3.10+, no third-party dependencies.

## Usage

### Dry-run (default)

Preview which files would be moved without touching anything:

```bash
python main.py
python main.py /path/to/some/directory
```

### Apply

Move files into categorized subdirectories. A `move_log.json` is saved before any file is touched:

```bash
python main.py --apply
python main.py /path/to/some/directory --apply
```

### Undo

Reverse the last `--apply` using `move_log.json`. Empty category directories are removed and the log is deleted on success:

```bash
python main.py --undo
python main.py /path/to/some/directory --undo
```

> `--apply` and `--undo` are mutually exclusive.

## Categories

| Folder      | Extensions                                              |
|-------------|----------------------------------------------------------|
| `images`    | jpg jpeg png gif bmp svg webp tiff ico raw heic          |
| `videos`    | mp4 avi mkv mov wmv flv webm m4v mpeg mpg               |
| `documents` | pdf doc docx txt xls xlsx ppt pptx odt csv rtf epub     |
| `archives`  | zip tar gz rar 7z bz2 xz                                |
| `code`      | py js ts html css java c cpp go rs rb php sh bat ps1 …  |
| `others`    | anything that doesn't match the above                    |

## move_log.json

Created automatically in the target directory on every `--apply`. Format:

```json
{
  "timestamp": "2026-06-08T14:00:00",
  "moves": [
    {"src": "/path/to/photo.jpg", "dst": "/path/to/images/photo.jpg"}
  ]
}
```

The log is deleted automatically after a successful `--undo`.

## Name collision handling

If a file already exists at the destination (during `--apply`) or at the source (during `--undo`), a numeric suffix is appended (`photo_1.jpg`, `photo_2.jpg`, …) rather than overwriting.

## Examples

```
$ python main.py ~/Downloads

Dry-run — 5 file(s) would be moved:

  [archives]
    backup.zip  →  archives/backup.zip
  [documents]
    report.pdf  →  documents/report.pdf
  [images]
    photo.jpg   →  images/photo.jpg
    logo.png    →  images/logo.png
  [videos]
    clip.mp4    →  videos/clip.mp4

Run with --apply to execute these moves.

$ python main.py ~/Downloads --apply
  Log saved: move_log.json

  Moved: backup.zip  →  archives/backup.zip
  ...
Done — 5 file(s) moved.

$ python main.py ~/Downloads --undo
Undoing 5 move(s) logged at 2026-06-08T14:00:00:

  Restored: archives/backup.zip  →  backup.zip
  ...
Done — 5 restored, 0 skipped.
```

## Running tests

```bash
python test_main.py
```
