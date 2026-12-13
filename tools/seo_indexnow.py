#!/usr/bin/env python3
"""Notify IndexNow only for new or changed verified canonical pages; retain receipts."""
import argparse
import datetime
import json
import re
import subprocess
from pathlib import Path
from seo_audit import BASE, get

KEY = "b44fca5184a5a65d6d115294cc4ae682"
KEY_URL = BASE + KEY + ".txt"
ENDPOINT = "https://api.indexnow.org/indexnow"

def changed_pages(current, previous):
    return sorted(u for u, rec in current.items() if rec["sha256"] != previous.get(u, {}).get("sha256"))

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--manifest", type=Path, required=True)
    p.add_argument("--previous", type=Path)
    p.add_argument("--bootstrap", action="store_true", help="Explicitly allow initial full submission")
    p.add_argument("--audit", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    current = json.loads(args.manifest.read_text())
    old = json.loads(args.previous.read_text())["pages"] if args.previous and args.previous.exists() else {}
    pages = current["pages"]
    targets = changed_pages(pages, old)
    audit = json.loads(args.audit.read_text())
    summary = audit["summary"]
    checked = {r["url"]: r for r in audit["rows"]}
    record = {"timestamp_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
              "revision": current["revision"], "previous_manifest_present": bool(old),
              "changed_urls": targets, "removed_from_sitemap": sorted(set(old)-set(pages)),
              "removed_urls_not_submitted": True,
              "index_status": "unknown", "endpoint": ENDPOINT, "key_location": KEY_URL,
              "http_status": None, "state": "not_sent"}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    def save():
        args.output.write_text(json.dumps(record, ensure_ascii=False, indent=2)+"\n")
        print(json.dumps({k:v for k,v in record.items() if k not in ("changed_urls","removed_from_sitemap","response_body")}, ensure_ascii=False))
    if not old and not args.bootstrap:
        record["state"]="previous_manifest_missing";save();return 1
    if summary["technical_eligibility_count"] != len(pages) or summary["root_robots_status"] != 200 or not summary["root_robots_sitemap_declared"] or any(not checked.get(u,{}).get("technically_eligible") or checked[u].get("sha256")!=r["sha256"] for u,r in pages.items()):
        record["state"]="blocked_by_live_audit";save();return 1
    if not targets:
        record["state"]="no_changes";save();return 0
    if any(not u.startswith(BASE) for u in targets) or len(targets)>10000:
        record["state"]="invalid_target";save();return 1
    key = get(KEY_URL)
    if key["status"]!=200 or key["body"].strip()!=KEY or key["final_url"]!=KEY_URL:
        record["state"]="key_verification_failed";record["key_http_status"]=key["status"];save();return 1
    payload={"host":"mikaozhao-dot.github.io","key":KEY,"keyLocation":KEY_URL,"urlList":targets}
    # A single POST, no automatic retries on 429, timeout or ambiguous delivery.
    proc=subprocess.run(["curl","--silent","--show-error","--proto","=https","--connect-timeout","10","--max-time","45","-H","Content-Type: application/json; charset=utf-8","--data-binary","@-","-w","\n%{http_code}",ENDPOINT],input=json.dumps(payload),capture_output=True,text=True)
    body,_,code=proc.stdout.rpartition("\n")
    code=int(code) if re.fullmatch(r"\d{3}",code) else 0
    record.update(http_status=code,response_body=body[:10000],transport_error=proc.stderr[:1000],state="accepted" if code==200 and not proc.returncode else "validation_pending" if code==202 and not proc.returncode else "failed_or_ambiguous")
    save()
    return 0 if record["state"] in ("accepted","validation_pending") else 1

if __name__ == "__main__":
    raise SystemExit(main())
