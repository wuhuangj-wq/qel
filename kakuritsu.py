# -*- coding: utf-8 -*-
"""式の確率。サイコロ・コイン・くじの確率、2つの割合を比べる検定、予測の答え合わせ。

どれも分数のまま、起こり方を数えて出す。小さい問題は、全部の起こり方を1つずつ並べる方法でも数え直す。
"""
import re
from fractions import Fraction as F
from itertools import combinations, product
from math import comb, perm

from kihon import HANTEI, KAKUTEI, Answer, CannotRead, NotSupported, check_keys, no_table, number, same, show, table, whole
from yosoku import line_of, percent, ratio

MAX_DICE, MAX_COINS, MAX_TICKETS, MAX_PEOPLE = 100, 10_000, 10_000, 10_000


def prob_text(x):
    f = f"{x.numerator}/{x.denominator}" if x.denominator != 1 else str(x.numerator)
    return f"{f}({percent(x)})"


def count_of(text, what, zero=False):
    """「10本」「3回」などを整数にする。zero が真なら0も認める。"""
    body = re.sub(r"(本|枚|個|回|人)$", "", text)
    if zero:
        n = number(body)
        if n.denominator != 1 or n < 0:
            raise CannotRead(f"{what}は0以上の整数で書いてください「{text}」")
        return int(n)
    return whole(body, what)


# ---------------------------------------------------------------- サイコロ

DICE_EVENTS = (
    (r"合計が([0-9]+)(以上|以下|未満|より大きい|より小さい)?", "合計"),
    (r"(?:全部|すべて)同じ目", "同じ"),
    (r"(?:全部|すべて)違う目", "違う"),
    (r"([1-6])が少なくとも1(?:個|回)", "少なくとも"),
    (r"([1-6])が1(?:個|回)も出ない", "出ない"),
    (r"([1-6])がちょうど([0-9]+)(?:個|回)", "ちょうど"),
)


def compare(value, k, how):
    return {None: value == k, "以上": value >= k, "以下": value <= k, "未満": value < k, "より大きい": value > k,
            "より小さい": value < k}[how]


def dice_sums(n):
    ways = [1]
    for _ in range(n):
        new = [0] * (len(ways) + 6)
        for s, w in enumerate(ways):
            if w:
                for f in range(1, 7):
                    new[s + f] += w
        ways = new
    return ways


def dice_sum_by_formula(n, s):
    """n 個の合計が s になる数(1から6の数を n 個足して s にする数え方。包除原理)。"""
    total, j = 0, 0
    while j <= n and s - 6 * j - 1 >= n - 1:
        total += (-1) ** j * comb(n, j) * comb(s - 6 * j - 1, n - 1)
        j += 1
    return total


def dice_count(n, kind, m):
    if kind == "合計":
        k, how = int(m[1]), m[2]
        return sum(w for s, w in enumerate(dice_sums(n)) if compare(s, k, how))
    if kind == "同じ":
        return 6
    if kind == "違う":
        return perm(6, n) if n <= 6 else 0
    v = int(m[1])
    if kind == "少なくとも":
        return 6 ** n - 5 ** n
    if kind == "出ない":
        return 5 ** n
    return comb(n, int(m[2])) * 5 ** (n - int(m[2])) if int(m[2]) <= n else 0


def dice_by_list(n, kind, m):
    """全部の目の出方を1つずつ並べて数える(6個まで)。"""
    def ok(roll):
        if kind == "合計":
            return compare(sum(roll), int(m[1]), m[2])
        if kind == "同じ":
            return len(set(roll)) == 1
        if kind == "違う":
            return len(set(roll)) == n
        c = roll.count(int(m[1]))
        return c >= 1 if kind == "少なくとも" else c == 0 if kind == "出ない" else c == int(m[2])
    return sum(ok(r) for r in product(range(1, 7), repeat=n))


# ---------------------------------------------------------------- コイン

COIN_EVENT = r"(表|裏)が(?:ちょうど)?([0-9]+)回(以上|以下)?|(表|裏)が少なくとも1回"


