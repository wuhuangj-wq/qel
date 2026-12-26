# -*- coding: utf-8 -*-
"""式の解き方。計算・作業選択・作業計画・範囲・観測・条件変更。"""
import re
from fractions import Fraction as F
from heapq import nsmallest
from itertools import combinations
from math import gcd, lcm

import kazu
from kihon import (KAKUTEI, KIMERARENAI, MISHOUMEI, NASHI, NUM, Answer, CannotRead, Clock, NotSupported, Problem,
                   about, check_keys, no_table, number, same, scores, show, table, unique_names, whole)

MAX_BITS = 70_000          # 計算の途中の数の大きさ(およそ2万けた)
MAX_STATES = 200_000       # 作業選択で残す途中の状態の数
MAX_NODES = 200_000        # 作業計画で調べる途中の状態の数
ENUM_LIMIT = 16            # この数までの作業は、全部の組合せも別に数える


# ---------------------------------------------------------------- 1 計算

PRIORITY = {"+": 1, "-": 1, "*": 2, "/": 2, "neg": 3, "^": 4, "sqrt": 5}
CHECK_PRIMES = (2 ** 61 - 1, 2 ** 89 - 1, 2 ** 107 - 1)
SUPER = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹", "0123456789")


def to_rpn(text):
    """式を、計算する順に並べ直す。かけ算の記号の省略などは、推測せずに断る。

    省略してよいのは「2√3」「2π」のように、数のすぐ後に √ か π が来るときだけ(数の前が 始め・(・+・-・× のとき)。
    「1/2π」「√2π」は読み方が2通りあるので断る。
    """
    text = re.sub("[⁰¹²³⁴⁵⁶⁷⁸⁹]+", lambda m: "^" + m.group().translate(SUPER), text)     # 3² → 3^2、10²³ → 10^23
    out, stack, want_value, pos = [], [], True, 0
    before, glue = None, False                   # 直前に読んだ記号/数の後ろに √ π を続けてよいか
    if len(text) > 2000:
        raise NotSupported("式が長すぎます(2000文字まで)")
    while pos < len(text):
        if text[pos].isspace():
            pos += 1
            continue
        m = re.compile(NUM).match(text, pos)
        if m:
            if not want_value:
                raise CannotRead(f"「{m.group()}」の前に記号がありません")
            out.append(F(m.group().replace(",", "")))
            want_value, pos, glue = False, m.end(), before in (None, "(", "+", "-", "*", "neg")
            before = "数"
            continue
        c = {"×": "*", "÷": "/"}.get(text[pos], text[pos])
        pos += 1
        if c in "√π" and not want_value:
            if not glue:
                raise CannotRead(f"「{c}」の前のかけ算が、どこまでにかかるか決められません。× とかっこで書いてください")
            pos -= 1
            c = "*"
        glue = False
        if c == "π":
            if not want_value:
                raise CannotRead("「π」の前に記号がありません")
            out.append("pi")
            want_value, before = False, "π"
        elif c == "√":
            stack.append("sqrt")
            before = "sqrt"
        elif c == "(":
            if not want_value:
                raise CannotRead("「(」の前に記号がありません(かけ算は × を書いてください)")
            stack.append(c)
            before = c
        elif c == ")":
            if want_value:
                raise CannotRead("「)」の前に数がありません")
            while stack and stack[-1] != "(":
                out.append(stack.pop())
            if not stack:
                raise CannotRead("かっこの数が合いません")
            stack.pop()
            before = c
        elif c in "+-*/^":
            if want_value:
                if c == "-":
                    stack.append("neg")
                    before = "neg"
                    continue
                raise CannotRead(f"「{c}」の前に数がありません")
            while stack and stack[-1] != "(" and (
                    PRIORITY[stack[-1]] > PRIORITY[c] or (PRIORITY[stack[-1]] == PRIORITY[c] and c != "^")):
                if stack[-1] == "sqrt" and c == "^":
                    raise CannotRead("「√2^2」のような書き方は、√(2^2) か (√2)^2 か決められません。かっこで書いてください")
                out.append(stack.pop())
            stack.append(c)
            want_value, before = True, c
        else:
            raise CannotRead(f"式の中に読めない文字があります「{c}」")
    if want_value:
        raise CannotRead("式が途中で終わっています")
    while stack:
        if stack[-1] == "(":
            raise CannotRead("かっこの数が合いません")
        out.append(stack.pop())
    return out


def run_exact(rpn):
    st, powers = [], []
    for tok in rpn:
        if isinstance(tok, F):
            st.append(tok)
        elif tok == "neg":
            st.append(-st.pop())
        else:
            b, a = st.pop(), st.pop()
            if tok == "+":
                a += b
            elif tok == "-":
                a -= b
            elif tok == "*":
                a *= b
            elif tok == "/":
                a = a / b
            else:
                if b.denominator != 1:
                    raise NotSupported("整数ではない累乗(ルートなど)は、この版では扱えません")
                if a == 0 and b == 0:
                    raise NotSupported("0の0乗は、決め方が分かれるので扱いません")
                size = max(a.numerator.bit_length(), a.denominator.bit_length())
                if abs(a) != 1 and a != 0 and size * abs(b) > MAX_BITS:
                    raise NotSupported("数が大きすぎます(およそ2万けたまで)")
                powers.append(int(b))
                a = a ** int(b)
            st.append(a)
        if max(st[-1].numerator.bit_length(), st[-1].denominator.bit_length()) > MAX_BITS:
            raise NotSupported("数が大きすぎます(およそ2万けたまで)")
    return st[0], powers


