# -*- coding: utf-8 -*-
"""式の方程式。1次・2次の方程式、連立1次方程式、1次・2次の不等式を、分数とルートのまま正確に解く。

3次以上は、分数の答えを全部見つけて残りが2次以下になるときだけ解く。解いた答えは、必ず元の式に入れて確かめる。
"""
import re
from fractions import Fraction as F
from math import lcm

import kazu
from kihon import KAKUTEI, KIMERARENAI, NASHI, NUM, Answer, CannotRead, NotSupported, check_keys, no_table, same, show

SUPER = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹", "0123456789")
RELATIONS = {"<=": "≤", ">=": "≥", "≦": "≤", "≧": "≥", "≤": "≤", "≥": "≥", "<": "<", ">": ">", "=": "="}
MAX_VARS, MAX_POWER = 10, 20


# ---------------------------------------------------------------- 多項式(文字の式)
# {(("x", 2),): 3, (): -1} は 3x²-1。分数のまま持つ。

def p_add(a, b, sign=1):
    out = dict(a)
    for m, c in b.items():
        out[m] = out.get(m, 0) + sign * c
        if out[m] == 0:
            del out[m]
    return out


def p_mul(a, b):
    out = {}
    for m1, c1 in a.items():
        for m2, c2 in b.items():
            powers = dict(m1)
            for v, e in m2:
                powers[v] = powers.get(v, 0) + e
            m = tuple(sorted(powers.items()))
            out[m] = out.get(m, 0) + c1 * c2
            if out[m] == 0:
                del out[m]
    return out


def p_const(p):
    return set(p) <= {()}


def degree(p):
    return max((sum(e for _, e in m) for m in p), default=0)


def names_in(p):
    return {v for m in p for v, _ in m}


# ---------------------------------------------------------------- 読む

def tokens(text):
    text = re.sub("[⁰¹²³⁴⁵⁶⁷⁸⁹]+", lambda m: "^" + m.group().translate(SUPER), text)
    out, pos = [], 0
    while pos < len(text):
        if text[pos].isspace():
            pos += 1
            continue
        m = re.compile(NUM).match(text, pos)
        if m:
            out.append(("数", F(m.group().replace(",", ""))))
            pos = m.end()
            continue
        m = re.compile(r"<=|>=|[<>=≦≧≤≥]").match(text, pos)
        if m:
            out.append(("比べる", RELATIONS[m.group()]))
            pos = m.end()
            continue
        c = {"×": "*", "÷": "/", "・": "*"}.get(text[pos], text[pos])
        if re.fullmatch("[a-zA-Z]", c):
            out.append(("文字", c))
        elif c in "+-*/^()":
            out.append((c, c))
        else:
            raise CannotRead(f"式の中に読めない文字があります「{c}」")
        pos += 1
    return out


class Reader:
    """文字の式を読む。かけ算の記号は、「3x」「2(x+1)」「x(x+1)」のように文字かかっこの前だけ省略してよい。"""

    def __init__(self, toks):
        self.t, self.i = toks, 0

    def peek(self):
        return self.t[self.i][0] if self.i < len(self.t) else None

    def take(self):
        self.i += 1
        return self.t[self.i - 1]

    def expr(self):
        sign = 1
        if self.peek() in ("+", "-"):
            sign = -1 if self.take()[0] == "-" else 1
        value = self.term()
        value = value if sign > 0 else p_mul({(): F(-1)}, value)
        while self.peek() in ("+", "-"):
            op = self.take()[0]
            value = p_add(value, self.term(), 1 if op == "+" else -1)
        return value

    def term(self):
        value, divided = self.factor(), False
        while True:
            k = self.peek()
            if k in ("*", "/"):
                self.take()
                right = self.factor()
                if k == "*":
                    value = p_mul(value, right)
                else:
                    if not p_const(right):
                        raise NotSupported("文字で割る式は、この版では扱えません")
                    c = right.get((), 0)
                    if c == 0:
                        raise CannotRead("0で割っています")
                    value = p_mul(value, {(): 1 / F(c)})
                    divided = True
            elif k in ("文字", "("):
                if divided:
                    raise CannotRead("「1/2x」のような書き方は、1/(2x) か (1/2)x か決められません。かっこで書いてください")
                value = p_mul(value, self.factor())
            else:
                return value

    def factor(self):
        k = self.peek()
        if k == "数":
            c = self.take()[1]
            base = {(): c} if c != 0 else {}
        elif k == "文字":
            base = {((self.take()[1], 1),): F(1)}
        elif k == "(":
            self.take()
            base = self.expr()
            if self.peek() != ")":
                raise CannotRead("かっこの数が合いません")
            self.take()
        else:
            raise CannotRead("式の形が読めません(数か文字が来るはずの所に、ほかの物があります)")
        if self.peek() == "^":
            self.take()
            if self.peek() != "数":
                raise CannotRead("累乗の右側は、整数で書いてください")
            e = self.take()[1]
            if e.denominator != 1 or not 0 <= e <= MAX_POWER:
                raise NotSupported(f"累乗は、0から{MAX_POWER}までの整数だけ扱えます")
            if self.peek() == "^":
                raise CannotRead("「x^2^3」のような書き方は、どこからかけるか決められません。かっこで書いてください")
            out = {(): F(1)}
            for _ in range(int(e)):
                out = p_mul(out, base)
            if not base and e == 0:
                raise NotSupported("0の0乗は、決め方が分かれるので扱いません")
            base = out
        if self.peek() == "数":
            raise CannotRead("数の前に記号がありません")
        return base


