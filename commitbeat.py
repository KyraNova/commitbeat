#!/usr/bin/env python3
# language: Python 3.10+, file: commitbeat.py, runtime: CLI, platform: Linux/macOS/Windows
# dependensi: stdlib saja (argparse, subprocess, collections, datetime); git harus ada di PATH.
# *git log --pretty=format:%x1f dipakai sebagai pemisah field; subjek commit boleh mengandung | aman.

import argparse
import shutil
import subprocess
import sys
from collections import Counter
from datetime import date, timedelta
from pathlib import Path

FIELD_SEP = "\x1f"


class GitError(Exception):
    """git gagal dijalankan atau direktori bukan repo."""


def git(repo: Path, *args: str) -> str:
    proc = subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        detail = proc.stderr.strip() or f"git {' '.join(args)} keluar {proc.returncode}"
        raise GitError(detail)
    return proc.stdout


def collect(repo: Path, days: int, author: str | None = None) -> dict:
    """Ambil commit & file tersentuh dalam `days` hari terakhir (termasuk hari ini)."""
    since_date = date.today() - timedelta(days=days - 1)
    since = since_date.isoformat()
    # git approxidate salah mengurai tanggal sebelum 1970 (mktime/time_t), jadi
    # --since ditiadakan dan jatah waktu dipotong di bawah. Tanggal >= 1970 juga
    # harus diberi jam T00:00:00, kalau tidak git memotong commit di hari pertama.
    use_since = since_date >= date(1970, 1, 1)
    pretty = f"--pretty=format:%H{FIELD_SEP}%an{FIELD_SEP}%cd{FIELD_SEP}%s"
    log_args = ["log", "--date=format:%Y-%m-%d", pretty]
    if use_since:
        log_args.append(f"--since={since}T00:00:00")
    if author:
        log_args.append(f"--author={author}")

    commits = []
    for line in git(repo, *log_args).splitlines():
        if not line.strip():
            continue
        parts = line.split(FIELD_SEP)
        if len(parts) != 4:
            raise GitError(f"baris log tak terduga: {line[:80]!r}")
        # jaring pengaman: bandingkan tanggal murni di Python, tidak bergantung
        # pada parsing tanggal git
        if parts[2] < since:
            continue
        commits.append(dict(sha=parts[0], author=parts[1], day=parts[2], subject=parts[3]))

    files_args = ["log", "--name-only", "--pretty=format:"]
    if use_since:
        files_args.append(f"--since={since}T00:00:00")
    files = [
        p for p in git(repo, *files_args).splitlines()
        if p.strip()
    ]
    return {
        "since": since,
        "days": days,
        "commits": commits,
        "files": Counter(files),
    }


def render(data: dict, repo: Path) -> str:
    commits = data["commits"]
    head = f"repo: `{repo.name}` · periode {data['since']} s/d {date.today().isoformat()} ({data['days']} hari)"
    if not commits:
        return f"# Commitbeat\n\n{head}\n\nTidak ada commit dalam periode ini.\n"

    by_day = Counter(c["day"] for c in commits)
    by_author = Counter(c["author"] for c in commits)
    total_files = len(data["files"])
    touched = sum(data["files"].values())

    lines = [
        "# Commitbeat",
        "",
        head,
        "",
        f"**{len(commits)} commit** · **{total_files} file** disentuh (**{touched} perubahan**)",
        "",
        "## Per hari",
        "",
        "| tanggal | commits |",
        "|---|---:|",
    ]
    lines += [f"| {day} | {n} |" for day, n in sorted(by_day.items())]

    lines += ["", "## Kontributor", "", "| author | commits |", "|---|---:|"]
    lines += [f"| {name} | {n} |" for name, n in by_author.most_common()]

    hot = data["files"].most_common(5)
    if hot:
        lines += ["", "## File paling tersentuh", "", "| file | perubahan |", "|---|---:|"]
        lines += [f"| `{path}` | {n} |" for path, n in hot]

    lines += ["", "## Commit terakhir", ""]
    lines += [f"- `{c['sha'][:8]}` {c['day']} **{c['author']}** — {c['subject']}" for c in commits[:10]]
    return "\n".join(lines) + "\n"


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(
        prog="commitbeat",
        description="Ringkas aktivitas commit jadi laporan Markdown.",
    )
    parser.add_argument("-r", "--repo", default=".", type=Path, help="path repo git (default: cwd)")
    parser.add_argument("-d", "--days", type=int, default=7, help="jumlah hari ke belakang (default: 7)")
    parser.add_argument("-a", "--author", help="filter author (cocok sebagian, seperti --author git)")
    parser.add_argument("-o", "--output", type=Path, help="tulis ke file alih-alih stdout")
    args = parser.parse_args(argv)

    if shutil.which("git") is None:
        print("git tidak ditemukan di PATH", file=sys.stderr)
        return 2
    if args.days < 1:
        print("--days minimal 1", file=sys.stderr)
        return 2
    if not args.repo.is_dir():
        print(f"bukan direktori: {args.repo}", file=sys.stderr)
        return 2
    args.repo = args.repo.resolve()  # Path(".").name kosong; resolve agar nama repo tampil

    try:
        data = collect(args.repo, args.days, args.author)
        report = render(data, args.repo)
    except GitError as exc:
        print(f"gagal membaca repo: {exc}", file=sys.stderr)
        return 2

    if args.output:
        args.output.write_text(report, encoding="utf-8")
        print(f"ditulis: {args.output}")
    else:
        print(report, end="")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))