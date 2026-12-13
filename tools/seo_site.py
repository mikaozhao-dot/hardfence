#!/usr/bin/env python3
"""Post-process public documentation; maintain deterministic discovery metadata."""
from __future__ import annotations
import argparse
import hashlib
import html
import json
import re
import subprocess
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path

BASE = "https://mikaozhao-dot.github.io/hardfence/"
SITEMAP = "http://www.sitemaps.org/schemas/sitemap/0.9"
XHTML = "http://www.w3.org/1999/xhtml"
LOCALES = ("en", "zh-CN", "zh-TW", "ja", "ko", "de", "fr", "es", "pt", "ru")
# Historical benchmark source and deployed product version are intentionally separate.
NOTICE = {
    "en": "Evidence boundary: schema-token counts are deterministic estimates for a tools/list catalog or folded interface, not measured provider invoices or guaranteed per-turn usage. Cache, discovery, tool responses, extra turns and prices change actual cost. Local guard logic requires no model inference; configured MCP upstream processes may use networks or incur charges. Discovery is not authorization. The 16 KiB default limit applies to serialized invocation result JSON, not the RPC wrapper, discovery or upstream memory. See methodology.",
    "zh-CN": "证据边界：Schema Token 为 tools/list 工具目录或折叠接口的确定性估算，不等于实测账单或每轮实际用量。缓存、发现调用、工具响应、额外轮次和价格影响真实费用。本地守卫无需模型推理；配置的 MCP 上游进程可能联网或产生费用。工具发现不是授权边界。默认 16 KiB 上限仅适用于序列化调用结果 JSON，不含 RPC 外壳、发现响应或上游内存。详见方法说明。",
    "zh-TW": "證據邊界：Schema Token 是工具目錄或折疊介面的確定性估算，不等於實測帳單或每輪實際用量。快取、探索、工具回應及價格影響成本。本地守衛無需模型推理；MCP 上游程序可能連網或產生費用。工具探索並非授權。預設 16 KiB 僅限制序列化呼叫結果 JSON，不含 RPC 外殼、探索或上游記憶體。詳見方法說明。",
    "ja": "証拠の範囲：Schema Token はツールカタログの推定値であり、請求額や各ターンの実使用量ではありません。キャッシュ、探索、応答、追加ターン、料金が実費に影響します。ローカルガードは推論不要ですが、MCP の上流プロセスは通信や課金を行う場合があります。探索は認可ではありません。既定 16 KiB は呼び出し結果の JSON のみを対象とします。",
    "ko": "증거 범위: Schema Token은 도구 카탈로그의 추정치이며 실제 청구액이나 매 턴 사용량이 아닙니다. 캐시, 탐색, 응답, 추가 요청 및 가격에 따라 비용이 달라집니다. 로컬 가드는 모델 추론이 필요 없지만 MCP 업스트림 프로세스는 네트워크를 사용하거나 비용을 발생시킬 수 있습니다. 탐색은 권한 부여가 아닙니다. 기본 16 KiB 제한은 호출 결과 JSON에만 적용됩니다.",
    "de": "Evidenzgrenze: Schema-Token sind Schätzwerte des Werkzeugkatalogs, keine gemessenen Rechnungen oder garantierte Nutzung je Turn. Cache, Suche, Antworten, weitere Turns und Preise beeinflussen die Kosten. Lokale Guards benötigen keine Modellinferenz; MCP-Upstream-Prozesse können Netzwerk und Kosten verursachen. Discovery ist keine Autorisierung. Das 16-KiB-Limit betrifft das serialisierte Aufrufergebnis.",
    "fr": "Périmètre des preuves : les tokens de schéma sont des estimations de catalogue, pas des factures mesurées ni une consommation garantie par tour. Cache, découverte, réponses, tours supplémentaires et prix influent sur le coût. Les gardes locales ne requièrent pas d'inférence ; les processus MCP en amont peuvent accéder au réseau ou générer des frais. La découverte ne vaut pas autorisation. La limite de 16 Kio vise le JSON du résultat d'appel.",
    "es": "Alcance de la evidencia: los tokens de esquema son estimaciones del catálogo, no facturas medidas ni uso garantizado por turno. Caché, descubrimiento, respuestas, turnos adicionales y precios afectan el coste. Las guardas locales no requieren inferencia; los procesos MCP ascendentes pueden usar la red o generar cargos. Descubrimiento no es autorización. El límite de 16 KiB se aplica al JSON del resultado de invocación.",
    "pt": "Limite da evidência: tokens de esquema são estimativas do catálogo, não faturas medidas nem uso garantido por turno. Cache, descoberta, respostas, turnos adicionais e preços afetam o custo. As proteções locais não requerem inferência; processos MCP a montante podem acessar a rede ou gerar cobranças. Descoberta não é autorização. O limite de 16 KiB aplica-se ao JSON do resultado de invocação.",
    "ru": "Границы доказательств: токены схемы — оценки каталога инструментов, а не измеренные счета или гарантированный расход за ход. Кэш, поиск, ответы, дополнительные ходы и цены влияют на стоимость. Локальные проверки не требуют инференса; процессы MCP могут обращаться к сети и создавать расходы. Поиск не является авторизацией. Лимит 16 КиБ относится к JSON результата вызова.",
}
PUBLIC_TOP = {"index.html", "video-mcp-token-benchmark.html", "ENGINEERING_AUDIT_2026-12-13.html", "RELEASE_1.1.4.html", "methodology.html"}
EXCLUDED = {"CN_LAUNCH_PACK.html", "LAUNCH_PLAYBOOK.html"}

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def git(*args): return subprocess.check_output(["git", *args], text=True).strip()
def absolute(rel): return BASE + ("" if rel == "index.html" else rel)
def lang_for(rel):
    if rel.startswith("benchmarks/"): return rel.split("/")[1]
    if rel == "arena/zh.html": return "zh-CN"
    if rel == "CN_LAUNCH_PACK.html": return "zh-CN"
    return "en"
