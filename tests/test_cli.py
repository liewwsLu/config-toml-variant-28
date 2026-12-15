"""Проверки запуска конвертера из командной строки."""

from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import tomllib
import unittest


PROJECT = Path(__file__).resolve().parents[1]


class CliTests(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, "-X", "utf8", "-m", "src.main", *args],
            cwd=PROJECT, capture_output=True, encoding="utf-8", check=False,
        )

    def test_paths_with_spaces_and_utf8_bom(self):
        with TemporaryDirectory() as directory:
            source = Path(directory) / "учебный язык.cfg"
            output = Path(directory) / "выходной файл.toml"
            source.write_text('note <- @"Привет"', encoding="utf-8-sig")
            result = self.run_cli("--input", source, "--output", output)
            self.assertEqual(result.returncode, 0, result.stderr)
            with output.open("rb") as stream:
                self.assertEqual(tomllib.load(stream), {"note": "Привет"})

    def test_error_reports_file_and_position(self):
        with TemporaryDirectory() as directory:
            source = Path(directory) / "invalid.cfg"
            output = Path(directory) / "existing.toml"
            source.write_text("a <- 0o1\nb <- .{c}.", encoding="utf-8")
            output.write_text("saved = 1", encoding="utf-8")
            result = self.run_cli("-i", source, "-o", output)
            self.assertEqual(result.returncode, 1)
            self.assertIn(f"{source}:2:8: неизвестная", result.stderr)
            self.assertEqual(output.read_text(encoding="utf-8"), "saved = 1")

    def test_required_options_and_missing_source(self):
        self.assertEqual(self.run_cli().returncode, 2)
        with TemporaryDirectory() as directory:
            source = Path(directory) / "missing.cfg"
            output = Path(directory) / "output.toml"
            result = self.run_cli("-i", source, "-o", output)
            self.assertEqual(result.returncode, 1)
            self.assertIn("Ошибка файла", result.stderr)
            self.assertFalse(output.exists())