def coin_count(n, side_k_how):
    k, how = side_k_how
    return sum(comb(n, j) for j in range(n + 1) if compare(j, k, how))


# ---------------------------------------------------------------- くじ

LOT_EVENT = r"(?:ちょうど)?([0-9]+)本(以上)?当たる|少なくとも1本当たる|1本も当たらない|全部はずれる|全部外れる|全部当たる"


def lot_chances(total, win, draw, back):
    """当たりが j 本になる確率の一覧。back が真なら、引いたくじを戻す。"""
    if back:
        return [F(comb(draw, j) * win ** j * (total - win) ** (draw - j), total ** draw) for j in range(draw + 1)]
    return [F(comb(win, j) * comb(total - win, draw - j), comb(total, draw)) for j in range(draw + 1)]


def lot_by_list(total, win, draw, back):
    tickets = [1] * win + [0] * (total - win)
    rolls = list(product(tickets, repeat=draw)) if back else list(combinations(tickets, draw))
    return [F(sum(sum(r) == j for r in rolls), len(rolls)) for j in range(draw + 1)]


def solve_chance(p, _):
    check_keys(p, ["サイコロ", "コイン", "くじ", "当たり", "引く", "引き方", "求める"])
    no_table(p)
    tools = [k for k in ("サイコロ", "コイン", "くじ") if p.get(k) is not None]
    if len(tools) != 1:
        raise CannotRead("「サイコロ」「コイン」「くじ」のどれか1つを書いてください")
    tool, goal = tools[0], p.need("求める")
    a = Answer()
    a.why.append("どの目・どの面・どのくじも、同じ確からしさで出るとした")
    if tool == "サイコロ":
        n = count_of(p.get("サイコロ"), "サイコロの数")
        if n > MAX_DICE:
            raise NotSupported(f"サイコロは{MAX_DICE}個までです")
        hit = next(((re.fullmatch(x, goal), kind) for x, kind in DICE_EVENTS if re.fullmatch(x, goal)), None)
        if hit is None:
            raise CannotRead(f"サイコロの「求める」が読めません「{goal}」(例: 合計が7、合計が10以上、全部同じ目、6が少なくとも1個)")
        m, kind = hit
        count, all_ways = dice_count(n, kind, m), 6 ** n
        if kind == "合計":
            same(count == sum(dice_sum_by_formula(n, s) for s in range(n, 6 * n + 1) if compare(s, int(m[1]), m[2])), "合計の数え直し")
        if n <= 6:
            same(count == dice_by_list(n, kind, m), "全部並べて数え直し")
            a.checks.append(f"目の出方 {all_ways} 通りを1つずつ並べて数え直して一致")
        elif kind == "合計":
            a.checks.append("足し上げる数え方と、包除原理の式の2つで一致")
        x = F(count, all_ways)
        a.say(KAKUTEI, f"サイコロ{n}個で「{goal}」になる確率は {prob_text(x)}")
        a.why.append(f"目の出方は全部で 6^{n} = {all_ways} 通り。そのうち {count} 通り")
        a.data = {"確率": show(x)}
        return a
    if tool == "コイン":
        n = count_of(p.get("コイン"), "コインを投げる回数")
        if n > MAX_COINS:
            raise NotSupported(f"コインは{MAX_COINS}回までです")
        m = re.fullmatch(COIN_EVENT, goal)
        if not m:
            raise CannotRead(f"コインの「求める」が読めません「{goal}」(例: 表がちょうど3回、表が3回以上、表が少なくとも1回)")
        k_how = (int(m[2]), m[3]) if m[1] else (1, "以上")
        count = coin_count(n, k_how)
        same(sum(comb(n, j) for j in range(n + 1)) == 2 ** n, "全部足すと1")
        if n <= 16:
            same(count == sum(compare(sum(r), *k_how) for r in product((0, 1), repeat=n)), "全部並べて数え直し")
            a.checks.append(f"表と裏の出方 {2 ** n} 通りを1つずつ並べて数え直して一致")
        x = F(count, 2 ** n)
        a.say(KAKUTEI, f"コインを{n}回投げて「{goal}」になる確率は {prob_text(x)}")
        a.why.append(f"表と裏の出方は全部で 2^{n} 通り。そのうち {count} 通り")
        a.data = {"確率": show(x)}
        return a
    total = count_of(p.get("くじ"), "くじの数")
    win = count_of(p.need("当たり"), "当たりの数", zero=True)
    draw = count_of(p.need("引く"), "引く数")
    if not 0 <= win <= total or total > MAX_TICKETS:
        raise CannotRead(f"当たりの数は、くじの数({total})以下にしてください" if total <= MAX_TICKETS else f"くじは{MAX_TICKETS}本までです")
    m = re.fullmatch(LOT_EVENT, goal)
    if not m:
        raise CannotRead(f"くじの「求める」が読めません「{goal}」(例: 少なくとも1本当たる、ちょうど1本当たる、1本も当たらない)")
    if m[1]:
        want = (int(m[1]), "以上" if m[2] else None)
    else:
        want = {"少なくとも1本当たる": (1, "以上"), "全部当たる": (draw, None)}.get(goal, (0, None))
    how = p.get("引き方")
    if how not in (None, "戻さない", "戻す"):
        raise CannotRead(f"「引き方」は「戻さない」か「戻す」で書いてください「{how}」")
    ways = [x for x in (False, True) if how is None or x == (how == "戻す")]
    if draw > total and False in ways:
        raise CannotRead(f"戻さずに引くなら、引く数({draw})はくじの数({total})以下にしてください")
    a.data = {}
    for back in ways:
        chances = lot_chances(total, win, draw, back)
        same(sum(chances) == 1, "全部足すと1")
        if total <= 12 and draw <= 4:
            same(chances == lot_by_list(total, win, draw, back), "全部並べて数え直し")
        x = sum((c for j, c in enumerate(chances) if compare(j, *want)), F(0))
        label = "1本ずつ戻して引く" if back else "戻さずに引く(同時に引くのと同じ)"
        a.say(KAKUTEI, f"{total}本中{win}本が当たりのくじを{draw}本、{label}とき「{goal}」の確率は {prob_text(x)}")
        a.data["戻す" if back else "戻さない"] = show(x)
    if how is None:
        a.why.append("引いたくじを戻すかが書いてないので、両方出した")
    a.checks.append("当たりが0本から全部までの確率を足して、ちょうど1になる" + ("。全部の引き方を1つずつ並べて数え直して一致" if total <= 12 and draw <= 4 else ""))
    return a