def significant_date(path):
    return git("log", "-1", "--format=%cs", "--", str(path)) or git("show", "-s", "--format=%cs", "HEAD")
def alternates(rel, all_pages):
    if rel.startswith("benchmarks/"):
        suffix = rel.split("/", 2)[2]
        candidates = {l:absolute(f"benchmarks/{l}/{suffix}") for l in LOCALES if f"benchmarks/{l}/{suffix}" in all_pages}
        if "en" in candidates: candidates["x-default"]=candidates["en"]
        return candidates
    if rel in ("arena/index.html", "arena/zh.html"):
        return {"en":absolute("arena/index.html"),"zh-CN":absolute("arena/zh.html"),"x-default":absolute("arena/index.html")}
    return {}
SUMMARY = {
    "en": ("{name} MCP benchmark: estimated tool-schema size, optimization tradeoffs and reproducible source evidence.", "MCP benchmark index: 50 servers, estimated schema sizes, methodology and source evidence.", "{name}: MCP tool-schema estimates, optimization tradeoffs and source evidence."),
    "zh-CN": ("{name} MCP 测评：工具 Schema 大小估算、优化取舍与可复现来源。", "50 个 MCP Server 测评索引：Schema 估算、方法与来源。", "{name}：MCP Schema 估算、优化取舍与来源。"),
    "zh-TW": ("{name} MCP 評測：工具 Schema 大小估算、最佳化取捨與可重現來源。", "50 個 MCP Server 評測索引：Schema 估算、方法與來源。", "{name}：MCP Schema 估算、最佳化取捨與來源。"),
    "ja": ("{name} MCP ベンチマーク：ツールスキーマの推定サイズ、最適化と検証可能な資料。", "50 MCP サーバーのスキーマ推定値、方法と資料。", "{name}：MCP スキーマ推定値、最適化と資料。"),
    "ko": ("{name} MCP 벤치마크: 도구 스키마 추정 크기, 최적화 및 검증 자료.", "50개 MCP 서버 스키마 추정치, 방법 및 자료.", "{name}: MCP 스키마 추정치, 최적화 및 자료."),
    "de": ("{name} MCP-Benchmark: geschätzte Tool-Schema-Größe, Optimierung und überprüfbare Quellen.", "50 MCP-Server: Schema-Schätzwerte, Methodik und Quellen.", "{name}: MCP-Schema-Schätzwerte, Optimierung und Quellen."),
    "fr": ("Benchmark MCP {name} : taille estimée des schémas, optimisation et sources vérifiables.", "50 serveurs MCP : estimations de schéma, méthode et sources.", "{name} : estimations de schéma MCP, optimisation et sources."),
    "es": ("Benchmark MCP de {name}: tamaño estimado del esquema, optimización y fuentes verificables.", "50 servidores MCP: estimaciones de esquema, método y fuentes.", "{name}: estimaciones de esquema MCP, optimización y fuentes."),
    "pt": ("Benchmark MCP de {name}: tamanho estimado do esquema, otimização e fontes verificáveis.", "50 servidores MCP: estimativas de esquema, método e fontes.", "{name}: estimativas de esquema MCP, otimização e fontes."),
    "ru": ("Бенчмарк MCP {name}: оценка размера схемы, оптимизация и проверяемые источники.", "50 серверов MCP: оценки схем, методика и источники.", "{name}: оценки схем MCP, оптимизация и источники."),
}
def page_description(rel):
    locale = lang_for(rel)
    name = Path(rel).stem.replace("-", " ")
    a, b, c = SUMMARY[locale]
    if rel.startswith("benchmarks/"):
        return b if name == "index" else (a if "/tools/" in rel else c).format(name=name)
    if rel == "index.html":
        return "Hardfence benchmark hub: 50 MCP servers, ten languages, estimated schema sizes and reproducible methodology."
    return "Video and creative MCP benchmark: estimated tool-schema sizes, optimization tradeoffs and evidence."

