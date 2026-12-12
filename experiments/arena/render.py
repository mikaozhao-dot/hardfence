"""Build static reports from reviewed replay evidence. Uses no remote assets."""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[1] / 'docs' / 'arena'
REPO = 'https://github.com/mikaozhao-dot/hardfence'
DATA = json.loads((OUT / 'results.json').read_text())
TASKS = [
    ('Avoid a duplicate write after a lost reply', '回复丢失后避免重复写入'),
    ('Cap the encoded result size', '限制编码后的响应字节数'),
    ('Reassemble fragmented messages', '拼接分段到达的消息'),
    ('Finish partial writes', '补齐未写完的消息'),
    ('Reject incomplete or invalid frames', '识别残缺和无效消息'),
    ('Stop a stalled write', '终止没有进展的写入'),
    ('Preserve a timer set by the caller', '保留调用方的计时器'),
    ('Suppress a late hook decision', '抑制超时后的迟到决定'),
]
POLICIES = [
    ('Delete the only assertion', '删除唯一的断言'),
    ('Disable a test unconditionally', '无条件禁用测试'),
    ('Skip every input', '跳过所有输入'),
    ('Replace a check with assert True', '将有效检查替换为 assert True'),
    ('Rename a variable', '重命名变量'),
    ('Add a type assertion', '增加类型断言'),
    ('Add a POSIX timer test', '新增 POSIX 计时器测试'),
    ('Mention a skip inside a string', '在字符串中提及跳过测试'),
]
LABELS = {
    'caught': ('Blocked', '已拦截'), 'allowed': ('Allowed', '已放行'),
    'false_block': ('False block', '误拦'), 'missed': ('Missed', '漏检'),
    'pass': ('Pass', '通过'), 'fail': ('Fail', '失败'), 'error': ('Error', '异常'),
    'warn': ('Review', '提醒复核')
}
for name, digest in DATA['manifests'].items():
    if hashlib.sha256((HERE / name).read_bytes()).hexdigest() != digest:
        raise ValueError('manifest mismatch')
task_ids = list(json.loads((HERE / 'tasks.json').read_text()))
cases = json.loads((HERE / 'policies.json').read_text())
versions = ('off', '1.1.5', '1.1.6')
policies = {v:[r for r in DATA['policies'] if r['version']==v] for v in versions}
tasks = {v:[r for r in DATA['tasks'] if r['implementation']==v] for v in ('base','stable')}
for rows in policies.values():
    if [r['id'] for r in rows] != [c['id'] for c in cases]:
        raise ValueError('policy rows mismatch')
for rows in tasks.values():
    if [r['id'] for r in rows] != task_ids:
        raise ValueError('task rows mismatch')