def relation(text):
    """「左辺 = 右辺」を読み、(左辺-右辺, 比べ方) にする。"""
    toks = tokens(text)
    where = [i for i, (k, _) in enumerate(toks) if k == "比べる"]
    if len(where) != 1:
        raise CannotRead(f"「=」や「<」は、1つの式に1つだけ書いてください「{text}」")
    i = where[0]
    sides = []
    for part in (toks[:i], toks[i + 1:]):
        r = Reader(part)
        if not part:
            raise CannotRead(f"「{toks[i][1]}」の片側が空です「{text}」")
        sides.append(r.expr())
        if r.i != len(part):
            raise CannotRead(f"式の形が読めません「{text}」")
    return p_add(sides[0], sides[1], -1), toks[i][1], {v for k, v in toks if k == "文字"}


# ---------------------------------------------------------------- 1つの文字の方程式

def coefs(p, x):
    """多項式を、x の0乗・1乗・2乗…の係数の一覧にする。"""
    d = degree(p)
    out = [F(0)] * (d + 1)
    for m, c in p.items():
        out[sum(e for _, e in m)] = F(c)
    while len(out) > 1 and out[-1] == 0:
        out.pop()
    return out


def horner(cs, x):
    v = F(0)
    for c in reversed(cs):
        v = v * x + c
    return v


def horner_surd(cs, a, b, r):
    """a+b√r を入れた値を、(分数の部分, √r の係数) で返す。"""
    va, vb = F(0), F(0)
    for c in reversed(cs):
        va, vb = va * a + vb * b * r + c, va * b + vb * a
    return va, vb


def divisors(n):
    if n > kazu.MAX_FACTOR:
        raise NotSupported("係数が大きすぎて、分数の答えを探しきれません")
    ds = [1]
    for q in set(kazu.factor(n)) if n > 1 else []:
        e = kazu.factor(n).count(q)
        ds = [d * q ** i for d in ds for i in range(e + 1)]
    return ds


def roots(cs):
    """係数 cs(0乗から)の方程式の、実数の答えを全部出す。

    戻り値: (分数の答えの一覧(重なりも数える), ルートの答えの組 (中心, ずれ, ルートの中) か None, 答えが分数でない残りの2次式)
    """
    cs, found = list(cs), []
    while len(cs) > 1 and cs[0] == 0:              # x = 0 の答え
        found.append(F(0))
        cs = cs[1:]
    while len(cs) > 3:
        k = lcm(*(c.denominator for c in cs))
        ints = [int(c * k) for c in cs]
        hit = next((r for q in divisors(abs(ints[-1])) for p in divisors(abs(ints[0])) for r in (F(p, q), F(-p, q))
                    if horner(cs, r) == 0), None)
        if hit is None:
            raise NotSupported("3次以上で、分数の答えだけでは解ききれない方程式は、この版では扱えません"
                               + (f"(見つかった答え: {', '.join(show(r) for r in found)})" if found else ""))
        found.append(hit)
        out = [cs[-1]]                             # 組立除法で (x - hit) を外す
        for c in reversed(cs[1:-1]):
            out.append(c + out[-1] * hit)
        same(cs[0] + out[-1] * hit == 0, "組立除法の余り")
        cs = list(reversed(out))
    surd, rest = None, [F(1)]
    if len(cs) == 2:
        found.append(-cs[0] / cs[1])
    elif len(cs) == 3:
        c, b, a = cs
        d = b * b - 4 * a * c
        s = kazu.exact_sqrt(d) if d >= 0 else None
        if s is not None:
            found += [(-b - s) / (2 * a), (-b + s) / (2 * a)]
        else:
            rest = cs
            if d > 0:
                m = d.numerator * d.denominator                          # √d = √m / d.denominator
                out, inside = kazu.squarefree(m) if m <= kazu.MAX_FACTOR else (1, m)
                surd = (-b / (2 * a), abs(F(out, d.denominator) / (2 * a)), inside)
    return found, surd, rest


