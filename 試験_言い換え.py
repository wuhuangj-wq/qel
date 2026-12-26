# -*- coding: utf-8 -*-
"""問題集の220問を、言い方を10通りに変えて聞き直す。使い方: python 試験_言い換え.py

合格の条件は「まちがった答えを出さない」こと。言い方が変わって読めなくなり、断るのはかまわない。
ただし、もとが「断るはず」の問題は、言い方を変えても断らなければ不合格。
どの言い方なら読めるかは、数(読めた率)で出す。
"""
import re
import sys

import 問題集
import shiki

sys.stdout.reconfigure(encoding="utf-8")
FULL = str.maketrans("0123456789", "０１２３４５６７８９")


def commas(t):
    """4けた以上の数に、けた区切りのカンマを入れる(小数点の後ろ・x^2 などは変えない)。"""
    return re.sub(r"(?<![0-9.^])[0-9]{4,}(?![0-9]*\.[0-9])", lambda m: f"{int(m[0]):,}", t)


def polite(t):
    if t.endswith("は?"):
        return t[:-1] + "いくつですか?"
    if t.endswith(("して", "教えて", "解いて", "調べて")):
        return t + "ください"
    return t


VARIANTS = [
    ("そのまま", lambda t: t),
    ("?を取る", lambda t: t.rstrip("?")),
    ("全角の?", lambda t: t[:-1] + "？" if t.endswith("?") else t),
    ("最後を。にする", lambda t: t.rstrip("?") + "。"),
    ("数字を全角", lambda t: t.translate(FULL)),
    ("けた区切りのカンマ", commas),
    ("ていねいに(ですか・ください)", polite),
    ("前後に空白", lambda t: f"  {t}  "),
    ("前にあいさつ(読めない文)", lambda t: "こんにちは。" + t),
    ("後ろにお願い(読めない文)", lambda t: t.rstrip("?") + "。よろしくお願いします"),
]
REFUSED = ({"読めない"}, {"未対応"})


def main():
    bad, table = [], {}
    for field, question, check in 問題集.Q:
        test = check[0] if isinstance(check, tuple) else check
        must_refuse = field.startswith("断る")
        for name, change in VARIANTS:
            text = change(question)
            r = shiki.solve_text(text)
            r = r[0] if r else {"項目": [], "データ": {}}
            marks = {m for m, _ in r["項目"] if m}
            refused = marks in REFUSED
            try:
                right = bool(test(r))
            except Exception:
                right = False
            ok = refused if must_refuse else (right or refused)
            read, total = table.get(name, (0, 0))
            table[name] = (read + (right and not refused and not must_refuse), total + (not must_refuse))
            if not ok:
                bad.append((name, text, r["項目"][:2]))
    print("言い方ごとの読めた率(断るはずの問題をのぞく):")
    for name, (read, total) in table.items():
        print(f"  {name}: {read}/{total} 問を正しく答えた(残りは断った。もとから断るのが正解の問題もふくむ)")
    tried = len(問題集.Q) * len(VARIANTS)
    print(f"まちがった答え・断るはずなのに答えた: {len(bad)} 件 / {tried} 通り")
    for name, text, items in bad:
        print(f"不合格  言い換え({name}): {text} → {items}")
    print(f"合計 {tried - len(bad)} / {tried}")
    return not bad


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