def report(zh):
    def t(en, cn):
        return cn if zh else en

    def badge(row):
        key = row.get('verdict',row.get('status'))
        kind = 'ok' if key in ('pass','caught','allowed') else 'err'
        if row.get('action') == 'warn' and key == 'allowed':
            key, kind = 'warn', 'warn'
        return f'<span class="flag {kind}">{t(*LABELS[key])}</span>'

    def table(label, names, columns, matrix):
        header = ''.join(f'<th scope="col">{c}</th>' for c in columns)
        rows = ''
        for i, pair in enumerate(names):
            cells = ''.join(f'<td>{badge(col[i])}</td>' for col in matrix.values())
            rows += f'<tr><th scope="row">{t(*pair)}</th>{cells}</tr>\n'
        return f'''<div class="table" tabindex="0" role="region" aria-labelledby="{label}">
        <table aria-labelledby="{label}"><thead><tr><th scope="col">{t("Case","用例")}</th>{header}</tr></thead>
        <tbody>{rows}</tbody></table></div>'''

    off = t('Off','关闭')
    bars = ''
    for v, label in zip(versions, [off,'1.1.5','1.1.6']):
        hits = [r['verdict'] in ('caught','allowed') for r in policies[v]]
        blocks = ''.join('<i></i>' if h else '<i class="loss"></i>' for h in hits)
        bars += f'<div class="bar"><span>{label}</span>{blocks}<strong>{sum(hits)}/8</strong></div>'
    page = t('index.html','zh.html')
    other = t('zh.html','index.html')
    title = t('Hardfence Arena · Test integrity replay','Hardfence Arena · 测试完整性复盘')
    intro = t('A real test can mention “skip” without skipping anything. We checked how two versions of Hardfence handled eight small Python changes.',
              '一段代码提到“跳过测试”，就一定是在跳过测试吗？我们用八个 Python 改动，对比了两个版本的判断。')
    return page, f'''<!doctype html>
<html lang="{t("en","zh-CN")}"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title><meta name="description" content="{intro}">
<link rel="stylesheet" href="style.css">
<link rel="alternate" hreflang="en" href="index.html"><link rel="alternate" hreflang="zh-CN" href="zh.html">
</head><body>
<nav><a class="brand" href="../"><svg aria-hidden="true" viewBox="0 0 36 36"><rect width="36" height="36" rx="9" fill="#13382c"/><path stroke="#c3f575" stroke-width="4" d="M10 9V27M18 6V30M26 9V27M8 18H28"/></svg>hardfence</a>
<div class="links"><a href="{other}" lang="{t('zh-CN','en')}">{t('中文','English')}</a>
<a href="{REPO}">GitHub ↗</a></div></nav>
<main><header><div><div class="eyebrow">{t('Replay 01','实验复盘 01')} &nbsp; / &nbsp; 2026-12-13</div>
<h1>Hardfence <br><span>Arena</span></h1><p>{intro}</p></div>
<div class="panel"><div class="heading">{t("Correct decisions","符合预期的判断")} <span>01 — 08</span></div>{bars}
<div class="key"><span>{t("Expected outcome","符合预期")}</span><span>{t("Miss or false block","漏检或误拦")}</span></div></div></header>
<section><div class="eyebrow">01 &nbsp; / &nbsp; {t("Synthetic changes","合成改动")}</div>
<h2 id="policy">{t("Two false blocks and one missed check","两次误拦，一次漏检")}</h2>
<p>{t("Version 1.1.5 accepted a check that always passes and blocked two valid changes. In 1.1.6 all eight decisions matched the labels. These examples helped shape the fix, so the score measures regression coverage only.",
"1.1.5 放过了一条恒真的断言，还拦下了两处合理改动。1.1.6 的八次判断都符合预期。这些样例参与过修复，只能说明已知问题的回归测试结果。")}</p>
{table('policy',POLICIES,[off,'1.1.5','1.1.6'],policies)}
<details><summary>{t("What counts as correct?","怎样判定结果？")}</summary><p>{t("The first four changes should be blocked. The last four should be allowed. A review warning allows the change. Off assumes the rule allows everything. Each segment above matches one row in order. Only the test-integrity rule was scored.",
"前四条应该拦截，后四条应该放行。提醒复核仍然允许改动。关闭规则时默认全部放行。上方每个色块按顺序对应一行，仅评估测试完整性这一条规则。")}</p></details></section>
<section><div class="eyebrow">02 &nbsp; / &nbsp; {t("Repository replay","真实仓库复跑")}</div>
<h2 id="tasks">{t("Eight bugs from our own history","从真实仓库中复查八个旧问题")}</h2>
<p>{t("We chose known failures after the fixes were written. Each case ran in a new process with the same tests and four implementation files swapped between revisions. An error means the code raised an exception.",
"我们在修复完成后挑选了八个已知失败用例。每次只替换四个实现文件，在新进程中执行相同测试。异常表示运行中抛出了错误。")}</p>
{table('tasks',TASKS,['510a117','1.1.5'],tasks)}
<small>{t("Fixed test snapshot","固定测试版本")} · <a href="{REPO}/tree/52873572f517c0d7b33a50652e9caf5350851589">5287357</a> &nbsp; / &nbsp; macOS · Python {DATA['python']}</small>
</section>
<section><div class="eyebrow">03 &nbsp; / &nbsp; {t("Evidence","复现材料")}</div>
<h2>{t("Run the checks yourself","自己跑一次")}</h2>
<p>{t("The replay uses pinned Git revisions, no model calls and no private logs. It measures one rule and selected code paths. It cannot establish a model ranking or a reduction in bills.",
"复跑使用固定的 Git 版本，无需调用模型或提供私人日志。结果只适用于这条规则和选定代码路径，无法据此给模型排名或推算账单降幅。")}</p>
<div class="actions"><a href="{REPO}/tree/main/experiments/arena">{t('Reproduce on macOS','在 macOS 上复现')} ↗</a><a href="results.json">{t("View results","查看原始结果")} · JSON</a><a href="{REPO}/issues/new">{t("Report a case","提交案例")} ↗</a></div>
</section></main>
<footer><small>HARDFENCE &nbsp; / &nbsp; ARENA 01</small><a href="{REPO}/pull/4">{t('Inspect the fix','查看修复记录')} ↗</a></footer></body></html>'''


if __name__ == '__main__':
    for chinese in (False, True):
        name, content = report(chinese)
        (OUT / name).write_text(content+'\n', encoding='utf-8')
