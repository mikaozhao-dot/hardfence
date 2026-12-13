#!/usr/bin/env python3
"""Record public project metrics; missing private search/provider evidence stays null."""
import argparse
import datetime
import json
import subprocess
from pathlib import Path

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    record={"timestamp_utc":datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "repository":"mikaozhao-dot/hardfence","github_public":None,
            "google_indexed":None,"bing_indexed":None,"google_clicks":None,
            "google_impressions":None,"bing_clicks":None,"github_unique_visitors":None,
            "verified_geo_citation_rate":None,"qualified_leads":None,
            "note":"null means not observed, not zero. Public GitHub counters are not acquisition attribution."}
    r=subprocess.run(["curl","--silent","--show-error","--fail","--max-time","20",
        "-H","Accept: application/vnd.github+json","https://api.github.com/repos/mikaozhao-dot/hardfence"],capture_output=True,text=True)
    if r.returncode==0:
        try:
            data=json.loads(r.stdout)
            record["github_public"]={k:data.get(k) for k in ("stargazers_count","forks_count","open_issues_count","subscribers_count")}
        except (ValueError,TypeError):
            record["github_public_error"]="Invalid JSON"
    else: record["github_public_error"]=r.stderr[:500]
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(record,indent=2)+"\n")
    print(json.dumps(record))
if __name__=="__main__":main()
