# -*- coding: utf-8 -*-
"""本物の記録で、式の予測を答え合わせする。

どの月も、その月より前の記録だけを式に渡して予測させ、本当の値と比べる。
過去の答え合わせだけに使う(これから先の天気の予報を人に出すには、気象業務法の決まりがある)。
使い方: python 答え合わせ.py
"""
import os
import statistics
import sys
from collections import Counter
from fractions import Fraction as F

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import yosoku  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")


def load(name):
    with open(os.path.join(HERE, name), encoding="utf-8-sig") as f:
        rows = [x.strip().split(",") for x in f if x[0].isdigit()]
    return {(int(y), int(m)): int(F(v) * 10) for y, m, v in rows}


def judge(title, d, first, last, years):
    months = [(y, m) for y in range(first, last + 1) for m in range(1, 13)]
    inside, mine, naive, rules, adopted = 0, [], [], Counter(), 0
    for y, m in months:
        past = [d[y - years + k // 12, k % 12 + 1] for k in range(m - 1, m - 1 + 12 * years)]
        r = yosoku.forecast(past, F(1, 20), F(9, 10))
        inside += abs(r["次"] - d[y, m]) <= r["幅"]
        adopted += r["採用"]
        rules[r["規則"]] += 1
        mine.append(abs(float(r["次"]) - d[y, m]) / 10)
        naive.append(abs(past[-1] - d[y, m]) / 10)
    n = len(months)
    print(f"{title} {first}〜{last}年の{n}か月(前の{years}年分だけで予測)")
    print(f"  90%の範囲に入った: {inside}/{n} = {inside / n:.1%}")
    print(f"  外れの平均: 式 {statistics.mean(mine):.2f} / 「前の月と同じ」なら {statistics.mean(naive):.2f}")
    print(f"  「規則がある」と言った月: {adopted}/{n}  使った規則: {dict(rules)}")


judge("東京の月平均気温(℃)", load("東京_月平均気温.csv"), 2006, 2025, 20)
judge("東京の月平均気温(℃)", load("東京_月平均気温.csv"), 2006, 2025, 10)
judge("東京の月降水量(mm)", load("東京_月降水量.csv"), 2006, 2025, 20)