# ---------------------------------------------------------------- 2つの割合を比べる

def solve_compare(p, _):
    check_keys(p, ["棄却の線"])
    rows = table(p, {"組": ["名前"], "回数": ["人数", "全体"], "当たり": ["人", "成功", "買った"]})
    if len(rows) != 2:
        raise CannotRead("比べる組は、ちょうど2つにしてください")
    (n1, k1), (n2, k2) = [(count_of(r["回数"], "回数"), count_of(r["当たり"], "当たり", zero=True)) for r in rows]
    if not (0 <= k1 <= n1 and 0 <= k2 <= n2):
        raise CannotRead("当たりは、0から回数までの整数にしてください")
    if n1 + n2 > MAX_PEOPLE:
        raise NotSupported(f"回数の合計は{MAX_PEOPLE}までです")
    line, note = line_of(p)
    t = k1 + k2
    xs = range(max(0, t - n2), min(n1, t) + 1)
    w = {x: comb(n1, x) * comb(n2, t - x) for x in xs}
    whole_w = comb(n1 + n2, t)
    same(sum(w.values()) == whole_w, "分かれ方の数の合計")
    pv = F(sum(v for v in w.values() if v <= w[k1]), whole_w)
    a = Answer()
    g1, g2 = rows[0]["組"], rows[1]["組"]
    a.say(KAKUTEI, f"{g1}は {k1}/{n1}({percent(F(k1, n1))})、{g2}は {k2}/{n2}({percent(F(k2, n2))})")
    a.say(KAKUTEI, f"2つの割合が同じなら、これと同じか、もっと片寄った分かれ方になる確率は {percent(pv)}")
    reject = pv <= line
    if reject:
        a.say(HANTEI, f"棄却の線 {show(line * 100)}% 以下なので、帰無仮説「2つの割合は同じ」を棄てる(差は偶然では説明しにくい)")
    else:
        a.say(HANTEI, f"棄却の線 {show(line * 100)}% より大きいので、帰無仮説「2つの割合は同じ」を棄てられない(偶然の差かもしれない)")
    a.why.append(f"当たりの合計 {t} を決まった物として、{g1}と{g2}への分かれ方を全部数えた(フィッシャーの正確検定)")
    a.why.append("棄てても「何が差の原因か」までは分からない。比べた2つの組が、ほかの点で同じかは記録の取り方による")
    if note:
        a.why.append(note)
    a.checks.append("分かれ方の数を全部足すと、全体の選び方の数とちょうど同じになることを確かめた")
    a.data = {"p": show(pv), "棄てる": reject}
    return a


