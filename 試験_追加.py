# -*- coding: utf-8 -*-
"""0.3.0 で足した物の試験。使い方: python 試験_追加.py [1種類あたりの問題数]

答え合わせには、式のコードを使わずに、この中で別に書いた計算(全部並べて数える・1日ずつ数える・Decimal など)を使う。
"""
import calendar
import math
import random
import re
import statistics
import sys
from datetime import date
from decimal import Decimal, getcontext
from fractions import Fraction as F
from itertools import combinations, product

import shiki

sys.stdout.reconfigure(encoding="utf-8")
N = int(sys.argv[1]) if len(sys.argv) > 1 else 200
R = random.Random(1205)
score, bad = {}, []
REFUSED = ({"読めない"}, {"未対応"})


def check(group, ok, detail=""):
    good, total = score.get(group, (0, 0))
    score[group] = (good + bool(ok), total + 1)
    if not ok:
        bad.append(f"{group}: {detail}"[:600])


def solve(text):
    return shiki.solve_text(text)


def one(text):
    return solve(text)[0]


def marks(r):
    return {m for m, _ in r["項目"] if m}


def core(r):
    return r["項目"], r["データ"]


# ------------------------------------------------ 別に書いた道具

def is_prime_mr(n):
    """ミラー・ラビン(この7個の数で、3.4×10^14 未満なら正しく決まる)。"""
    if n < 2:
        return False
    for p in (2, 3, 5, 7, 11, 13, 17):
        if n % p == 0:
            return n == p
    d, s = n - 1, 0
    while d % 2 == 0:
        d, s = d // 2, s + 1
    for a in (2, 3, 5, 7, 11, 13, 17):
        x = pow(a, d, n)
        if x in (1, n - 1):
            continue
        for _ in range(s - 1):
            x = x * x % n
            if x == n - 1:
                break
        else:
            return False
    return True


SIEVE_TOP = 200_000
sieve = bytearray([1]) * (SIEVE_TOP + 1)
sieve[0] = sieve[1] = 0
for i in range(2, int(SIEVE_TOP ** 0.5) + 1):
    if sieve[i]:
        sieve[i * i::i] = bytearray(len(sieve[i * i::i]))


def pi_gauss_legendre(digits):
    getcontext().prec = digits + 20
    a, b, t, p = Decimal(1), Decimal(1) / Decimal(2).sqrt(), Decimal(1) / 4, Decimal(1)
    for _ in range(int(math.log2(digits)) + 4):
        a, b, t, p = (a + b) / 2, (a * b).sqrt(), t - p * ((a - b) / 2) ** 2, 2 * p
    return (a + b) ** 2 / (4 * t)


PI100 = "3.1415926535897932384626433832795028841971693993751058209749445923078164062862089986280348253421170679"


def inside(box, x, slack=Decimal(0)):
    lo, hi = (Decimal(v) for v in box)
    return lo - slack <= x <= hi + slack


