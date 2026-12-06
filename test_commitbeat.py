#!/usr/bin/env python3
# language: Python 3.10+, file: test_commitbeat.py, test: unittest, stdlib saja.
# *setiap test membuat repo git tempel sendiri dengan identitas & tanggal commit dikunci,
#  jadi hasil deterministik dan tidak menyentuh repo asli manapun.

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

import commitbeat


def run(repo: Path, *args: str, env: dict | None = None) -> None:
    merged = dict(os.environ, **(env or {}))
    proc = subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True, text=True, env=merged,
    )
    assert proc.returncode == 0, f"git {' '.join(args)} gagal: {proc.stderr}"


def make_repo(path: Path, commits: list[tuple[str, str]]) -> Path:
    """commits: list (subjek, tanggal YYYY-MM-DD)."""
    run(path, "init", "-q")
    run(path, "config", "user.name", "Tester")
    run(path, "config", "user.email", "tester@example.com")
    for i, (subject, day) in enumerate(commits):
        (path / f"file{i}.txt").write_text(f"isi {i}\n")
        run(path, "add", ".")
        env = {"GIT_AUTHOR_DATE": f"{day}T12:00:00", "GIT_COMMITTER_DATE": f"{day}T12:00:00"}
        run(path, "commit", "-q", "-m", subject, env=env)
    return path


class CollectTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.repo = Path(self.tmp.name)

    def test_collect_hitung_commit_dan_file(self):
        make_repo(self.repo, [("satu", "2020-01-01"), ("dua", "2020-01-02")])
        data = commitbeat.collect(self.repo, days=100_000)  # menjangkau semua commit lama
        self.assertEqual(len(data["commits"]), 2)
        self.assertEqual([c["subject"] for c in data["commits"]], ["dua", "satu"])  # git log: terbaru dulu
        self.assertEqual(data["commits"][0]["author"], "Tester")
        self.assertEqual(len(data["files"]), 2)

    def test_collect_filter_author(self):
        make_repo(self.repo, [("hanya satu", "2020-01-01")])
        data = commitbeat.collect(self.repo, days=100_000, author="Tester")
        self.assertEqual(len(data["commits"]), 1)
        data = commitbeat.collect(self.repo, days=100_000, author="OrangLain")
        self.assertEqual(len(data["commits"]), 0)

    def test_collect_repo_bukan_git(self):
        with self.assertRaises(commitbeat.GitError):
            commitbeat.collect(self.repo, days=7)

    def test_collect_periode_kosong(self):
        make_repo(self.repo, [("lama", "2020-01-01")])
        data = commitbeat.collect(self.repo, days=1)  # hari ini, tak ada commit
        self.assertEqual(data["commits"], [])


class RenderTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.repo = Path(self.tmp.name)

    def test_render_laporan_penuh(self):
        make_repo(self.repo, [("fitur a", "2020-01-01"), ("fix b", "2020-01-01")])
        text = commitbeat.render(commitbeat.collect(self.repo, days=100_000), self.repo)
        self.assertIn("# Commitbeat", text)
        self.assertIn("| 2020-01-01 | 2 |", text)      # agregasi per hari
        self.assertIn("| Tester | 2 |", text)           # kontributor
        self.assertIn("`file0.txt`", text)              # file paling tersentuh
        self.assertIn("fix b", text)                    # commit terakhir

    def test_render_periode_kosong(self):
        make_repo(self.repo, [("lama", "2020-01-01")])
        text = commitbeat.render(commitbeat.collect(self.repo, days=1), self.repo)
        self.assertIn("Tidak ada commit", text)


class MainTest(unittest.TestCase):
    def test_exit_2_bukan_direktori(self):
        self.assertEqual(commitbeat.main(["--repo", "/path/tidak/ada"]), 2)

    def test_exit_2_days_minim(self):
        self.assertEqual(commitbeat.main(["--days", "0"]), 2)

    def test_output_ke_file(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        repo = make_repo(Path(tmp.name), [("commit", "2020-01-01")])
        out = Path(tmp.name) / "laporan.md"
        self.assertEqual(commitbeat.main(["--repo", str(repo), "--days", "100000", "-o", str(out)]), 0)
        self.assertIn("# Commitbeat", out.read_text())


if __name__ == "__main__":
    unittest.main()