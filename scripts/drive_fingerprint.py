"""Fingerprints public Google Drive files without downloading them.

Large files show a virus-scan interstitial that includes a rounded size
label; posting the confirm form then returns an exact Content-Length header
before any zip bytes are saved.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

SIZE_RE = re.compile(r'class="uc-name-size"[^>]*>.*?\(([^)]+)\)', re.S)
UUID_RE = re.compile(r'name="uuid"\s+value="([^"]+)"')
# Drive quota/error pages are a couple KB of HTML, not a real zip.
MIN_REAL_FILE_BYTES = 50_000


def plausible_size(size: int | None, label: str = "") -> int | None:
    """Drop HTML-error Content-Lengths that would look like a zip replacement."""
    if not size:
        return None
    if size < MIN_REAL_FILE_BYTES and any(unit in (label or "").lower() for unit in ("g", "m")):
        return None
    if size < 5_000:
        return None
    return size


def parse_interstitial(html: str) -> dict[str, str]:
    label = ""
    match = SIZE_RE.search(html)
    if match:
        label = match.group(1).strip()
    uuid = ""
    match = UUID_RE.search(html)
    if match:
        uuid = match.group(1).strip()
    return {"label": label, "uuid": uuid}


def fingerprint_file(file_id: str, timeout: int = 30) -> dict[str, Any]:
    """Return {size, label} for a public Drive file. size may be None."""
    import requests

    session = requests.Session()
    session.headers["User-Agent"] = "SaintPetersRegistersIngest/1.0"
    first = session.get(
        f"https://drive.google.com/uc?export=download&id={file_id}",
        timeout=timeout,
    )
    first.raise_for_status()
    ctype = (first.headers.get("content-type") or "").lower()
    if "text/html" not in ctype:
        length = first.headers.get("content-length")
        return {"size": int(length) if length and length.isdigit() else None, "label": ""}

    parsed = parse_interstitial(first.text)
    if not parsed["uuid"]:
        return {"size": None, "label": parsed["label"]}

    second = session.get(
        "https://drive.usercontent.google.com/download",
        params={
            "id": file_id,
            "export": "download",
            "confirm": "t",
            "uuid": parsed["uuid"],
        },
        timeout=timeout,
        stream=True,
    )
    length = second.headers.get("content-length")
    second.close()
    raw = int(length) if length and length.isdigit() else None
    return {
        "size": plausible_size(raw, parsed["label"]),
        "label": parsed["label"],
    }


def download_viewable_file(file_id: str, dest: str | Path, timeout: int = 120) -> Path:
    """Download a Drive file even when “viewers can view, not download” is on.

    gdown/uc?export=download fails for those files. Google still serves a
    JPEG via lh3.googleusercontent.com for anyone-with-the-link Viewer.
    """
    dest_path = Path(dest)
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        import gdown

        gdown.download(id=file_id, output=str(dest_path), quiet=True)
        if dest_path.exists() and dest_path.stat().st_size > 20_000:
            return dest_path
    except Exception:
        if dest_path.exists():
            dest_path.unlink()

    import requests

    session = requests.Session()
    session.headers["User-Agent"] = "SaintPetersRegistersIngest/1.0"
    urls = [
        f"https://lh3.googleusercontent.com/d/{file_id}=s0",
        f"https://drive.google.com/thumbnail?id={file_id}&sz=w4000",
        f"https://lh3.googleusercontent.com/d/{file_id}=w4000",
    ]
    last_error = "no URL tried"
    for url in urls:
        try:
            resp = session.get(url, timeout=timeout)
        except Exception as exc:  # noqa: BLE001
            last_error = str(exc)
            continue
        ctype = (resp.headers.get("content-type") or "").lower()
        if resp.status_code == 200 and "image" in ctype and len(resp.content) > 20_000:
            dest_path.write_bytes(resp.content)
            return dest_path
        last_error = f"HTTP {resp.status_code} {ctype} {len(resp.content)} bytes"
    raise RuntimeError(f"could not download {file_id}: {last_error}")


def fingerprint_files(files: list[dict], kinds: set[str] | None = None) -> list[dict]:
    """Add size/label onto each listing row. kinds defaults to zip only."""
    wanted = kinds if kinds is not None else {"zip"}
    out = []
    for row in files:
        extra = {"size": row.get("size"), "label": row.get("label") or ""}
        if row.get("kind") in wanted and row.get("id"):
            try:
                extra = fingerprint_file(row["id"])
                print(f"fingerprint {row.get('name')}: size={extra.get('size')} label={extra.get('label')}")
            except Exception as exc:  # noqa: BLE001
                print(f"fingerprint failed {row.get('name')}: {exc}")
        out.append({**row, **extra})
    return out
