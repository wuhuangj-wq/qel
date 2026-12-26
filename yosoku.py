# -*- coding: utf-8 -*-
"""式の検定と予測。

計算そのものは分数のまま正確に行う。ただし、検定の結論と予測は外れることがあるので「∎」を付けない。

予測の手順
1. 記録を前半と後半に分ける。前半の後ろ半分で、規則の候補の中から一番近く当てた物を1つ選ぶ。
2. 選ぶときに使っていない後半で、その規則が「単純な3つの予測」のどれよりも近く当たるかを試す。
   帰無仮説は「近く当たるのは、多くても半分」。3つとも棄てられたときだけ、その規則を使う。
3. 後半での外れ方から、次の値が入る範囲を出す。
どの回の予測も、その回より前の記録だけで作る。
"""
import re
from bisect import insort
from fractions import Fraction as F
from math import comb, lcm

from kihon import (HANTEI, KAKUTEI, MIKOMI, MISHOUMEI, NUM, Answer, CannotRead, NotSupported, check_keys, number, same,
                   show, table, whole)

MIN_RECORDS, MAX_RECORDS, MAX_CYCLE = 12, 1000, 60


def ratio(s):
    """「50%」「1/6」「6分の1」「0.5」を分数にする。"""
    m = re.fullmatch(rf"({NUM})%", s)
    if m:
        return number(m.group(1)) / 100
    m = re.fullmatch(r"([0-9]+)分の([0-9]+)", s)
    return number(f"{m.group(2)}/{m.group(1)}" if m else s)


def percent(x):
    """確率を%で書く。丸めるのは表示だけ。"""
    if x == 0:
        return "0%"
    n = (x * 10 ** 6 * 2 + 1) // 2
    if n == 0:
        return "0.0001%未満"
    exact = F(n, 10 ** 6) == x
    return ("" if exact else "約") + show(F(n, 10 ** 4)) + "%"


def line_of(p):
    """棄却の線。書いてなければ、よく使われる5%にして、そのことを書く。"""
    text = p.get("棄却の線")
    value = ratio(text or "5%")
    if not 0 < value < 1:
        raise CannotRead(f"「棄却の線」は0%より大きく100%より小さくしてください「{text}」")
    return value, "" if text else "「棄却の線」が書いてないので、よく使われる5%にした"


def at_least(wins, n):
    """当たりが半分ずつのとき、n 回のうち wins 回以上になる確率。"""
    return F(sum(comb(n, k) for k in range(wins, n + 1)), 2 ** n)


# ---------------------------------------------------------------- 検定