# ---------------------------------------------------------------- 予測の答え合わせ

def two_sided(n, k, p0):
    """当たる割合が p0 のとき、n 回のうち k 回と同じか、もっと珍しい回数になる確率。"""
    a, b, whole_w = p0.numerator, p0.denominator - p0.numerator, p0.denominator ** n
    ws = [comb(n, j) * a ** j * b ** (n - j) for j in range(n + 1)]
    same(sum(ws) == whole_w, "確率の合計が1")
    return F(sum(x for x in ws if x <= ws[k]), whole_w)


def solve_score(p, _):
    check_keys(p, ["見込み", "棄却の線"])
    rows = table(p, {"下": ["予測の下", "下限"], "上": ["予測の上", "上限"], "本当の値": ["実際", "結果"]})
    target = ratio(p.need("見込み"))
    if not 0 < target < 1:
        raise CannotRead("「見込み」は0%より大きく100%より小さくしてください")
    if len(rows) > 3000:
        raise NotSupported("答え合わせは3000回までです")
    line, note = line_of(p)
    hits = 0
    for r in rows:
        lo, hi, v = number(r["下"]), number(r["上"]), number(r["本当の値"])
        if lo > hi:
            raise CannotRead(f"下が上より大きい行があります「{r['下']} 〜 {r['上']}」")
        hits += lo <= v <= hi
    n = len(rows)
    pv = two_sided(n, hits, target)
    a = Answer()
    a.say(KAKUTEI, f"{n}回のうち {hits}回({percent(F(hits, n))})が、予測の範囲に入った")
    a.say(KAKUTEI, f"本当に {show(target * 100)}% 入る予測なら、これと同じか、もっと珍しい結果になる確率は {percent(pv)}")
    if pv <= line:
        few = F(hits, n) < target
        a.say(HANTEI, f"「{show(target * 100)}%入る」は当てにならない。入った割合が" + ("少なすぎる(範囲が狭すぎる)" if few else "多すぎる(範囲が広すぎて、役に立ちにくい)"))
    else:
        a.say(HANTEI, f"「{show(target * 100)}%入る」と食い違うとは言えない")
    if n < 30:
        a.why.append(f"答え合わせが{n}回だけなので、食い違いを見つける力は弱い(30回以上あるとよい)")
    a.why.append("帰無仮説は「本当に言ったとおりの割合で入る」。結果を見る前に、範囲と見込みを書いておくことが前提")
    if note:
        a.why.append(note)
    a.checks.append("入った回数が0回から全部までの確率を足して、ちょうど1になることを確かめた")
    a.data = {"入った": hits, "回数": n, "p": show(pv)}
    return a


SOLVERS = {"確率": solve_chance, "比べる検定": solve_compare, "答え合わせ": solve_score}
