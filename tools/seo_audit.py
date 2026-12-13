#!/usr/bin/env python3
"""Audit public Pages URLs. Network tooling, not part of the local guard runtime."""
import argparse
import concurrent.futures
import datetime
import json
import hashlib
import re
import subprocess
import tempfile
import time
import xml.etree.ElementTree as ET
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit
from urllib.robotparser import RobotFileParser

BASE = "https://mikaozhao-dot.github.io/hardfence/"
ROOT = "https://mikaozhao-dot.github.io/robots.txt"
AGENTS = ("Googlebot", "bingbot", "OAI-SearchBot", "PerplexityBot")
NS = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9", "h": "http://www.w3.org/1999/xhtml"}

class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.canonical = []
        self.alternates = {}
        self.duplicate_languages = []
        self.robots = []
        self.lang = ""
        self.title = False
        self.main = False
        self.sources = []
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "html": self.lang = a.get("lang", "")
        if tag == "title": self.title = True
        if tag == "main": self.main = True
        if tag == "meta" and a.get("name", "").lower() in ("robots", "googlebot", "bingbot"):
            self.robots.append(a.get("content", ""))
        if tag == "link":
            rel = a.get("rel", "").lower().split()
            if "canonical" in rel: self.canonical.append(a.get("href", ""))
            if "alternate" in rel and a.get("hreflang"):
                language = a["hreflang"]
                if language in self.alternates: self.duplicate_languages.append(language)
                self.alternates[language] = a.get("href", "")
            if "alternate" in rel and a.get("type") in ("text/markdown", "text/plain", "application/json"):
                self.sources.append(a.get("href", ""))

def get(url):
    # Restrict target host and HTTPS; record final URL, headers and body separately.
    if urlsplit(url).netloc != urlsplit(BASE).netloc or not url.startswith("https://"):
        raise ValueError("URL outside site host")
    with tempfile.TemporaryDirectory() as td:
        h, b = Path(td)/"headers", Path(td)/"body"
        args = ["curl", "--silent", "--show-error", "--location", "--max-redirs", "5",
                "--proto", "=https", "--proto-redir", "=https", "--connect-timeout", "8",
                "--max-time", "25", "--retry", "1", "--retry-delay", "1",
                "-A", "Hardfence-SEO-Audit/1.0", "-H", "Cache-Control: no-cache", "-D", str(h), "-o", str(b),
                "-w", "%{http_code}\n%{url_effective}\n%{content_type}", url]
        p = subprocess.run(args, capture_output=True, text=True)
        parts = p.stdout.splitlines()
        code = int(parts[0]) if parts and parts[0].isdigit() else 0
        final = parts[1] if len(parts) > 1 else ""
        ctype = parts[2] if len(parts) > 2 else ""
        headers = h.read_text(errors="replace") if h.exists() else ""
        final_headers = re.split(r"\r?\n\r?\n", headers.strip())[-1]
        body = b.read_text(encoding="utf-8", errors="replace") if b.exists() else ""
        return {"status": code, "final_url": final, "content_type": ctype,
                "headers": final_headers, "body": body, "error": p.stderr[:300] if p.returncode else ""}

def read_sitemap(path):
    root = ET.parse(path).getroot()
    records = {}
    for n in root.findall("s:url", NS):
        url = n.findtext("s:loc", namespaces=NS)
        if not url or url in records or not url.startswith(BASE):
            raise ValueError(f"Invalid/duplicate sitemap URL: {url}")
        records[url] = {a.attrib["hreflang"]: a.attrib["href"] for a in n.findall("h:link", NS)}
    return records

def robots_info():
    f = get(ROOT)
    parser = RobotFileParser(ROOT)
    if f["status"] == 200 and not f["error"]:
        parser.parse(f["body"].splitlines())
    elif 400 <= f["status"] < 500 and f["status"] != 429:
        parser.allow_all = True
    else:
        parser.disallow_all = True
    return f, parser