def run_mod(rpn, powers, p):
    """同じ式を、素数 p で割った余りだけで計算する(検算用)。使えない素数なら None。"""
    st, powers = [], iter(powers)

    def inverse(x):
        if x % p == 0:
            raise ZeroDivisionError
        return pow(x, p - 2, p)
    try:
        for tok in rpn:
            if isinstance(tok, F):
                st.append(tok.numerator * inverse(tok.denominator) % p)
            elif tok == "neg":
                st.append(-st.pop() % p)
            else:
                b, a = st.pop(), st.pop()
                if tok == "^":
                    e = next(powers)
                    st.append(pow(a if e >= 0 else inverse(a), abs(e), p))
                else:
                    st.append({"+": a + b, "-": a - b, "*": a * b}[tok] % p if tok != "/" else a * inverse(b) % p)
    except ZeroDivisionError:
        return None
    return st[0]


def solve_calc(p, _):
    check_keys(p, ["式", "けた"], repeat=["式"])
    no_table(p)
    formulas = [v for k, v, _ in p.keys if k == "式"]
    if not formulas:
        raise CannotRead("「式」が書いてありません")
    places = kazu.SHOWN_PLACES
    if p.get("けた") is not None:
        places = whole(re.sub("^小数第|位(まで)?$", "", p.get("けた")), "「けた」")
        if places > kazu.MAX_PLACES:
            raise NotSupported(f"小数は第{kazu.MAX_PLACES}位までです")
    a = Answer()
    a.data["答え"] = []
    real = rooted = False
    for text in formulas:
        rpn = to_rpn(text)
        if "sqrt" in rpn or "pi" in rpn:
            value, box = kazu.say_real(a, text, rpn, places)
            real = real or box is not None
            if value is None:
                a.data["答え"].append(list(box) if box else None)
                continue
            rooted = True
        else:
            try:
                value, powers = run_exact(rpn)
            except ZeroDivisionError:
                a.say(NASHI, f"{text} は、0で割る所があるので答えがない")
                a.data["答え"].append(None)
                continue
            used = 0
            for prime in CHECK_PRIMES:
                r = run_mod(rpn, powers, prime)
                if r is not None:
                    same((r * value.denominator - value.numerator) % prime == 0, "計算の検算")
                    used += 1
        short = f"{value.numerator}/{value.denominator}" if value.denominator != 1 else str(value.numerator)
        shown = short
        if "/" in short and "/" not in show(value):
            shown = f"{show(value)}(分数では {short})"
        elif "/" in short and about(value):
            shown = f"{short}(小数では約 {about(value)})"
        a.say(KAKUTEI, f"{text} = {shown}")
        if "sqrt" not in rpn and "pi" not in rpn:
            a.checks.append(f"{short if len(short) < 60 else '上の答え'}: "
                            + (f"素数{used}個それぞれで割った余りだけで計算し直して一致" if used else "検算に使える素数がなく、検算なし")
                            + ("。これ以上約分できない" if value.denominator != 1 and gcd(value.numerator, value.denominator) == 1 else ""))
        a.data["答え"].append(short)
    for text, rpn in ((t, to_rpn(t)) for t in formulas):         # √12 = 2√3 のように、ルートの中を小さくした形も出す
        if len(rpn) == 2 and rpn[1] == "sqrt" and rpn[0].denominator == 1 and 2 <= rpn[0] <= kazu.MAX_FACTOR:
            out, inside = kazu.squarefree(int(rpn[0]))
            if out > 1 and inside > 1:
                same(out * out * inside == rpn[0], "ルートの中を小さくする")
                a.say(KAKUTEI, f"{text} = {out}√{inside}")
    if real:
        a.why.append("ルートや円周率は分数で書けないので、本当の値を必ずはさむ2つの数で答えた。はさむ計算は整数だけで行い、いつも外側へ丸めた")
        a.checks.append("細かさを2倍にして計算し直し、はさむ範囲が重なることを確かめた")
    if rooted:
        a.why.append("ルートが分数になる所(√16 = 4、√2×√8 = 4 など)は、分数のまま計算した")
    if any(isinstance(x, str) for x in a.data["答え"]):
        a.why.append("小数も分数に直し、丸めずに計算した")
    return a


# ---------------------------------------------------------------- 2 作業選択

