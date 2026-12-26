# -*- coding: utf-8 -*-
"""式の試験。数字を変えた問題を大量に作り、式とは別に書いた総当たりの答えと比べる。

使い方: python 試験.py [1種類あたりの問題数]   (初めは200)
総当たりは、式の中の手順を1つも使わない。
"""
import ast
import operator
import random
import re
import sys
from fractions import Fraction as F
from itertools import combinations, permutations, product

import shiki
import toku

sys.stdout.reconfigure(encoding="utf-8")
N = int(sys.argv[1]) if len(sys.argv) > 1 else 200
R = random.Random(20261203)
score, bad = {}, []


def check(group, ok, detail=""):
    good, total = score.get(group, (0, 0))
    score[group] = (good + bool(ok), total + 1)
    if not ok:
        bad.append(f"{group}: {detail}"[:700])


def solve(text):
    return shiki.solve_text(text)


def marks(r):
    return [m for m, _ in r["項目"] if m]


# ------------------------------------------------ 1 計算(Python の構文木+分数と比べる)
OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv}


def reference_value(text):
    tree = ast.parse(text.replace("×", "*").replace("÷", "/").replace("^", "**"), mode="eval").body

    def go(n):
        if isinstance(n, ast.Constant):
            return F(str(n.value))
        if isinstance(n, ast.UnaryOp):
            return -go(n.operand)
        a, b = go(n.left), go(n.right)
        return a ** int(b) if isinstance(n.op, ast.Pow) else OPS[type(n.op)](a, b)
    return go(tree)


def random_formula(depth):
    if depth == 0 or R.random() < 0.25:
        return R.choice([str(R.randint(0, 999)), f"{R.randint(0, 99)}.{R.randint(0, 9)}", str(R.randint(1, 10 ** 12))])
    a, b = random_formula(depth - 1), random_formula(depth - 1)
    k = R.random()
    if k < 0.1:
        return f"({a})^{R.randint(0, 5)}"
    if k < 0.2:
        return f"-({a})"
    if k < 0.35:                                   # かっこの無い -2^2 や 2^-1 の読み方
        return f"{R.choice(['', '-'])}{R.randint(1, 20)}^{R.choice(['', '-'])}{R.randint(1, 4)}"
    text = f"{a}{R.choice('+-×÷*/')}{b}"
    return f"({text})" if R.random() < 0.5 else text


done = 0
while done < N:
    f = random_formula(3)
    try:
        want = reference_value(f)
        zero_power = re.search(r"\^0", f)
    except ZeroDivisionError:
        want = None
        zero_power = re.search(r"\^0", f)
    r = solve(f"種類: 計算\n式: {f}")[0]
    if marks(r) == ["未対応"] and zero_power:      # 0の0乗は断る決まり
        continue
    got = r["データ"].get("答え", ["なし"])[0]
    check("計算", got != "なし" and (F(got) if got else None) == want, f"{f} → {got} / 正 {want}")
    if want is not None and len(str(want)) < 60:   # 画面に出た小数が、答えと合うか
        shown = r["項目"][0][1].split(" = ")[1]
        m = re.search(r"約 (-?[0-9.]+)", shown)
        near = m and abs(F(m.group(1)) - want) * 2 * 10 ** 10 <= 1
        check("計算の表示", near if m else F(re.match(r"[-0-9./]+", shown).group()) == want, f"{f} → {shown}")
    done += 1


# ------------------------------------------------ 2・6 作業選択と条件変更
def best_by_force(jobs, limit):
    top, sets = None, []
    for k in range(len(jobs) + 1):
        for c in combinations(jobs, k):
            t = sum((jobs[j][0] for j in c), F(0))
            if t <= limit:
                key = (-sum((jobs[j][1] for j in c), F(0)), t)
                if top is None or key < top:
                    top, sets = key, [set(c)]
                elif key == top:
                    sets.append(set(c))
    return -top[0], top[1], sets


