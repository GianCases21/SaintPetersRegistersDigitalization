# Pending scans

Drive listing at 2026-12-05T12:40:15Z.

The website is updated from CSVs under `transcriptions/`. This file is the
queue of Drive files that are not in those CSVs yet.

No new page images. The Drive folder is still the original zip dumps plus
the logbook. When photographers add `PAGE ….JPG` files next to those zips,
or replace a zip with a newer dump that contains new pages, they will show
up here and `scripts/ingest_incoming.py` can transcribe them into the website.

## What happens next

```bash
python3 scripts/watch_drive.py --download-new incoming
python3 scripts/ingest_incoming.py
```

The ingest job publishes each new page to `transcriptions/new_scans.csv`
(visible on the website) and transcribes names with Copilot or an optional
`OPENAI_API_KEY` / `ANTHROPIC_API_KEY` / `GEMINI_API_KEY`.
