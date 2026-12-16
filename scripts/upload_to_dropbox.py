#!/usr/bin/env python3
"""Upload finished Titan 1 Chief Inspector reports to Dropbox.

Default destination: /Shared Davy - Ethan/titan 1 flare project/chief report

Usage:
    python3 scripts/upload_to_dropbox.py FILE [FILE ...] [--dest FOLDER] [--overwrite]
    python3 scripts/upload_to_dropbox.py --date 2026-12-15        # daily (+ weekly if one exists)

Auth: in the Claude cloud session the network proxy injects the Dropbox access
token for content.dropboxapi.com, so no real token is read here. Run elsewhere,
set DROPBOX_TOKEN in the environment.

Files under 150 MB use the single-call /2/files/upload endpoint. Existing files
are never overwritten unless --overwrite is given.
"""
import argparse
import json
import os
import ssl
import sys
import urllib.error
import urllib.request
from pathlib import Path

DEST = "/Shared Davy - Ethan/titan 1 flare project/chief report"
URL = "https://content.dropboxapi.com/2/files/upload"
OUTPUT = Path(__file__).resolve().parent.parent / "reports" / "output"
CA = "/root/.ccr/ca-bundle.crt"


def ssl_context():
    if os.path.exists(CA):
        return ssl.create_default_context(cafile=CA)
    return ssl.create_default_context()


def upload(path: Path, dest_folder: str, overwrite: bool) -> str:
    data = path.read_bytes()
    if len(data) > 150 * 1024 * 1024:
        raise SystemExit(f"{path.name}: over 150 MB, not supported by this script")
    arg = {
        "path": f"{dest_folder.rstrip('/')}/{path.name}",
        "mode": "overwrite" if overwrite else "add",
        "autorename": False,
        "mute": False,
    }
    token = os.environ.get("DROPBOX_TOKEN", "proxy-injected")
    req = urllib.request.Request(URL, data=data, method="POST", headers={
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/octet-stream",
        # json.dumps escapes non-ASCII, as Dropbox requires for header values
        "Dropbox-API-Arg": json.dumps(arg),
    })
    try:
        with urllib.request.urlopen(req, context=ssl_context(), timeout=120) as r:
            meta = json.load(r)
            return f"uploaded  {meta['path_display']}  ({meta['size']} bytes)"
    except urllib.error.HTTPError as e:
        body = e.read().decode(errors="replace")
        if e.code == 409 and "conflict" in body:
            return f"SKIPPED   {path.name}: already in Dropbox (use --overwrite to replace)"
        return f"FAILED    {path.name}: HTTP {e.code} {body[:300]}"


def files_for_date(date: str):
    names = [f"Titan1_Daily_Chief_Inspector_Report_{date}",
             f"Titan1_Weekly_Chief_Inspector_Report_{date}"]
    found = [OUTPUT / f"{n}{ext}" for n in names for ext in (".docx", ".pdf")]
    return [f for f in found if f.exists()]


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("files", nargs="*", type=Path)
    p.add_argument("--date", help="YYYY-MM-DD: upload that day's report files from reports/output")
    p.add_argument("--dest", default=DEST, help="Dropbox folder (default: chief report folder)")
    p.add_argument("--overwrite", action="store_true", help="replace files that already exist")
    a = p.parse_args()

    files = list(a.files) + (files_for_date(a.date) if a.date else [])
    if not files:
        p.error("no files given (pass FILE paths or --date)")
    failed = False
    for f in files:
        if not f.is_file():
            print(f"FAILED    {f}: not found")
            failed = True
            continue
        msg = upload(f, a.dest, a.overwrite)
        failed |= msg.startswith("FAILED")
        print(msg)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