def surd_text(center, part, r, sign):
    """中心 ± ずれ×√r を「(3 - √17)/4」の形で書く。"""
    d = lcm(center.denominator, part.denominator)
    c, k = int(center * d), int(part * d)
    body = f"{'' if k == 1 else k}√{r}"
    text = (f"-{body}" if sign < 0 else body) if c == 0 else f"{c} {'+' if sign > 0 else '-'} {body}"
    return text if d == 1 else (f"({text})" if c != 0 else text) + f"/{d}"


def surd_box(center, part, r, sign):
    rpn = [center, part, F(r), "sqrt", "*", "+" if sign > 0 else "-"]
    _, box = kazu.enclose(rpn, kazu.SHOWN_PLACES)
    return box


def check_roots(cs, found, surd, rest):
    """見つけた答えを元の式に入れて0になるか。さらに、(x-答え) を全部かけ直すと元の式に戻るか(答えの漏れがない)。"""
    same(all(horner(cs, r) == 0 for r in found), "分数の答えを元の式に入れる")
    if surd:
        center, part, r = surd
        same(all(horner_surd(cs, center, sign * part, r) == (0, 0) for sign in (1, -1)), "ルートの答えを元の式に入れる")
    back = list(rest)
    for r in found:
        nb = [F(0)] * (len(back) + 1)
        for i, c in enumerate(back):
            nb[i + 1] += c
            nb[i] -= r * c
        back = nb
    same([cs[-1] / back[-1] * c for c in back] == cs, "かけ直すと元の式に戻る")


def one_variable(a, p, x, text):
    cs = coefs(p, x)
    if len(cs) == 1:
        if cs[0] == 0:
            a.say(KAKUTEI, f"{x} がどんな数でも成り立つ(式を整理すると 0 = 0)")
            a.data = {"答え": "全部"}
        else:
            a.say(NASHI, f"成り立つ {x} はない(式を整理すると 0 = {show(-cs[0])} になる)")
            a.data = {"答え": []}
        return a
    if len(cs) > MAX_POWER + 1:
        raise NotSupported(f"{MAX_POWER}次までです")
    found, surd, rest = roots(cs)
    check_roots(cs, found, surd, rest)
    distinct = sorted(set(found))
    texts = [show(r) for r in distinct]
    if surd:
        center, part, r = surd
        texts += [surd_text(center, part, r, -1), surd_text(center, part, r, 1)]
    if not texts:
        a.say(NASHI, f"ふつうの数(実数)で成り立つ {x} はない(2次式の判別式 b²-4ac がマイナス)")
        a.data = {"答え": []}
        return a
    a.say(KAKUTEI, f"{x} = " + "、".join(texts))
    twice = [show(r) for r in distinct if found.count(r) > 1]
    if twice:
        a.why.append(f"{'、'.join(twice)} は2回重なった答え(重解)")
    if surd:
        center, part, r = surd
        for sign in (-1, 1):
            box = surd_box(center, part, r, sign)
            if box:
                lo, hi = (kazu.decimal(v, kazu.SHOWN_PLACES, up) for v, up in zip(box, (False, True)))
                a.say(KAKUTEI, f"{surd_text(center, part, r, sign)} は {lo} 以上 {hi} 以下")
    a.why.append(f"{len(cs) - 1}次の方程式。" + ("2次の部分は、解の公式 x = (-b ± √(b²-4ac)) / 2a で解いた" if len(cs) > 2 else "移項して割った"))
    a.checks.append("出した答えを元の式に入れて、ちょうど0になることを確かめた" + ("。(x-答え) をかけ直すと元の式に戻るので、ほかの答えはない" if len(cs) > 3 else ""))
    a.data = {"答え": texts}
    return a


# ---------------------------------------------------------------- 連立1次方程式

