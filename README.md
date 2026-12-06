# Commitbeat

[![CI](https://github.com/KyraNova/commitbeat/actions/workflows/ci.yml/badge.svg)](https://github.com/KyraNova/commitbeat/actions/workflows/ci.yml)

CLI Python **zero-dependency** yang merangkum aktivitas commit suatu repo jadi laporan Markdown: kontribusi per hari, kontributor, file paling tersentuh, dan commit terakhir.

## Instalasi

Butuh Python 3.10+ dan `git` di PATH (diuji di CI untuk 3.11–3.13). Tanpa pip:

```bash
git clone https://github.com/KyraNova/commitbeat.git
cd commitbeat
python3 commitbeat.py --help
```

## Pemakaian

```bash
python3 commitbeat.py                      # laporan 7 hari terakhir, repo cwd
python3 commitbeat.py -r ../proyek -d 30   # repo lain, 30 hari
python3 commitbeat.py -a "kyra"            # filter author (cocok sebagian)
python3 commitbeat.py -o laporan.md        # tulis ke file
```

Opsi:

| flag | arti | default |
|---|---|---|
| `-r, --repo` | path repo git | `.` |
| `-d, --days` | hari ke belakang (termasuk hari ini) | `7` |
| `-a, --author` | filter author | tanpa filter |
| `-o, --output` | tulis laporan ke file | stdout |

## Contoh keluaran

```markdown
# Commitbeat

repo: `commitbeat` · periode 2026-11-30 s/d 2026-12-06 (7 hari)

**12 commit** · **6 file** disentuh (**31 perubahan**)

## Per hari

| tanggal | commits |
|---|---:|
| 2026-12-05 | 7 |
| 2026-12-06 | 5 |

## Kontributor

| author | commits |
|---|---:|
| kyra | 12 |
```

## Pengujian

```bash
python3 -m unittest -v
```

Setiap test membuat repo git tempel sendiri dengan tanggal commit dikunci — deterministik, tidak menyentuh repo asli.

## Lisensi

MIT — lihat [LICENSE](LICENSE).