def best_sets(times, points, limit):
    """時間と得点の両方で負けている途中の組合せを捨てながら、全部の組合せを調べる。"""
    states = [(0, 0, 1, (0,))]                    # 時間, 得点, 同じ結果の数, 組合せ(5つまで)
    for i, (t, s) in enumerate(zip(times, points)):
        more = [(a + t, b + s, c, tuple(m | 1 << i for m in ms)) for a, b, c, ms in states if a + t <= limit]
        kept = []
        for st in sorted(states + more, key=lambda x: (x[0], -x[1])):
            if not kept or st[1] > kept[-1][1]:
                kept.append(st)
            elif st[:2] == kept[-1][:2]:
                old = kept[-1]
                kept[-1] = (old[0], old[1], old[2] + st[2], (old[3] + st[3])[:5])
        states = kept
        if len(states) > MAX_STATES:
            return None
    return states[-1]


def every_set(times, points, limit):
    """全部の組合せを1つずつ数える(上とは別の道)。"""
    n = len(times)
    t, s, ok = [0] * (1 << n), [0] * (1 << n), []
    for mask in range(1 << n):
        if mask:
            low = mask & -mask
            i = low.bit_length() - 1
            t[mask], s[mask] = t[mask ^ low] + times[i], s[mask ^ low] + points[i]
        if t[mask] <= limit:
            ok.append((-s[mask], t[mask], mask))
    return len(ok), nsmallest(2, ok)


RULE_KEYS = ("一緒に選べない", "必ず選ぶ", "選ばない", "選ぶなら")


def rule_names(text, names, what, count=None):
    """「A、B」「AとB」を、作業の名前の番号にする。知らない名前があれば断る。"""
    try:
        got = needed(text, names) if text != "なし" else []
    except CannotRead:
        got = []
    if not got or (count and len(got) != count):
        raise CannotRead(f"「{what}」は、表にある作業の名前を{f'{count}つ' if count else ''}「、」で区切って書いてください「{text}」")
    return got


def read_select(p):
    check_keys(p, ["制限時間", "同点なら", "個数", *RULE_KEYS], repeat=RULE_KEYS)
    rows = table(p, {"作業": [], "所要時間": [], "得点": ["得られる得点"]})
    names = [r["作業"] for r in rows]
    unique_names(names)
    limit_text = p.need("制限時間")
    clock = Clock([limit_text] + [r["所要時間"] for r in rows])
    tie = p.get("同点なら")
    if tie not in (None, "短い時間", "時間が短い方", "所要時間が短い方"):
        raise CannotRead(f"「同点なら」は「短い時間」だけ使えます「{tie}」")
    points, unit = scores([r["得点"] for r in rows])
    rules = {k: [rule_names(v, names, k, 2 if k in ("一緒に選べない", "選ぶなら") else None) for key, v, _ in p.keys if key == k]
             for k in RULE_KEYS}
    if p.get("個数") is not None:
        rules["個数"] = whole(p.get("個数"), "「個数」")
    return names, [clock.read(r["所要時間"]) for r in rows], points, clock.read(limit_text), clock, unit, tie, rules


def obeys(mask, rules):
    for a, b in rules["一緒に選べない"]:
        if mask >> a & 1 and mask >> b & 1:
            return False
    for a, b in rules["選ぶなら"]:
        if mask >> a & 1 and not mask >> b & 1:
            return False
    if any(not mask >> i & 1 for group in rules["必ず選ぶ"] for i in group):
        return False
    if any(mask >> i & 1 for group in rules["選ばない"] for i in group):
        return False
    return bin(mask).count("1") <= rules.get("個数", 99)


def ruled_by_list(times, points, limit, rules):
    """全部の組合せを1つずつ調べる。戻り値: 条件を守る組合せの数、良い順の一覧(5つまで)、一番と同じ結果の数。"""
    ok = []
    for mask in range(1 << len(times)):
        t = sum(times[i] for i in range(len(times)) if mask >> i & 1)
        if t <= limit and obeys(mask, rules):
            ok.append((-sum(points[i] for i in range(len(times)) if mask >> i & 1), t, mask))
    ok.sort()
    ties = sum(x[:2] == ok[0][:2] for x in ok) if ok else 0
    return len(ok), ok[:6], ties


def ruled_by_search(times, points, limit, rules):
    """1つずつ「選ぶ/選ばない」を決めながら、条件に反した所で先を調べるのをやめる(上とは別の道)。"""
    n, best = len(times), [None, 0]
    must = {i for g in rules["必ず選ぶ"] for i in g}
    banned = {i for g in rules["選ばない"] for i in g}
    cap = rules.get("個数", 99)

    def go(i, mask, t, s, count):
        if t > limit or count > cap:
            return
        for a, b in rules["一緒に選べない"]:
            if mask >> a & 1 and mask >> b & 1:
                return
        if i == n:
            if all(mask >> a & 1 == 0 or mask >> b & 1 for a, b in rules["選ぶなら"]):
                key = (-s, t)
                if best[0] is None or key < best[0]:
                    best[0], best[1] = key, 1
                elif key == best[0]:
                    best[1] += 1
            return
        if i not in must:
            go(i + 1, mask, t, s, count)
        if i not in banned:
            go(i + 1, mask | 1 << i, t + times[i], s + points[i], count + 1)
    go(0, 0, 0, 0, 0)
    return best