def inspect(url, expected, canonical_pages, robots):
    row = {"url": url, "kind": "canonical_html" if url in canonical_pages else "legacy_or_discovery",
           "actual_index_status": "unknown_not_inspected_in_search_console"}
    try:
        f = get(url)
    except Exception as e:
        row.update(status=0, issues=["fetch_error"], error=str(e), technically_eligible=False)
        return row
    row.update({k:v for k,v in f.items() if k not in ("headers","body")})
    issues = []
    allowed = {agent: robots.can_fetch(agent, url) for agent in AGENTS}
    row["robots_allowed"] = allowed
    if f["error"] or f["status"] != 200: issues.append("http_not_200")
    if f["final_url"] != url: issues.append("redirect_or_final_url_mismatch")
    if not all(allowed.values()): issues.append("robots_denied_or_unavailable")
    xrobots = re.findall(r"(?im)^x-robots-tag:\s*(.*)$", f["headers"])
    page = Page()
    is_html = "text/html" in f["content_type"].lower()
    if is_html: page.feed(f["body"])
    row.update(canonical=page.canonical, hreflang=page.alternates, lang=page.lang,
               x_robots_tag=xrobots, meta_robots=page.robots, discovery_links=page.sources)
    noindex = any(re.search(r"\b(noindex|none)\b", v, re.I) for v in xrobots+page.robots)
    row["noindex"] = noindex
    row["sha256"] = hashlib.sha256(f["body"].encode("utf-8")).hexdigest()
    if row["kind"] == "canonical_html":
        if not is_html or not page.title or not page.main: issues.append("not_expected_html")
        if page.canonical != [url]: issues.append("canonical_mismatch")
        if noindex: issues.append("noindex")
        if expected != page.alternates or page.duplicate_languages: issues.append("hreflang_mismatch")
        expected_lang = next((k for k,v in expected.items() if v==url and k!="x-default"), "")
        if expected_lang and page.lang.lower() != expected_lang.lower(): issues.append("html_lang_mismatch")
    elif is_html:
        # Legacy content deliberately excluded from the new sitemap must not be silently counted as eligible.
        row["legacy_html_noindex"] = noindex
        if not noindex: issues.append("excluded_html_missing_noindex")
    row["issues"] = issues
    row["technically_eligible"] = row["kind"] == "canonical_html" and not issues
    return row

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--sitemap", type=Path, required=True)
    ap.add_argument("--legacy-sitemap", type=Path)
    ap.add_argument("--legacy-urls", type=Path)
    ap.add_argument("--manifest", type=Path)
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--strict", action="store_true")
    args = ap.parse_args()
    current = read_sitemap(args.sitemap)
    legacy = read_sitemap(args.legacy_sitemap) if args.legacy_sitemap else {}
    if args.legacy_urls:
        for url in args.legacy_urls.read_text().splitlines():
            if not url.startswith(BASE): raise ValueError("Legacy URL outside site")
            legacy.setdefault(url,{})
    manifest = json.loads(args.manifest.read_text())["pages"] if args.manifest else {}
    canonical = {u for u in current if u.endswith(".html") or u == BASE}
    targets = sorted(set(current)|set(legacy))
    robots_raw, robots = robots_info()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    started = time.monotonic()
    rows = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1,min(8,args.workers))) as ex:
        jobs = {ex.submit(inspect,u,current.get(u,{}),canonical,robots):u for u in targets}
        for i, f in enumerate(concurrent.futures.as_completed(jobs), 1):
            rows.append(f.result())
            if i%50==0 or i==len(targets):
                print(f"Audited {i}/{len(targets)}", flush=True)
    rows.sort(key=lambda r:r["url"])
    by_url = {r["url"]:r for r in rows}
    for r in rows:
        if r["kind"] != "canonical_html": continue
        if manifest and (r.get("sha256") != manifest.get(r["url"],{}).get("sha256")):
            r["issues"].append("deployed_content_hash_mismatch")
            r["technically_eligible"] = False
        for lang, target in r.get("hreflang",{}).items():
            if target not in by_url or target not in canonical or not target.startswith(BASE) or r["url"] not in by_url[target].get("hreflang",{}).values():
                r["issues"].append("hreflang_target_missing_or_not_reciprocal")
                r["technically_eligible"] = False
                break
    summary = {"timestamp_utc":datetime.datetime.now(datetime.timezone.utc).isoformat(),
               "url_count":len(rows),"legacy_count":len(legacy),"canonical_count":len(canonical),
               "status_counts":dict(Counter(str(r["status"]) for r in rows)),
               "issues":dict(Counter(i for r in rows for i in r["issues"])),
               "technical_eligibility_count":sum(r["technically_eligible"] for r in rows),
               "actual_indexed_count":None,
               "root_robots_status":robots_raw["status"],"root_robots_error":robots_raw["error"],
               "root_robots_sitemap_declared":f"Sitemap: {BASE}sitemap.xml" in robots_raw["body"],
               "elapsed_seconds":round(time.monotonic()-started,2)}
    args.output.write_text(json.dumps({"summary":summary,"rows":rows},ensure_ascii=False,indent=2)+"\n")
    print(json.dumps(summary,ensure_ascii=False),flush=True)
    if args.strict and (summary["technical_eligibility_count"] != len(canonical) or any(r["status"]!=200 or r.get("error") or "excluded_html_missing_noindex" in r["issues"] for r in rows) or summary["root_robots_status"]!=200 or not summary["root_robots_sitemap_declared"]): return 1
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
