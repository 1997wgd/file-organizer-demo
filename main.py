#!/usr/bin/env python3
"""File organizer: sorts files in a directory into categorized subdirectories."""

import argparse
import json
import shutil
from datetime import datetime
from pathlib import Path

CATEGORIES = {
    "images":    {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".svg", ".webp", ".tiff", ".ico", ".raw", ".heic"},
    "videos":    {".mp4", ".avi", ".mkv", ".mov", ".wmv", ".flv", ".webm", ".m4v", ".mpeg", ".mpg"},
    "documents": {".pdf", ".doc", ".docx", ".txt", ".xls", ".xlsx", ".ppt", ".pptx", ".odt", ".csv", ".rtf", ".epub"},
    "archives":  {".zip", ".tar", ".gz", ".rar", ".7z", ".bz2", ".xz", ".tar.gz", ".tar.bz2"},
    "code":      {".py", ".js", ".ts", ".html", ".css", ".java", ".c", ".cpp", ".h", ".go", ".rs",
                  ".rb", ".php", ".sh", ".bat", ".ps1", ".json", ".yaml", ".yml", ".toml", ".xml",
                  ".sql", ".r", ".kt", ".swift", ".m", ".cs", ".lua", ".dart", ".scala"},
}

LOG_FILENAME = "move_log.json"


def get_category(file: Path) -> str:
    ext = file.suffix.lower()
    for category, extensions in CATEGORIES.items():
        if ext in extensions:
            return category
    return "others"


def collect_moves(target_dir: Path) -> list[tuple[Path, Path]]:
    """Return a list of (source, destination) pairs for all files to be moved."""
    moves = []
    for item in target_dir.iterdir():
        if not item.is_file():
            continue
        if item.resolve() == Path(__file__).resolve():
            continue
        if item.name == LOG_FILENAME:
            continue
        category = get_category(item)
        dest_dir = target_dir / category
        dest = dest_dir / item.name
        if item.parent.resolve() == dest_dir.resolve():
            continue
        moves.append((item, dest))
    return moves


def safe_dest(path: Path) -> Path:
    """Return path unchanged, or a counter-suffixed variant if path already exists."""
    if not path.exists():
        return path
    counter = 1
    while True:
        candidate = path.with_stem(f"{path.stem}_{counter}")
        if not candidate.exists():
            return candidate
        counter += 1


def print_plan(moves: list[tuple[Path, Path]], target_dir: Path) -> None:
    if not moves:
        print("Nothing to organize — no files found in the target directory.")
        return

    by_category: dict[str, list[tuple[Path, Path]]] = {}
    for src, dst in moves:
        cat = dst.parent.name
        by_category.setdefault(cat, []).append((src, dst))

    print(f"Dry-run — {len(moves)} file(s) would be moved:\n")
    for cat in sorted(by_category):
        print(f"  [{cat}]")
        for src, dst in by_category[cat]:
            print(f"    {src.name}  →  {dst.relative_to(target_dir)}")
    print("\nRun with --apply to execute these moves.")


def save_log(target_dir: Path, moves: list[tuple[Path, Path]]) -> Path:
    log_path = target_dir / LOG_FILENAME
    data = {
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "moves": [{"src": str(src), "dst": str(dst)} for src, dst in moves],
    }
    log_path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    return log_path


def apply_moves(moves: list[tuple[Path, Path]], target_dir: Path) -> None:
    if not moves:
        print("Nothing to organize.")
        return

    log_path = save_log(target_dir, moves)
    print(f"  Log saved: {log_path.name}\n")

    moved = 0
    for src, dst in moves:
        dst.parent.mkdir(parents=True, exist_ok=True)
        final_dst = safe_dest(dst)
        shutil.move(str(src), str(final_dst))
        print(f"  Moved: {src.name}  →  {final_dst.relative_to(target_dir)}")
        moved += 1

    print(f"\nDone — {moved} file(s) moved.")


def undo_moves(target_dir: Path) -> None:
    log_path = target_dir / LOG_FILENAME
    if not log_path.exists():
        print(f"No move log found at: {log_path}")
        return

    data = json.loads(log_path.read_text(encoding="utf-8"))
    entries = data.get("moves", [])
    if not entries:
        print("Move log is empty — nothing to undo.")
        return

    print(f"Undoing {len(entries)} move(s) logged at {data.get('timestamp', '?')}:\n")
    restored = skipped = 0
    for entry in reversed(entries):
        src = Path(entry["src"])
        dst = Path(entry["dst"])
        if not dst.exists():
            print(f"  Skip (not found): {dst.name}")
            skipped += 1
            continue
        src.parent.mkdir(parents=True, exist_ok=True)
        final_src = safe_dest(src)
        shutil.move(str(dst), str(final_src))
        print(f"  Restored: {dst.relative_to(target_dir)}  →  {final_src.name}")
        restored += 1

    # Clean up now-empty category directories
    for entry in entries:
        d = Path(entry["dst"]).parent
        if d.is_dir() and not any(d.iterdir()):
            d.rmdir()

    log_path.unlink()
    print(f"\nDone — {restored} restored, {skipped} skipped.")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Organize files in a directory by type.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Categories:
  images    jpg jpeg png gif bmp svg webp tiff ico raw heic
  videos    mp4 avi mkv mov wmv flv webm m4v mpeg mpg
  documents pdf doc docx txt xls xlsx ppt pptx odt csv rtf epub
  archives  zip tar gz rar 7z bz2 xz
  code      py js ts html css java c cpp go rs rb php sh bat ps1 ...
  others    everything else
        """,
    )
    parser.add_argument(
        "directory",
        nargs="?",
        default=".",
        help="Directory to organize (default: current directory)",
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Actually move files (default is dry-run)",
    )
    parser.add_argument(
        "--undo",
        action="store_true",
        help="Reverse the last --apply using move_log.json",
    )
    args = parser.parse_args()

    if args.apply and args.undo:
        parser.error("--apply and --undo are mutually exclusive")

    target_dir = Path(args.directory).resolve()
    if not target_dir.is_dir():
        parser.error(f"Not a directory: {target_dir}")

    if args.undo:
        undo_moves(target_dir)
    elif args.apply:
        moves = collect_moves(target_dir)
        apply_moves(moves, target_dir)
    else:
        moves = collect_moves(target_dir)
        print_plan(moves, target_dir)


if __name__ == "__main__":
    main()