def eliminate(rows, n):
    """掃き出し法。rows は [係数…, 右辺]。戻り値: (段の形にした行, 主になった列)"""
    rows = [list(r) for r in rows]
    pivots, at = [], 0
    for col in range(n):
        hit = next((i for i in range(at, len(rows)) if rows[i][col] != 0), None)
        if hit is None:
            continue
        rows[at], rows[hit] = rows[hit], rows[at]
        lead = rows[at][col]
        rows[at] = [v / lead for v in rows[at]]
        for i in range(len(rows)):
            if i != at and rows[i][col] != 0:
                f = rows[i][col]
                rows[i] = [v - f * w for v, w in zip(rows[i], rows[at])]
        pivots.append(col)
        at += 1
    return rows, pivots


def linear_system(a, ps, xs):
    n = len(xs)
    if n > MAX_VARS or len(ps) > MAX_VARS:
        raise NotSupported(f"文字と式は、{MAX_VARS}個までです")
    rows = []
    for p in ps:
        row = [F(0)] * n + [-F(p.get((), 0))]
        for m, c in p.items():
            if m:
                row[xs.index(m[0][0])] = F(c)
        rows.append(row)
    done, pivots = eliminate(rows, n)
    back, piv2 = eliminate([list(reversed(r[:n])) + [r[n]] for r in rows], n)     # 文字の順番を逆にして、もう一度
    same(len(pivots) == len(piv2), "2つの順番で、式の本数の数え方が一致")
    bad = next((r for r in done if all(v == 0 for v in r[:n]) and r[n] != 0), None)
    if bad is not None:
        a.say(NASHI, f"全部の式を満たす {'・'.join(xs)} はない(式を組み合わせると 0 = {show(bad[n])} になる)")
        a.data = {"答え": []}
        return a

    def solution(free_value):
        val = {x: F(free_value) for i, x in enumerate(xs) if i not in pivots}
        for r, col in zip(done, pivots):
            val[xs[col]] = r[n] - sum(r[j] * val[xs[j]] for j in range(n) if j != col and j not in pivots)
        same(all(sum((F(c) * val[m[0][0]] if m else F(c)) for m, c in p.items()) == 0 for p in ps), "答えを元の式に入れる")
        return val
    if len(pivots) == n:
        val = solution(0)
        a.say(KAKUTEI, "、".join(f"{x} = {show(val[x])}" for x in xs))
        a.why.append("掃き出し法(式を何倍かして足し引きし、文字を1つずつ消す)で解いた")
        a.checks.append("出した答えを全部の式に入れて、どれも成り立つことを確かめた。文字の順番を逆にして解き直しても、式の本数の数え方が一致")
        a.data = {"答え": {x: show(val[x]) for x in xs}}
        return a
    v0, v1 = solution(0), solution(1)
    a.say(KIMERARENAI, f"答えが無数にあり、1つに決まらない(式が実質 {len(pivots)} 本しかなく、文字が {n} 個ある)")
    for v in (v0, v1):
        a.say(None, "例: " + "、".join(f"{x} = {show(v[x])}" for x in xs))
    a.checks.append("違う2つの答えを、どちらも全部の式に入れて成り立つことを確かめた")
    a.data = {"答え": "無数"}
    return a


# ---------------------------------------------------------------- 不等式

FLIP = {"<": ">", ">": "<", "≤": "≥", "≥": "≤"}


def holds(v, rel):
    return {"<": v < 0, ">": v > 0, "≤": v <= 0, "≥": v >= 0}[rel]


