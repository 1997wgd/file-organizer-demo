"""Tests for main.py — uses a temporary directory, no real files are touched."""

import json
import shutil
import tempfile
import unittest
from pathlib import Path

from main import (
    CATEGORIES,
    LOG_FILENAME,
    apply_moves,
    collect_moves,
    get_category,
    safe_dest,
    undo_moves,
)


class TestGetCategory(unittest.TestCase):
    def test_image_extensions(self):
        for ext in (".jpg", ".jpeg", ".png", ".gif", ".svg", ".webp"):
            with self.subTest(ext=ext):
                self.assertEqual(get_category(Path(f"file{ext}")), "images")

    def test_video_extensions(self):
        for ext in (".mp4", ".avi", ".mkv", ".mov"):
            with self.subTest(ext=ext):
                self.assertEqual(get_category(Path(f"file{ext}")), "videos")

    def test_document_extensions(self):
        for ext in (".pdf", ".doc", ".docx", ".txt", ".xlsx", ".csv"):
            with self.subTest(ext=ext):
                self.assertEqual(get_category(Path(f"file{ext}")), "documents")

    def test_archive_extensions(self):
        for ext in (".zip", ".rar", ".7z", ".tar", ".gz"):
            with self.subTest(ext=ext):
                self.assertEqual(get_category(Path(f"file{ext}")), "archives")

    def test_code_extensions(self):
        for ext in (".py", ".js", ".ts", ".html", ".css", ".java", ".go", ".rs"):
            with self.subTest(ext=ext):
                self.assertEqual(get_category(Path(f"file{ext}")), "code")

    def test_unknown_extension_returns_others(self):
        self.assertEqual(get_category(Path("file.xyz123")), "others")
        self.assertEqual(get_category(Path("file.unknown")), "others")

    def test_case_insensitive(self):
        self.assertEqual(get_category(Path("FILE.JPG")), "images")
        self.assertEqual(get_category(Path("FILE.MP4")), "videos")
        self.assertEqual(get_category(Path("FILE.PDF")), "documents")


