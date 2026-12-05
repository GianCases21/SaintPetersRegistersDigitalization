#!/usr/bin/env python3
"""Sanity checks for Drive path mapping and photographer resume stats."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from drive_fingerprint import download_viewable_file, parse_interstitial, plausible_size
from ingest_incoming import (
    DEFAULT_GEMINI_MODELS,
    copilot_headers,
    copilot_request_body,
    gemini_model_candidates,
    is_copilot_quota_error,
    is_daily_quota_error,
    pending_scan_row,
    remove_new_scan,
    stub_rows,
    upsert_new_scans,
    vision_name,
    vision_ready,
    write_new_scans,
)
from register_catalog import (
    EXTRA_DRIVE_SOURCES,
    analyze_register,
    csv_header,
    load_manifest,
    map_drive_path,
    is_index_tab_filename,
    register_title,
    should_skip_filename,
)
from watch_drive import classify, extract_new_images_from_zip, skip_archive


def _by_id() -> dict:
    return {item["id"]: analyze_register(item) for item in load_manifest()}


def main() -> None:
    mapping = {
        "incoming/baptism_2011/PAGE 068.JPG": "baptism_2011",
        "Baptism 2011-/PAGE 047.JPG": "baptism_2011",
        "Baptism 1839-1875/PAGE 133.JPG": "baptism_1839",
        "Baptism 1839-1875/PAGE 134.JPG": "funerals_1868",
        "Baptism 1839-1875/PAGE 140.JPG": "confirmation_early",
        "incoming/baptism_1839/PAGE 147.JPG": "confirmation_early",
        "Marriage 1937-1963/PAGE 059.JPG": "marriage_1937",
        "incoming/confirmation_2015/PAGE 4.JPG": "confirmation_2015",
        "Confirmation 2015-/PAGE 22.JPG": "confirmation_2015",
        "TITLE.JPG": None,
        "St. Joseph Section 1939/PAGE 067.JPG": "st_joseph_section_1939",
        "Baptism Registers/Baptism 2011-/PAGE 068.JPG": "baptism_2011",
        "Marriage Registers/Marriage 1937-1963/PAGE 059.JPG": "marriage_1937",
        "Marriage 1964-2009/PAGE 002.JPG": "marriage_1964",
        "Marriage Registers/1964-2009/PAGE 100.JPG": "marriage_1964",
        "1964-2009/PAGE 100.JPG": "marriage_1964",
        "incoming/marriage_1964/PAGE 002.JPG": "marriage_1964",
        "Death Registers/Death C 1924-1964/PAGE 047.JPG": "death_c_1924",
    }
    failed = 0
    for path, expected in mapping.items():
        got = map_drive_path(path)
        if got != expected:
            print(f"FAIL map {path!r}: expected {expected!r} got {got!r}")
            failed += 1

    stats = _by_id()

    def expect(register_id: str, attr: str, needle: str) -> None:
        nonlocal failed
        value = str(stats[register_id].get(attr) or "")
        if needle.lower() not in value.lower():
            print(f"FAIL {register_id}.{attr}: expected to contain {needle!r}, got {value!r}")
            failed += 1

    expect("baptism_1839", "last_name", "Early, John")
    expect("baptism_1839", "last_date_text", "1875")
    expect("marriage_1937", "last_name", "Perrone")
    expect("marriage_1937", "last_name", "Rogers")
    expect("baptism_2011", "last_name", "Hernandez, Gianna Marie")
    expect("confirmation_2015", "last_name", "Yeye")
    expect("marriage_2009", "last_name", "Velasquez")
    expect("marriage_1840", "last_name", "McKenna")
    if stats["confirmation_2015"]["holes"] != [4, 15]:
        print(f"FAIL confirmation_2015 holes {stats['confirmation_2015']['holes']}")
        failed += 1
    if stats["marriage_2009"]["holes"] != [18]:
        print(f"FAIL marriage_2009 holes {stats['marriage_2009']['holes']}")
        failed += 1

    import csv as _csv

    death_pairs = [
        row for row in _csv.DictReader(open("transcriptions/death_index.csv", newline="", encoding="utf-8"))
        if "index_pair" in (row.get("notes") or "")
    ]
    if death_pairs:
        print(f"FAIL death_index still has {len(death_pairs)} marriage index_pair rows")
        failed += 1

    mar_idx = list(_csv.DictReader(open("transcriptions/marriage_1937_index.csv", newline="", encoding="utf-8")))
    if any(r.get("register") != "marriage_1937_index" for r in mar_idx):
        print("FAIL marriage_1937_index register column")
        failed += 1
    if not any(
        (r.get("surname") or "").lower() == "buontempo" and "minasian" in (r.get("given_name") or "").lower()
        for r in mar_idx
    ):
        print("FAIL marriage_1937_index missing Buontempo & Minasian")
        failed += 1
    if not any(
        "ruggiero" in (r.get("given_name") or "").lower() and "giorgio" in (r.get("surname") or "").lower()
        for r in mar_idx
    ):
        print("FAIL marriage_1937_index missing Di Giorgio & Di Ruggiero")
        failed += 1

    mar = list(_csv.DictReader(open("transcriptions/marriage_1937.csv", newline="", encoding="utf-8")))
    if not any(
        (r.get("groom_surname") or "").lower() == "buontempo" and (r.get("bride_surname") or "").lower() == "minasian"
        for r in mar
    ):
        print("FAIL marriage_1937 missing Buontempo & Minasian page 197")
        failed += 1
    if not any(
        "ruggiero" in (r.get("bride_surname") or "").lower()
        for r in mar
    ):
        print("FAIL marriage_1937 missing Di Ruggiero")
        failed += 1
    if any(r.get("register") != "marriage_1937" for r in mar):
        print("FAIL marriage_1937 register column")
        failed += 1

    if "Marriage 1937" not in register_title("marriage_1937_index"):
        print(f"FAIL marriage_1937_index title {register_title('marriage_1937_index')!r}")
        failed += 1
    if map_drive_path("Marriage 1937-1963/index/PAGE B.JPG") != "marriage_1937_index":
        print(f"FAIL map marriage 1937 index {map_drive_path('Marriage 1937-1963/index/PAGE B.JPG')!r}")
        failed += 1
    if map_drive_path("Marriage Registers/1964-2009/PAGE 100.JPG") != "marriage_1964":
        print(f"FAIL map 1964-2009 folder {map_drive_path('Marriage Registers/1964-2009/PAGE 100.JPG')!r}")
        failed += 1
    if map_drive_path("1964-2009/PAGE 100.JPG") != "marriage_1964":
        print(f"FAIL map 1964-2009 path {map_drive_path('1964-2009/PAGE 100.JPG')!r}")
        failed += 1
    if map_drive_path("1937-1963/PAGE 14.JPG") != "marriage_1937":
        print(f"FAIL map 1937-1963 {map_drive_path('1937-1963/PAGE 14.JPG')!r}")
        failed += 1
    if map_drive_path("2009-/PAGE 1.JPG") != "marriage_2009":
        print(f"FAIL map 2009- {map_drive_path('2009-/PAGE 1.JPG')!r}")
        failed += 1
    if not any("1Hdh78dvqbV0OvMvfiRxTNO2k_bUnnYQb" in url for url, _rid in EXTRA_DRIVE_SOURCES):
        print("FAIL EXTRA_DRIVE_SOURCES missing 1964-2009 folder")
        failed += 1
    if not any(rid == "marriage_1964" for _url, rid in EXTRA_DRIVE_SOURCES):
        print("FAIL EXTRA_DRIVE_SOURCES should force-register marriage_1964")
        failed += 1
    if not callable(download_viewable_file):
        print("FAIL download_viewable_file missing")
        failed += 1
    if DEFAULT_GEMINI_MODELS[0] != "gemini-2.5-flash":
        print(f"FAIL default Gemini model {DEFAULT_GEMINI_MODELS[0]!r}")
        failed += 1
    if "gemini-2.0-flash" in gemini_model_candidates()[:1]:
        print("FAIL Gemini still defaults to retired gemini-2.0-flash")
        failed += 1
    if not is_daily_quota_error("Gemini HTTP 429: requests per day limit exceeded on Free Tier"):
        print("FAIL is_daily_quota_error should catch free-tier day cap")
        failed += 1
    if is_daily_quota_error("Gemini HTTP 503: high demand"):
        print("FAIL is_daily_quota_error should ignore 503")
        failed += 1
    if not is_copilot_quota_error("copilot CLI 1: You have exceeded your monthly quota"):
        print("FAIL is_copilot_quota_error should catch monthly quota")
        failed += 1
    if is_copilot_quota_error("Copilot HTTP 400: image media type not supported"):
        print("FAIL is_copilot_quota_error should ignore media-type 400")
        failed += 1
    if not is_index_tab_filename("PAGE A.JPG"):
        print("FAIL should skip letter-index PAGE A.JPG")
        failed += 1
    if not is_index_tab_filename("PAGE Mc.JPG"):
        print("FAIL should skip letter-index PAGE Mc.JPG")
        failed += 1
    if not is_index_tab_filename("PAGE B2.JPG"):
        print("FAIL should skip letter-index PAGE B2.JPG")
        failed += 1
    if not is_index_tab_filename("PAGE XYZ.JPG"):
        print("FAIL should skip letter-index PAGE XYZ.JPG")
        failed += 1
    if is_index_tab_filename("PAGE 2.JPG"):
        print("FAIL should not skip numbered PAGE 2.JPG")
        failed += 1
    if is_index_tab_filename("PAGE 10.JPG"):
        print("FAIL should not skip numbered PAGE 10.JPG")
        failed += 1
    if should_skip_filename("PAGE 2.JPG"):
        print("FAIL title-skip should not catch PAGE 2.JPG")
        failed += 1
    if "Marriage 1964" not in register_title("marriage_1964"):
        print(f"FAIL marriage_1964 title {register_title('marriage_1964')!r}")
        failed += 1
    mar64 = list(_csv.DictReader(open("transcriptions/marriage_1964.csv", newline="", encoding="utf-8")))
    if any(r.get("register") != "marriage_1964" for r in mar64):
        print("FAIL marriage_1964 register column")
        failed += 1
    if not any(
        (r.get("groom_surname") or "").lower() == "suppa" and (r.get("bride_surname") or "").lower() == "zarconi"
        for r in mar64
    ):
        print("FAIL marriage_1964 missing Suppa & Zarconi page 1")
        failed += 1
    if not any(
        "corsaro" in (r.get("groom_surname") or "").lower() and "conforti" in (r.get("bride_surname") or "").lower()
        for r in mar64
    ):
        print("FAIL marriage_1964 missing Del Corsaro & Conforti")
        failed += 1
    if len(mar64) < 11:
        print(f"FAIL marriage_1964 expected at least the 11 page-1 rows, got {len(mar64)}")
        failed += 1

    if not skip_archive("NEW 2023-2024 UPDATED-20260817T172911Z-1-001.zip"):
        print("FAIL skip_archive should skip the duplicate 2023 dump")
        failed += 1
    if skip_archive("Baptism Registers-20260817T172854Z-1-003.zip"):
        print("FAIL skip_archive should not skip Baptism Registers.zip")
        failed += 1

    if plausible_size(2040, "2.0G") is not None:
        print("FAIL plausible_size should drop quota HTML lengths")
        failed += 1
    if plausible_size(2_042_000_000, "2.0G") != 2_042_000_000:
        print("FAIL plausible_size should keep real zip sizes")
        failed += 1

    listed_old = [
        {
            "id": "page2",
            "path": "1964-2009/PAGE 2.JPG",
            "name": "PAGE 2.JPG",
            "kind": "image",
            "size": 800_000,
        }
    ]
    already_listed = classify(
        listed_old,
        old_ids={"page2"},
        transcribed={"marriage_1964": {"PAGE 1.JPG"}},
        old_sizes={"page2": 800_000},
    )
    if already_listed["new_images"]:
        print("FAIL already-listed 1964 page should not be new_images")
        failed += 1
    if len(already_listed["images_not_in_csv"]) != 1:
        print("FAIL untranscribed 1964 page should stay in images_not_in_csv")
        failed += 1

    fake_zip_resize = classify(
        [
            {
                "id": "zip1",
                "path": "Marriage Registers-20260817T172909Z-1-001.zip",
                "name": "Marriage Registers-20260817T172909Z-1-001.zip",
                "kind": "zip",
                "size": 2040,
            }
        ],
        old_ids={"zip1"},
        transcribed={},
        old_sizes={"zip1": 2_000_000_000},
    )
    if fake_zip_resize["new_zips"]:
        print("FAIL tiny Drive error-page size should not mark zip as new")
        failed += 1

    import tempfile
    import zipfile

    tmp = Path(tempfile.mkdtemp(prefix="zip_ingest_"))
    zip_path = tmp / "sample.zip"
    with zipfile.ZipFile(zip_path, "w") as zf:
        zf.writestr("Baptism 2011-/PAGE 068.JPG", b"new-page")
        zf.writestr("Baptism 2011-/PAGE 046.JPG", b"already")
        zf.writestr("Baptism 2011-/TITLE.JPG", b"skip-me")
    dest = tmp / "incoming"
    extracted = extract_new_images_from_zip(
        zip_path,
        dest,
        {"baptism_2011": {"PAGE 046.JPG"}},
        "Baptism Registers.zip",
        10,
    )
    names = {row["name"] for row in extracted}
    if names != {"PAGE 068.JPG"}:
        print(f"FAIL zip extract names {names}")
        failed += 1
    copied = dest / "baptism_2011" / "PAGE 068.JPG"
    if not copied.exists() or copied.read_bytes() != b"new-page":
        print("FAIL zip extract did not copy PAGE 068.JPG")
        failed += 1

    html = '''<span class="uc-name-size"><a href="/open?id=abc">Book.zip</a> (1.9G)</span>
<input type="hidden" name="uuid" value="u-1">'''
    parsed = parse_interstitial(html)
    if parsed["label"] != "1.9G" or parsed["uuid"] != "u-1":
        print(f"FAIL parse_interstitial {parsed}")
        failed += 1

    classified = classify(
        [{"id": "zip1", "path": "Book.zip", "name": "Book.zip", "kind": "zip", "size": 200}],
        old_ids={"zip1"},
        transcribed={},
        old_sizes={"zip1": 100},
    )
    if not classified["new_zips"] or not classified["size_changed_zips"]:
        print(f"FAIL size-changed zip not detected {classified['new_zips']}")
        failed += 1

    header = csv_header("baptism_2011") or []
    stubs = stub_rows("baptism_2011", "PAGE 068.JPG", header)
    if not stubs or stubs[0].get("source_image") != "PAGE 068.JPG" or stubs[0].get("needs_review") != "yes":
        print(f"FAIL stub_rows {stubs}")
        failed += 1

    if "Baptism 2011" not in register_title("baptism_2011"):
        print(f"FAIL register_title {register_title('baptism_2011')!r}")
        failed += 1

    pending = pending_scan_row("baptism_2011", "PAGE 068.JPG")
    if pending["page"] != "68" or "New scan" not in pending["name"] or "Baptism 2011" not in pending["book"]:
        print(f"FAIL pending_scan_row {pending}")
        failed += 1

    import os
    import tempfile as _tempfile

    old_skip = os.environ.get("INGEST_SKIP_COPILOT")
    old_token = os.environ.get("GITHUB_TOKEN")
    os.environ["INGEST_SKIP_COPILOT"] = "1"
    os.environ.pop("GITHUB_TOKEN", None)
    os.environ.pop("COPILOT_GITHUB_TOKEN", None)
    os.environ.pop("GH_TOKEN", None)
    os.environ.pop("OPENAI_API_KEY", None)
    os.environ.pop("ANTHROPIC_API_KEY", None)
    os.environ.pop("GEMINI_API_KEY", None)
    os.environ.pop("GOOGLE_API_KEY", None)
    os.environ.pop("INGEST_STUB", None)
    if vision_ready() or vision_name() != "missing":
        print(f"FAIL vision without keys: ready={vision_ready()} name={vision_name()}")
        failed += 1
    os.environ.pop("INGEST_SKIP_COPILOT", None)
    os.environ["GITHUB_TOKEN"] = "ghs_test_token"
    if not vision_ready() or vision_name() != "copilot":
        print(f"FAIL copilot vision: ready={vision_ready()} name={vision_name()}")
        failed += 1
    body = copilot_request_body(b"jpeg-bytes", "transcribe")
    if "data:image/jpeg;base64," not in body["messages"][0]["content"][1]["image_url"]["url"]:
        print(f"FAIL copilot_request_body {body}")
        failed += 1
    headers = copilot_headers("ghs_test_token")
    if headers.get("copilot-vision-request") != "true" or "Bearer " not in headers.get("Authorization", ""):
        print(f"FAIL copilot_headers {headers}")
        failed += 1
    if old_skip is None:
        os.environ.pop("INGEST_SKIP_COPILOT", None)
    else:
        os.environ["INGEST_SKIP_COPILOT"] = old_skip
    if old_token is None:
        os.environ.pop("GITHUB_TOKEN", None)
    else:
        os.environ["GITHUB_TOKEN"] = old_token

    scratch = Path(_tempfile.mkdtemp(prefix="new_scans_"))
    fake = scratch / "PAGE 099.JPG"
    fake.write_bytes(b"x")
    from ingest_incoming import NEW_SCANS

    previous = NEW_SCANS.read_text(encoding="utf-8") if NEW_SCANS.exists() else None
    try:
        write_new_scans([])
        added = upsert_new_scans([("baptism_2011", fake)])
        if added != 1:
            print(f"FAIL upsert_new_scans added={added}")
            failed += 1
        added_again = upsert_new_scans([("baptism_2011", fake)])
        if added_again != 0:
            print(f"FAIL upsert_new_scans should be idempotent, added={added_again}")
            failed += 1
        remove_new_scan("baptism_2011", "PAGE 099.JPG")
        leftover = [row for row in (NEW_SCANS.read_text(encoding="utf-8").splitlines()) if "PAGE 099" in row]
        if leftover:
            print(f"FAIL remove_new_scan left {leftover}")
            failed += 1
    finally:
        if previous is None:
            NEW_SCANS.unlink(missing_ok=True)
        else:
            NEW_SCANS.write_text(previous, encoding="utf-8")

    for item in load_manifest():
        csv_path = Path("transcriptions") / item["file"]
        if not csv_path.exists():
            print(f"FAIL missing CSV {csv_path}")
            failed += 1
            continue
        with csv_path.open(newline="", encoding="utf-8") as fh:
            placed = list(_csv.DictReader(fh))
        allowed = {item["id"]}
        if item["id"] == "baptism_fragments":
            allowed.update({"baptism_1875", "baptism_1904"})
        wrong_reg = [row for row in placed if (row.get("register") or "") not in allowed]
        if wrong_reg:
            print(f"FAIL {item['id']} has {len(wrong_reg)} rows with the wrong register id")
            failed += 1
        if item["type"] == "marriage" and item["id"] != "marriage_1937":
            missing_names = [
                row for row in placed
                if not ((row.get("groom_surname") or row.get("groom") or "").strip() or (row.get("bride_surname") or row.get("bride") or "").strip())
                and "index" not in (row.get("notes") or "").lower()
            ]
            # allow empty title pages already filtered by having no name fields
            if len(missing_names) > 20:
                print(f"FAIL {item['id']} has {len(missing_names)} marriage rows with no couple names")
                failed += 1
        if item["id"] not in {"marriage_1840_index", "marriage_1937_index"}:
            sneaky = [row for row in placed if "index_pair" in (row.get("notes") or "")]
            if sneaky:
                print(f"FAIL {item['id']} still contains {len(sneaky)} index_pair marriage-index rows")
                failed += 1

    if failed:
        raise SystemExit(f"{failed} check(s) failed")
    print(f"ok ({len(mapping)} maps, {len(stats)} registers)")


if __name__ == "__main__":
    main()
