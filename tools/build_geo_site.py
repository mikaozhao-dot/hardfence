import html, pathlib, re, shutil
import markdown

src = pathlib.Path("docs")
out = pathlib.Path("_site")
shutil.rmtree(out, ignore_errors=True)
shutil.copytree(src, out)

CSS = """
:root { color-scheme: light dark; --bg:#ffffff; --fg:#1f2328; --muted:#59636e; --border:#d0d7de; --code:#f6f8fa; --accent:#0969da; }
@media (prefers-color-scheme: dark) { :root { --bg:#0d1117; --fg:#e6edf3; --muted:#8b949e; --border:#30363d; --code:#161b22; --accent:#58a6ff; } }
body { margin:0; font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif; background:var(--bg); color:var(--fg); line-height:1.65; }
.wrap { max-width:980px; margin:0 auto; padding:2rem 1.25rem 4rem; }
a { color:var(--accent); text-decoration:none; } a:hover { text-decoration:underline; }
h1,h2,h3 { line-height:1.25; margin-top:1.75rem; }
h1 { border-bottom:1px solid var(--border); padding-bottom:.4rem; }
blockquote { margin:1rem 0; padding:.6rem 1rem; border-left:4px solid var(--accent); background:var(--code); color:var(--muted); }
pre { background:var(--code); padding:1rem; border-radius:8px; overflow-x:auto; border:1px solid var(--border); }
code { background:var(--code); padding:.15rem .35rem; border-radius:4px; font-size:.9em; }
pre code { background:none; padding:0; }
table { border-collapse:collapse; width:100%; margin:1rem 0; display:block; overflow-x:auto; }
th,td { border:1px solid var(--border); padding:.45rem .7rem; text-align:left; font-size:.92rem; }
th { background:var(--code); }
.topbar { display:flex; justify-content:space-between; flex-wrap:wrap; gap:.75rem; padding-bottom:1rem; margin-bottom:1.5rem; border-bottom:1px solid var(--border); font-size:.9rem; }
"""

md_ext = ["tables", "fenced_code", "toc", "sane_lists"]
link_re = re.compile(r'href="([^":#]+)\.md(#[^"]*)?"')
count = 0

for md_path in sorted(src.rglob("*.md")):
    rel = md_path.relative_to(src)
    raw = md_path.read_text(encoding="utf-8")
    title_m = re.search(r"^#\s+(.+)$", raw, flags=re.M)
    title = title_m.group(1).strip() if title_m else rel.stem
    desc_m = re.search(r"^>\s+(.+)$", raw, flags=re.M)
    desc = re.sub(r"[`*_[\]()]", "", desc_m.group(1).strip())[:160] if desc_m else title

    # Detect HTML lang attribute from benchmarks/<locale>/...
    parts = rel.parts
    lang = parts[1] if len(parts) >= 2 and parts[0] == "benchmarks" else "en"

    body_html = markdown.markdown(raw, extensions=md_ext)
    body_html = link_re.sub(
        lambda m: f'href="{m.group(1)}.html{m.group(2) or ""}"',
        body_html,
    )

    rel_url = rel.with_suffix(".html").as_posix()
    raw_md_url = rel.as_posix()
    canonical = f"https://mikaozhao-dot.github.io/hardfence/{'' if rel_url == 'index.html' else rel_url}"
    root_rel = "../" * (len(parts) - 1) if len(parts) > 1 else ""

    page_html = f"""<!doctype html>
<html lang="{html.escape(lang)}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)} | hardfence</title>
<meta name="description" content="{html.escape(desc)}">
<link rel="canonical" href="{html.escape(canonical)}">
<style>{CSS}</style>
</head>
<body>
<div class="wrap">
  <nav class="topbar">
    <div><a href="{root_rel}index.html"><strong>hardfence GEO Benchmark Hub</strong></a> · <a href="{root_rel}llms.txt">llms.txt</a> · <a href="{root_rel}sitemap.xml">sitemap.xml</a></div>
    <div><a href="{html.escape(md_path.name)}">Raw Markdown</a> · <a href="https://github.com/mikaozhao-dot/hardfence">GitHub Repo</a></div>
  </nav>
  <main>{body_html}</main>
</div>
</body>
</html>
"""
    target = out / rel.with_suffix(".html")
    target.write_text(page_html, encoding="utf-8")
    count += 1

(out / ".nojekyll").write_text("", encoding="utf-8")
print(f"Built {count} HTML pages + preserved all raw .md / llms.txt / sitemap.xml / robots.txt")