def solve_select(p, _):
    names, times, points, limit, clock, unit, tie, rules = read_select(p)
    n = len(names)
    tk = lcm(*(x.denominator for x in times + [limit]))
    sk = lcm(*(x.denominator for x in points))
    it, ip, il = [int(x * tk) for x in times], [int(x * sk) for x in points], int(limit * tk)

    def label(mask):
        return "・".join(names[i] for i in range(n) if mask >> i & 1) or "(何も選ばない)"
    a = Answer()
    if any(rules[k] for k in RULE_KEYS) or "個数" in rules:
        return solve_ruled(a, names, it, ip, il, tk, sk, clock, unit, tie, rules, label)
    found = best_sets(it, ip, il)
    if found is None:
        a.say(MISHOUMEI, "途中の組合せが多すぎて調べきれなかった。最大と言える答えは出せない")
        return a
    t, s, count, masks = found
    for m in masks:                                # 出す前に、元の数で足し直して確かめる
        chosen = [i for i in range(n) if m >> i & 1]
        same(sum((times[i] for i in chosen), F(0)) == F(t, tk) <= limit
             and sum((points[i] for i in chosen), F(0)) == F(s, sk), "作業選択の足し直し")
    total = f"合計 {clock.show(F(t, tk))}、{show(F(s, sk))}{unit}"
    if count == 1:
        a.say(KAKUTEI, f"{label(masks[0])} を選ぶ。{total}(制限 {clock.show(limit)})")
    else:
        a.say(KAKUTEI, f"最大は {total}(制限 {clock.show(limit)})。得点も時間も同じ組合せが {count} 通り: "
              + " / ".join(label(m) for m in masks) + (" など" if count > len(masks) else ""))
    if n <= ENUM_LIMIT:
        inside, top = every_set(it, ip, il)
        same((-top[0][0], top[0][1]) == (s, t), "作業選択の総当たり")
        a.why.append(f"組合せは全部で {1 << n} 通り。制限に入るのは {inside} 通りで、その全部と比べて最大")
        if len(top) > 1 and count == 1:
            s2, t2, m2 = -top[1][0], top[1][1], top[1][2]
            a.why.append(f"次は {label(m2)}(合計 {clock.show(F(t2, tk))}、{show(F(s2, sk))}{unit})"
                         + ("。得点は同じだが、時間が長い" if s2 == s else ""))
        a.checks.append("捨てながら調べる方法と、1つずつ全部数える方法の2つで一致")
    else:
        a.why.append("「時間が同じか短く、得点が同じか高い」ほかの組合せがある物だけを捨て、残りを全部調べた")
    if tie is None:
        a.why.append("「同点なら」が書いてないので、同点のときは時間の短い方を出している")
    a.data = {"選んだ作業": [[names[i] for i in range(n) if m >> i & 1] for m in masks], "通り": count,
              "合計時間": show(F(t, tk)), "合計得点": show(F(s, sk)), "単位": clock.unit}
    return a


def solve_ruled(a, names, it, ip, il, tk, sk, clock, unit, tie, rules, label):
    """「一緒に選べない」「必ず選ぶ」などの条件がある作業選択。全部の組合せを調べる方法と、途中でやめる方法の2つで解く。"""
    n = len(names)
    if n > 20:
        raise NotSupported("条件つきの作業選択は、作業20個までです")
    inside, top, ties = ruled_by_list(it, ip, il, rules)
    best, count2 = ruled_by_search(it, ip, il, rules)
    same((top[0][:2] if top else None) == best and (ties == count2 or not top), "条件つき作業選択の2つの方法")
    told = ([f"{names[x]}と{names[y]}は一緒に選ばない" for x, y in rules["一緒に選べない"]]
            + [f"{'・'.join(names[i] for i in g)}は必ず選ぶ" for g in rules["必ず選ぶ"]]
            + [f"{'・'.join(names[i] for i in g)}は選ばない" for g in rules["選ばない"]]
            + [f"{names[x]}を選ぶなら{names[y]}も選ぶ" for x, y in rules["選ぶなら"]]
            + ([f"選ぶのは{rules['個数']}個まで"] if "個数" in rules else []))
    if not top:
        a.say(NASHI, "条件を全部守る選び方がない(" + "、".join(told) + "、制限時間)")
        a.why.append(f"組合せ {1 << n} 通りを全部調べて、条件と制限時間を全部守る物が1つもなかった")
        a.data = {"選んだ作業": [], "通り": 0}
        return a
    s, t, mask = -top[0][0], top[0][1], top[0][2]
    for m in [x[2] for x in top[:ties]]:
        same(obeys(m, rules) and sum(it[i] for i in range(n) if m >> i & 1) <= il, "条件の守り直し")
    total = f"合計 {clock.show(F(t, tk))}、{show(F(s, sk))}{unit}"
    if ties == 1:
        a.say(KAKUTEI, f"{label(mask)} を選ぶ。{total}(制限 {clock.show(F(il, tk))})")
    else:
        a.say(KAKUTEI, f"最大は {total}(制限 {clock.show(F(il, tk))})。得点も時間も同じ組合せが {ties} 通り: "
              + " / ".join(label(x[2]) for x in top[:min(ties, 5)]) + (" など" if ties > 5 else ""))
    a.why.append("守った条件: " + "、".join(told))
    a.why.append(f"組合せは全部で {1 << n} 通り。条件と制限を守るのは {inside} 通りで、その全部と比べて最大")
    if ties == 1 and len(top) > 1:
        s2, t2, m2 = -top[1][0], top[1][1], top[1][2]
        a.why.append(f"次は {label(m2)}(合計 {clock.show(F(t2, tk))}、{show(F(s2, sk))}{unit})" + ("。得点は同じだが、時間が長い" if s2 == s else ""))
    if tie is None:
        a.why.append("「同点なら」が書いてないので、同点のときは時間の短い方を出している")
    a.checks.append("全部の組合せを1つずつ調べる方法と、条件に反した所で先を調べるのをやめる方法の2つで一致")
    a.data = {"選んだ作業": [[names[i] for i in range(n) if x[2] >> i & 1] for x in top[:min(ties, 5)]], "通り": ties,
              "合計時間": show(F(t, tk)), "合計得点": show(F(s, sk)), "単位": clock.unit}
    return a


