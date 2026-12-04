# Saint Peter's Registers Digitalization

Digitization of Saint Peter's church records: scanned register images are
transcribed into structured CSV files that can be searched by name, year,
register type, and other fields.

## How it works

1. **Download** — `scripts/download_drive.py` pulls the scanned register
   images from the shared Google Drive folder.
2. **Transcribe** — each register page is transcribed into rows of a CSV.
   Old handwritten registers require vision-model transcription (not plain
   OCR); uncertain readings are flagged in a `needs_review` column instead
   of being silently guessed.
3. **Store** — one CSV per register under `transcriptions/`, with a schema
   suited to that register type (see `docs/schemas.md`).
4. **Query** — `scripts/query.py` searches across all transcribed CSVs by
   name, year, register type, etc.

## Registers

| Register | Date range | Status |
|---|---|---|
| St. Joseph Section 1939 (plot book) | 1939–1980s | **complete** — 475 entries, pages 17–79 |
| St. Joseph 1939 name index | — | **complete** — 148 name→page pointers |
| Cemetery Plots 1847 | ~1847–1890s | **complete** — 2,463 entries |
| Reception Into Full Communion | 2009–2012 | **complete** — 5 entries (the whole book) |
| Baptism 1839–1875 | 1839–1875 | **complete** — 2,514 baptisms (pages 1–133) |
| Confirmation 1854–1875 (in Baptism book) | 1854–1875 | **complete** — 911 confirmands (pages 135–147 of the baptism book) |
| Funerals 1868 (in Baptism book) | 1868 | **complete** — 16 burials (page 134 + attached slip) |
| Marriage 1840–1871 | 1840–1871 | **complete** — 613 marriages (fuller 59–60 / 75–76 photos replace overlapping 57–58 / 73–74 scans) |
| Marriage 1840–1871 name index | — | **complete for Drive scans** — 255 groom–bride page pointers (letter tabs on Drive) |
| First Communion 1895–1941 | 1895–1941 | **complete** — 2,377 communicants |
| Record of Cemetery 1854–1870 | 1854–1870 | **complete** — 686 burials |
| Record of Interments 1847–54 | 1847–1854 | **complete** — 225 burials (pages 2–62; later pages are accounts) |
| Sick Call Register | 1973–2006 | **complete** — 3,213 visits + index |
| Confirmation 2015– | 2015–2019 | **complete** — 756 confirmations + index (all Drive scans; pages 4 and 15 were never on Drive) |
| Confirmation 1991–2014 | 1991–2014 | **complete** — 3,763 confirmations (all assigned scans) |
| Marriage 1872–1907 | 1872–1908 | **complete** — 456 marriages (all 65 scans) |
| Marriage 2009– | 2009–2019 | **complete** — 598 marriages + index (all Drive scans; page 18 was never uploaded) |
| Baptism 1989–2011 | 1989–2011 | **complete** — 2,015 baptisms (all assigned scans) |
| First Communion 1953–1961 | 1953–1961 | **complete** — 3,749 communicants (all assigned scans) |
| Death 1990–2001 | 1990–2001 | **complete** — 2,327 deaths + index (all 75 scans) |
| Death 2001–2018 | 2001–2018 | **complete** — 2,605 deaths + index (all 62 scans) |
| Confirmation 1942–1952 | 1942–1952 | **complete** — 1,852 communicants (all Drive scans; title page has no names) |
| Confirmation 1957–1964 | 1964 fragment | **complete for Drive scans** — 949 confirmations + index (PAGE 96, 99 and letter tabs) |
| Death 1895–1899 | 1895–1899 | **complete** — 346 deaths + index (all 26 scans) |
| Death Registers name index | — | **complete** — 312 individual name→page pointers (groom–bride pairs moved to the 1937 marriage index) |
| Marriage 1937–1963 name index | — | **complete for letter tabs** — 1,813 groom–bride page pointers |
| Marriage 1908–1936 | 1908–1936 | **complete** — 802 marriages (all 72 Drive scans) |
| Marriage 1937–1963 | 1946 fragment + page 197 | **partial** — 31 marriages (PAGE 58, 60, 197) |
| Marriage 1964–2009 | 1964 fragment | **on parish Shared Drive, not the public zip folder** — 11 marriages from a parish photo of page 1; share the 1964-2009 folder as Anyone with the link so ingest can read the rest |
| Confirmation 1895–1944 | 1895–1944 | **complete for Drive scans** — year/page index (PAGE 000) |
| Confirmation 1974–1990 folder | 1923 | **complete for Drive scans** — 10 baptisms (PAGE 164 is a misfiled 1923 baptism leaf) |
| Death C 1924–1964 | 1948–1949 fragment | **complete for Drive scans** — 9 burials (PAGE 46) |
| Death Section E | ~1929–1970s | **complete** — 552 burials + index (all 33 scans) |
| Baptism 2011– | 2016–2019 fragment | **complete for Drive scans** — 20 baptisms + name indexes (5 scans) |
| Baptism 1965–1972 | 1965–1972 | **complete for Drive scans** — 621 name-index entries (all letter tabs; title page has no names) |
| First Communion 1962–1970 | ~1962–1970 | **complete for Drive scans** — 168 name-index entries (PAGE R2-S and PAGE X-Y) |
| Death SECTION D | plot-book fragment | **complete for Drive scans** — 161 burials/index rows (all 5 scans) |
| Baptism 1875–1903 / 1904–1921 | fragments | **complete for Drive scans** — 65 baptisms (PAGE I, 358, 008, 014, 061) |

