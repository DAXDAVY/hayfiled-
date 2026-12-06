#!/usr/bin/env python3
"""Send a report file (PDF or DOCX) to a WhatsApp number via the official
WhatsApp Business Cloud API (Meta Graph API).

Setup (one time):
  1. Create a Meta developer app (developers.facebook.com) and add the
     "WhatsApp" product. Note the Phone Number ID it gives you.
  2. Create a permanent access token (System User in Meta Business Settings)
     with whatsapp_business_messaging permission.
  3. Add the recipient number to the app's allowed list (test mode) or
     use a verified business number.
  4. Set environment variables (never hard-code the token):
       export WA_TOKEN="..."            # access token
       export WA_PHONE_ID="..."         # sender Phone Number ID
  5. pip install requests

Usage:
  python send_whatsapp.py --to 15551234567 \
      --file Titan1_Weekly_Chief_Inspector_Report_2026-12-05.pdf \
      --caption "Titan 1 Weekly Chief Inspector Report CIR-W-2026-12-05"

Note: WhatsApp only allows free-form messages (like this document) within
24 hours of the recipient last messaging your business number. Outside that
window you must first send an approved template message (--template NAME).
"""
import argparse
import mimetypes
import os
import sys

import requests

API = "https://graph.facebook.com/v21.0"


def env(name):
    val = os.environ.get(name)
    if not val:
        sys.exit(f"Missing environment variable {name}")
    return val


def upload_media(token, phone_id, path):
    mime = mimetypes.guess_type(path)[0] or "application/octet-stream"
    with open(path, "rb") as fh:
        r = requests.post(
            f"{API}/{phone_id}/media",
            headers={"Authorization": f"Bearer {token}"},
            data={"messaging_product": "whatsapp", "type": mime},
            files={"file": (os.path.basename(path), fh, mime)},
            timeout=60,
        )
    r.raise_for_status()
    return r.json()["id"]


def send(token, phone_id, payload):
    r = requests.post(
        f"{API}/{phone_id}/messages",
        headers={"Authorization": f"Bearer {token}"},
        json={"messaging_product": "whatsapp", **payload},
        timeout=30,
    )
    if not r.ok:
        sys.exit(f"WhatsApp API error {r.status_code}: {r.text}")
    return r.json()


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--to", required=True, help="Recipient number, country code, digits only")
    ap.add_argument("--file", required=True, help="PDF or DOCX to send")
    ap.add_argument("--caption", default="")
    ap.add_argument("--template", help="Approved template to send first (opens the 24h window)")
    ap.add_argument("--lang", default="en_US", help="Template language code")
    a = ap.parse_args()

    if not os.path.isfile(a.file):
        sys.exit(f"File not found: {a.file}")
    # In a Claude cloud environment the real token is saved as a network secret
    # and added to requests by the proxy, so a placeholder is fine there.
    token = os.environ.get("WA_TOKEN") or "proxy-injected"
    phone_id = env("WA_PHONE_ID")

    if a.template:
        send(token, phone_id, {"to": a.to, "type": "template",
                               "template": {"name": a.template, "language": {"code": a.lang}}})
        print(f"Template '{a.template}' sent")

    media_id = upload_media(token, phone_id, a.file)
    res = send(token, phone_id, {"to": a.to, "type": "document",
                                 "document": {"id": media_id,
                                              "filename": os.path.basename(a.file),
                                              "caption": a.caption}})
    print("Sent:", res.get("messages", [{}])[0].get("id", res))


if __name__ == "__main__":
    main()