def minutes(x):
    """同じ長さを、いろいろな書き方で書く(分の整数だけ)。"""
    x = int(x)
    if x >= 60 and R.random() < 0.4:
        return f"{x // 60}時間" + (f"{x % 60}分" if x % 60 else "")
    return R.choice([f"{x}分", f"{x} 分".replace(" ", ""), str(x).translate({48 + i: 0xFF10 + i for i in range(10)}) + "分"])


def select_table(jobs):
    return "| 作業 | 所要時間 | 得点 |\n|---|---|---|\n" + "".join(f"| {j} | {minutes(t)} | {p} |\n" for j, (t, p) in jobs.items())


def same_best(data, jobs, limit):
    p, t, sets = best_by_force(jobs, limit)
    unit = {"時間": 60, "分": 1, "秒": F(1, 60)}[data["単位"]]
    return (F(data["合計得点"]) == p and F(data["合計時間"]) * unit == t and data["通り"] == len(sets)
            and all(set(s) in sets for s in data["選んだ作業"]))


for _ in range(N):
    jobs = {f"仕事{i}": (R.randint(1, 90), R.randint(0, 12) if R.random() < 0.5 else R.randint(1, 200)) for i in range(R.randint(1, 9))}
    limit, limit2 = R.randint(1, 240), R.randint(1, 240)
    if R.random() < 0.4:                           # 得点も時間も同じ組合せが、いくつも出る問題
        jobs = {j: (R.randint(1, 3) * 10, R.randint(1, 3)) for j in jobs}
        limit, limit2 = R.randint(1, 9) * 10, R.randint(1, 9) * 10
    text = (f"# もと\n種類: 作業選択\n制限時間: {minutes(limit)}\n同点なら: 短い時間\n{select_table(jobs)}\n"
            f"# 変更\n種類: 条件変更\nもと: もと\n制限時間: {minutes(limit2)}\n")
    a, b = solve(text)
    check("作業選択", marks(a) == ["確定"] and same_best(a["データ"], jobs, limit), text + str(a))
    ok = marks(b) == ["確定", "確定"] and same_best(b["データ"], jobs, limit2)
    if ok:
        t = sum(jobs[j][0] for j in a["データ"]["選んだ作業"][0])
        ok = b["データ"]["もとの答えが入るか"] == (t <= limit2)
    check("条件変更(作業選択)", ok, text + str(b))

