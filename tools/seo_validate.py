#!/usr/bin/env python3
"""Verify built pages without sending network traffic."""
import argparse
import hashlib
import json
from pathlib import Path
from seo_audit import BASE, Page, read_sitemap

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--site",type=Path,default=Path("_site"));a=p.parse_args()
    site=a.site
    entries=read_sitemap(site/"sitemap.xml")
    manifest=json.loads((site/"seo-manifest.json").read_text())["pages"]
    assert set(entries)==set(manifest)
    assert len(entries)>=557
    assert len([u for u in entries if "/benchmarks/" in u])==550
    descriptions = {}
    for url,expected in entries.items():
        rel=url[len(BASE):] or "index.html"
        path=site/rel
        pg=Page();pg.feed(path.read_text())
        assert pg.canonical==[url],(url,pg.canonical)
        assert pg.alternates==expected and not pg.duplicate_languages,(url,pg.alternates)
        assert pg.title and pg.main and pg.lang and not pg.robots,url
        assert manifest[url]["sha256"]==hashlib.sha256(path.read_bytes()).hexdigest(),url
        for lang,target in expected.items():
            assert target.startswith(BASE) and target in entries and url in entries[target].values(),(url,target)
            if lang!="x-default" and target==url: assert pg.lang.lower()==lang.lower()
        for resource in pg.sources:
            assert resource.startswith(BASE) and (site/resource[len(BASE):]).is_file(),(url,resource)
        if "/benchmarks/" in url:
            assert "evidence-boundary" in path.read_text(),url
            assert len(pg.sources)==3,url
            import re
            desc = re.search(r'<meta name="description" content="([^"]+)">', path.read_text())
            assert desc, url
            key = (pg.lang, desc.group(1))
            assert key not in descriptions, (url, descriptions.get(key))
            descriptions[key] = url
    for n in ("CN_LAUNCH_PACK.html","LAUNCH_PLAYBOOK.html"):
        pg=Page();pg.feed((site/n).read_text());assert any("noindex" in x for x in pg.robots),n
    dataset=json.loads((site/"benchmark-data.json").read_text())
    assert len(dataset["rows"])==50 and dataset["actual_invoice_savings"] is None
    assert len({r["slug"] for r in dataset["rows"]})==50
    assert dataset["upstream_network_activity"] is None
    legacy=Path("tools/seo_legacy_urls.txt").read_text().splitlines()
    assert len(legacy)==len(set(legacy))==568
    for u in legacy:
        assert (site/(u[len(BASE):] or "index.html")).is_file(),u
    print(f"Static gate PASS: {len(entries)} canonical HTML, {len(set(legacy)|set(entries))} legacy+current URLs, 50 dataset rows")
if __name__=="__main__": main()
