# -*- coding: utf-8 -*-
"""式の数の道具。整数(余り・素数・約数など)、ルートと円周率、集計。

ルートや円周率は分数で書けないので、本当の値を必ずはさむ2つの数(「以上」「以下」)で答える。
はさむ数は整数だけで計算し、丸めるときはいつも外側へ丸める(小数の誤差が入らない)。
"""
import re
from collections import Counter
from fractions import Fraction as F
from functools import lru_cache
from math import gcd as math_gcd, isqrt, prod

from kihon import (KAKUTEI, KIMERARENAI, MISHOUMEI, NASHI, Answer, CannotRead, NotSupported, about, check_keys, no_table,
                   number, same, show)

MAX_FACTOR = 10 ** 12          # 素数・約数・素因数分解で調べる数の上限
MAX_BITS = 70_000              # 途中の数の大きさ(およそ2万けた)
MAX_PLACES = 1000              # ルートや円周率で出せる小数のけた
TOP_BITS = 1 << 16             # はさむ計算の細かさの上限(2進法で65536けた)
SHOWN_PLACES = 12              # 書いてなければ、小数第12位まではさむ


# ---------------------------------------------------------------- 整数

def factor(n):
    """n(2以上)を素数のかけ算に分ける。2、3、そのあとは 6の倍数±1 で順に割ってみる。"""
    out = []
    for d in (2, 3):
        while n % d == 0:
            out.append(d)
            n //= d
    d = 5
    while d * d <= n:
        for e in (d, d + 2):
            while n % e == 0:
                out.append(e)
                n //= e
        d += 6
    if n > 1:
        out.append(n)
    return out


def euclid(a, b):
    while b:
        a, b = b, a % b
    return a


def int_list(p):
    out = []
    for x in [x for x in re.split(r"、\s*|\s+", p.need("数")) if x]:
        v = number(x)
        if v.denominator != 1:
            raise CannotRead(f"整数ではありません「{x}」")
        out.append(int(v))
    return out


def power_text(fs):
    return "×".join(f"{q}^{e}" if e > 1 else str(q) for q, e in sorted(Counter(fs).items()))