# ---------------------------------------------------------------- 3 作業計画

def find_loop(pre):
    """先に終える作業をたどって元に戻る輪があれば、その並びを返す。"""
    state = {}
    for start in range(len(pre)):
        if start in state:
            continue
        path, todo = [start], [iter(pre[start])]
        state[start] = 1
        while todo:
            nxt = next(todo[-1], None)
            if nxt is None:
                state[path.pop()] = 2
                todo.pop()
            elif state.get(nxt) == 1:
                return path[path.index(nxt):] + [nxt]
            elif nxt not in state:
                state[nxt] = 1
                path.append(nxt)
                todo.append(iter(pre[nxt]))
    return None


def plan(p, pre, m):
    """同時に m 個までの計画で、一番早く終わる物を探す。

    戻り値: (開始時刻, 終わり, 下限1, 一番長い道, 下限2, 調べた数, 証明できたか)
    作業の開始は「0」か「ほかの作業が終わった時」だけ考えればよい(それより遅らせても早くならない)。
    手が空いていてもわざと待つ計画も調べる(待った方が早く終わることがあるため)。
    """
    n = len(p)
    order, placed = [], set()
    while len(order) < n:
        for i in range(n):
            if i not in placed and all(j in placed for j in pre[i]):
                order.append(i)
                placed.add(i)
    nxt = [[j for j in range(n) if i in pre[j]] for i in range(n)]
    tail = [0] * n                                 # その作業から最後までに最低かかる時間
    for i in reversed(order):
        tail[i] = p[i] + max((tail[j] for j in nxt[i]), default=0)
    i = max(range(n), key=lambda k: tail[k])
    path = [i]
    while nxt[i]:
        i = max(nxt[i], key=lambda k: tail[k])
        path.append(i)
    low_path, low_work = max(tail), -(-sum(p) // m)
    low = max(low_path, low_work)
    rank = sorted(range(n), key=lambda k: (-tail[k], k))

    # まず、急ぐ作業から詰めるだけの計画を作る
    start, end_at, t = {}, {}, 0
    while len(start) < n:
        for i in rank:
            busy = sum(e > t for e in end_at.values())
            if i not in start and busy < m and all(j in end_at and end_at[j] <= t for j in pre[i]):
                start[i], end_at[i] = t, t + p[i]
        if len(start) < n:
            t = min(e for e in end_at.values() if e > t)
    best, best_start = max(end_at.values()), dict(start)
    nodes, proved, seen = 0, True, {}

    def bound(t, done, running, begun):
        est, left = {}, 0
        worst = max((e for e, _ in running), default=t)
        ends = {i: e for e, i in running}
        for i in order:
            if i in begun:
                continue
            est[i] = max([t] + [ends.get(j, t) if j in begun else est[j] + p[j] for j in pre[i]])
            worst = max(worst, est[i] + tail[i])
            left += p[i]
        left += sum(e - t for e, _ in running)
        return max(worst, t - (-left // m))

    if best > low:
        stack = [(0, frozenset(), (), {})]
        while stack and best > low:
            t, done, running, begun = stack.pop()
            nodes += 1
            if nodes > MAX_NODES:
                proved = False
                break
            if len(begun) == n:
                finish = max((e for e, _ in running), default=t)
                if finish < best:
                    best, best_start = finish, begun
                continue
            if bound(t, done, running, begun) >= best:
                continue
            ready = [i for i in rank if i not in begun and all(j in done for j in pre[i])]
            children = []
            for k in range(min(m - len(running), len(ready)), -1, -1):
                for pick in combinations(ready, k):
                    now = list(running) + [(t + p[i], i) for i in pick]
                    if not now:
                        continue
                    new_begun = {**begun, **{i: t for i in pick}}
                    t2 = min(e for e, _ in now)
                    done2 = done | {i for e, i in now if e == t2}
                    run2 = tuple(sorted((e, i) for e, i in now if e > t2))
                    key = (done2, tuple((e - t2, i) for e, i in run2))
                    if seen.get(key, t2 + 1) <= t2:
                        continue
                    seen[key] = t2
                    children.append((t2, done2, run2, new_begun))
            stack.extend(reversed(children))
    return best_start, best, low_path, path, low_work, nodes, proved


def plan_errors(names, times, pre, m, start):
    """できた計画が条件を守っているか、計画を作る手順とは別に調べる。"""
    bad = []
    if set(start) != set(range(len(names))):
        return ["入っていない作業がある"]
    for i, need in enumerate(pre):
        if start[i] < 0:
            bad.append(f"{names[i]} が0より前に始まる")
        bad += [f"{names[i]} が {names[j]} の終わる前に始まる" for j in need if start[i] < start[j] + times[j]]
    for t in set(start.values()):                  # 同時の数が増えるのは、何かが始まる時だけ
        if sum(start[i] <= t < start[i] + times[i] for i in start) > m:
            bad.append(f"同時に {m} 個をこえる")
    return bad


def needed(text, names):
    """「なし」「A」「A、B」「Aの完了」「BとCの両方の完了」だけを読む。「AかB」などは断る。"""
    if text == "なし":
        return []
    body = re.sub(r"の(両方の|全部の)?完了$", "", text)
    pieces = re.split(r"(と、|[、,・]|と)", body)         # 「まとめ」のように、名前の中の「と」もある
    ways = {len(pieces) + 1: [()]}                 # i 番目から後ろを、知っている名前だけで区切る方法
    for i in range(len(pieces) - 1, -1, -2):
        ways[i] = [(name,) + rest for j in range(i + 1, len(pieces) + 1, 2)
                   for name in ["".join(pieces[i:j]).strip()] if name in names for rest in ways[j + 1]][:9]
    if len({frozenset(w) for w in ways[0]}) != 1:
        raise CannotRead(f"先に終える作業として読めません「{text}」(「なし」か、作業の名前を「、」で区切る)")
    return [names.index(x) for x in dict.fromkeys(ways[0][0])]


def read_plan(p):
    check_keys(p, ["同時に"])
    rows = table(p, {"作業": [], "所要時間": [], "先に終える作業": ["開始に必要な条件"]})
    names = [r["作業"] for r in rows]
    unique_names(names)
    m = whole(p.need("同時に"), "「同時に」")
    clock = Clock([r["所要時間"] for r in rows])
    times = [clock.read(r["所要時間"]) for r in rows]
    if min(times) <= 0:
        raise CannotRead("所要時間は0より大きくしてください")
    return names, times, [needed(r["先に終える作業"], names) for r in rows], m, clock


def solve_plan(p, _):
    names, times, pre, m, clock = read_plan(p)
    if len(names) > 60:
        raise NotSupported("作業が多すぎます(60個まで)")
    a = Answer()
    loop = find_loop(pre)
    if loop:
        a.say(NASHI, "計画は作れない。先に終える作業が輪になっている: " + " ← ".join(names[i] for i in loop))
        a.data = {"最短時間": None}
        return a
    k = lcm(*(x.denominator for x in times))
    start, best, low_path, path, low_work, nodes, proved = plan([int(x * k) for x in times], pre, m)
    real = {i: F(s, k) for i, s in start.items()}
    same(not plan_errors(names, times, pre, m, real), "計画の条件")
    same(max(real[i] + times[i] for i in real) == F(best, k), "計画の終わり")
    total = clock.show(F(best, k))
    if proved:
        a.say(KAKUTEI, f"最短は {total}")
    else:
        a.say(MISHOUMEI, f"見つけた中では {total} が最短。これより短くできないとは、まだ言えない"
              f"(少なくとも {clock.show(F(max(low_path, low_work), k))} は必要)")
    rows = sorted(real, key=lambda i: (real[i], i))
    for i in rows:
        a.say("", f"{names[i]}: {clock.show(real[i])} 〜 {clock.show(real[i] + times[i])}")
    if best == low_path:
        a.why.append(f"{names[path[0]]} だけで {total} かかる。だから、これより短くできない" if len(path) == 1 else
                     f"{' → '.join(names[i] for i in path)} は順番にしかできず、"
                     f"{'+'.join(show(times[i]) for i in path)} = {total} かかる。だから、これより短くできない")
    elif best == low_work:
        a.why.append(f"全部の作業を足すと {clock.show(sum(times))}。同時に {m} 個までなので、"
                     f"どう並べても {total} より短くできない")
    elif proved:
        a.why.append(f"{total} より短い計画が無いか、残る可能性を全部調べて、1つも無かった(調べた途中の状態 {nodes} 個)")
    a.checks.append(f"できた計画を調べ直し、順番・同時に {m} 個まで・途中で止めない、を全部守っている")
    a.data = {"最短時間": show(F(best, k)), "単位": clock.unit, "証明": proved,
              "計画": {names[i]: [show(real[i]), show(real[i] + times[i])] for i in rows}}
    return a


# ---------------------------------------------------------------- 4 範囲

def solve_range(p, _):
    check_keys(p, ["求める", "分布"])
    rows = table(p, {"段階": [], "回数": [], "最短": [], "最長": []})
    clock = Clock([r[c] for r in rows for c in ("最短", "最長")])
    low = high = F(0)
    for r in rows:
        n, lo, hi = whole(r["回数"], "「回数」"), clock.read(r["最短"]), clock.read(r["最長"])
        if lo > hi:
            raise CannotRead(f"「{r['段階']}」の最短が最長より長くなっています")
        low, high = low + n * lo, high + n * hi
    a = Answer()
    a.say(KAKUTEI, f"最短 {clock.show(low)}、最長 {clock.show(high)}(1つずつ順番に行うとき)")

    def terms(c):
        return " + ".join(f"{r['回数']}×{show(clock.read(r[c]))}" for r in rows)
    a.why.append(f"最短は {terms('最短')} = {show(low)}、最長は {terms('最長')} = {show(high)}。どちらも実際に起こりうる")
    a.data = {"最短": show(low), "最長": show(high), "単位": clock.unit}
    want = p.get("求める")
    spread = p.get("分布")
    if spread not in (None, "なし", "不明"):
        raise NotSupported("時間のばらつき方(分布)を使う計算は、この版にはありません")
    if want is None:
        return a
    m = re.fullmatch(rf"({NUM})%で(?:終わる|完了する)時間", want)
    if not m or not 0 < number(m.group(1)) <= 100:
        raise CannotRead(f"「求める」は「95%で終わる時間」の形で書いてください「{want}」")
    pct = m.group(1)
    if low == high or number(pct) == 100:
        why = "ばらつきがない" if low == high else "一番長くかかっても終わる時間が、必ず終わる時間"
        a.say(KAKUTEI, f"{pct}%で終わる時間は {clock.show(high)}({why})")
        a.data["確率の時間"] = show(high)
    else:
        a.say(KIMERARENAI, f"「{pct}%で終わる時間」は、この情報では計算できない")
        a.why.append(f"いつも最短なら {clock.show(low)}、いつも最長なら {clock.show(high)} が答えになる。"
                     "どちらも入力の条件に合うので、1つに決まらない(ばらつき方の情報が足りない)")
        a.why.append(f"{clock.show(high)} あれば必ず終わる。{pct}%以上でもあるが、「ちょうど{pct}%の時間」ではない")
        a.data["確率の時間"] = None
    return a


# ---------------------------------------------------------------- 5 観測

def through_points(pts):
    """全部の点を通る式の係数(低い次数から)。"""
    coef = [F(0)] * len(pts)
    for i, (xi, yi) in enumerate(pts):
        basis, scale = [F(1)], yi
        for j, (xj, _) in enumerate(pts):
            if i != j:
                basis = [(basis[k - 1] if k else 0) - xj * (basis[k] if k < len(basis) else 0)
                         for k in range(len(basis) + 1)]
                scale /= xi - xj
        for k, b in enumerate(basis):
            coef[k] += b * scale
    while len(coef) > 1 and coef[-1] == 0:
        coef.pop()
    return coef


def poly_text(coef):
    out = ""
    for k in range(len(coef) - 1, -1, -1):
        c = coef[k]
        if c == 0 and len(coef) > 1:
            continue
        var = "" if k == 0 else "t" if k == 1 else f"t^{k}"
        size = show(abs(c))
        size = "" if size == "1" and var else f"({size})" if "/" in size and var else size
        out += ("-" if c < 0 else "+" if out else "") + size + var
    return out or "0"


def solve_observe(p, _):
    check_keys(p, ["求める", "規則"])
    rows = table(p, {"時刻": ["t"], "値": ["観測値"]})
    pts = {}
    a = Answer()
    for r in rows:
        x, y = number(r["時刻"]), number(r["値"])
        if pts.setdefault(x, y) != y:
            a.say(NASHI, f"t={show(x)} の値が {show(pts[x])} と {show(y)} の2つあり、観測どうしが合わない")
            a.data = {"一意": None}
            return a
    if len(pts) > 30:
        raise NotSupported("観測が多すぎます(30個まで)")
    x = number(re.sub(r"^t\s*=\s*", "", p.need("求める")))
    rule = p.get("規則") or "なし"
    m = re.fullmatch(r"([0-9]{1,2})次式", rule)
    if rule != "なし" and not m:
        raise CannotRead(f"「規則」は「なし」か「1次式」のように書いてください「{rule}」")
    degree = int(m.group(1)) if m else None
    pts = sorted(pts.items())
    coef = through_points(pts)

    def rule1(t):
        return sum(c * t ** k for k, c in enumerate(coef))

    def rule2(t):
        extra = F(1)
        for xi, _ in pts:
            extra *= t - xi
        return rule1(t) + extra
    same(all(rule1(xi) == yi == rule2(xi) for xi, yi in pts), "規則が観測に合うか")
    first = poly_text(coef)
    if degree is not None and len(coef) - 1 > degree and len(pts) > degree:
        a.say(NASHI, f"観測の全部に合う {degree}次以下の式はない")
        a.why.append(f"全部の点を通る一番低い次数の式は {len(coef) - 1}次の {first}")
        a.data = {"一意": None}
        return a
    if x in dict(pts):
        a.say(KAKUTEI, f"t={show(x)} は観測済みで、値は {show(dict(pts)[x])}")
        a.data = {"一意": True, "値": show(dict(pts)[x])}
        return a
    if degree is not None and len(pts) > degree:
        a.say(KAKUTEI, f"規則が {degree}次以下の式なら、t={show(x)} の値は {show(rule1(x))}(規則は {first})")
        a.why.append(f"{degree}次以下の式は、違う時刻の観測が {degree + 1} 個あれば1つに決まる(観測は {len(pts)} 個)")
        a.data = {"一意": True, "値": show(rule1(x))}
        return a
    factors = "".join("t" if xi == 0 else f"(t{'-' if xi > 0 else '+'}{show(abs(xi))})" for xi, _ in pts)
    v1, v2 = rule1(x), rule2(x)
    same(v1 != v2, "2つの規則の値")
    second = factors if first == "0" else f"{first}+{factors}"
    a.say(KIMERARENAI, f"t={show(x)} の値は、この情報では1つに決まらない")
    a.say("", f"規則1: {first} → t={show(x)} で {show(v1)}")
    a.say("", f"規則2: {second} → t={show(x)} で {show(v2)}")
    a.why.append(f"どちらの規則も、観測した {len(pts)} 個の値に全部合う。それなのに t={show(x)} では違う値になる")
    a.checks.append("2つの規則に観測した時刻を全部入れて、値が合うことを確かめた")
    a.data = {"一意": False, "規則": [first, second], "値": [show(v1), show(v2)],
              "観測での値": [[show(rule1(xi)), show(rule2(xi))] for xi, _ in pts]}
    return a


# ---------------------------------------------------------------- 6 条件変更

def solve_change(p, others):
    base_name = p.need("もと")
    base = [q for q in others if q.name == base_name and q is not p]
    if len(base) != 1:
        raise CannotRead(f"もとの問題「{base_name}」が" + ("入力の中にありません" if not base else "2つ以上あります"))
    base = base[0]
    if base.errors:
        raise CannotRead(f"もとの問題「{base_name}」が読めません")
    kind = base.get("種類")
    if kind not in ("作業選択", "作業計画"):
        raise NotSupported("条件変更は、作業選択と作業計画だけで使えます")
    changes = [(k, v, no) for k, v, no in p.keys if k not in ("種類", "もと", "メモ")]
    if not changes and not p.header:
        raise CannotRead("変える条件が書いてありません")
    keys = [k for k, _, _ in changes]
    if len(set(keys)) < len(keys) or [k for k, _, _ in p.keys].count("もと") > 1:
        raise CannotRead("同じ条件が2回あります")
    new = Problem(p.name, [x for x in base.keys if x[0] not in keys] + changes, base.header, list(base.rows))
    if p.header:
        if p.header != base.header:
            raise CannotRead("変える表の列は、もとの表と同じにしてください")
        col = base.header.index("作業") if "作業" in base.header else 0
        for cells, no in p.rows:
            at = [i for i, (c, _) in enumerate(new.rows) if c[col] == cells[col]]
            if len(at) != 1:
                raise CannotRead(f"{no}行目: もとの表に「{cells[col]}」がありません")
            new.rows[at[0]] = (cells, no)
    before = SOLVERS[kind](base, others)
    a = SOLVERS[kind](new, others)
    if before.items[0][0] != KAKUTEI:
        a.say(before.items[0][0], f"もとの問題「{base_name}」の答えが確定していないので、比べられない")
        return a
    if kind == "作業選択":
        names, times, _, limit, clock, *_ = read_select(new)
        old = before.data["選んだ作業"][0]
        t = sum((times[names.index(x)] for x in old), F(0))
        fits = t <= limit
        a.say(KAKUTEI, f"もとの答え {'・'.join(old) or '(何も選ばない)'}({clock.show(t)})は、新しい制限 {clock.show(limit)} に"
              + ("入る" if fits else f"入らない({clock.show(t - limit)} こえる)"))
    else:
        names, times, pre, m, _ = read_plan(new)
        _, _, _, _, old_clock = read_plan(base)
        new_clock = read_plan(new)[4]
        ratio = F(old_clock.size, new_clock.size)
        start = {names.index(x): F(v[0]) * ratio for x, v in before.data["計画"].items()}
        bad = [] if find_loop(pre) else plan_errors(names, times, pre, m, start)
        fits = not bad and not find_loop(pre)
        a.say(KAKUTEI, "もとの計画は、新しい条件でも" + ("守れている" if fits else "守れない: " + ("、".join(dict.fromkeys(bad)) or "条件が輪になった")))
    a.data["もとの答えが入るか"] = fits
    return a


SOLVERS = {"計算": solve_calc, "作業選択": solve_select, "作業計画": solve_plan,
           "範囲": solve_range, "観測": solve_observe, "条件変更": solve_change}