def links_for(rel, cluster, md_exists):
    raw = rel[:-5]+".md"
    loc = lang_for(rel)
    esc = html.escape
    tags = [f'<link rel="canonical" href="{esc(absolute(rel))}">']
    tags += [f'<link rel="alternate" hreflang="{esc(k)}" href="{esc(v)}">' for k,v in cluster.items()]
    if md_exists: tags.append(f'<link rel="alternate" type="text/markdown" href="{esc(BASE+raw)}" title="Raw Markdown">')
    llms = f"benchmarks/{loc}/llms.txt" if rel.startswith("benchmarks/") else "llms.txt"
    tags += [f'<link rel="alternate" type="text/plain" href="{esc(BASE+llms)}" title="LLM discovery">']
    if rel.startswith("benchmarks/"):
        tags.append(f'<link rel="alternate" type="application/json" href="{BASE}benchmark-data.json" title="Benchmark dataset">')
    if rel.startswith("arena/"):
        tags.append(f'<link rel="alternate" type="application/json" href="{BASE}arena/results.json" title="Arena replay data">')
    if rel in EXCLUDED: tags.append('<meta name="robots" content="noindex,follow">')
    return "\n".join(tags)
def add_notice(path, rel):
    notice = NOTICE[lang_for(rel)]
    data = path.read_text(encoding="utf-8")
    data = re.sub(r'<link\b[^>]*\brel=["\']canonical["\'][^>]*>','',data,flags=re.I)
    data = re.sub(r'<link\b[^>]*\bhreflang=["\'][^"\']+["\'][^>]*>','',data,flags=re.I)
    return data, notice