def squarefree(n):
    """n = a²×b(b は同じ素数を2つ含まない)の a と b。"""
    a, b = 1, 1
    for q, e in Counter(factor(n)).items():
        a *= q ** (e // 2)
        b *= q ** (e % 2)
    return a, b


INT_GOALS = ("余り", "商と余り", "素数か", "素因数分解", "約数", "最大公約数", "最小公倍数")


def solve_int(p, _):
    check_keys(p, ["求める", "数"])
    no_table(p)
    what = p.need("求める")
    if what not in INT_GOALS:
        raise CannotRead(f"「求める」は {'・'.join(INT_GOALS)} のどれかにしてください「{what}」")
    xs = int_list(p)
    count = {"余り": 2, "商と余り": 2, "素数か": 1, "素因数分解": 1, "約数": 1}.get(what)
    if count and len(xs) != count:
        raise CannotRead(f"{what}は、数を{count}つ書いてください(書いてあるのは{len(xs)}つ)")
    if not count and len(xs) < 2:
        raise CannotRead(f"{what}は、数を2つ以上書いてください")
    if any(x.bit_length() > MAX_BITS for x in xs):
        raise NotSupported("数が大きすぎます(およそ2万けたまで)")
    a = Answer()
    if count == 2:
        x, y = xs
        if y == 0:
            a.say(NASHI, f"{x}÷0 は、0で割るので答えがない")
            return a
        if x < 0 or y < 0:
            raise NotSupported("マイナスの数の余りは、決め方が分かれるので扱いません")
        q, r = x // y, x % y
        same(q * y + r == x and 0 <= r < y, "余りの確かめ")
        a.say(KAKUTEI, f"{x}÷{y} = {q} 余り {r}" if what == "商と余り" else f"{x}を{y}で割った余りは {r}(商は {q})")
        a.checks.append(f"{y}×{q}+{r} = {x} で、余り {r} は {y} より小さい")
        a.data = {"商": q, "余り": r}
        return a
    if what in ("最大公約数", "最小公倍数"):
        if min(xs) < 1:
            raise CannotRead(f"{what}は、1以上の整数で書いてください")
        g = xs[0]
        for x in xs[1:]:
            g = euclid(g, x)
        listed = "、".join(map(str, xs))
        if what == "最大公約数":
            same(all(x % g == 0 for x in xs) and math_gcd(*(x // g for x in xs)) == 1, "最大公約数の確かめ")
            a.say(KAKUTEI, f"{listed} の最大公約数は {g}")
            a.checks.append(f"どの数も {g} で割り切れ、割った後の数({'、'.join(str(x // g) for x in xs)})には1より大きい共通の約数がない")
            a.data = {"答え": g}
            return a
        m = xs[0]
        for x in xs[1:]:
            m = m // euclid(m, x) * x
            if m.bit_length() > MAX_BITS:
                raise NotSupported("答えが大きすぎます(およそ2万けたまで)")
        same(all(m % x == 0 for x in xs) and math_gcd(*(m // x for x in xs)) == 1, "最小公倍数の確かめ")
        a.say(KAKUTEI, f"{listed} の最小公倍数は {m}")
        a.checks.append(f"{m} はどの数でも割り切れ、割った後の数には1より大きい共通の約数がない(だから、もっと小さい公倍数はない)")
        a.data = {"答え": m}
        return a
    n = xs[0]
    if n > MAX_FACTOR:
        raise NotSupported("1兆より大きい数の素数・約数・素因数分解は、この版では調べません")
    if what == "素数か":
        if n < 2:
            a.say(KAKUTEI, f"{n} は素数ではない(素数は2以上の整数)")
            a.data = {"素数": False}
            return a
        fs = factor(n)
        if len(fs) == 1:
            same(all(pow(b, n - 1, n) == 1 for b in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37) if b % n), "素数の確かめ")
            a.say(KAKUTEI, f"{n} は素数")
            a.why.append(f"2から {isqrt(n)}(√{n} 以下の一番大きい整数)までの数で割り切れない")
            a.checks.append("素数なら必ず成り立つ性質(フェルマーの小定理)を、12個の数で確かめた")
        else:
            same(n % fs[0] == 0 and 1 < fs[0] < n, "割り切れる数の確かめ")
            a.say(KAKUTEI, f"{n} は素数ではない。{fs[0]} で割り切れる({n} = {fs[0]}×{n // fs[0]})")
        a.data = {"素数": len(fs) == 1}
        return a
    if what == "素因数分解":
        if n < 2:
            raise CannotRead("素因数分解は、2以上の整数で書いてください")
        fs = factor(n)
        same(prod(fs) == n and all(all(q % d for d in range(2, isqrt(q) + 1)) for q in set(fs)), "素因数分解の確かめ")
        a.say(KAKUTEI, f"{n} = {power_text(fs)}")
        a.checks.append("かけ直すと元の数になり、どの数も素数であることを、割ってみて確かめた")
        a.data = {"答え": sorted(fs)}
        return a
    if n < 1:
        raise CannotRead("約数は、1以上の整数で書いてください")
    divisors = [1]
    for q, e in Counter(factor(n) if n > 1 else []).items():
        divisors = [d * q ** i for d in divisors for i in range(e + 1)]
    divisors.sort()
    small = [d for d in range(1, isqrt(n) + 1) if n % d == 0]
    same(divisors == sorted(set(small + [n // d for d in small])), "約数の確かめ")
    shown = "、".join(map(str, divisors)) if len(divisors) <= 120 else \
        "、".join(map(str, divisors[:40])) + " … " + "、".join(map(str, divisors[-40:]))
    a.say(KAKUTEI, f"{n} の約数は {len(divisors)} 個: {shown}")
    a.checks.append(f"素数のかけ算から作った約数と、1から {isqrt(n)} まで順に割ってみた約数が一致")
    a.data = {"答え": divisors}
    return a


# ---------------------------------------------------------------- ルートと円周率

class NeedMore(Exception):
    """今の細かさでは、はさみきれない(0をまたいでいる)。"""


class NoReal(Exception):
    """マイナスの数のルートが入るので、ふつうの数(実数)の答えがない。"""


@lru_cache(maxsize=32)
def pi_scaled(k):
    """円周率×2^k をはさむ2つの整数。π = 16×arctan(1/5) - 4×arctan(1/239)(マチンの公式)で計算する。

    arctan(1/x) の項を切り捨てると、1項あたりの誤差は1未満。残りの項の合計は、最初に捨てた項(1未満)より小さい。
    """
    g = k + 24
    one = 1 << g

    def atan_inv(x):
        total, n, power = 0, 0, x
        while True:
            t = one // (power * (2 * n + 1))
            if not t:
                return total, n
            total += -t if n % 2 else t
            n, power = n + 1, power * x * x
    a, na = atan_inv(5)
    b, nb = atan_inv(239)
    mid, err = 16 * a - 4 * b, 16 * (na + 1) + 4 * (nb + 1)
    return (mid - err) >> 24, -((-(mid + err)) >> 24)


def exact_sqrt(q):
    if q < 0:
        return None
    a, b = isqrt(q.numerator), isqrt(q.denominator)
    return F(a, b) if a * a == q.numerator and b * b == q.denominator else None


def grid(q, k):
    s = q * (1 << k)
    return s.__floor__(), s.__ceil__()


def up_shift(x, s):
    return -((-x) >> s)


def power(ea, la, ha, eb, k):
    if eb is None or eb.denominator != 1:
        raise NotSupported("ルートや円周率が入る式では、累乗の右側は整数だけ扱えます")
    e = int(eb)
    if ea is not None:
        if ea == 0 and e == 0:
            raise NotSupported("0の0乗は、決め方が分かれるので扱いません")
        if ea not in (0, 1, -1) and max(ea.numerator.bit_length(), ea.denominator.bit_length()) * abs(e) > MAX_BITS:
            raise NotSupported("数が大きすぎます(およそ2万けたまで)")
        r = ea ** e
        return (r, *grid(r, k))
    if e == 0:
        if la <= 0 <= ha:
            raise NeedMore
        return (F(1), *grid(F(1), k))
    n = abs(e)
    if max(la.bit_length(), ha.bit_length()) * n > MAX_BITS + k * n:
        raise NotSupported("数が大きすぎます(およそ2万けたまで)")
    lo_c, hi_c = la ** n, ha ** n
    if n % 2 == 0:
        lo, hi = (lo_c, hi_c) if la >= 0 else (hi_c, lo_c) if ha <= 0 else (0, max(lo_c, hi_c))
    else:
        lo, hi = lo_c, hi_c
    s = k * (n - 1)
    lo, hi = lo >> s, up_shift(hi, s)
    if e < 0:
        if lo <= 0 <= hi:
            raise NeedMore
        c = [F(1 << (2 * k), y) for y in (lo, hi)]
        lo, hi = min(c).__floor__(), max(c).__ceil__()
    return (None, lo, hi)


def evaluate(rpn, k):
    """rpn を細かさ 2^-k ではさむ。戻り値: (分数で書けるならその値, 下, 上)。下と上は 2^k 倍した整数。"""
    st = []
    for tok in rpn:
        if isinstance(tok, F):
            st.append((tok, *grid(tok, k)))
        elif tok == "pi":
            st.append((None, *pi_scaled(k)))
        elif tok == "neg":
            e, lo, hi = st.pop()
            st.append((None if e is None else -e, -hi, -lo))
        elif tok == "sqrt":
            e, lo, hi = st.pop()
            if e is not None:
                if e < 0:
                    raise NoReal
                r = exact_sqrt(e)
                if r is not None:
                    st.append((r, *grid(r, k)))
                    continue
            if hi < 0:
                raise NoReal
            if lo < 0:
                raise NeedMore
            st.append((None, isqrt(lo << k), isqrt(hi << k) + 1))
        else:
            (eb, lb, hb), (ea, la, ha) = st.pop(), st.pop()
            if tok == "^":
                st.append(power(ea, la, ha, eb, k))
            elif ea is not None and eb is not None or tok == "*" and 0 in (ea, eb):
                r = {"+": lambda: ea + eb, "-": lambda: ea - eb, "*": lambda: F(0) if 0 in (ea, eb) else ea * eb,
                     "/": lambda: ea / eb}[tok]()
                st.append((r, *grid(r, k)))
            elif tok == "+":
                st.append((None, la + lb, ha + hb))
            elif tok == "-":
                st.append((None, la - hb, ha - lb))
            elif tok == "*":
                c = (la * lb, la * hb, ha * lb, ha * hb)
                st.append((None, min(c) >> k, up_shift(max(c), k)))
            else:
                if eb == 0:
                    raise ZeroDivisionError
                if lb <= 0 <= hb:
                    raise NeedMore
                c = [F(x << k, y) for x in (la, ha) for y in (lb, hb)]
                st.append((None, min(c).__floor__(), max(c).__ceil__()))
        if max(abs(st[-1][1]), abs(st[-1][2])).bit_length() > MAX_BITS + k:
            raise NotSupported("数が大きすぎます(およそ2万けたまで)")
    return st[0]


def enclose(rpn, places):
    """本当の値をはさむ。戻り値: (分数で書けるならその値, (下, 上))。はさみきれなければ (None, None)。"""
    need = F(1, 4 * 10 ** places)
    k = max(64, int(places * 3.33) + 40)
    while k <= TOP_BITS:
        try:
            e, lo, hi = evaluate(rpn, k)
            if e is not None:
                return e, None
            lo, hi = F(lo, 1 << k), F(hi, 1 << k)
            if hi - lo <= need:
                _, lo2, hi2 = evaluate(rpn, 2 * k)              # 細かくして計算し直しても、はさむ範囲が重なるか
                same(max(lo, F(lo2, 1 << 2 * k)) <= min(hi, F(hi2, 1 << 2 * k)), "はさむ範囲の確かめ")
                return None, (lo, hi)
        except NeedMore:
            pass
        k *= 2
    return None, None


def surd_mul(x, y):
    """(r1√s1)×(r2√s2)。s1・s2 は同じ素数を2つ含まないので、√(s1×s2) = g√((s1/g)×(s2/g))(g は最大公約数)。"""
    (r1, s1), (r2, s2) = x, y
    g = math_gcd(s1, s2)
    r = r1 * r2 * g
    return (r, 1) if r == 0 else (r, (s1 // g) * (s2 // g))


def surd_form(rpn):
    """ルートが入る式を「r√s」(r は分数、s は同じ素数を2つ含まない整数。s=1 なら分数)のまま、ちょうど計算する。

    書けないとき(円周率・違うルートの足し算・ルートの中にルートなど)は None。はさむ計算とは別の計算なので、
    答えは必ず、はさむ計算の範囲に入ることを確かめてから使う。
    """
    st = []
    for tok in rpn:
        if isinstance(tok, F):
            st.append((tok, 1))
            continue
        if tok == "pi":
            st.append(None)
            continue
        if tok in ("neg", "sqrt"):
            x = st.pop()
            if x is None:
                st.append(None)
            elif tok == "neg":
                st.append((-x[0], x[1]))
            elif x[1] != 1 or x[0] < 0 or x[0].numerator * x[0].denominator > MAX_FACTOR:
                st.append(None)
            else:                                      # √(a/b) = √(a×b)/b
                n = x[0].numerator * x[0].denominator
                out, inside = squarefree(n) if n >= 2 else (n, 1)
                st.append((F(out, x[0].denominator), inside))
            continue
        y, x = st.pop(), st.pop()
        if x is None or y is None:
            st.append(None)
            continue
        if tok in "+-":
            r2 = y[0] if tok == "+" else -y[0]
            if r2 == 0:
                res = x
            elif x[0] == 0:
                res = (r2, y[1])
            elif x[1] == y[1]:
                r = x[0] + r2
                res = (r, 1) if r == 0 else (r, x[1])
            else:
                res = None
        elif tok == "*":
            res = surd_mul(x, y)
        elif tok == "/":
            if y[0] == 0:                              # ルートのまま計算して、ちょうど0になった数で割る
                raise ZeroDivisionError
            res = surd_mul(x, (1 / (y[0] * y[1]), y[1]))                               # 1/(r√s) = √s/(r×s)
        else:                                          # ^: 右側は整数だけ
            r2, s2 = y
            if s2 != 1 or r2.denominator != 1:
                res = None
            elif x[0] == 0 and r2 == 0:
                raise NotSupported("0の0乗は、決め方が分かれるので扱いません")
            elif x[0] == 0 and r2 < 0:
                raise ZeroDivisionError
            else:
                (r, s), n = x, int(r2)
                if n < 0 and r != 0:
                    r, n = 1 / (r * s), -n
                big = max(r.numerator.bit_length(), r.denominator.bit_length(), s.bit_length()) * n
                res = None if big > MAX_BITS else (r ** n * s ** (n // 2), s if n % 2 else 1)
                if res and res[0] == 0:
                    res = (F(0), 1)
        if res and max(res[0].numerator.bit_length(), res[0].denominator.bit_length()) > MAX_BITS:
            res = None
        st.append(res)
    return st[0]


def surd_text(r, s):
    """r√s を「3√2/4」の形の文字にする。"""
    if s == 1:
        return show(r)
    head = {1: "", -1: "-"}.get(r.numerator, str(r.numerator))
    return f"{head}√{s}" + (f"/{r.denominator}" if r.denominator != 1 else "")


def surd_at_least(r, s, q):
    """r√s ≥ q か(2乗して整数・分数だけで比べる)。"""
    if r >= 0:
        return q <= 0 or r * r * s >= q * q
    return q < 0 and r * r * s <= q * q


def decimal(x, places, up):
    n = (x * 10 ** places).__ceil__() if up else (x * 10 ** places).__floor__()
    digits = str(abs(n)).rjust(places + 1, "0")
    return ("-" if n < 0 else "") + (digits[:-places] + "." + digits[-places:] if places else digits)


def say_real(a, text, rpn, places):
    """ルートや円周率が入る式を解く。分数で書ける答えならその値を、書けなければ None を返す(言うことは a に入れる)。"""
    try:
        form = surd_form(rpn)                          # √2×√8 = 4 のように、ルートのまま計算すると分数になるか
        e, box = enclose(rpn, places)
    except NoReal:
        a.say(NASHI, f"{text} は、マイナスの数のルートが入るので、ふつうの数(実数)の答えがない")
        return None, None
    except ZeroDivisionError:
        a.say(NASHI, f"{text} は、0で割る所があるので答えがない")
        return None, None
    if e is not None:
        same(form is None or form == (e, 1), "ルートのまま計算した答えと、はさむ計算の答えが同じか")
        return e, None
    if form is not None and form[1] == 1:
        if box is None:                                # 0 に近すぎて、はさむ計算では決めきれなかった
            try:
                _, lo, hi = evaluate(rpn, 512)
            except NeedMore:
                form = None
            else:
                same(F(lo, 1 << 512) <= form[0] <= F(hi, 1 << 512), "ルートのまま計算した答えが、はさむ範囲に入るか")
        else:
            same(box[0] <= form[0] <= box[1], "ルートのまま計算した答えが、はさむ範囲に入るか")
        if form is not None:
            a.why.append(f"{text} は、ルートを「a√b」の形のまま、分数だけで計算した。答えがはさむ計算の範囲に入ることも確かめた")
            return form[0], None
    if box is None:
        a.say(MISHOUMEI, f"{text} は、途中に0にとても近いか、ちょうど0の数があり、細かく計算しても決めきれなかった")
        return None, None
    lo, hi = box
    low, high = decimal(lo, places, False), decimal(hi, places, True)
    a.say(KAKUTEI, f"{text} は {low} 以上 {high} 以下")
    near = about(lo), about(hi)
    if places == SHOWN_PLACES and near[0] == near[1] and near[0]:
        a.say(KAKUTEI, f"小数第10位までにすると 約 {near[0]}")
    if form is not None and len(rpn) > 2:              # ちょうどの形も出す(√12 のような1つだけのルートは、計算の側で出す)
        r, s = form                                    # s は 2 以上なので r√s は分数にならず、上の端とは等しくならない
        same(surd_at_least(r, s, lo) and not surd_at_least(r, s, hi), "ルートのまま計算した答えが、はさむ範囲に入るか")
        a.say(KAKUTEI, f"ちょうどの形では {text} = {surd_text(r, s)}")
    return None, (low, high)


# ---------------------------------------------------------------- 集計

STAT_GOALS = ("全部", "個数", "合計", "平均", "中央値", "最大", "最小", "範囲", "最頻値", "分散", "標準偏差")


def solve_stat(p, _):
    check_keys(p, ["値", "求める"])
    no_table(p)
    xs = [number(x) for x in re.split(r"、\s*|\s+", p.need("値")) if x]
    what = p.get("求める") or "全部"
    if what not in STAT_GOALS:
        raise CannotRead(f"「求める」は {'・'.join(STAT_GOALS)} のどれかにしてください「{what}」")
    if not xs:
        raise CannotRead("値が書いてありません")
    if len(xs) > 100_000:
        raise NotSupported("値は10万個までです")
    n = len(xs)
    total = sum(xs, F(0))
    mean = total / n
    same(sum((x - mean for x in xs), F(0)) == 0, "平均の確かめ")
    s = sorted(xs)
    median = s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2
    same(sum(x < median for x in xs) * 2 <= n and sum(x > median for x in xs) * 2 <= n, "中央値の確かめ")
    pop_var = sum(((x - mean) ** 2 for x in xs), F(0)) / n
    same(pop_var == sum((x * x for x in xs), F(0)) / n - mean * mean, "分散の確かめ")
    counts = Counter(xs)
    top = max(counts.values())
    a = Answer()

    def num(x):
        t = show(x)
        return f"{t}(小数では約 {about(x)})" if "/" in t and about(x) else t

    def tell(key, text):
        if what in ("全部", key):
            a.say(KAKUTEI, text)
    tell("個数", f"個数は {n}")
    tell("合計", f"合計は {num(total)}")
    tell("平均", f"平均は {num(mean)}")
    tell("中央値", f"中央値(真ん中の値)は {num(median)}" + ("" if n % 2 else f"(真ん中の2つ {show(s[n // 2 - 1])} と {show(s[n // 2])} の平均)"))
    tell("最大", f"最大は {show(s[-1])}")
    tell("最小", f"最小は {show(s[0])}")
    tell("範囲", f"範囲(最大-最小)は {show(s[-1] - s[0])}")
    if top == 1 and n > 1:
        tell("最頻値", "どの値も1回ずつなので、最頻値(一番多く出た値)はない")
    else:
        tell("最頻値", f"最頻値(一番多く出た値)は {'、'.join(show(x) for x in sorted(x for x, c in counts.items() if c == top))}({top}回)")
    if what in ("全部", "分散", "標準偏差"):
        variants = [("全体の", pop_var, n)] + ([("標本の", pop_var * n / (n - 1), n - 1)] if n > 1 else [])
        for label, var, div in variants:
            if what != "標準偏差":
                a.say(KAKUTEI, f"{label}分散(ずれの2乗の合計を {div} で割る)は {num(var)}")
            if what != "分散":
                e, box = say_real(a, f"{label}標準偏差 √({show(var)})", [var, "sqrt"], SHOWN_PLACES)
                if e is not None:
                    a.say(KAKUTEI, f"{label}標準偏差 √({show(var)}) = {num(e)}")
        a.why.append("分散と標準偏差には、個数で割る「全体の」と、個数-1で割る「標本の」の2通りがあるので、両方出した")
    a.checks.append("平均からのずれの合計が0、中央値より小さい数と大きい数がどちらも半分以下、を確かめた")
    a.data = {"個数": n, "合計": show(total), "平均": show(mean), "中央値": show(median), "最大": show(s[-1]), "最小": show(s[0]),
              "分散": show(pop_var)}
    return a


SOLVERS = {"整数": solve_int, "集計": solve_stat}
