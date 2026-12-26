# -*- coding: utf-8 -*-
"""QEL の窓。左に問題を書き(文章でも、決まった形でもよい)、「解く」を押すと右に答えが出る。通信はしない。"""
import ctypes
import os
import queue
import threading
import tkinter as tk
from tkinter import filedialog, font, ttk

import shiki

HERE = os.path.dirname(os.path.abspath(__file__))
EXAMPLES = os.path.join(HERE, "例")
COLORS = {"確定": "#1b6e3c", "決められない": "#8a5a00", "答えなし": "#8a5a00", "未証明": "#8a5a00",
          "判定": "#1a4f8b", "見込み": "#1a4f8b", "読めない": "#b3261e", "未対応": "#b3261e", "故障": "#b3261e"}


def example_order(name):
    """「2 作業選択」を「10 ルートと円周率」より前に並べる(先頭の番号を数として比べる。番号がなければ最後)。"""
    head = name.split(" ", 1)[0]
    return (int(head), name) if head.isdigit() else (10 ** 6, name)


class Window:
    def __init__(self, root):
        self.root, self.done, self.busy = root, queue.Queue(), False
        root.title(f"QEL {shiki.VERSION}")
        root.geometry("1180x720")
        root.minsize(760, 420)
        base = font.Font(family="Yu Gothic UI", size=11)
        mono = font.Font(family="BIZ UDゴシック", size=11)
        ttk.Style().configure(".", font=base)

        bar = ttk.Frame(root, padding=(10, 8))
        bar.pack(fill="x")
        ttk.Label(bar, text="例:").pack(side="left")
        names = sorted((f[:-4] for f in os.listdir(EXAMPLES) if f.endswith(".txt")), key=example_order) if os.path.isdir(EXAMPLES) else []
        self.pick = ttk.Combobox(bar, values=names, state="readonly", width=24, font=base)
        self.pick.pack(side="left", padx=(4, 12))
        self.pick.bind("<<ComboboxSelected>>", lambda _: self.load(os.path.join(EXAMPLES, self.pick.get() + ".txt")))
        ttk.Button(bar, text="ファイルを開く", command=self.open).pack(side="left")
        self.button = ttk.Button(bar, text="解く(Ctrl+Enter)", command=self.solve)
        self.button.pack(side="left", padx=12)
        self.status = ttk.Label(bar, text="AIは使っていません。このPCのCPUだけで計算します。")
        self.status.pack(side="left")

        panes = ttk.PanedWindow(root, orient="horizontal")
        panes.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        self.source = self.area(panes, "問題", mono)
        self.result = self.area(panes, "答え", base)
        self.result.configure(state="disabled", wrap="char")
        self.result.tag_configure("head", font=(base.cget("family"), 13, "bold"), spacing1=10)
        self.result.tag_configure("note", foreground="#555555", lmargin1=16, lmargin2=32)
        self.result.tag_configure("body", lmargin1=16, lmargin2=32)
        for mark, color in COLORS.items():
            self.result.tag_configure(mark, foreground=color, font=(base.cget("family"), 11, "bold"), lmargin1=16, lmargin2=32)
        self.source.bind("<Control-Return>", lambda _: (self.solve(), "break")[1])
        if names:
            self.pick.set(names[0])
            self.load(os.path.join(EXAMPLES, names[0] + ".txt"))

    @staticmethod
    def area(panes, title, face):
        frame = ttk.LabelFrame(panes, text=title, padding=4)
        panes.add(frame, weight=1)
        scroll = ttk.Scrollbar(frame)
        scroll.pack(side="right", fill="y")
        text = tk.Text(frame, font=face, wrap="word", undo=True, relief="flat", padx=8, pady=6, width=40, yscrollcommand=scroll.set)
        text.pack(side="left", fill="both", expand=True)
        scroll.configure(command=text.yview)
        return text

    def open(self):
        path = filedialog.askopenfilename(filetypes=[("文字のファイル", "*.txt *.md")])
        if path:
            self.pick.set("")
            self.load(path)

    def load(self, path):
        try:
            with open(path, encoding="utf-8-sig") as f:
                text = f.read()
        except (OSError, UnicodeDecodeError) as e:
            self.status.configure(text=f"ファイルを読めません: {e}")
            return
        self.source.delete("1.0", "end")
        self.source.insert("1.0", text)
        self.show([])

    def solve(self):
        if self.busy:
            return
        self.busy = True
        self.button.configure(state="disabled")
        self.status.configure(text="計算しています…")
        text = self.source.get("1.0", "end-1c")
        threading.Thread(target=lambda: self.done.put(shiki.solve_text(text)), daemon=True).start()
        self.root.after(30, self.wait)

    def wait(self):
        try:
            results = self.done.get_nowait()
        except queue.Empty:
            self.root.after(30, self.wait)
            return
        self.busy = False
        self.button.configure(state="normal")
        self.show(results)
        ms = sum(r["ミリ秒"] for r in results)
        self.status.configure(text=f"{len(results)}問、計算にかかった時間 {ms:.1f}ミリ秒" if results else "問題がありません。")

    def show(self, results):
        box = self.result
        box.configure(state="normal")
        box.delete("1.0", "end")
        for r in results:
            box.insert("end", r["名前"] + (f"({r['種類']})" if r["種類"] else "") + "\n", "head")
            for text in r["読み取り"]:
                box.insert("end", f"読み取り: {text}\n", "note")
            for mark, text in r["項目"]:
                if mark:
                    box.insert("end", f"{mark}{' ∎' if mark in shiki.PROVED else ''}  ", mark)
                box.insert("end", text + "\n", "body")
            for label in ("根拠", "確かめ"):
                for text in r[label]:
                    box.insert("end", f"{label}: {text}\n", "note")
        box.configure(state="disabled")


def main():
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except (AttributeError, OSError):
        pass
    root = tk.Tk()
    Window(root)
    root.mainloop()


if __name__ == "__main__":
    main()
