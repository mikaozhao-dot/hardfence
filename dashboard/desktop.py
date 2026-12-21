"""Shared desktop data. Neither desktop app needs an HTTP server."""
from __future__ import annotations

import json
import sys
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from dashboard.data import build_view_model, build_view_model_from_ledger
from dashboard.sample_data import normalized_sample_events

NAMES = {
    "token-autopsy": ("大文件拦截", "Large files", "避免把整份大文件送入上下文。", "Avoid loading oversized files."),
    "mcp-diet": ("MCP 工具精简", "MCP tools", "按需加载工具，缩短工具清单。", "Load tool schemas on demand."),
    "egress-shield": ("敏感数据防护", "Secret checks", "检查外发请求和命令输出。", "Check outgoing calls and Bash output."),
    "atomic-edit-guard": ("编辑防撞", "Edit conflicts", "文件变化后，提醒先重新读取。", "Flag changes since the last read."),
    "slop-gate": ("代码质量检查", "Code quality", "识别测试被跳过、删除等问题。", "Flag deleted or skipped tests."),
    "other": ("其他护栏", "Other", "其他版本写入的护栏记录。", "Unrecognized ledger entries."),
}


def snapshot(mode="real", lang="en", path=None):
    if mode not in {"real", "real-full", "sample", "sample-full"} or lang not in ("en", "zh"):
        raise ValueError("Unsupported dashboard request")
    full = mode.endswith("-full")
    zh = lang == "zh"
    if mode.startswith("sample"):
        vm = build_view_model(normalized_sample_events(), sample=True, ledger_display="Demo", full_paths=full)
    else:
        vm = build_view_model_from_ledger(path, full_paths=full)
        if not full:
            vm["ledger"]["display_path"] = "本机账本" if zh else "Local ledger"
    for engine in vm["engines"]:
        labels = NAMES[engine["slug"]]
        engine["name"], engine["blurb"] = labels[0::2] if zh else labels[1::2]
    for event in vm["recent"] + [e["last_event"] for e in vm["engines"] if e["last_event"]]:
        event["engine_name"] = NAMES[event["engine"]][0 if zh else 1]
        if zh:
            event["what"] = next((text for key, text in (
                ("fold", "精简工具清单"), ("block", "已拦截"), ("intercept", "已拦截"),
                ("warn", "提醒"), ("redact", "已隐藏敏感内容"),
            ) if key in event["action"]), "已记录")
        if not full:
            event["detail"] = ""
        event.pop("raw_engine", None)
        event.pop("action", None)
    return vm


if __name__ == "__main__":
    print(json.dumps(snapshot(*sys.argv[1:3]), allow_nan=False))