class TestCollectMoves(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def _touch(self, name: str) -> Path:
        p = self.tmp / name
        p.touch()
        return p

    def test_collects_files_with_correct_destinations(self):
        self._touch("photo.jpg")
        self._touch("report.pdf")
        self._touch("script.py")
        moves = collect_moves(self.tmp)
        dests = {m[1].parent.name for m in moves}
        self.assertIn("images", dests)
        self.assertIn("documents", dests)
        self.assertIn("code", dests)

    def test_ignores_subdirectories(self):
        (self.tmp / "subdir").mkdir()
        moves = collect_moves(self.tmp)
        self.assertEqual(moves, [])

    def test_empty_directory_returns_no_moves(self):
        moves = collect_moves(self.tmp)
        self.assertEqual(moves, [])

    def test_unknown_file_goes_to_others(self):
        self._touch("mystery.xyz")
        moves = collect_moves(self.tmp)
        self.assertEqual(len(moves), 1)
        self.assertEqual(moves[0][1].parent.name, "others")

    def test_file_count_matches(self):
        self._touch("a.jpg")
        self._touch("b.mp4")
        self._touch("c.pdf")
        self._touch("d.xyz")
        moves = collect_moves(self.tmp)
        self.assertEqual(len(moves), 4)

    def test_log_file_is_skipped(self):
        self._touch(LOG_FILENAME)
        moves = collect_moves(self.tmp)
        self.assertEqual(moves, [])


class TestSafeDest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_returns_path_unchanged_when_free(self):
        p = self.tmp / "file.txt"
        self.assertEqual(safe_dest(p), p)

    def test_appends_counter_on_collision(self):
        p = self.tmp / "file.txt"
        p.touch()
        result = safe_dest(p)
        self.assertEqual(result.name, "file_1.txt")

    def test_increments_counter_until_free(self):
        p = self.tmp / "file.txt"
        p.touch()
        (self.tmp / "file_1.txt").touch()
        result = safe_dest(p)
        self.assertEqual(result.name, "file_2.txt")


class TestApplyMoves(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def _touch(self, name: str) -> Path:
        p = self.tmp / name
        p.touch()
        return p

    def test_files_are_actually_moved(self):
        self._touch("photo.jpg")
        self._touch("report.pdf")
        moves = collect_moves(self.tmp)
        apply_moves(moves, self.tmp)
        self.assertTrue((self.tmp / "images" / "photo.jpg").exists())
        self.assertTrue((self.tmp / "documents" / "report.pdf").exists())
        self.assertFalse((self.tmp / "photo.jpg").exists())
        self.assertFalse((self.tmp / "report.pdf").exists())

    def test_name_collision_is_handled(self):
        self._touch("photo.jpg")
        dest_dir = self.tmp / "images"
        dest_dir.mkdir()
        (dest_dir / "photo.jpg").touch()
        moves = collect_moves(self.tmp)
        apply_moves(moves, self.tmp)
        self.assertTrue((dest_dir / "photo.jpg").exists())
        self.assertTrue((dest_dir / "photo_1.jpg").exists())

    def test_destination_directories_are_created(self):
        self._touch("clip.mp4")
        moves = collect_moves(self.tmp)
        apply_moves(moves, self.tmp)
        self.assertTrue((self.tmp / "videos").is_dir())

    def test_log_file_is_created(self):
        self._touch("photo.jpg")
        moves = collect_moves(self.tmp)
        apply_moves(moves, self.tmp)
        self.assertTrue((self.tmp / LOG_FILENAME).exists())

    def test_log_contains_correct_entries(self):
        self._touch("photo.jpg")
        moves = collect_moves(self.tmp)
        apply_moves(moves, self.tmp)
        data = json.loads((self.tmp / LOG_FILENAME).read_text(encoding="utf-8"))
        self.assertEqual(len(data["moves"]), 1)
        self.assertIn("src", data["moves"][0])
        self.assertIn("dst", data["moves"][0])
        self.assertIn("timestamp", data)

    def test_log_has_all_entries(self):
        self._touch("a.jpg")
        self._touch("b.pdf")
        self._touch("c.py")
        moves = collect_moves(self.tmp)
        apply_moves(moves, self.tmp)
        data = json.loads((self.tmp / LOG_FILENAME).read_text(encoding="utf-8"))
        self.assertEqual(len(data["moves"]), 3)


class TestUndoMoves(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def _touch(self, name: str) -> Path:
        p = self.tmp / name
        p.touch()
        return p

    def _apply(self, *names: str):
        for name in names:
            self._touch(name)
        moves = collect_moves(self.tmp)
        apply_moves(moves, self.tmp)

    def test_undo_restores_files_to_original_locations(self):
        self._apply("photo.jpg", "report.pdf")
        undo_moves(self.tmp)
        self.assertTrue((self.tmp / "photo.jpg").exists())
        self.assertTrue((self.tmp / "report.pdf").exists())
        self.assertFalse((self.tmp / "images" / "photo.jpg").exists())
        self.assertFalse((self.tmp / "documents" / "report.pdf").exists())

    def test_undo_removes_log_file(self):
        self._apply("photo.jpg")
        undo_moves(self.tmp)
        self.assertFalse((self.tmp / LOG_FILENAME).exists())

    def test_undo_removes_empty_category_dirs(self):
        self._apply("photo.jpg")
        undo_moves(self.tmp)
        self.assertFalse((self.tmp / "images").exists())

    def test_undo_skips_missing_destination(self):
        self._apply("photo.jpg")
        # Manually delete the moved file to simulate it being gone
        (self.tmp / "images" / "photo.jpg").unlink()
        # Should not raise; missing file is skipped
        undo_moves(self.tmp)
        self.assertFalse((self.tmp / LOG_FILENAME).exists())

    def test_undo_does_not_overwrite_existing_file_at_source(self):
        self._apply("photo.jpg")
        # Put a different file back at the original location
        (self.tmp / "photo.jpg").touch()
        undo_moves(self.tmp)
        # Both the pre-existing file and the restored file should exist
        self.assertTrue((self.tmp / "photo.jpg").exists())
        self.assertTrue((self.tmp / "photo_1.jpg").exists())

    def test_undo_no_log_prints_message(self):
        # Should not raise when log is absent
        undo_moves(self.tmp)

    def test_full_roundtrip(self):
        names = ["a.jpg", "b.pdf", "c.py", "d.zip", "note.txt"]
        for name in names:
            self._touch(name)
        moves = collect_moves(self.tmp)
        apply_moves(moves, self.tmp)
        # Verify files were moved
        for name in names:
            self.assertFalse((self.tmp / name).exists())
        # Undo
        undo_moves(self.tmp)
        # Verify all files are back
        for name in names:
            self.assertTrue((self.tmp / name).exists())
        # Log is cleaned up
        self.assertFalse((self.tmp / LOG_FILENAME).exists())


class TestCategories(unittest.TestCase):
    def test_no_overlapping_extensions(self):
        seen = {}
        for cat, exts in CATEGORIES.items():
            for ext in exts:
                self.assertNotIn(
                    ext, seen,
                    f"Extension '{ext}' appears in both '{seen.get(ext)}' and '{cat}'"
                )
                seen[ext] = cat


if __name__ == "__main__":
    unittest.main(verbosity=2)
