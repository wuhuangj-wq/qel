# -*- coding: utf-8 -*-
"""検定と予測の試験。使い方: python 試験_予測.py [問題数]

1. 式とは別に書いた、遅くても分かりやすい計算と比べる。
2. 規則の無い記録を大量に作り、「規則がある」と間違って言う割合と、範囲に入る割合を数える。
"""
import random
import statistics
import sys
from fractions import Fraction as F
from math import comb, sin

import shiki
import yosoku

sys.stdout.reconfigure(encoding="utf-8")
N = int(sys.argv[1]) if len(sys.argv) > 1 else 200
R = random.Random(41204)
score, bad = {}, []


def check(group, ok, detail=""):
    good, total = score.get(group, (0, 0))
    score[group] = (good + bool(ok), total + 1)
    if not ok:
        bad.append(f"{group}: {detail}"[:600])


def solve(text):
    r = shiki.solve_text(text)[0]
    return r, [m for m, _ in r["項目"] if m], r["データ"]


# ------------------------------------------------ 検定(1回ごとの確率を全部書き出して足す)
for _ in range(N):
    n, b = R.randint(1, 60), R.randint(2, 20)
    a, k = R.randint(1, b - 1), R.randint(0, n)
    side, line = R.choice(["", "以下", "以上"]), R.choice([1, 5, 10])
    p0 = F(a, b)
    chance = [comb(n, i) * p0 ** i * (1 - p0) ** (n - i) for i in range(n + 1)]
    want = sum(chance[i] for i in range(n + 1) if (i >= k if side == "以下" else i <= k if side == "以上" else chance[i] <= chance[k]))
    r, marks, d = solve(f"種類: 検定\n帰無仮説: 割合は{a}/{b}{side}\n回数: {n}\n当たり: {k}\n棄却の線: {line}%")
    check("検定", marks == ["確定", "判定"] and F(d["p"]) == want and d["棄てる"] == (want <= F(line, 100))
          and r["項目"][1][1].endswith("を棄てる" if want <= F(line, 100) else "を棄てられない"), f"{a}/{b}{side} {k}/{n} {d} / 正 {want}")

# 仮説が正しいとき、間違って棄てる割合が線をこえないか(全部の結果の確率を足すので、誤差はない)
for n, p0, side in ((20, "1/2", ""), (50, "1/6", ""), (37, "1/10", "以下"), (64, "9/10", "以上")):
    chance = [comb(n, i) * F(p0) ** i * (1 - F(p0)) ** (n - i) for i in range(n + 1)]
    wrong = sum(c for i, c in enumerate(chance) if solve(f"種類: 検定\n帰無仮説: 割合は{p0}{side}\n回数: {n}\n当たり: {i}\n棄却の線: 5%")[2]["棄てる"])
    check("検定で間違って棄てる割合が5%以下", wrong <= F(1, 20), f"{n} {p0} {float(wrong)}")


# ------------------------------------------------ 予測(毎回、その時までの記録を切り出して計算し直す)
def plain_rules(longest):
    def line(h):
        n, mx, my = len(h), F(len(h) - 1, 2), F(sum(h), len(h))
        slope = sum((x - mx) * (y - my) for x, y in enumerate(h)) / sum((x - mx) ** 2 for x in range(n))
        return my + slope * (n - mx)
    simple = [("前回と同じ", lambda h: h[-1]), ("これまでの平均", lambda h: F(sum(h), len(h))), ("これまでの真ん中の値", lambda h: statistics.median(h))]
    pattern = [("直近3回の平均", lambda h: F(sum(h[-3:]), 3)), ("前回の増え方が続く", lambda h: h[-1] + (h[-1] - h[-2])),
               ("平均の増え方が続く", lambda h: h[-1] + F(h[-1] - h[0], len(h) - 1)), ("まっすぐな線", line)]
    for k in range(2, longest + 1):
        pattern.append((f"{k}回前と同じ", lambda h, k=k: h[-k]))
        pattern.append((f"{k}回ごとの平均", lambda h, k=k: F(sum(h[-k::-k]), len(h[-k::-k]))))
    return simple, pattern