def dataset(src, out, rev, version):
    text=(src/"benchmarks/en/index.md").read_text()
    rows=[]
    pattern=re.compile(r"^\|\s*`([a-z0-9-]+)`[^|]*\|\s*\[[^\n]*?\]\(\./tools/([^/)]+)\.md\)\s*\|\s*([^|]+)\|\s*([\d,]+)\s*\|\s*([\d,]+)\s*\|\s*([\d,]+)\s*\|\s*([\d,]+)\s*\|\s*([^|]+)\|",re.M)
    for m in pattern.finditer(text):
        slug, file, source, count, raw, mini, folded, reported = m.groups()
        if slug!=file: raise ValueError(f"slug mismatch {slug} {file}")
        nums=[int(n.replace(",","")) for n in (count,raw,mini,folded)]
        p=src/f"benchmarks/en/tools/{slug}.md"
        body=p.read_text()
        ev=next((line.strip() for line in body.splitlines() if "Evidence Reference" in line), None)
        upstream_commit = re.search(r"\b[0-9a-f]{40}\b", ev or "")
        upstream_url = re.search(r"https?://[^\s`)>]+", ev or "")
        n,r,mn,f=nums
        rows.append({"slug":slug,"source_tier":source.strip(),"tool_count":n,"estimated_raw_schema_tokens":r,"estimated_minified_schema_tokens":mn,"estimated_folded_schema_tokens":f,"calculated_folded_reduction_pct":round((1-f/r)*100,4),"reported_reduction":reported.strip(),"evidence_reference_text":ev,"upstream_commit":upstream_commit.group(0) if upstream_commit else None,"upstream_evidence_url":upstream_url.group(0) if upstream_url else None,"source_sha256":sha(p),"canonical_url":absolute(f"benchmarks/en/tools/{slug}.html"),"raw_markdown_url":BASE+f"benchmarks/en/tools/{slug}.md"})
    if len(rows)!=50 or len({r["slug"] for r in rows})!=50:
        raise ValueError(f"expected 50 unique benchmark rows; got {len(rows)}")
    result={"schema_version":1,"dataset_revision":rev,"deployed_hardfence_version":version,"historical_benchmark_version":"1.1.3","historical_benchmark_note":"Original published matrix; not a remeasurement of the deployed release","metric":"schema token estimate, not invoice or guaranteed per-turn usage","estimator":"ceil(utf8_bytes / 3.7 + punct_count * 0.16); source-specific aggregation as documented","source_index":absolute("benchmarks/en/index.html"),"methodology":absolute("methodology.html"),"workstation_reference":{"tool_count":193,"estimated_raw_schema_tokens":99331,"estimated_folded_schema_tokens":387,"measurement_type":"historical workstation schema estimate, not paired billing"},"synthetic_reference":{"tool_count":93,"estimated_raw_schema_tokens":28050,"estimated_folded_schema_tokens":387,"measurement_type":"synthetic fixture"},"actual_invoice_savings":None,"upstream_network_activity":None,"rows":rows}
    (out/"benchmark-data.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n")
    arena=out/"arena/results.json"
    if arena.exists():
        data=json.loads(arena.read_text())
        data.update(schema_version=data.get("schema",1),deployed_hardfence_version=version,evidence_type="synthetic regression replay; not a general leaderboard",source_revision=rev)
        arena.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n")
    return result

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--src",type=Path,default=Path("docs"))
    ap.add_argument("--site",type=Path,default=Path("_site"))
    ap.add_argument("--previous",type=Path)
    args=ap.parse_args();src,out=args.src,args.site
    version=json.loads(Path("package.json").read_text())["version"]
    rev=git("rev-parse","HEAD")
    all_pages={p.relative_to(out).as_posix() for p in out.rglob("*.html")}
    canonical={r for r in all_pages if r.startswith("benchmarks/") or r.startswith("arena/") or r in PUBLIC_TOP}
    if not PUBLIC_TOP<=canonical or len([r for r in canonical if r.startswith("benchmarks/")])!=550: raise ValueError("Missing public benchmark pages")
    previous={}
    if args.previous and args.previous.exists():
        previous=json.loads(args.previous.read_text())["pages"]
    records={}
    for rel in sorted(canonical|EXCLUDED):
        p=out/rel
        raw=out/(rel[:-5]+".md")
        data,notice=add_notice(p,rel)
        data=re.sub(r'<html lang="[^"]+"', f'<html lang="{lang_for(rel)}"', data, count=1)
        cluster=alternates(rel,canonical)
        data=data.replace("</head>",links_for(rel,cluster,raw.exists())+"\n</head>",1)
        # Human-visible and machine-readable source disclosure is placed before article content.
        if rel.startswith("benchmarks/") or rel in {"index.html","video-mcp-token-benchmark.html"}:
            block=f'<aside class="evidence-boundary" style="border:1px solid #888;padding:1rem;margin:1rem 0"><strong>Evidence / methodology</strong><p>{html.escape(notice)} <a href="{BASE}methodology.html">Methodology</a> · <a href="{BASE}benchmark-data.json">JSON data</a></p></aside>'
            data=data.replace("<main>","<main>"+block,1)
            # Avoid extracting historical per-turn claims into a search snippet.
            desc=html.escape(page_description(rel),quote=True)
            data=re.sub(r'<meta name="description" content="[^"]*">', lambda _: f'<meta name="description" content="{desc}">',data,count=1)
            if raw.exists():
                s=raw.read_text()
                if notice not in s:
                    raw.write_text(f"> {notice} [Methodology]({BASE}methodology.html) · [JSON data]({BASE}benchmark-data.json)\n\n"+s)
        if rel.startswith("arena/"):
            data=data.replace("</main>",f'<p><a href="{BASE}arena/results.json">Machine-readable replay data</a> · <a href="{BASE}ENGINEERING_AUDIT_2026-12-13.html">Engineering audit</a></p></main>',1)
        p.write_text(data)
        if rel in canonical:
            origin=src/(rel[:-5]+".md")
            if not origin.exists(): origin=src/rel
            digest=sha(p)
            old=previous.get(absolute(rel),{})
            # Carry an unchanged page date across builds. Otherwise use content/template Git history,
            # not the wall-clock deployment date. The template change affects visible methodology.
            date=old.get("lastmod") if old.get("sha256")==digest else max(significant_date(origin),significant_date(Path("tools/seo_site.py")))
            records[absolute(rel)]={"sha256":digest,"lastmod":date,"hreflang":cluster,"source":origin.as_posix()}
    for p in out.rglob("llms*.txt"):
        rel=p.relative_to(out).as_posix();loc=lang_for(rel)
        s=p.read_text()
        s=re.sub(r"XML sitemap \(`\d+` URLs\)","XML sitemap (canonical HTML URLs only)",s)
        notice=f"> {NOTICE[loc]}\n> Methodology: {BASE}methodology.html\n> Dataset: {BASE}benchmark-data.json\n\n"
        if s.startswith("# "):
            heading, sep, remainder=s.partition("\n")
            p.write_text(heading+sep+"\n"+notice+remainder.lstrip("\n"))
        else:
            p.write_text(notice+s)
    result=dataset(src,out,rev,version)
    ET.register_namespace("",SITEMAP);ET.register_namespace("xhtml",XHTML)
    root=ET.Element(f"{{{SITEMAP}}}urlset")
    for url,rec in records.items():
        n=ET.SubElement(root,f"{{{SITEMAP}}}url")
        ET.SubElement(n,f"{{{SITEMAP}}}loc").text=url
        ET.SubElement(n,f"{{{SITEMAP}}}lastmod").text=rec["lastmod"]
        for lang,target in rec["hreflang"].items():
            ET.SubElement(n,f"{{{XHTML}}}link",rel="alternate",hreflang=lang,href=target)
    ET.indent(root,space="  ")
    ET.ElementTree(root).write(out/"sitemap.xml",encoding="utf-8",xml_declaration=True)
    (out/"seo-manifest.json").write_text(json.dumps({"schema_version":1,"revision":rev,"version":version,"pages":records},indent=2)+"\n")
    print(f"Canonical HTML: {len(records)}; historical benchmark rows: {len(result['rows'])}; noindex operational HTML: {len(EXCLUDED)}")
if __name__=="__main__": main()