def inequality(a, p, rel, x):
    cs = coefs(p, x)
    if len(cs) > 3:
        raise NotSupported("不等式は、2次までです")
    if len(cs) == 1:
        if holds(cs[0], rel):
            a.say(KAKUTEI, f"{x} がどんな数でも成り立つ")
        else:
            a.say(NASHI, f"成り立つ {x} はない")
        return a
    if len(cs) == 2:
        b, k = cs
        r, out_rel = -b / k, rel if k > 0 else FLIP[rel]
        a.say(KAKUTEI, f"{x} {out_rel} {show(r)}")
        same(holds(horner(cs, r + 1), rel) == (out_rel in "≥>") and holds(horner(cs, r - 1), rel) == (out_rel in "≤<")
             and holds(horner(cs, r), rel) == (out_rel in "≤≥"), "境目と両側で確かめる")
        a.why.append("移項して割った" + ("。マイナスの数で割ったので、向きを逆にした" if k < 0 else ""))
        a.checks.append(f"境目の {show(r)} と、その両側の数を入れて確かめた")
        a.data = {"答え": f"{x}{out_rel}{show(r)}"}
        return a
    c, b, k = cs
    found, surd, rest = roots(cs)
    check_roots(cs, found, surd, rest)
    pos = rel in (">", "≥")                       # 0より大きい側が欲しいか
    edge = rel in ("≤", "≥")
    want_outside = (k > 0) == pos
    if surd:
        center, part, r = surd
        lo_t, hi_t = surd_text(center, part, r, -1), surd_text(center, part, r, 1)
        lo_box, hi_box = surd_box(center, part, r, -1), surd_box(center, part, r, 1)
        lo_v, hi_v = lo_box[0], hi_box[1]
    elif found:
        lo_v, hi_v = min(found), max(found)
        lo_t, hi_t = show(lo_v), show(hi_v)
    if not found and not surd:                     # 判別式がマイナス: いつも同じ符号
        always = (k > 0) == pos
        a.say(KAKUTEI if always else NASHI, f"{x} がどんな数でも成り立つ" if always else f"成り立つ {x} はない")
        same(holds(horner(cs, F(0)), rel) == always, "0を入れて確かめる")
        a.why.append("2次式が0になる所がない(判別式がマイナス)ので、いつも同じ符号")
        return a
    lt, le = ("≤", "≤") if edge else ("<", "<")
    if found and lo_v == hi_v:                     # 重解
        r = lo_v
        if want_outside:
            text = f"{x} がどんな数でも成り立つ" if edge else f"{x} ≠ {show(r)} のすべての数"
        else:
            text = f"{x} = {show(r)}" if edge else None
        if text is None:
            a.say(NASHI, f"成り立つ {x} はない")
        else:
            a.say(KAKUTEI, text)
        same(holds(horner(cs, r), rel) == edge and holds(horner(cs, r + 1), rel) == want_outside, "境目と外側で確かめる")
        return a
    if want_outside:
        a.say(KAKUTEI, f"{x} {'≤' if edge else '<'} {lo_t} または {x} {'≥' if edge else '>'} {hi_t}")
    else:
        a.say(KAKUTEI, f"{lo_t} {lt} {x} {le} {hi_t}")
    if surd:
        mid = (lo_box[1] + hi_box[0]) / 2
        outside = [lo_box[0].__floor__() - 1, hi_box[1].__ceil__() + 1]
    else:
        mid = (lo_v + hi_v) / 2
        outside = [lo_v - 1, hi_v + 1]
        same(all(holds(horner(cs, v), rel) == edge for v in (lo_v, hi_v)), "境目で確かめる")
    same(holds(horner(cs, mid), rel) == (not want_outside) and all(holds(horner(cs, F(v)), rel) == want_outside for v in outside),
         "間と外側で確かめる")
    a.why.append("2次式が0になる2つの数を解の公式で出し、その間と外側で符号を調べた")
    a.checks.append("2つの数の間・外側の数と、境目を元の式に入れて確かめた")
    return a


# ---------------------------------------------------------------- まとめ

def solve_equation(p, _):
    check_keys(p, ["式"], repeat=["式"])
    no_table(p)
    texts = [v for k, v, _ in p.keys if k == "式"]
    if not texts:
        raise CannotRead("「式」が書いてありません")
    read = [relation(t) for t in texts]
    eqs = [(q, r) for q, r, _ in read]
    xs = sorted(set().union(*(v for _, _, v in read)))
    a = Answer()
    if not xs:
        raise CannotRead("文字(x など)が入っていません。計算なら「種類: 計算」で書いてください")
    if len(xs) > MAX_VARS:
        raise NotSupported(f"文字は{MAX_VARS}個までです")
    if any(r != "=" for _, r in eqs):
        if len(eqs) > 1 or len(xs) > 1:
            raise NotSupported("不等式は、文字1つ・式1本だけ扱えます")
        return inequality(a, eqs[0][0], eqs[0][1], xs[0])
    if len(xs) == 1 and len(eqs) == 1:
        return one_variable(a, eqs[0][0], xs[0], texts[0])
    if all(degree(q) <= 1 for q, _ in eqs):
        return linear_system(a, [q for q, _ in eqs], xs)
    raise NotSupported("文字が2つ以上ある2次以上の方程式や、文字1つで式が2本以上ある2次以上の方程式は、この版では扱えません")


SOLVERS = {"方程式": solve_equation}