for _ in range(max(3, N // 20)):                   # 作業が多いときは、1分ごとの表を埋める別の方法と比べる
    jobs = {f"j{i}": (R.randint(1, 60), R.randint(1, 100)) for i in range(R.randint(17, 60))}
    limit = R.randint(60, 600)
    table = [0] * (limit + 1)
    for t, p in jobs.values():
        for x in range(limit, t - 1, -1):
            table[x] = max(table[x], table[x - t] + p)
    want = (table[limit], next(x for x in range(limit + 1) if table[x] == table[limit]))
    d = solve(f"種類: 作業選択\n制限時間: {limit}分\n{select_table(jobs)}")[0]["データ"]
    check("作業選択(17〜60個)", (int(d["合計得点"]), int(d["合計時間"])) == want, f"{d} / 正 {want}")


# ------------------------------------------------ 3 作業計画
def shortest_by_grid(dur, need, m):
    """開始時刻を1きざみで全部試す。"""
    names = list(dur)
    for end in range(max(dur.values()), sum(dur.values()) + 1):
        for st in product(*(range(end - dur[n] + 1) for n in names)):
            s = dict(zip(names, st))
            if all(s[n] >= s[q] + dur[q] for n in names for q in need[n]) and \
                    all(sum(s[n] <= x < s[n] + dur[n] for n in names) <= m for x in range(end)):
                return end


def shortest_by_orders(dur, need, m):
    """作業を置く順番を全部試し、1つずつ一番早い空きに入れる。"""
    best = None
    for order in permutations(dur):
        use, end = [0] * (sum(dur.values()) + 1), {}
        for n in order:
            if any(q not in end for q in need[n]):
                break
            t = max([end[q] for q in need[n]], default=0)
            while any(use[x] >= m for x in range(t, t + dur[n])):
                t += 1
            for x in range(t, t + dur[n]):
                use[x] += 1
            end[n] = t + dur[n]
        else:
            best = min(best or 10 ** 9, max(end.values()))
    return best


def plan_table(dur, need):
    def words(qs):
        if not qs:
            return "なし"
        return R.choice(["、".join(qs), "と".join(qs) + ("の両方の完了" if len(qs) == 2 else "の全部の完了" if len(qs) > 2 else "の完了")])
    return "| 作業 | 所要時間 | 先に終える作業 |\n|---|---|---|\n" + "".join(f"| {n} | {d}分 | {words(need[n])} |\n" for n, d in dur.items())


def valid(plan, dur, need, m, total):
    s = {n: F(a) for n, (a, _) in plan.items()}
    e = {n: F(b) for n, (_, b) in plan.items()}
    return (set(s) == set(dur) and all(e[n] - s[n] == dur[n] and s[n] >= 0 for n in dur)
            and all(s[n] >= e[q] for n in dur for q in need[n]) and max(e.values()) == total
            and all(sum(s[n] <= x < e[n] for n in dur) <= m for x in s.values()))


def random_plan(n, longest):
    names = "ABCDEFGHIJ"[:n]
    dur = {x: R.randint(1, longest) for x in names}
    need = {x: [y for y in names[:i] if R.random() < 0.35] for i, x in enumerate(names)}
    mixed = list(names)
    R.shuffle(mixed)                               # 表の順番と、条件の順番をずらす
    return {x: dur[x] for x in mixed}, need, R.randint(1, 3)


searched = 0
for k in range(N * 2):
    dur, need, m = random_plan(R.randint(1, 5), 4) if k % 2 else random_plan(R.randint(5, 7), 9)
    want = (shortest_by_grid if k % 2 else shortest_by_orders)(dur, need, m)
    text = f"種類: 作業計画\n同時に: {m}\n{plan_table(dur, need)}"
    r = solve(text)[0]
    d = r["データ"]
    searched += any("残る可能性を全部調べて" in w for w in r["根拠"])
    check("作業計画", marks(r) == ["確定"] and int(d["最短時間"]) == want and valid(d["計画"], dur, need, m, want), f"{text}{r} / 正 {want}")

for _ in range(N // 2):
    dur, need, m = random_plan(R.randint(2, 6), 6)
    m2 = R.randint(1, 3)
    text = f"# も\n種類: 作業計画\n同時に: {m}\n{plan_table(dur, need)}\n# 変\n種類: 条件変更\nもと: も\n同時に: {m2}つまで\n"
    a, b = solve(text)
    want = shortest_by_orders(dur, need, m2)
    fits = valid(a["データ"]["計画"], dur, need, m2, int(a["データ"]["最短時間"]))
    check("条件変更(作業計画)", int(b["データ"]["最短時間"]) == want and b["データ"]["もとの答えが入るか"] == fits, text + str(b))

# 手が空いていても、わざと待つ方が早い問題だけを集める(詰めるだけの手順では正しい答えが出ない)
def shortest_without_waiting(dur, need, m):
    best = [10 ** 9]

    def go(t, end):
        if len(end) == len(dur):
            best[0] = min(best[0], max(end.values()))
            return
        ready = [n for n in dur if n not in end and all(end.get(q, t + 1) <= t for q in need[n])]
        if ready and sum(e > t for e in end.values()) < m:
            for n in ready:
                go(t, {**end, n: t + dur[n]})
        else:
            go(min(e for e in end.values() if e > t), end)
    go(0, {})
    return best[0]


waits = tries = 0
while waits < max(5, N // 10):
    tries += 1
    dur, need, m = random_plan(6, 9)
    if m == 1 or sum(map(len, need.values())) == 0:
        continue
    want = shortest_by_orders(dur, need, m)
    if shortest_without_waiting(dur, need, m) == want:
        continue
    waits += 1
    d = solve(f"種類: 作業計画\n同時に: {m}\n{plan_table(dur, need)}")[0]["データ"]
    check("作業計画(わざと待つ方が早い問題)", int(d["最短時間"]) == want and valid(d["計画"], dur, need, m, want), f"{dur}{need}{m}{d} / 正 {want}")


# 詰めただけでは証明できず、残りを全部調べる必要がある問題だけを集める
hard = [([3, 2, 2, 3, 2, 3, 3], [[], [], [], [1], [0, 1], [1], [1, 4, 5]], 2)]
for _ in range(20000):                             # 式が壊れていても、必ず終わるように回数を決めておく
    if len(hard) >= max(20, N // 2):
        break
    n, longest, q = R.randint(6, 7), R.choice([3, 5, 9, 15]), R.choice([.15, .25, .4])
    hard.append(([R.randint(1, longest) for _ in range(n)], [[j for j in range(i) if R.random() < q] for i in range(n)], R.randint(2, 3)))
    if toku.plan(*hard[-1])[5] == 0:
        hard.pop()
check("難しい作業計画を集められた", len(hard) >= max(20, N // 2), f"{len(hard)} 問だけ")
for p, pre, m in hard:
    dur = {"ABCDEFG"[i]: x for i, x in enumerate(p)}
    need = {"ABCDEFG"[i]: ["ABCDEFG"[j] for j in js] for i, js in enumerate(pre)}
    want = shortest_by_orders(dur, need, m)
    r = solve(f"種類: 作業計画\n同時に: {m}\n{plan_table(dur, need)}")[0]
    d = r["データ"]
    check("作業計画(全部調べる必要がある問題)", marks(r) == ["確定"] and int(d["最短時間"]) == want and valid(d["計画"], dur, need, m, want), f"{p}{pre}{m}{d} / 正 {want}")


# ------------------------------------------------ 4 範囲
for _ in range(N):
    rows = [(R.randint(1, 50), lo := R.randint(0, 30), lo + R.choice([0, 0, R.randint(1, 20)])) for _ in range(R.randint(1, 4))]
    pct = R.choice([50, 90, 95, 99, 100])
    text = f"種類: 範囲\n求める: {pct}%で終わる時間\n分布: なし\n| 段階 | 回数 | 最短 | 最長 |\n" + "".join(
        f"| 段{i} | {n} | {lo}秒 | {hi}秒 |\n" for i, (n, lo, hi) in enumerate(rows))
    r = solve(text)[0]
    lo = hi = 0
    for n, a, b in rows:
        for _ in range(n):
            lo, hi = lo + a, hi + b
    fixed = lo == hi or pct == 100
    check("範囲", (r["データ"]["最短"], r["データ"]["最長"]) == (str(lo), str(hi))
          and marks(r) == ["確定", "確定" if fixed else "決められない"]
          and r["データ"]["確率の時間"] == (str(hi) if fixed else None), text + str(r))


# ------------------------------------------------ 5 観測
def rule_value(text, t):
    """画面に出た規則の文字から、値を計算し直す。"""
    text = re.sub(r"(?<=[0-9)t])(?=[t(])", "*", text).replace("^", "**")
    text = re.sub(r"[0-9]+(?:\.[0-9]+)?", lambda m: m.group() if text[max(0, m.start() - 2):m.start()] == "**" else f"F('{m.group()}')", text)
    return eval(text, {"F": F, "t": t})            # 中身は式が書いた規則だけ


for _ in range(N):
    xs = R.sample(range(-6, 12), R.randint(1, 6))
    degree = R.choice([None, None, 1, 2, 3])
    c = [R.randint(-5, 5) for _ in range(R.randint(1, 4))]
    ys = [sum(k * x ** i for i, k in enumerate(c)) for x in xs] if R.random() < 0.7 else [R.randint(-9, 9) for _ in xs]
    q = R.randint(-8, 14)
    text = (f"種類: 観測\n求める: t={q}\n規則: {f'{degree}次式' if degree else 'なし'}\n| 時刻 | 値 |\n"
            + "".join(f"| {x} | {y} |\n" for x, y in zip(xs, ys)))
    r = solve(text)[0]
    d, seen = r["データ"], dict(zip(xs, ys))

    def interpolate(t, pts):
        return sum((F(y) * F(*[__import__("math").prod(v) for v in ([t - x2 for x2, _ in pts if x2 != x], [x - x2 for x2, _ in pts if x2 != x])])
                    for x, y in pts), F(0))
    pts = list(seen.items())
    if degree and len(pts) > degree and any(interpolate(x, pts[:degree + 1]) != y for x, y in pts):
        ok = marks(r) == ["答えなし"]
    elif q in seen:
        ok = marks(r) == ["確定"] and F(d["値"]) == seen[q]
    elif degree and len(pts) > degree:
        ok = marks(r) == ["確定"] and F(d["値"]) == interpolate(q, pts[:degree + 1])
    else:
        ok = marks(r) == ["決められない"] and d["値"][0] != d["値"][1]
        for rule, v in zip(d.get("規則", []), d.get("値", [])):
            ok = ok and all(rule_value(rule, x) == y for x, y in pts) and rule_value(rule, q) == F(v)
    check("観測", ok, text + str(r))


# ------------------------------------------------ 読めない入力を、答えを出さずに断るか
S = "種類: 作業選択\n制限時間: 60分\n| 作業 | 所要時間 | 得点 |\n| A | 30分 | 5 |\n| B | 40分 | 8 |\n"
P = "種類: 作業計画\n同時に: 2\n| 作業 | 所要時間 | 先に終える作業 |\n| A | 3分 | なし |\n| B | 4分 | A |\n"
G = "種類: 範囲\n| 段階 | 回数 | 最短 | 最長 |\n| x | 3 | 2秒 | 5秒 |\n"
K = "種類: 観測\n求める: 5\n| 時刻 | 値 |\n| 1 | 2 |\n"
broken = [f"種類: 計算\n式: {f}" for f in (
    "2½", "1,00+1", "2(3+4)", "(1+2", "1+2)", "1+", "×3", "1 2", "0.1.2", ".5", "5%", "1/2π", "√2π", "√2^2", "2π2", "π(2)", "1+1=", "２＋x", "2^0.5", "0^0",
    "9^99999999", "()", "__import__('os')", "1e5", "١+1", "1−−", "10^20000×10^20000")]
broken += [S.replace(a, b) for a, b in (
    ("60分", "60"), ("60分", "-60分"), ("60分", "約60分"), ("60分", "1日"), ("60分", "60分くらい"), ("30分", ""), ("| B |", "| A |"),
    ("| 5 |", "| 5点くらい |"), ("| 5 |", "| 5円 |"), ("得点", "重さ"), ("制限時間: 60分\n", ""), ("制限時間", "締切"),
    ("制限時間: 60分", "制限時間: 60分\n制限時間: 90分"), ("作業選択", "作業せんたく"), ("種類: 作業選択\n", ""), ("| 8 |", "| 8 | 9 |"))]
broken += [S + x for x in ("AとBは同時に選べない\n", "条件: Aは必ず選ぶ\n", "同点なら: 長い時間\n", "\n| 作業 | 所要時間 | 得点 |\n| C | 1分 | 1 |\n")]
broken += [P.replace(a, b) for a, b in (
    ("| A |\n", "| C |\n"), ("| A |\n", "| AかB |\n"), ("| A |\n", "| Aの開始 |\n"), ("同時に: 2", "同時に: 0"), ("同時に: 2", "同時に: 1.5"),
    ("同時に: 2\n", ""), ("3分", "0分"), ("3分", "3"), ("なし", "たぶんなし"))]
broken += [G.replace(a, b) for a, b in (("2秒", "9秒"), ("| 3 |", "| 0 |"), ("種類: 範囲\n", "種類: 範囲\n分布: 正規分布\n"),
                                        ("種類: 範囲\n", "種類: 範囲\n求める: だいたいの時間\n"), ("種類: 範囲\n", "種類: 範囲\n求める: 120%で終わる時間\n"))]
broken += [K.replace(a, b) for a, b in (("求める: 5\n", ""), ("| 2 |", "| 約2 |"), ("求める: 5", "求める: 来週"), ("種類: 観測\n", "種類: 観測\n規則: なめらか\n"), ("| 2 |", "| 1/0 |"))]
broken += ["種類: 条件変更\nもと: ない問題\n制限時間: 5分", "# a\n" + S + "# b\n種類: 条件変更\nもと: a\n", "# a\n" + S + "# b\n種類: 条件変更\nもと: a\n同時に: 2\n",
           "# a\n" + S + "# b\n種類: 条件変更\nもと: a\n| 作業 | 所要時間 | 得点 |\n| Z | 1分 | 5 |\n", "ただの文章です。", "種類: 天気"]
for text in broken:
    r = solve(text)[-1]
    check("壊れた入力を断る", marks(r) in (["読めない"], ["未対応"]) and not r["データ"], f"{text!r} → {r['項目']}")

sample = open("例/6つの課題.txt", encoding="utf-8").read()
lines = sample.splitlines()
for i in range(len(lines) + 1):                    # 知らない条件の文を、どこに足しても無視しない
    rs = solve("\n".join(lines[:i] + ["ただしAは使えない"] + lines[i:]))
    check("足した条件を無視しない", any(marks(r) == ["読めない"] for r in rs), f"{i}行目")

loop = solve(P.replace("| なし |", "| B |"))[0]
check("輪になった条件", marks(loop) == ["答えなし"], str(loop))
check("0で割る", marks(solve("種類: 計算\n式: 1÷(2-2)")[0]) == ["答えなし"])
check("観測の食い違い", marks(solve(K + "| 1 | 3 |\n")[0]) == ["答えなし"])


def plain(rs):
    return [{k: v for k, v in r.items() if k != "ミリ秒"} for r in rs]


check("同じ入力なら同じ答え", all(plain(solve(sample)) == plain(solve(sample)) for _ in range(20)))

# 調べる数の上限をわざと小さくしたら「最短」と言い切らないか
keep, toku.MAX_NODES = toku.MAX_NODES, 1
cut = 0
for _ in range(N):
    dur, need, m = random_plan(7, 9)
    r = solve(f"種類: 作業計画\n同時に: {m}\n{plan_table(dur, need)}")[0]
    if marks(r) == ["未証明"]:
        cut += 1
        ok = not r["データ"]["証明"] and valid(r["データ"]["計画"], dur, need, m, int(r["データ"]["最短時間"]))
    else:
        ok = marks(r) == ["確定"] and int(r["データ"]["最短時間"]) == shortest_by_orders(dur, need, m)
    check("調べきれない時に言い切らない", ok, str(r))
toku.MAX_NODES = keep

for group, (good, total) in score.items():
    print(f"{'合格' if good == total else '不合格'} {good}/{total}  {group}")
print(f"(作業計画のうち、全部調べて証明した問題 {searched}、上限で止めた問題 {cut}、わざと待つ問題は {tries} 問から {waits} 問見つけた)")
print("合計", sum(g for g, _ in score.values()), "/", sum(t for _, t in score.values()))
for b in bad[:6]:
    print("×", b)
sys.exit(bool(bad))