## Searching the records

**Web interface** — the easiest way to browse. From the repo folder run:

```bash
python3 -m http.server 8000
```

then open [http://localhost:8000](http://localhost:8000) in a browser. Search
by name, year, and register. (The page can also be hosted for free on GitHub
Pages: repo Settings → Pages → deploy from the main branch root.)

**Status briefing for leadership** — live counts and next-scan priorities:

```bash
python3 scripts/manager_report.py
python3 scripts/manager_report.py --out briefing.md
```

**Where to photograph next** — latest date, last named record, and last page
for every register:

```bash
python3 scripts/scan_resume.py
```

See [docs/scan_resume.md](docs/scan_resume.md). New Drive pages are ingested
with `scripts/watch_drive.py` and `scripts/ingest_incoming.py`
([docs/drive_ingest.md](docs/drive_ingest.md)).

**Command line:**

```bash
python3 scripts/query.py --name "Monaghan"
python3 scripts/query.py --year 1940
python3 scripts/query.py --register st_joseph_section_1939 --name "Cody"
```

**SQL (optional)** — the CSVs are the master copy, but you can build a
SQLite database from them at any time:

```bash
python3 scripts/export_sqlite.py
sqlite3 registers.db "SELECT * FROM records WHERE surname LIKE '%Cody%' AND year > '1950'"
```

New registers are added to the web UI by listing their CSV in
`transcriptions/manifest.json`.

## Setup

```bash
pip install -r requirements.txt
python3 scripts/download_drive.py   # downloads scans from Google Drive
python3 scripts/auto_ingest.py --download-new incoming   # watch Drive, fetch, transcribe
```

## Review workflow

Every transcribed row carries a `needs_review` flag and a `source_image`
reference so a human reviewer can pull up the original scan and confirm
uncertain readings. The `St. Peter's Registers Logbook` in the Drive tracks
which registers have been reviewed. Machine-ingested pages are always flagged
`needs_review=yes` until a person checks them.

## Photographing new pages

Start from the last named record in [docs/scan_resume.md](docs/scan_resume.md)
— that file lists, for each book, the latest date in the database, the last
person (or couple), the last page on Drive, and where to stand with the camera.

Upload **individual `PAGE ….JPG` files** into the existing book folder on the
same Drive, or replace a register zip with a dump that includes the new pages.
Overnight, GitHub Actions lists that Drive (including zip size changes),
adds each new page to the search site, and transcribes names with GitHub
Copilot (no extra secret) or an optional `OPENAI_API_KEY` /
`ANTHROPIC_API_KEY` / `GEMINI_API_KEY`. Details:
[docs/drive_ingest.md](docs/drive_ingest.md).