def days_by_counting(d):
    """0001年1月1日から数えた日数を、年と月を1つずつ足して出す。"""
    n = 0
    for y in range(1, d.year):
        n += 366 if (y % 4 == 0 and (y % 100 != 0 or y % 400 == 0)) else 365
    lengths = [31, 29 if (d.year % 4 == 0 and (d.year % 100 != 0 or d.year % 400 == 0)) else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
    return n + sum(lengths[:d.month - 1]) + d.day - 1


SAT_2000 = days_by_counting(date(2000, 1, 1))           # 2000年1月1日は土曜日


def weekday_by_counting(d):
    return "土日月火水木金"[(days_by_counting(d) - SAT_2000) % 7]


def jdate(d):
    return f"{d.year}年{d.month}月{d.day}日"


# ------------------------------------------------ 1 整数
for _ in range(N):
    a, b = R.randrange(0, 10 ** R.randint(1, 30)), R.randrange(1, 10 ** R.randint(1, 15))
    r = one(f"種類: 整数\n求める: 余り\n数: {a}、{b}")
    check("余り", r["データ"] == {"商": a // b, "余り": a % b}, str(r))
    r2 = one(f"{a}を{b}で割った余りは?")
    check("余り(文章)", core(r2) == core(r), str(r2))
    n = R.randrange(0, SIEVE_TOP)
    r = one(f"種類: 整数\n求める: 素数か\n数: {n}")
    check("素数か(ふるいと比べる)", r["データ"]["素数"] == bool(sieve[n]), f"{n} {r}")
    n = R.randrange(10 ** 6, 10 ** 12)
    if R.random() < 0.3:                                       # 素数どうしのかけ算(見分けにくい物)も混ぜる
        ps = [p for p in range(R.randrange(10 ** 5, 9 * 10 ** 5), 10 ** 6) if is_prime_mr(p)][:2]
        n = ps[0] * ps[-1] if len(ps) == 2 else n
    r = one(f"種類: 整数\n求める: 素数か\n数: {n}")
    check("素数か(ミラー・ラビンと比べる)", r["データ"]["素数"] == is_prime_mr(n), f"{n} {r}")
    r = one(f"種類: 整数\n求める: 素因数分解\n数: {max(n, 2)}")
    fs = r["データ"]["答え"]
    check("素因数分解", math.prod(fs) == max(n, 2) and all(is_prime_mr(q) for q in fs) and fs == sorted(fs), f"{n} {r}")
    m = R.randrange(1, 100_000)
    r = one(f"種類: 整数\n求める: 約数\n数: {m}")
    check("約数(全部割ってみる)", r["データ"]["答え"] == [d for d in range(1, m + 1) if m % d == 0], f"{m} {r}")
    xs = [R.randrange(1, 10 ** R.randint(1, 12)) for _ in range(R.randint(2, 5))]
    g = one(f"種類: 整数\n求める: 最大公約数\n数: {'、'.join(map(str, xs))}")
    lc = one(f"種類: 整数\n求める: 最小公倍数\n数: {'、'.join(map(str, xs))}")
    check("最大公約数・最小公倍数", g["データ"]["答え"] == math.gcd(*xs) and lc["データ"]["答え"] == math.lcm(*xs), f"{xs}")
    check("最大公約数(文章)", core(one(f"{'と'.join(map(str, xs))}の最大公約数は?")) == core(g), str(xs))

# ------------------------------------------------ 2 ルートと円周率
pi_ref = pi_gauss_legendre(1050)
r = one("種類: 計算\n式: π\nけた: 1000")
check("円周率1000けた(ガウス=ルジャンドル法と比べる)", inside(r["データ"]["答え"][0], pi_ref), str(r)[:300])
check("円周率100けた(知られている値と比べる)", r["データ"]["答え"][0][0][:102] == PI100[:102], str(r)[:300])
getcontext().prec = 120
for _ in range(N):
    n, places = R.randrange(2, 10 ** 6), R.randint(3, 40)
    r = one(f"種類: 計算\n式: √{n}\nけた: {places}")
    ans = r["データ"]["答え"][0]
    exact = math.isqrt(n) ** 2 == n
    if exact:
        check("ルート(ちょうど割り切れる)", ans == str(math.isqrt(n)), f"{n} {r}")
    else:
        lo, hi = (Decimal(v) for v in ans)
        check("ルート(Decimal と比べる)", lo <= Decimal(n).sqrt() <= hi and hi - lo <= Decimal(2) / 10 ** places
              and len(ans[0].partition(".")[2]) == places, f"√{n} {places} {ans}")


def random_expr(depth):
    """ルート・円周率・分数が入った式と、Decimal で計算した値。"""
    if depth == 0 or R.random() < 0.3:
        c = R.random()
        if c < 0.25:
            return "π", pi_ref
        v = R.randint(1, 30)
        if c < 0.5:
            return f"√{v}", Decimal(v).sqrt()
        return str(v), Decimal(v)
    op = R.choice("+-×÷^")
    a, av = random_expr(depth - 1)
    if op == "^":
        e = R.randint(-3, 3)
        if av == 0 and e <= 0:
            e = 1
        if abs(av) < Decimal(10) ** -30 and e <= 0:            # ちょうど0かもしれない数の0乗・マイナス乗
            NEAR_ZERO.append(a)
        return f"({a})^{e}" if e >= 0 else f"({a})^({e})", av ** e
    b, bv = random_expr(depth - 1)
    if op == "÷" and bv == 0:
        op = "+"
    if op == "÷" and abs(bv) < Decimal(10) ** -30:              # ちょうど0かもしれない数で割る
        NEAR_ZERO.append(b)
    val = {"+": av + bv, "-": av - bv, "×": av * bv, "÷": av / bv if op == "÷" else 0}[op]
    return f"({a}){op}({b})", val


NEAR_ZERO = []
for _ in range(N):
    NEAR_ZERO.clear()
    text, val = random_expr(3)
    r = one(f"種類: 計算\n式: {text}")
    ans = r["データ"].get("答え", [None])[0]
    if isinstance(ans, list):
        check("ルートと円周率の式(Decimal と比べる)", inside(ans, val, Decimal(10) ** -40), f"{text} = {val} {ans}")
    elif isinstance(ans, str):
        check("ルートと円周率の式(分数になる)", abs(Decimal(F(ans).numerator) / Decimal(F(ans).denominator) - val) < Decimal(10) ** -40, f"{text} {ans} {val}")
    elif NEAR_ZERO:                                        # 0に近い数で割った: 決めきれない(未証明)か、ちょうど0と分かった(答えなし・未対応)
        check("ルートと円周率の式(0に近い数で割る)", marks(r) in ({"未証明"}, {"答えなし"}, {"未対応"}), f"{text} {NEAR_ZERO} {r['項目']}")
    else:
        check("ルートと円周率の式(決めきれない時だけ未証明)", marks(r) == {"未証明"} and abs(val) < Decimal(10) ** -30, f"{text} {val} {r['項目']}")


def signed_expr(depth):
    """マイナスの数も入る式(はさみ方の端を確かめる用)。"""
    if depth == 0 or R.random() < 0.3:
        c, v, sign = R.random(), R.randint(1, 30), R.choice([1, -1])
        text, val = ("π", pi_ref) if c < 0.3 else (f"√{v}", Decimal(v).sqrt()) if c < 0.7 else (str(v), Decimal(v))
        return (f"(-{text})", -val) if sign < 0 else (text, val)
    op = R.choice("+-×÷")
    (a, av), (b, bv) = signed_expr(depth - 1), signed_expr(depth - 1)
    if op == "÷" and bv == 0:
        op = "×"
    return f"({a}){op}({b})", {"+": av + bv, "-": av - bv, "×": av * bv, "÷": av / bv if op == "÷" else 0}[op]


for _ in range(N):                                         # 粗い細かさでも、本当の値がはさんだ幅の中にあるか
    text, val = signed_expr(3)
    rpn = shiki.toku.to_rpn(text.replace("×", "*").replace("÷", "/"))
    ok, seen = True, []
    for k in (1, 2, 3, 5, 8, 13):
        try:
            _, lo, hi = shiki.kazu.evaluate(rpn, k)
        except (shiki.kazu.NeedMore, ZeroDivisionError):
            continue
        scale = Decimal(2) ** k
        seen.append((k, lo, hi))
        ok &= lo <= hi and Decimal(lo) / scale <= val <= Decimal(hi) / scale
    check("はさむ計算(粗い細かさでも本当の値が中にある)", ok, f"{text} = {val} {seen}")

for n in range(2, 300):                                    # √12 = 2√3 の形
    r = one(f"種類: 計算\n式: √{n}")
    shown = [t for m, t in r["項目"] if t.startswith(f"√{n} = ") and "√" in t[len(f'√{n} = '):]]
    if shown:
        k, inner = re.fullmatch(rf"√{n} = ([0-9]+)√([0-9]+)", shown[0]).groups()
        ok = int(k) ** 2 * int(inner) == n and all(int(inner) % (q * q) for q in range(2, int(inner)))
    else:
        ok = math.isqrt(n) ** 2 == n or all(n % (q * q) for q in range(2, n))
    check("ルートの中を小さくした形", ok, str(r["項目"]))


def rational_sqrt(q):
    """q が分数の2乗なら、その正の平方根。違えば None。"""
    a, b = math.isqrt(q.numerator), math.isqrt(q.denominator)
    return F(a, b) if a * a == q.numerator and b * b == q.denominator else None


for _ in range(N):                                         # ルートのかけ算・わり算: 係数の積と、ルートの中の積を別に計算して比べる
    terms = [(R.choice([c for c in range(-5, 6) if c]), R.randint(1, 50)) for _ in range(R.randint(2, 4))]
    ops = [R.choice("×÷") for _ in terms[1:]]
    coef, under = F(terms[0][0]), F(terms[0][1])
    text = f"({terms[0][0]}√{terms[0][1]})"
    for (c, n), op in zip(terms[1:], ops):
        coef, under = (coef * c, under * n) if op == "×" else (coef / c, under / n)
        text += f"{op}({c}√{n})"
    r = one(f"種類: 計算\n式: {text}")                       # 本当の値は coef×√under
    root = rational_sqrt(under)
    ans = r["データ"].get("答え", [None])[0]
    if root is not None:
        check("ルートのかけ算・わり算(分数になる)", ans == shiki.toku.show(coef * root).replace(" ", "") or F(ans) == coef * root,
              f"{text} {r['項目']}")
        continue
    form = [t for m, t in r["項目"] if t.startswith("ちょうどの形では ")]
    m = re.fullmatch(r".* = (-?)([0-9]*)√([0-9]+)(?:/([0-9]+))?", form[0]) if form else None
    ok = bool(m) and isinstance(ans, list)
    if ok:
        k = F(int(m[2] or 1), int(m[4] or 1)) * (-1 if m[1] else 1)
        ok = k * k * int(m[3]) == coef * coef * under and (k > 0) == (coef > 0) \
            and all(int(m[3]) % (q * q) for q in range(2, math.isqrt(int(m[3])) + 1))
        real = Decimal(coef.numerator) / Decimal(coef.denominator) * (Decimal(under.numerator) / Decimal(under.denominator)).sqrt()
        ok = ok and inside(ans, real)
    check("ルートのかけ算・わり算(ちょうどの形と、はさむ範囲)", ok, f"{text} {r['項目']}")
for text, want in (("√2×√8", "4"), ("√12÷√3", "2"), ("(√2)^2", "2"), ("√2×√8-4", "0"), ("√0×√2", "0"), ("(√3)^4", "9"), ("√(1/2)×√2", "1")):
    r = one(f"種類: 計算\n式: {text}")
    check("ルートのかけ算・わり算(決まった例)", r["データ"].get("答え") == [want] and marks(r) == {"確定"}, f"{text} {r['項目']}")
for text, want in (("1÷(√2-√2)", {"答えなし"}), ("1÷(√2×√8-4)", {"答えなし"}), ("(√2×√8-4)^(-1)", {"答えなし"}), ("(√2-√2)^0", {"未対応"})):
    r = one(f"種類: 計算\n式: {text}")
    check("ルートのまま計算して、ちょうど0と分かる", marks(r) == want, f"{text} {r['項目']}")

# ------------------------------------------------ 3 方程式


def frac(lo=-9, hi=9, den=1):
    return F(R.randint(lo, hi), R.randint(1, den))


def term(c, x=""):
    c = F(c)
    t = str(c.numerator) if c.denominator == 1 else f"({c.numerator}/{c.denominator})"
    return t + x


def poly_text(cs):
    """係数(0乗から)を「3x^2+(1/2)x-4」のような文字にする。"""
    parts = []
    for i in reversed(range(len(cs))):
        if cs[i] == 0:
            continue
        x = "" if i == 0 else "x" if i == 1 else f"x^{i}"
        c = cs[i]
        body = term(abs(c), x) if not (abs(c) == 1 and x) else x
        parts.append(("-" if c < 0 else "+") + body)
    s = "".join(parts) or "0"
    return s[1:] if s.startswith("+") else s


def from_roots(rs, lead):
    cs = [F(lead)]
    for r in rs:
        new = [F(0)] * (len(cs) + 1)
        for i, c in enumerate(cs):
            new[i + 1] += c
            new[i] -= r * c
        cs = new
    return cs


for _ in range(N):
    a, b, c = frac(den=3), frac(den=3), frac(den=3)
    if a == 0:
        a = F(2)
    r = one(f"種類: 方程式\n式: {poly_text([b, a])}={term(c) if c >= 0 else '-' + term(-c)}")
    check("1次方程式", r["データ"].get("答え") == [kshow := shiki.toku.show((c - b) / a)], f"{a}x+{b}={c} {r['項目']} {kshow}")
    rs = [frac(-6, 6, 2) for _ in range(R.randint(2, 4))]
    lead = R.choice([1, 2, -3, F(1, 2)])
    r = one(f"種類: 方程式\n式: {poly_text(from_roots(rs, lead))}=0")
    want = [shiki.toku.show(x) for x in sorted(set(rs))]
    check("答えから作った2〜4次の方程式", r["データ"].get("答え") == want, f"{rs} {poly_text(from_roots(rs, lead))} {r['項目']}")
    qa, qb, qc = R.choice([1, 2, -1, 3]), R.randint(-9, 9), R.randint(-9, 9)
    r = one(f"種類: 方程式\n式: {poly_text([F(qc), F(qb), F(qa)])}=0")
    d = qb * qb - 4 * qa * qc
    if d < 0:
        ok = marks(r) == {"答えなし"}
    else:
        roots = sorted({(-qb - math.sqrt(d)) / (2 * qa), (-qb + math.sqrt(d)) / (2 * qa)})
        boxes = [tuple(map(float, re.search(r"は (-?[0-9.]+) 以上 (-?[0-9.]+) 以下", t).groups())) for m, t in r["項目"] if "以上" in t]
        texts = r["データ"].get("答え", [])
        if math.isqrt(d) ** 2 == d:
            ok = sorted(float(F(t)) for t in texts) == sorted(F(-qb + s * math.isqrt(d), 2 * qa) for s in {-1, 1}) or len(texts) == len(roots) and \
                all(abs(float(F(t)) - x) < 1e-12 for t, x in zip(sorted(texts, key=lambda t: float(F(t))), roots))
        else:
            ok = len(boxes) == 2 and all(lo - 1e-9 <= x <= hi + 1e-9 for (lo, hi), x in zip(sorted(boxes), roots))
    check("ばらばらの係数の2次方程式(小数で解いた値と比べる)", ok, f"{qa}x^2+{qb}x+{qc} {r['項目']}")
    n = R.randint(2, 4)
    sol = [frac(-9, 9, 2) for _ in range(n)]
    names = "xyzw"[:n]
    rows, cos = [], [[0] * n]
    while any(all(c[i] == 0 for c in cos) for i in range(n)):     # どの文字も、どこかの式に出てくるようにする
        cos = [[R.randint(-5, 5) for _ in range(n)] for _ in range(n)]
    for co in cos:
        left = "".join(("-" if k < 0 else "+") + (f"{abs(k)}" if abs(k) != 1 else "") + v for k, v in zip(co, names) if k) or "0"
        rhs = sum(k * x for k, x in zip(co, sol))
        rows.append(left.lstrip("+") + "=" + ("-" if rhs < 0 else "") + term(abs(rhs)))
    r = one("種類: 方程式\n" + "".join(f"式: {row}\n" for row in rows))
    if marks(r) == {"確定"}:
        ok = r["データ"]["答え"] == {v: shiki.toku.show(x) for v, x in zip(names, sol)}
    else:                                          # 式が足りないとき。答えから作ったので「答えなし」にはならない
        ok = marks(r) == {"決められない"}
    check("連立1次方程式(答えから作った)", ok, f"{rows} {sol} {r['項目']}")

checks_eq = [("x+y=1\n式: 2x+2y=3", {"答えなし"}), ("x+y=1\n式: 2x+2y=2", {"決められない"}), ("x^3-2=0", {"未対応"}), ("xy=1", {"未対応"}),
             ("1/2x=3", {"読めない"}), ("x=1=2", {"読めない"}), ("2x=2x", {"確定"}), ("2x=2x+1", {"答えなし"}), ("x^2+1=0", {"答えなし"}),
             ("x^2-4x+4>0", {"確定"}), ("x^2+1<0", {"答えなし"}), ("x^2+1>0", {"確定"}), ("x^2^3=1", {"読めない"}), ("x/(x+1)=2", {"未対応"})]
for body, want in checks_eq:
    r = one(f"種類: 方程式\n式: {body}")
    check("方程式の決まった答え", marks(r) == want, f"{body} {r['項目']}")
for _ in range(N):                                         # 1次と2次の不等式: 境目の両側の数で確かめる
    rs = sorted(frac(-6, 6, 2) for _ in range(2))
    lead, rel = R.choice([1, -1, 2]), R.choice(["<", ">", "<=", ">="])
    cs = from_roots(rs, lead)
    r = one(f"種類: 方程式\n式: {poly_text(cs)}{rel}0")
    text = r["項目"][0][1]

    def holds(x):
        v = sum(c * x ** i for i, c in enumerate(cs))
        return {"<": v < 0, ">": v > 0, "<=": v <= 0, ">=": v >= 0}[rel]

    def claim(x):
        t = text.replace(" ", "")
        if t == "xがどんな数でも成り立つ":
            return True
        if t.startswith("成り立つ"):
            return False
        m = re.fullmatch(r"x≠(.+)のすべての数", t)
        if m:
            return x != F(m[1])
        m = re.fullmatch(r"x=(.+)", t)
        if m:
            return x == F(m[1])
        alts = t.split("または")
        ok = False
        for part in alts:
            m = re.fullmatch(r"(.+?)(<|≤)x(<|≤)(.+)", part)
            if m:
                lo, hi = F(m[1]), F(m[4])
                ok |= (lo < x if m[2] == "<" else lo <= x) and (x < hi if m[3] == "<" else x <= hi)
                continue
            m = re.fullmatch(r"x(<|>|≤|≥)(.+)", part)
            v = F(m[2])
            ok |= {"<": x < v, ">": x > v, "≤": x <= v, "≥": x >= v}[m[1]]
        return ok
    points = sorted({rs[0] - 1, rs[0], (rs[0] + rs[1]) / 2, rs[1], rs[1] + 1, rs[0] - F(1, 3), rs[1] + F(1, 7)})
    try:
        ok = all(claim(x) == holds(x) for x in points)
    except (AttributeError, ValueError, TypeError) as e:
        ok = False
    check("不等式(境目の両側で確かめる)", ok, f"{poly_text(cs)}{rel}0 → {text}")
for _ in range(N):                                         # 1次の不等式(xの前がマイナスのときも)
    k = R.choice([n for n in range(-9, 10) if n])
    b = R.randint(-20, 20)
    rel = R.choice(["<", ">", "<=", ">="])
    r = one(f"種類: 方程式\n式: {k}x{b:+d}{rel}0")
    m = re.fullmatch(r"x(<|>|≤|≥)(.+)", r["データ"].get("答え", ""))
    edge = F(-b, k)

    def truth(x):
        v = k * x + b
        return {"<": v < 0, ">": v > 0, "<=": v <= 0, ">=": v >= 0}[rel]
    ok = bool(m)
    if ok:
        v = F(m[2])
        for x in (edge - 1, edge - F(1, 7), edge, edge + F(1, 7), edge + 1):
            ok &= {"<": x < v, ">": x > v, "≤": x <= v, "≥": x >= v}[m[1]] == truth(x)
    check("1次の不等式(マイナスで割ると向きが変わる)", ok, f"{k}x{b:+d}{rel}0 → {r['項目']}")

# ------------------------------------------------ 4 確率
for _ in range(N):
    n = R.randint(1, 4)
    k = R.randint(n - 1, 6 * n + 1)
    how = R.choice(["", "以上", "以下", "未満", "より大きい"])
    rolls = list(product(range(1, 7), repeat=n))
    test = {"": lambda s: s == k, "以上": lambda s: s >= k, "以下": lambda s: s <= k, "未満": lambda s: s < k, "より大きい": lambda s: s > k}[how]
    want = F(sum(test(sum(x)) for x in rolls), len(rolls))
    r = one(f"種類: 確率\nサイコロ: {n}個\n求める: 合計が{k}{how}")
    check("サイコロの合計(全部並べる)", F(r["データ"]["確率"]) == want, f"{n} {k}{how} {r['項目']}")
    r2 = one(f"サイコロを{n}個振って、合計が{k}{how}になる確率は?")
    check("サイコロの合計(文章)", core(r2) == core(r), str(r2["項目"]) + str(r2["読み取り"]))
    v = R.randint(1, 6)
    for goal, f in ((f"{v}が少なくとも1個", lambda x: x.count(v) >= 1), (f"{v}が1個も出ない", lambda x: v not in x), ("全部同じ目", lambda x: len(set(x)) == 1),
                    ("全部違う目", lambda x: len(set(x)) == n), (f"{v}がちょうど1個", lambda x: x.count(v) == 1)):
        r = one(f"種類: 確率\nサイコロ: {n}個\n求める: {goal}")
        check("サイコロのいろいろ(全部並べる)", F(r["データ"]["確率"]) == F(sum(map(f, rolls)), len(rolls)), f"{n} {goal} {r['項目']}")
    n, k = R.randint(1, 12), R.randint(0, 12)
    how = R.choice(["", "以上", "以下"])
    flips = list(product((0, 1), repeat=n))
    test = {"": lambda s: s == k, "以上": lambda s: s >= k, "以下": lambda s: s <= k}[how]
    r = one(f"種類: 確率\nコイン: {n}回\n求める: 表が{k}回{how}")
    check("コイン(全部並べる)", F(r["データ"]["確率"]) == F(sum(test(sum(x)) for x in flips), len(flips)), f"{n} {k}{how} {r['項目']}")
    words = f"表がちょうど{k}回出る" if not how else f"表が{k}回{how}出る"
    check("コイン(文章)", one(f"コインを{n}回投げて、{words}確率は?")["データ"] == r["データ"], f"{n} {words}")
    r = one(f"コインを{n}回投げて、少なくとも1回表が出る確率は?")
    check("コインの少なくとも1回(全部並べる)", F(r["データ"]["確率"]) == F(sum(sum(x) >= 1 for x in flips), len(flips)), f"{n} {r['項目']}")
    total, draw = R.randint(2, 9), R.randint(1, 3)
    win = R.randint(0, total)
    draw = min(draw, total)
    tickets = [1] * win + [0] * (total - win)
    for back in (False, True):
        rolls = list(product(tickets, repeat=draw)) if back else list(combinations(tickets, draw))
        r = one(f"種類: 確率\nくじ: {total}本\n当たり: {win}本\n引く: {draw}本\n引き方: {'戻す' if back else '戻さない'}\n求める: 少なくとも1本当たる")
        check("くじ(全部並べる)", F(r["データ"]["戻す" if back else "戻さない"]) == F(sum(sum(x) >= 1 for x in rolls), len(rolls)), f"{total} {win} {draw} {back} {r['項目']}")
    r = one(f"{total}本中{win}本が当たりのくじを{draw}本引く。少なくとも1本当たる確率は?")
    check("くじ(文章・戻すか書いてないので両方)", len(r["項目"]) == 2 and set(r["データ"]) == {"戻す", "戻さない"}, str(r["項目"]))

# ------------------------------------------------ 5 集計
for _ in range(N):
    xs = [F(R.randint(-50, 100), R.choice([1, 1, 2, 4])) for _ in range(R.randint(1, 15))]
    text = "、".join(shiki.toku.show(x) for x in xs)
    r = one(f"種類: 集計\n値: {text}")
    d = r["データ"]
    ok = (F(d["合計"]) == sum(xs) and F(d["平均"]) == statistics.mean(xs) and F(d["中央値"]) == statistics.median(xs)
          and F(d["分散"]) == statistics.pvariance(xs) and F(d["最大"]) == max(xs) and F(d["最小"]) == min(xs))
    check("集計(statistics と比べる)", ok, f"{xs} {d}")
    if len(xs) > 1:
        sd = [t for m, t in r["項目"] if t.startswith("標本の標準偏差")][0]
        m = re.search(r"は (-?[0-9.]+) 以上 (-?[0-9.]+) 以下", sd)
        real = Decimal(statistics.variance(xs).numerator) / Decimal(statistics.variance(xs).denominator)
        check("標本の標準偏差(Decimal と比べる)", (m and Decimal(m[1]) <= real.sqrt() <= Decimal(m[2])) or (not m and "=" in sd), sd)
    if len(xs) > 1 and all(x.denominator == 1 and x >= 0 for x in xs):
        check("集計(文章)", one(f"{'、'.join(str(x) for x in xs)}の平均は?")["項目"] == [m for m in r["項目"] if m[1].startswith("平均は")], text)

# ------------------------------------------------ 6 日付
for _ in range(N):
    d1 = date.fromordinal(R.randint(date(1, 1, 1).toordinal(), date(9999, 12, 31).toordinal()))
    r = one(f"{jdate(d1)}は何曜日?")
    check("曜日(2000年1月1日の土曜から数える)", r["データ"].get("答え") == weekday_by_counting(d1), f"{d1} {r['項目']}")
    d2 = date.fromordinal(R.randint(d1.toordinal(), min(d1.toordinal() + 40000, date(9999, 12, 31).toordinal())))
    r = one(f"{jdate(d1)}から{jdate(d2)}までは何日?")
    check("日数(1年ずつ数える)", r["データ"].get("答え") == days_by_counting(d2) - days_by_counting(d1), f"{d1} {d2} {r['項目']}")
    k = R.randint(0, 3000)
    if d1.toordinal() + k <= date(9999, 12, 31).toordinal():
        r = one(f"{jdate(d1)}の{k}日後は?")
        want = date.fromordinal(d1.toordinal() + k)
        check("何日後", r["データ"].get("答え") == want.isoformat() and days_by_counting(want) - days_by_counting(d1) == k, f"{d1} {k} {r['項目']}")
    y = R.randint(1, 9999)
    r = one(f"{y}年はうるう年ですか?")
    check("うるう年(calendar と比べる)", r["データ"].get("答え") == calendar.isleap(y), f"{y} {r['項目']}")
for text in ("2025年2月29日は何曜日?", "2025年13月1日は何曜日?", "12月25日は何曜日?", "今日から100日後は?", "2025年1月1日から2024年1月1日までは何日?"):
    check("ない日付や、年のない日付を断る", marks(one(text)) in REFUSED, text)

# ------------------------------------------------ 7 単位と速さ
LEN_M = {"mm": F(1, 1000), "cm": F(1, 100), "m": F(1), "km": F(1000), "インチ": F(254, 10000), "フィート": F(3048, 10000), "マイル": F(1609344, 1000)}
WEIGHT_G = {"mg": F(1, 1000), "g": F(1), "kg": F(1000), "t": F(1000000), "ポンド": F(45359237, 100000)}
TIME_S = {"秒": F(1), "分": F(60), "時間": F(3600), "日": F(86400), "週": F(604800)}
for _ in range(N):
    table = R.choice([LEN_M, WEIGHT_G, TIME_S])
    a, b = R.sample(list(table), 2)
    x = F(R.randint(1, 5000), R.choice([1, 10, 100]))
    xt = shiki.toku.show(x)
    r = one(f"{xt}{a}は何{b}?")
    check("単位(別の表で計算)", r["データ"].get("答え") == shiki.toku.show(x * table[a] / table[b]), f"{xt}{a}→{b} {r['項目']}")
    v, t = R.randint(1, 120), R.randint(1, 300)
    r = one(f"時速{v}kmで{t}分走ると、何km進む?")
    check("速さ→道のり", r["データ"].get("道のり_m") == shiki.toku.show(F(v * 1000, 3600) * t * 60), f"{v} {t} {r['項目']}")
    dist = R.randint(1, 50000)
    r = one(f"{dist}mを分速{v}mで歩くと、何分かかる?")
    check("道のり→時間", r["データ"].get("時間_秒") == shiki.toku.show(F(dist, v) * 60), f"{dist} {v} {r['項目']}")
    r = one(f"{dist}mを{t}分で走ると、速さは?")             # 速さの答えの文: 時速・分速・秒速の3つとも
    m = re.fullmatch(r"速さは 時速(.+?)km\(分速(.+?)m、秒速(.+)m\)", r["項目"][0][1] if r["項目"] else "")
    per_s = F(dist, t * 60)
    ok = bool(m) and [F(g.split("(")[0]) for g in m.groups()] == [per_s * 3600 / 1000, per_s * 60, per_s]
    check("道のりと時間→速さ(時速・分速・秒速の文)", ok, f"{dist} {t} {r['項目']}")
for text, want in (("種類: 計算\n式: 3²+2³", ["17"]), ("種類: 計算\n式: 10⁻²", None), ("種類: 計算\n式: 2¹⁰", ["1024"]),
                   ("種類: 計算\n式: (1+1)²", ["4"]), ("種類: 計算\n式: 3²²", ["31381059609"])):
    r = one(text)
    check("小さい数字の累乗(見出しの書き方)", r["データ"].get("答え") == want if want else marks(r) in REFUSED, f"{text} {r['項目']}")
for text, key, want in (("3²は?", "答え", ["9"]), ("2³+1は?", "答え", ["9"]), ("10²×3は?", "答え", ["300"]),
                        ("x²-4x+4=0を解いて", "答え", ["2"]), ("x²=9を解いて", "答え", ["-3", "3"])):
    r = one(text)
    check("小さい数字の累乗(文章の書き方)", r["データ"].get(key) == want, f"{text} {r['項目']}")
check("違う種類の単位は断る", marks(one("3kgは何m?")) in REFUSED)
check("キロだけは断る", marks(one("3キロは何m?")) in REFUSED)
for text in ("2時間75分は何分?", "1m150cmは何cm?", "3kg1500gは何g?", "時速60kmで1時間60分走ると、何km進む?", "1分60秒は何秒?",
             "掃除は50分で40点。買い物は1時間810分で60点。散歩は40分で30点。2時間以内で得点が一番高い組み合わせを教えて"):
    check("下の単位が1つ上の単位以上なら断る(1時間90分など)", marks(one(text)) == {"読めない"}, text)
for text in ("2時間59分は何分?", "1m99cmは何cm?", "1分59秒は何秒?"):
    check("下の単位が1つ上より小さければ読む", marks(one(text)) == {"確定"}, text)
for text in ("=除は50分で40点。買い物は1時間10分で60点。2時間以内で得点が一番高い組み合わせを教えて",
             "A+Bは100人中12人が買った。Cは100人中25人が買った。買う割合に差があるか調べて"):
    check("名前に式の記号が入っていたら断る", marks(one(text)) == {"読めない"}, text)

# ------------------------------------------------ 8 2つの割合を比べる・予測の答え合わせ


def fisher_by_list(n1, k1, n2, k2):
    t, people = k1 + k2, n1 + n2
    probs = {}
    for x in range(0, min(n1, t) + 1):
        if t - x <= n2:
            probs[x] = F(math.comb(n1, x) * math.comb(n2, t - x), math.comb(people, t))
    return sum(p for p in probs.values() if p <= probs[k1])


check("紅茶の例(知られている値 34/70)", F(one("種類: 比べる検定\n| 組 | 回数 | 当たり |\n| A | 4 | 3 |\n| B | 4 | 1 |")["データ"]["p"]) == F(34, 70))
for _ in range(N):
    n1, n2 = R.randint(1, 60), R.randint(1, 60)
    k1, k2 = R.randint(0, n1), R.randint(0, n2)
    r = one(f"種類: 比べる検定\n| 組 | 回数 | 当たり |\n| A | {n1} | {k1} |\n| B | {n2} | {k2} |")
    check("比べる検定(別に数える)", F(r["データ"]["p"]) == fisher_by_list(n1, k1, n2, k2) and r["データ"]["棄てる"] == (fisher_by_list(n1, k1, n2, k2) <= F(1, 20)), f"{n1} {k1} {n2} {k2}")
    if k1 and k2:
        r2 = one(f"Aは{n1}人中{k1}人が買った。Bは{n2}人中{k2}人が買った。買う割合に差があるか調べて。")
        check("比べる検定(文章)", core(r2) == core(r), str(r2["読み取り"]) + str(r2["項目"]))
    n, target = R.randint(1, 80), R.choice([F(9, 10), F(4, 5), F(1, 2)])
    rows = [(R.randint(0, 5), R.randint(5, 10), R.randint(-2, 12)) for _ in range(n)]
    hits = sum(lo <= v <= hi for lo, hi, v in rows)
    r = one(f"種類: 答え合わせ\n見込み: {shiki.toku.show(target * 100)}%\n| 下 | 上 | 本当の値 |\n" + "".join(f"| {a} | {b} | {c} |\n" for a, b, c in rows))
    pm = [math.comb(n, j) * target ** j * (1 - target) ** (n - j) for j in range(n + 1)]
    check("予測の答え合わせ(別に計算)", r["データ"]["入った"] == hits and F(r["データ"]["p"]) == sum(x for x in pm if x <= pm[hits]), f"{n} {hits}")

# ------------------------------------------------ 9 条件つきの作業選択(全部並べて比べる)
for _ in range(N):
    n = R.randint(2, 8)
    names = [f"作業{chr(65 + i)}" for i in range(n)]
    t = [R.randint(5, 60) for _ in range(n)]
    s = [R.randint(1, 50) for _ in range(n)]
    limit = R.randint(30, 200)
    rules = []
    for _ in range(R.randint(1, 3)):
        kind = R.choice(["一緒に選べない", "必ず選ぶ", "選ばない", "選ぶなら", "個数"])
        i, j = R.sample(range(n), 2)
        rules.append((kind, (i, j) if kind in ("一緒に選べない", "選ぶなら") else R.randint(1, n) if kind == "個数" else (i,)))
    if sum(k == "個数" for k, _ in rules) > 1:
        rules = [x for x in rules if x[0] != "個数"]

    def fine(mask):
        for kind, v in rules:
            on = [mask >> i & 1 for i in range(n)]
            if (kind == "一緒に選べない" and on[v[0]] and on[v[1]]) or (kind == "必ず選ぶ" and not on[v[0]]) or (kind == "選ばない" and on[v[0]]) \
                    or (kind == "選ぶなら" and on[v[0]] and not on[v[1]]) or (kind == "個数" and sum(on) > v):
                return False
        return sum(t[i] for i in range(n) if mask >> i & 1) <= limit
    ok_sets = [(-sum(s[i] for i in range(n) if m >> i & 1), sum(t[i] for i in range(n) if m >> i & 1), m) for m in range(1 << n) if fine(m)]
    keys = "".join(f"{k}: {v if k == '個数' else '、'.join(names[i] for i in v)}\n" for k, v in rules)
    form = f"種類: 作業選択\n制限時間: {limit}分\n{keys}| 作業 | 所要時間 | 得点 |\n" + "".join(f"| {a} | {b}分 | {c} |\n" for a, b, c in zip(names, t, s))
    r = one(form)
    if not ok_sets:
        ok = marks(r) == {"答えなし"}
    else:
        best = min(ok_sets)[:2]
        ties = [m for a, b, m in ok_sets if (a, b) == best]
        ok = marks(r) == {"確定"} and r["データ"]["合計得点"] == str(-best[0]) and r["データ"]["合計時間"] == str(best[1]) and r["データ"]["通り"] == len(ties)
    check("条件つきの作業選択(全部並べる)", ok, f"{rules} {r['項目']}")
for text in ("掃除は50分で40点。買い物は60分で60点。散歩は40分で30点。掃除と買い物と散歩は一緒に選べない。2時間以内で得点が一番高い組み合わせを教えて。",
             "掃除は50分で40点。買い物は60分で60点。料理は必ず選ぶ。2時間以内で得点が一番高い組み合わせを教えて。",
             "掃除は50分で40点。買い物は60分で60点。掃除か買い物は必ず選ぶ。2時間以内で得点が一番高い組み合わせを教えて。"):
    check("条件の名前が読めなければ断る", marks(one(text)) in REFUSED, text)

# ------------------------------------------------ 10 文章で聞く計算(図形・割合・税)
for _ in range(N):
    a, b = R.randint(1, 50), R.randint(1, 50)
    shapes = [(f"底辺{a}cm、高さ{b}cmの三角形の面積は?", F(a * b, 2)), (f"縦{a}m、横{b}mの長方形の面積は?", F(a * b)),
              (f"1辺{a}cmの正方形の面積は?", F(a * a)), (f"上底{a}cm、下底{b}cm、高さ{a}cmの台形の面積は?", F((a + b) * a, 2))]
    for text, want in shapes:
        check("図形の面積(文章)", one(text)["データ"].get("答え") == [str(want.numerator) if want.denominator == 1 else f"{want.numerator}/{want.denominator}"], text)
    r = one(f"半径{a}cmの円の面積は?")
    check("円の面積(Decimal と比べる)", inside(r["データ"]["答え"][0], pi_ref * a * a), f"{a} {r['データ']}")
    hyp = one(f"直角をはさむ2辺が{a}cmと{b}cmの直角三角形の斜辺の長さは?")["データ"]["答え"][0]
    real = Decimal(a * a + b * b).sqrt()
    check("三平方の定理(Decimal と比べる)", inside(hyp, real) if isinstance(hyp, list) else Decimal(hyp) == real, f"{a} {b} {hyp}")
    price, rate = R.randint(1, 100000), R.choice([8, 10])
    r = one(f"{price}円の税込み価格は、消費税{rate}%のときいくら?")
    check("税込み(文章)", F(r["データ"]["答え"][0]) == F(price * (100 + rate), 100), str(r["項目"]))
    r = one(f"税込み{price}円の税抜き価格は、消費税{rate}%のときいくら?")
    check("税抜き(文章)", F(r["データ"]["答え"][0]) == F(price * 100, 100 + rate), str(r["項目"]))
    p2 = R.randint(1, price)
    r = one(f"{price}円が{p2}円になったら何%引き?")
    check("何%引き(文章)", F(r["データ"]["答え"][0]) == F((price - p2) * 100, price), str(r["項目"]))

# ------------------------------------------------ 11 新しい種類でも、知らない文が入ったら断る
NEW = ["100を7で割った余りは", "97は素数ですか", "3x+5=20を解いて", "サイコロを2個振って、合計が7になる確率は", "70、80、90の平均は", "2025年1月1日は何曜日",
       "2時間45分は何分", "時速60kmで2時間走ると、何km進む", "半径3cmの円の面積は", "2400円は3000円の何%"]
EXTRA = ["ただし、Aは使えない", "だいたいでいい", "例外がある", "値は3倍にして考える", "最後の値は間違い", "サイコロはいかさま", "今日の気温で考える", "少し多めに見る", "ほかの条件は後で言う"]
for s in NEW:
    check("新しい種類の文が読める", marks(one(s)) not in REFUSED, s)
    for x in EXTRA:
        for text in (f"{x}。{s}", f"{s}。{x}"):
            check("新しい種類に知らない文が入ったら断る", marks(one(text)) in REFUSED, text)
    for other in NEW:
        if other != s:
            check("新しい種類どうしが混じったら断る", marks(one(f"{s}。{other}")) in REFUSED, f"{s}。{other}")
for text in ("Aは100人中12人が買った。Bは100人中25人が買わなかった。差があるか調べて。", "70点、80、90の平均は?", "70点、80円、90点の平均は?",
             "サイコロを振って、合計が7になる確率は?", "コインを10回投げて、表が3回出た確率は?", "10本のくじから2本引く。少なくとも1本当たる確率は?",
             "x^2-2=0の解は?。1+1は?", "円周率を小数第5000位まで教えて", "2025年1月1日は何曜日?。2025年1月2日は何曜日?", "3x+5=20のとき、yは?"):
    check("新しい種類で、足りない・おかしい文を断る", marks(one(text)) in REFUSED, f"{text} → {one(text)['項目']}")
check("同じ入力なら同じ答え", all(core(one(s)) == core(one(s)) for s in NEW * 3))

for group, (good, total) in score.items():
    print(f"{'合格' if good == total else '不合格'} {good}/{total}  {group}")
print("合計", sum(g for g, _ in score.values()), "/", sum(t for _, t in score.values()))
for b in bad[:10]:
    print("×", b)
sys.exit(bool(bad))