def plain_forecast(y, line, target):
    n = len(y)
    late, early = n // 2, n - n // 2
    simple, pattern = plain_rules(min(60, early // 2))

    def misses(rule, a, b):
        return [abs(F(rule(y[:t])) - y[t]) for t in range(a, b)]

    def best(rules):
        totals = [sum(misses(f, early // 2, early)) for _, f in rules]
        return rules[totals.index(min(totals))]
    base, idea = best(simple), best(pattern)
    mine = misses(idea[1], early, n)
    ps, better = [], True
    for _, f in simple:
        other = misses(f, early, n)
        wins = sum(1 for a, b in zip(mine, other) if a < b)
        ps.append(sum(F(comb(late, i), 2 ** late) for i in range(wins, late + 1)))
        better = better and sum(mine) < sum(other)
    adopt = max(ps) <= line and better
    name, f = idea if adopt else base
    errors = sorted(misses(f, early, n))
    rank = next((i for i in range(1, late + 1) if F(i, late + 1) >= target), None)
    wide = errors[rank - 1] if rank else errors[-1]
    nxt = F(f(y))
    return name, adopt, nxt, [nxt - wide, nxt + wide], target if rank else F(late, late + 1), max(ps)


def records(kind, n):
    if kind == "サイコロ":
        return [R.randint(1, 6) for _ in range(n)]
    if kind == "でたらめ":
        return [round(R.gauss(0, 30)) for _ in range(n)]
    if kind == "かたよった でたらめ":
        return [round(R.expovariate(1 / 40)) for _ in range(n)]
    if kind == "ふらふら歩き":
        x, out = 0, []
        for _ in range(n):
            x += round(R.gauss(0, 20))
            out.append(x)
        return out
    if kind == "季節":
        return [round(100 * sin(i * 6.283185 / 12) + R.gauss(0, 15)) for i in range(n)]
    return [4 * i + round(R.gauss(0, 15)) for i in range(n)]      # 増えていく


KINDS = ["サイコロ", "でたらめ", "かたよった でたらめ", "ふらふら歩き", "季節", "増えていく"]
for i in range(N):
    y = records(KINDS[i % 6], R.randint(12, 48))
    scale = R.choice([1, 10])
    line, target = R.choice([1, 5, 10]), R.choice([50, 80, 90, 95])
    r, marks, d = solve("種類: 予測\n値: " + "、".join(str(F(v, scale).numerator / F(v, scale).denominator) if scale > 1 else str(v) for v in y)
                        + f"\n棄却の線: {line}%\n入る見込み: {target}%")
    name, adopt, nxt, span, share, pv = plain_forecast([F(v, scale) for v in y], F(line, 100), F(target, 100))
    got = (d["規則"], d["採用"], F(d["予測"]), [F(x) for x in d["範囲"]], F(d["見込み"]), F(d["p"]))
    check("予測", got == (name, adopt, nxt, span, share, pv) and marks == ["判定", "見込み", "見込み"], f"{y} {got} / 正 {(name, adopt, nxt, span, share, pv)}")
    shown = r["項目"][2][1].split("、")[1].split(" に入る")[0].split(" 〜 ")
    check("表示した範囲が、計算した範囲より狭くない", F(shown[0]) <= span[0] and F(shown[1]) >= span[1], f"{shown} {span}")

for _ in range(30):                                # 先の記録を変えても、前の回の予測は変わらない
    y = records(R.choice(KINDS), 40)
    cut = R.randint(13, 39)
    a, b = yosoku.History(y), yosoku.History(y[:cut] + records("でたらめ", 40 - cut))
    ra, rb = [yosoku.simple_rules(h) + yosoku.pattern_rules(h, 10) for h in (a, b)]
    check("先の記録をのぞかない", all(f(t) == g(t) for (_, f), (_, g) in zip(ra, rb) for t in range(10, cut + 1)))

for text, want in (("値: 1、2、3", ["未証明"]), ("値: " + "、".join("5" * 20), ["判定", "見込み", "見込み"])):
    check("少ない記録・同じ値ばかり", solve("種類: 予測\n" + text)[1] == want, text)
G = "種類: 予測\n値: " + "、".join(str(i % 5) for i in range(20)) + "\n"
T = "種類: 予測\n| 時刻 | 値 |\n" + "".join(f"| {i} | {i % 4} |\n" for i in range(1, 21))
check("表でも同じ予測", solve(T)[2] == solve("種類: 予測\n値: " + "、".join(str(i % 4) for i in range(1, 21)))[2])
for text in (G + "入る見込み: 100%", G + "入る見込み: 30%", G + "棄却の線: 0%", G + "求める: 明日", G + "値: 1、2", G.replace("、", ","), G.replace("、3、", "、約3、", 1),
             T.replace("| 7 |", "| 8.5 |"), T + "| 3 | 1 |\n", T.replace("| 20 |", "| 30 |"), G + "条件: 来週は休み",
             "種類: 検定\n帰無仮説: 割合は50%\n回数: 10\n当たり: 11", "種類: 検定\n帰無仮説: 割合は0%\n回数: 10\n当たり: 1", "種類: 検定\n帰無仮説: 割合は100%\n回数: 10\n当たり: 1",
             "種類: 検定\n帰無仮説: だいたい半分\n回数: 10\n当たり: 1", "種類: 検定\n回数: 10\n当たり: 1", "種類: 検定\n帰無仮説: 割合は50%\n回数: 10\n当たり: 1.5"):
    _, marks, d = solve(text)
    check("壊れた入力を断る", marks in (["読めない"], ["未対応"]) and not d, text)

# ------------------------------------------------ 大量に試して、言ったとおりの割合になるか
SIMS = max(300, N * 3)
print(f"({SIMS}回ずつ。「規則がある」は、規則の無い4つでは5%以下、「範囲に入る」は90%くらいになるはず)")
for kind in KINDS:
    for n in (40, 100):
        found = inside = 0
        for _ in range(SIMS):
            y = records(kind, n + 1)
            r = yosoku.forecast(y[:n], F(1, 20), F(9, 10))
            found += r["採用"]
            inside += abs(r["次"] - y[n]) <= r["幅"]
        a, b = found / SIMS, inside / SIMS
        print(f"  {kind} 記録{n}個: 規則がある {a:.1%} / 90%の範囲に入った {b:.1%}")
        if kind in KINDS[:4]:
            check("規則の無い記録で「規則がある」と言う割合が5%くらいまで", a <= 0.05 + 3 * (0.05 * 0.95 / SIMS) ** 0.5, f"{kind} {n} {a}")
        check("90%の範囲に、90%くらい入る", b >= 0.9 - 4 * (0.09 / SIMS) ** 0.5, f"{kind} {n} {b}")

for group, (good, total) in score.items():
    print(f"{'合格' if good == total else '不合格'} {good}/{total}  {group}")
print("合計", sum(g for g, _ in score.values()), "/", sum(t for _, t in score.values()))
for b in bad[:6]:
    print("×", b)
sys.exit(bool(bad))
