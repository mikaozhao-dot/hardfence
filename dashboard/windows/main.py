"""Hardfence desktop for Windows. Run with Python or the packaged executable."""
import argparse
import locale
import sys
import tkinter as tk
from datetime import datetime
from pathlib import Path
from tkinter import ttk

if not getattr(sys, "frozen", False):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from dashboard import __version__
from dashboard.desktop import snapshot

BG, CARD, FG, MUTED = "#10141b", "#1a2330", "#f3f6fc", "#a8b9cf"
BLUE, GREEN = "#60aaff", "#7de3be"


class Panel:
    def __init__(self, root, lang, demo):
        self.root, self.lang, self.demo = root, lang, demo
        self.events = False
        self.details = False
        self.root.title(f"Hardfence   ·   {__version__}")
        root.geometry("1150x850")
        root.minsize(830, 630)
        root.configure(bg=BG)
        style = ttk.Style(root)
        style.theme_use("clam")
        style.configure("Treeview", background=CARD, foreground=FG, fieldbackground=CARD,
                        rowheight=29, borderwidth=0, font=("Microsoft YaHei UI", 10))
        style.configure("Treeview.Heading", background="#25354a", foreground=FG, borderwidth=0)
        self.body = tk.Frame(root, bg=BG)
        self.body.pack(fill="both", expand=True, padx=22, pady=16)
        self.render()
        root.after(15000, self.tick)

    def tick(self):
        self.render()
        self.root.after(15000, self.tick)

    def toggle(self, key):
        if key == "lang":
            self.lang = "en" if self.lang == "zh" else "zh"
        else:
            setattr(self, key, not getattr(self, key))
        if key == "demo":
            self.details = False
        self.render()

    def label(self, parent, value, size=10, color=FG, bold=False):
        return tk.Label(parent, text=value, bg=parent["bg"], fg=color, anchor="w",
                        font=("Microsoft YaHei UI", size, "bold" if bold else "normal"))

    def button(self, parent, text, key):
        tk.Button(parent, text=text, command=lambda: self.toggle(key), bg="#293b54", fg=FG,
                  activebackground="#395576", activeforeground=FG, bd=0, padx=11, pady=6,
                  font=("Microsoft YaHei UI", 10)).pack(side="right", padx=4)

    def render(self):
        for w in self.body.winfo_children():
            w.destroy()
        zh = self.lang == "zh"
        def tr(cn, en):
            return cn if zh else en
        top = tk.Frame(self.body, bg=BG)
        top.pack(fill="x", pady=(0, 12))
        self.label(top, "Hardfence", 17, FG, True).pack(side="left")
        self.label(top, tr("  示例数据", "  SAMPLE DATA") if self.demo else tr("  本机账本", "  Local ledger"),
                   11, "#ffcb78" if self.demo else GREEN, True).pack(side="left")
        self.button(top, "English" if zh else "中文", "lang")
        self.button(top, tr("返回本机", "My data") if self.demo else tr("查看示例", "Sample data"), "demo")
        self.button(top, tr("隐藏备注", "Hide notes") if self.details else tr("显示原始备注", "Show raw notes"), "details")
        mode = ("sample" if self.demo else "real") + ("-full" if self.details else "")
        self.vm = snapshot(mode, self.lang)
        t = self.vm["totals"]
        hero = tk.Frame(self.body, bg="#192e49", padx=20, pady=12)
        hero.pack(fill="x")
        left = tk.Frame(hero, bg=hero["bg"])
        left.pack(side="left")
        self.label(left, tr("累计节省的 Token", "Tokens saved"), 11, MUTED).pack(anchor="w")
        self.label(left, f"{t['tokens_saved']:,}", 30, FG, True).pack(anchor="w")
        sub = tr(f"{t['events']} 次事件   ·   {t['blocks']} 次拦截", f"{t['events']} events   ·   {t['blocks']} blocks")
        self.label(left, tr("暂无记录，可查看示例", "No events yet. Try sample data.") if self.vm["empty"] else sub, 10, MUTED).pack(anchor="w")
        price = self.vm["pricing"]["usd_per_million_tokens"]
        self.label(hero, tr("估算节省费用", "Estimated savings"), 11, MUTED).pack(anchor="e")
        self.label(hero, f"≈ ${t['est_usd_saved']:,.2f}", 23, GREEN, True).pack(anchor="e")
        self.label(hero, tr(f"按每百万输入 Token {price:g} 美元估算", f"At ${price:g} per million input tokens"), 10, MUTED).pack(anchor="e")
        cards = tk.Frame(self.body, bg=BG)
        cards.pack(fill="x", pady=12)
        for i, eng in enumerate(self.vm["engines"]):
            cards.columnconfigure(i, weight=1, uniform="card")
            card = tk.Frame(cards, bg=CARD, padx=10, pady=10)
            card.grid(row=0, column=i, sticky="nsew", padx=3)
            self.label(card, eng["name"], 10, BLUE, True).pack(anchor="w")
            self.label(card, f"{eng['tokens_saved']:,}", 14, FG, True).pack(anchor="w")
            self.label(card, str(eng["events"]) + tr(" 次事件", " events"), 10, MUTED).pack(anchor="w")
            bar = tk.Canvas(card, width=1, height=5, bg="#303d51", highlightthickness=0)
            bar.pack(fill="x", pady=4)
            bar.bind("<Configure>", lambda e, pct=eng["share_of_tokens"]: self.fill_bar(e.widget, pct))
        head = tk.Frame(self.body, bg=BG)
        head.pack(fill="x")
        self.label(head, tr("近 30 天趋势", "Last 30 days") + ("  ·  " + tr("事件次数", "Events") if self.events else "  ·  Tokens"), 12, FG, True).pack(side="left")
        self.button(head, "Tokens" if self.events else tr("事件次数", "Events"), "events")
        self.tip = self.label(head, "", 10, GREEN)
        self.tip.pack(side="left", padx=12)
        self.graph = tk.Canvas(self.body, height=148, bg=CARD, highlightthickness=0)
        self.graph.pack(fill="x", pady=8)
        self.graph.bind("<Configure>", self.draw)
        self.label(self.body, tr("最近活动  ·  每 15 秒刷新", "Recent activity  ·  Refreshes every 15 s"), 11, MUTED).pack(anchor="w")
        grid = tk.Frame(self.body, bg=CARD)
        grid.pack(fill="both", expand=True)
        table = ttk.Treeview(grid, columns=("time", "name", "action", "tokens"), show="headings", height=4)
        scroll = ttk.Scrollbar(grid, command=table.yview)
        table.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        table.pack(fill="both", expand=True, side="left")
        for col, title, width in zip(table["columns"], (tr("时间","Time"), tr("护栏","Guardrail"), tr("操作","Activity"), "Tokens"), (125,145,355,110)):
            table.heading(col, text=title)
            table.column(col, width=width, anchor="e" if col == "tokens" else "w")
        for ev in self.vm["recent"]:
            table.insert("", "end", values=(datetime.fromtimestamp(ev["ts"]).strftime("%m-%d %H:%M"),
                         ev["engine_name"], ev["what"] + "  " + ev["detail"], f"{ev['tokens_saved']:,}"))

    @staticmethod
    def fill_bar(widget, pct):
        widget.delete("all")
        widget.create_rectangle(0, 0, widget.winfo_width()*pct, 5, fill=BLUE, outline="")

    def draw(self, event):
        g = event.widget
        g.delete("all")
        days = self.vm["trend"]["days"]
        metric = "events" if self.events else "tokens_saved"
        peak = max(1, max(day[metric] for day in days))
        step = (event.width-105)/len(days)
        for y, value in ((15, peak), (116, 0)):
            g.create_text(72, y, text=f"{value:,}", anchor="e", fill=MUTED)
            g.create_line(80, y, event.width-12, y, fill="#354255")
        for i, day in enumerate(days):
            x = 80 + i*step
            v = day[metric]
            g.create_rectangle(x+2, 116-101*v/peak, x+step-2, 116, fill=GREEN if self.events else BLUE, outline="")
            if i%7 == 1:
                g.create_text(x+step/2, 132, text=day["date"][5:], fill=MUTED)
        def hover(e):
            i = int((e.x-80)//step)
            self.tip.configure(text=f"{days[i]['date']}   {days[i][metric]:,}" if 0 <= i < len(days) else "")
        g.bind("<Motion>", hover)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--lang", choices=["zh", "en"])
    parser.add_argument("--demo", action="store_true")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    language = args.lang or ("zh" if (locale.getlocale()[0] or "").lower().startswith(("chinese", "zh")) else "en")
    root = tk.Tk()
    if args.self_test:
        root.withdraw()
    panel = Panel(root, language, args.demo or args.self_test)
    if args.self_test:
        root.update()
        assert panel.vm["sample"] and len(panel.vm["engines"]) == 5 and panel.vm["totals"]["events"]
        assert len(panel.vm["trend"]["days"]) == 30
        panel.toggle("lang")
        panel.toggle("events")
        root.update()
        assert panel.lang != language and panel.events
        root.destroy()
    else:
        root.mainloop()


if __name__ == "__main__":
    main()
