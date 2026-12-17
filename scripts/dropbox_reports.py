#!/usr/bin/env python3
"""
Titan 1 Chief Inspector reports  <->  Dropbox

Run this on your own computer (the same place you run the Outlook email script).
It signs in to Dropbox ONCE in your browser and remembers you, so it keeps
working every day (no 4-hour token to copy).

ONE-TIME SETUP
  1. pip install dropbox
  2. Dropbox app (dropbox.com/developers/apps -> your app):
       Permissions tab: check files.metadata.read, files.content.read,
                        files.content.write  -> Submit
       Settings tab:    copy the "App key" (the short one)
  3. python dropbox_reports.py login
       -> paste the App key, open the link it prints, click Allow,
          paste the code back. Done; you won't be asked again.

EVERYDAY USE
  python dropbox_reports.py upload-reports                 # every report not yet in Dropbox
  python dropbox_reports.py upload-reports --date 2026-12-15
  python dropbox_reports.py upload FILE [FILE ...] [--dest FOLDER] [--overwrite]
  python dropbox_reports.py download "/Email Attachments/some file.pdf" [--to FOLDER]
  python dropbox_reports.py download-folder "/Shared Davy - Ethan/titan 1 flare project/Scatter sheets"
  python dropbox_reports.py list ["/some/folder"]

Reports are taken from reports/output in this repo. Run `git pull` first (or
pass --pull) to get the newest reports Claude built.
Existing Dropbox files are never overwritten unless you add --overwrite.
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

try:
    import dropbox
    from dropbox.exceptions import ApiError, AuthError
    from dropbox.files import FileMetadata, FolderMetadata, WriteMode
except ImportError:
    sys.exit("The Dropbox library is missing. Run:  pip install dropbox")

CHIEF_REPORT = "/Shared Davy - Ethan/titan 1 flare project/chief report"
REPO = Path(__file__).resolve().parent.parent
OUTPUT = REPO / "reports" / "output"
DOWNLOADS = REPO / "reports" / "sources" / "dropbox"   # git-ignored folder
CONFIG = Path.home() / ".titan1_dropbox.json"           # stays on your computer
REPORT_PREFIXES = ("Titan1_Daily_Chief_Inspector_Report_",
                   "Titan1_Weekly_Chief_Inspector_Report_")
CHUNK = 8 * 1024 * 1024


# ---------------------------------------------------------------- sign-in ---
def login(_args):
    app_key = input("Paste your Dropbox App key: ").strip()
    flow = dropbox.DropboxOAuth2FlowNoRedirect(
        app_key, use_pkce=True, token_access_type="offline")
    print("\n1. Open this link and click Allow:\n\n   " + flow.start() + "\n")
    code = input("2. Paste the code Dropbox shows you: ").strip()
    result = flow.finish(code)
    CONFIG.write_text(json.dumps({"app_key": app_key,
                                  "refresh_token": result.refresh_token}))
    try:
        CONFIG.chmod(0o600)
    except OSError:
        pass
    name = client().users_get_current_account().name.display_name
    print(f"\nSigned in as {name}. Saved to {CONFIG}")


def client():
    if not CONFIG.exists():
        sys.exit("Not signed in yet. Run:  python dropbox_reports.py login")
    cfg = json.loads(CONFIG.read_text())
    dbx = dropbox.Dropbox(oauth2_refresh_token=cfg["refresh_token"],
                          app_key=cfg["app_key"])
    try:
        dbx.check_user()
    except AuthError:
        sys.exit("Dropbox sign-in expired or was removed. Run login again.")
    return dbx


# ----------------------------------------------------------------- upload ---
def exists(dbx, path):
    try:
        dbx.files_get_metadata(path)
        return True
    except ApiError:
        return False


def put(dbx, local: Path, folder: str, overwrite: bool) -> bool:
    target = f"{folder.rstrip('/')}/{local.name}"
    if not overwrite and exists(dbx, target):
        print(f"  skipped   {local.name}  (already in Dropbox)")
        return True
    mode = WriteMode.overwrite if overwrite else WriteMode.add
    size = local.stat().st_size
    try:
        with local.open("rb") as f:
            if size <= CHUNK:
                dbx.files_upload(f.read(), target, mode=mode)
            else:                                   # large file: upload in pieces
                start = dbx.files_upload_session_start(f.read(CHUNK))
                cursor = dropbox.files.UploadSessionCursor(start.session_id, f.tell())
                commit = dropbox.files.CommitInfo(path=target, mode=mode)
                while size - f.tell() > CHUNK:
                    dbx.files_upload_session_append_v2(f.read(CHUNK), cursor)
                    cursor.offset = f.tell()
                dbx.files_upload_session_finish(f.read(), cursor, commit)
        print(f"  uploaded  {local.name}  ->  {folder}")
        return True
    except ApiError as e:
        print(f"  FAILED    {local.name}: {e.error}")
        return False


def upload(args):
    dbx = client()
    ok = all([put(dbx, Path(p), args.dest, args.overwrite) for p in args.files])
    sys.exit(0 if ok else 1)


def upload_reports(args):
    if args.pull:
        subprocess.run(["git", "-C", str(REPO), "pull", "--ff-only"], check=False)
    files = sorted(p for p in OUTPUT.glob("*")
                   if p.suffix in (".docx", ".pdf")
                   and p.name.startswith(REPORT_PREFIXES)
                   and (not args.date or args.date in p.name))
    if not files:
        sys.exit(f"No reports found in {OUTPUT}" + (f" for {args.date}" if args.date else ""))
    dbx = client()
    print(f"Uploading {len(files)} file(s) to {args.dest}")
    ok = all([put(dbx, f, args.dest, args.overwrite) for f in files])
    sys.exit(0 if ok else 1)


# --------------------------------------------------------------- download ---
def get(dbx, path, to: Path) -> bool:
    to.mkdir(parents=True, exist_ok=True)
    local = to / Path(path).name
    try:
        dbx.files_download_to_file(str(local), path)
        print(f"  downloaded  {path}  ->  {local}")
        return True
    except ApiError as e:
        print(f"  FAILED      {path}: {e.error}")
        return False


def download(args):
    dbx = client()
    ok = all([get(dbx, p, Path(args.to)) for p in args.paths])
    sys.exit(0 if ok else 1)


def entries(dbx, folder):
    res = dbx.files_list_folder(folder)
    yield from res.entries
    while res.has_more:
        res = dbx.files_list_folder_continue(res.cursor)
        yield from res.entries


def download_folder(args):
    dbx = client()
    to = Path(args.to) / Path(args.folder).name
    files = [e for e in entries(dbx, args.folder) if isinstance(e, FileMetadata)]
    print(f"{len(files)} file(s) in {args.folder}")
    ok = all([get(dbx, e.path_display, to) for e in files])
    sys.exit(0 if ok else 1)


def list_folder(args):
    dbx = client()
    for e in sorted(entries(dbx, args.folder), key=lambda e: e.name.lower()):
        if isinstance(e, FolderMetadata):
            print(f"  [folder]  {e.name}")
        else:
            print(f"  {e.client_modified:%Y-%m-%d %H:%M}  {e.size:>10,}  {e.name}")


# -------------------------------------------------------------------- CLI ---
def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("login", help="sign in to Dropbox once").set_defaults(fn=login)

    s = sub.add_parser("upload-reports", help="upload daily/weekly reports")
    s.add_argument("--date", help="only this date, YYYY-MM-DD")
    s.add_argument("--dest", default=CHIEF_REPORT)
    s.add_argument("--overwrite", action="store_true")
    s.add_argument("--pull", action="store_true", help="git pull first")
    s.set_defaults(fn=upload_reports)

    s = sub.add_parser("upload", help="upload any files")
    s.add_argument("files", nargs="+")
    s.add_argument("--dest", default=CHIEF_REPORT)
    s.add_argument("--overwrite", action="store_true")
    s.set_defaults(fn=upload)

    s = sub.add_parser("download", help="download Dropbox files")
    s.add_argument("paths", nargs="+")
    s.add_argument("--to", default=str(DOWNLOADS))
    s.set_defaults(fn=download)

    s = sub.add_parser("download-folder", help="download every file in a folder")
    s.add_argument("folder")
    s.add_argument("--to", default=str(DOWNLOADS))
    s.set_defaults(fn=download_folder)

    s = sub.add_parser("list", help="list a Dropbox folder")
    s.add_argument("folder", nargs="?", default=CHIEF_REPORT)
    s.set_defaults(fn=list_folder)

    args = p.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