def solve_test(p, _):
    check_keys(p, ["帰無仮説", "回数", "当たり", "棄却の線"])
    if p.header:
        raise CannotRead("この種類では表を使いません")
    claim = p.need("帰無仮説")
    m = re.fullmatch(r"割合は(.+?)(以下|以上)?", claim)
    if not m:
        raise CannotRead(f"「帰無仮説」は「割合は50%」「割合は50%以下」のように書いてください「{claim}」")
    p0, side = ratio(m.group(1)), m.group(2)
    if not 0 < p0 < 1:
        raise CannotRead("仮説の割合は、0%より大きく100%より小さくしてください")
    n = whole(p.need("回数"), "「回数」")
    hit_text = re.sub(r"回$", "", p.need("当たり"))
    hits = number(hit_text)
    if hits.denominator != 1 or not 0 <= hits <= n:
        raise CannotRead(f"「当たり」は、0から回数までの整数にしてください「{hit_text}」")
    hits = int(hits)
    if n > 3000 or p0.denominator > 10 ** 6:
        raise NotSupported("この版で扱えるのは、3000回まで・割合は百万分の1のきざみまでです")
    line, note = line_of(p)

    # 当たりが k 回になる確率 = weight[k] / 全体(全体は「仮説の分母の n 乗」)
    a, rest, whole_weight = p0.numerator, p0.denominator - p0.numerator, p0.denominator ** n
    weight = [rest ** n]
    for k in range(n):
        weight.append(weight[-1] * (n - k) * a // ((k + 1) * rest))
    same(sum(weight) == whole_weight, "確率の合計が1")
    if side == "以下":
        total, what = sum(weight[hits:]), f"{hits}回以上になる"
    elif side == "以上":
        total, what = sum(weight[:hits + 1]), f"{hits}回以下になる"
    else:
        total, what = sum(w for w in weight if w <= weight[hits]), f"{hits}回か、それと同じくらい以上に珍しい結果になる"
    pv = F(total, whole_weight)
    reject = pv <= line
    ans = Answer()
    ans.say(KAKUTEI, f"仮説のとおり(割合がちょうど{m.group(1)})なら、{n}回のうち{what}確率は {percent(pv)}")
    if reject:
        ans.say(HANTEI, f"棄却の線 {show(line * 100)}% 以下なので、仮説「{claim}」を棄てる")
        ans.why.append(f"この決め方だと、仮説が本当に正しいときでも、最大で {show(line * 100)}% は間違って棄ててしまう")
    else:
        ans.say(HANTEI, f"棄却の線 {show(line * 100)}% より大きいので、仮説「{claim}」を棄てられない")
        ans.why.append("棄てられないのは「仮説が正しい」という意味ではない。この記録だけでは、違うと言えないという意味")
    ans.why.append(f"仮説のとおりなら平均は {show(n * p0)}回。実際は {hits}回")
    ans.why.append("この確率は「仮説が正しい確率」ではない。棄却の線と仮説は、結果を見る前に決めておく")
    if note:
        ans.why.append(note)
    ans.checks.append("0回から全部の回数までの確率を分数で足して、ちょうど1になることを確かめた")
    ans.data = {"p": f"{pv.numerator}/{pv.denominator}", "棄てる": reject}
    return ans


# ---------------------------------------------------------------- 予測

class History:
    """t 回目より前の記録だけを使って、t 回目を予測する。"""

    def __init__(self, y):
        self.y, n = y, len(y)
        self.sum, self.sum_x = [0], [0]
        for i, v in enumerate(y):
            self.sum.append(self.sum[-1] + v)
            self.sum_x.append(self.sum_x[-1] + i * v)
        self.middle, seen = [None], []
        for v in y:
            insort(seen, v)
            k = len(seen)
            self.middle.append(F(seen[(k - 1) // 2] + seen[k // 2], 2))

    def mean(self, t):
        return F(self.sum[t], t)

    def line(self, t):
        sx, sxx = t * (t - 1) // 2, (t - 1) * t * (2 * t - 1) // 6
        slope = F(t * self.sum_x[t] - sx * self.sum[t], t * sxx - sx * sx)
        return (self.sum[t] - slope * sx) / t + slope * t

    def every(self, t, k):
        past = self.y[t - k::-k]
        return F(sum(past), len(past))


def simple_rules(h):
    return [("前回と同じ", lambda t: F(h.y[t - 1])),
            ("これまでの平均", h.mean),
            ("これまでの真ん中の値", lambda t: h.middle[t])]


def pattern_rules(h, longest):
    y = h.y
    rules = [("直近3回の平均", lambda t: F(y[t - 1] + y[t - 2] + y[t - 3], 3)),
             ("前回の増え方が続く", lambda t: F(2 * y[t - 1] - y[t - 2])),
             ("平均の増え方が続く", lambda t: y[t - 1] + F(y[t - 1] - y[0], t - 1)),
             ("まっすぐな線", h.line)]
    for k in range(2, longest + 1):
        rules.append((f"{k}回前と同じ", lambda t, k=k: F(y[t - k])))
        rules.append((f"{k}回ごとの平均", lambda t, k=k: h.every(t, k)))
    return rules


def forecast(y, line, target):
    """y は整数の記録。戻り値は、使う規則・次の予測・範囲の幅・検定の結果。"""
    n = len(y)
    late = n // 2                                  # 確かめに使う数
    early = n - late
    choose, confirm = range(early // 2, early), range(early, n)
    h = History(y)
    simple, pattern = simple_rules(h), pattern_rules(h, min(MAX_CYCLE, early // 2))

    def misses(rule, when):
        return [abs(rule(t) - y[t]) for t in when]

    def best(rules):
        return min(rules, key=lambda r: sum(misses(r[1], choose)))
    base, idea = best(simple), best(pattern)
    idea_miss = misses(idea[1], confirm)
    rivals = []
    for name, rule in simple:
        other = misses(rule, confirm)
        wins = sum(a < b for a, b in zip(idea_miss, other))          # 同じ外れ方は、勝ちに数えない
        rivals.append((name, wins, at_least(wins, late), sum(other)))
    pv = max(r[2] for r in rivals)
    adopt = pv <= line and all(sum(idea_miss) < r[3] for r in rivals)
    name, rule = idea if adopt else base
    miss = sorted(misses(rule, confirm))
    rank = -(-(late + 1) * target.numerator // target.denominator)    # (後半の数+1)×見込み を切り上げた順位
    return {"採用": adopt, "候補": idea[0], "規則": name, "次": rule(n), "p": pv, "相手": rivals, "確かめた数": late, "選んだ数": len(choose),
            "候補の数": len(pattern), "幅": miss[rank - 1] if rank <= late else None, "最大の外れ": miss[-1], "平均の外れ": sum(miss) / late}


def rounded(x, places, way):
    """小数第 places 位まで。way は「下」「上」「近」。範囲は外側へ丸めて、狭くならないようにする。"""
    k = x * 10 ** places
    n = k.__floor__() if way == "下" else k.__ceil__() if way == "上" else (k + F(1, 2)).__floor__()
    return show(F(n, 10 ** places))


def read_records(p):
    listed = p.get("値")
    if listed is not None:
        if p.header:
            raise CannotRead("記録は「値:」か表の、どちらか1つに書いてください")
        return [number(v) for v in re.split(r"、\s*|\s+", listed)]
    rows = table(p, {"時刻": ["t", "回", "日", "月", "年"], "値": ["観測値"]})
    times = [r["時刻"] for r in rows]
    if all(re.fullmatch(rf"-?{NUM}", t) for t in times):
        x = [number(t) for t in times]
        if len({b - a for a, b in zip(x, x[1:])}) > 1 or (len(x) > 1 and x[1] <= x[0]):
            raise CannotRead("時刻の間隔がそろっていません。同じ間隔で、古い順に並べてください")
    return [number(r["値"]) for r in rows]


def solve_forecast(p, _):
    check_keys(p, ["求める", "値", "棄却の線", "入る見込み"])
    if p.get("求める") not in (None, "次", "次の値"):
        raise NotSupported("この版で予測できるのは、次の1回だけです(「求める: 次」)")
    values = read_records(p)
    line, note = line_of(p)
    target = ratio(p.get("入る見込み") or "90%")
    if not F(1, 2) <= target < 1:
        raise CannotRead("「入る見込み」は50%から100%の間で書いてください(100%の予測は作れません)")
    if len(values) > MAX_RECORDS:
        raise NotSupported(f"記録は{MAX_RECORDS}個までです")
    a = Answer()
    if len(values) < MIN_RECORDS:
        a.say(MISHOUMEI, f"記録が {len(values)} 個では少なすぎて、規則が当たるかを確かめられない。予測は出さない({MIN_RECORDS}個から)")
        a.data = {"予測": None}
        return a
    k = lcm(*(v.denominator for v in values))
    if k > 10 ** 12:
        raise NotSupported("値の分母が大きすぎます")
    r = forecast([int(v * k) for v in values], line, target)
    places = max(4 if "/" in show(v) else len(show(v).partition(".")[2]) for v in values) + 1
    nxt = r["次"] / k
    late = r["確かめた数"]
    if r["採用"]:
        a.say(HANTEI, f"帰無仮説「単純な予測より良くない」を棄てる。規則「{r['候補']}」を使う")
    else:
        a.say(HANTEI, f"帰無仮説「単純な予測より良くない」を棄てられない。規則があるとは言えないので、単純な予測「{r['規則']}」を使う")
    a.say(MIKOMI, f"次の値の予測は {'' if F(rounded(nxt, places, '近')) == nxt else '約'}{rounded(nxt, places, '近')}")
    if r["幅"] is not None:
        wide, share = r["幅"] / k, target
        a.say(MIKOMI, f"{show(target * 100)}%の見込みで、{rounded(nxt - wide, places, '下')} 〜 {rounded(nxt + wide, places, '上')} に入る")
    else:
        wide, share = r["最大の外れ"] / k, F(late, late + 1)
        need = (target / (1 - target)).__ceil__()
        a.say(MIKOMI, f"{percent(share)}の見込みで、{rounded(nxt - wide, places, '下')} 〜 {rounded(nxt + wide, places, '上')} に入る")
        a.why.append(f"{show(target * 100)}%の範囲を出すには、記録が{2 * need}個くらい要る(今は{len(values)}個)")
    a.why.append(f"前半の記録で、規則の候補 {r['候補の数']} 個から「{r['候補']}」を選び、後半の {late} 回で1回だけ試した")
    a.why += [f"「{name}」より近かったのは {late} 回のうち {wins} 回。良くないのに偶然こうなる確率は、大きくても {percent(pv)}"
              for name, wins, pv, _ in r["相手"]]
    if r["p"] <= line and not r["採用"]:
        a.why.append("近い回数は多いが、外れの合計が単純な予測より小さくないので、使わない")
    a.why.append("範囲は、これからもこれまでと同じ調子で外れることが前提。急に様子が変わると当たらない")
    a.checks.append(f"後半の {late} 回は、どの回もその前の記録だけで予測して答え合わせした。外れの平均は 約{rounded(r['平均の外れ'] / k, places, '近')}")
    if note:
        a.why.append(note)
    a.data = {"予測": show(nxt), "範囲": [show(nxt - wide), show(nxt + wide)], "見込み": show(share), "規則": r["規則"], "採用": r["採用"],
              "p": show(r["p"])}
    return a


SOLVERS = {"検定": solve_test, "予測": solve_forecast}
