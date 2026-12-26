# -*- coding: utf-8 -*-
"""式の日付・単位・速さ。

日付は今のこよみ(グレゴリオ暦)で数える。「今日」は使わない(同じ入力から、いつも同じ答えを出すため)。
単位は、決まった換算の値だけを使う(1インチ = 2.54cm など、定義で決まっている物)。
"""
import re
from datetime import date, timedelta
from fractions import Fraction as F

from kihon import KAKUTEI, NASHI, NUM, Answer, CannotRead, NotSupported, about, check_keys, no_table, number, same, show

WEEK = "月火水木金土日"


# ---------------------------------------------------------------- 日付

DATE = r"([0-9]{1,4})年([0-9]{1,2})月([0-9]{1,2})日|([0-9]{1,4})/([0-9]{1,2})/([0-9]{1,2})|([0-9]{4})-([0-9]{1,2})-([0-9]{1,2})"


def read_date(text):
    m = re.fullmatch(DATE, text.strip())
    if not m:
        raise CannotRead(f"日付として読めません「{text}」(例: 2025年1月1日)")
    y, mo, d = (int(x) for x in [g for g in m.groups() if g is not None])
    if not 1 <= y <= 9999:
        raise NotSupported("1年から9999年までの日付だけ扱えます")
    try:
        return date(y, mo, d)
    except ValueError:
        raise CannotRead(f"{y}年{mo}月{d}日 という日はありません")


def day_number(d):
    """紀元前4713年1月1日から数えた日の番号(ユリウス日)を、datetime を使わずに出す。"""
    a = (14 - d.month) // 12
    y, m = d.year + 4800 - a, d.month + 12 * a - 3
    return d.day + (153 * m + 2) // 5 + 365 * y + y // 4 - y // 100 + y // 400 - 32045


def from_day_number(j):
    a = j + 32044
    b = (4 * a + 3) // 146097
    c = a - 146097 * b // 4
    d = (4 * c + 3) // 1461
    e = c - 1461 * d // 4
    m = (5 * e + 2) // 153
    return (100 * b + d - 4800 + m // 10, m + 3 - 12 * (m // 10), e - (153 * m + 2) // 5 + 1)


def jp(d):
    return f"{d.year}年{d.month}月{d.day}日({WEEK[d.weekday()]})"


def leap(y):
    return y % 4 == 0 and (y % 100 != 0 or y % 400 == 0)


def solve_date(p, _):
    check_keys(p, ["求める", "日", "終わりの日", "日数", "年"])
    no_table(p)
    what = p.need("求める")
    a = Answer()
    old = []
    if what == "うるう年":
        y = int(number(p.need("年").rstrip("年")))
        if not 1 <= y <= 9999:
            raise NotSupported("1年から9999年までだけ扱えます")
        yes = leap(y)
        same(yes == ((date(y, 3, 1) - date(y, 2, 28)).days == 2), "2月29日があるか")
        a.say(KAKUTEI, f"{y}年は うるう年{'' if yes else 'ではない'}(2月が{29 if yes else 28}日まで)")
        a.why.append("4で割り切れる年はうるう年。ただし100で割り切れる年は違い、400で割り切れる年はうるう年")
        old = [y]
        a.data = {"答え": yes}
    elif what == "曜日":
        d = read_date(p.need("日"))
        same(day_number(d) % 7 == d.weekday(), "曜日の数え直し")
        a.say(KAKUTEI, f"{d.year}年{d.month}月{d.day}日は {WEEK[d.weekday()]}曜日")
        a.checks.append("こよみの部品(datetime)と、ユリウス日を自分で計算する方法の2つで一致")
        old = [d.year]
        a.data = {"答え": WEEK[d.weekday()]}
    elif what == "日数":
        d1, d2 = read_date(p.need("日")), read_date(p.need("終わりの日"))
        n = (d2 - d1).days
        same(n == day_number(d2) - day_number(d1), "日数の数え直し")
        if n < 0:
            raise CannotRead("終わりの日が、始めの日より前です")
        a.say(KAKUTEI, f"{jp(d1)}から{jp(d2)}までは {n}日後(始めの日を数えない)")
        a.say(KAKUTEI, f"両方の日を数えると {n + 1}日間")
        a.why.append("「何日」には、始めの日を数えない数え方と、両方の日を数える数え方があるので、両方出した")
        a.checks.append("こよみの部品(datetime)と、ユリウス日を自分で計算する方法の2つで一致")
        old = [d1.year, d2.year]
        a.data = {"答え": n, "両方数える": n + 1}
    elif what in ("何日後", "何日前"):
        d = read_date(p.need("日"))
        k = number(re.sub("日(後|前)?$", "", p.need("日数")))
        if k.denominator != 1 or k < 0:
            raise CannotRead("日数は0以上の整数で書いてください")
        k = int(k) * (1 if what == "何日後" else -1)
        try:
            e = d + timedelta(days=k)
        except OverflowError:
            raise NotSupported("1年から9999年までの日付だけ扱えます")
        same((e.year, e.month, e.day) == from_day_number(day_number(d) + k), "日付の数え直し")
        a.say(KAKUTEI, f"{jp(d)}の{abs(k)}日{'後' if k >= 0 else '前'}は {jp(e)}")
        a.checks.append("こよみの部品(datetime)と、ユリウス日から日付に戻す計算の2つで一致")
        old = [d.year, e.year]
        a.data = {"答え": e.isoformat()}
    else:
        raise CannotRead(f"「求める」は 曜日・日数・何日後・何日前・うるう年 のどれかにしてください「{what}」")
    if min(old) < 1873:
        a.why.append("今のこよみ(グレゴリオ暦)を昔にもあてはめた数え方。日本で今のこよみを使い始めたのは1873年なので、それより前の日本の日付とは違う")
    return a


# ---------------------------------------------------------------- 単位

UNITS = {
    "長さ": {("mm", "ミリメートル"): F(1, 1000), ("cm", "センチメートル", "センチ"): F(1, 100), ("m", "メートル"): F(1),
           ("km", "キロメートル"): F(1000), ("インチ",): F(254, 10000), ("フィート",): F(3048, 10000), ("ヤード",): F(9144, 10000),
           ("マイル",): F(1609344, 1000)},
    "重さ": {("mg", "ミリグラム"): F(1, 1000), ("g", "グラム"): F(1), ("kg", "キログラム"): F(1000), ("t", "トン"): F(10 ** 6),
           ("ポンド",): F(45359237, 100000), ("オンス",): F(45359237, 1600000)},
    "かさ": {("mL", "ml", "ミリリットル", "cc"): F(1), ("dL", "dl", "デシリットル"): F(100), ("L", "リットル"): F(1000),
           ("kL", "kl", "キロリットル"): F(10 ** 6), ("m³", "m^3", "立方メートル"): F(10 ** 6), ("cm³", "cm^3", "立方センチメートル"): F(1)},
    "面積": {("mm²", "mm^2", "平方ミリメートル"): F(1, 10 ** 6), ("cm²", "cm^2", "平方センチメートル"): F(1, 10 ** 4),
           ("m²", "m^2", "㎡", "平方メートル"): F(1), ("a", "アール"): F(100), ("ha", "ヘクタール"): F(10 ** 4),
           ("km²", "km^2", "平方キロメートル"): F(10 ** 6), ("坪",): F(400, 121)},
    "時間": {("秒",): F(1), ("分",): F(60), ("時間",): F(3600), ("日",): F(86400), ("週", "週間"): F(604800)},
    "速さ": {("秒速m",): F(1), ("秒速km",): F(1000), ("分速m",): F(1, 60), ("分速km",): F(1000, 60), ("時速m",): F(1, 3600),
           ("時速km",): F(1000, 3600)},
}
WORDS = {w: (kind, size, names[0]) for kind, table in UNITS.items() for names, size in table.items() for w in names}
UNIT_RE = "|".join(sorted(map(re.escape, WORDS), key=len, reverse=True))


def quantity(text):
    """「2時間45分」「1m50cm」「時速60km」を、(種類, 一番小さい単位にそろえた量, 書いてあった単位) にする。"""
    s = text.strip().replace("キロメートル毎時", "km").replace("km/h", "km").replace("m/s", "m")
    speed = re.fullmatch(rf"(秒速|分速|時速)({NUM})(km|m|キロメートル|メートル)", s)
    if speed:
        unit = speed[1] + {"キロメートル": "km", "メートル": "m"}.get(speed[3], speed[3])
        return "速さ", number(speed[2]) * WORDS[unit][1], [unit]
    parts = re.findall(rf"({NUM})({UNIT_RE})", s)
    if not parts or "".join(a + b for a, b in parts) != s:
        raise CannotRead(f"量として読めません「{text}」")
    kinds = {WORDS[u][0] for _, u in parts}
    if len(kinds) > 1:
        raise CannotRead(f"違う種類の単位がまざっています「{text}」")
    sizes = [WORDS[u][1] for _, u in parts]
    if len(parts) > 1 and any(a <= b for a, b in zip(sizes, sizes[1:])):
        raise CannotRead(f"「1m50cm」のように、大きい単位から順に書いてください「{text}」")
    for (n, u), above in zip(parts[1:], parts):                  # 「1m150cm」「1時間90分」は書き間違いかもしれない
        if number(n) * WORDS[u][1] >= WORDS[above[1]][1]:
            raise CannotRead(f"「{text}」の{n}{u}は、1{above[1]}以上です。書き間違いかもしれないので断ります(1つの単位だけで書いてください)")
    return kinds.pop(), sum((number(n) * WORDS[u][1] for n, u in parts), F(0)), [u for _, u in parts]


def amount(x):
    t = show(x)
    return f"{t}(小数では約 {about(x)})" if "/" in t and about(x) else t


def clock_text(seconds):
    """秒を「1時間40分」の形にする。秒が割り切れなければ分数の秒で書く。"""
    h, rest = divmod(seconds, 3600)
    m, s = divmod(rest, 60)
    out = (f"{int(h)}時間" if h else "") + (f"{int(m)}分" if m else "") + (f"{show(s)}秒" if s else "")
    return out or "0秒"


def solve_unit(p, _):
    check_keys(p, ["量", "求める"])
    no_table(p)
    kind, value, used = quantity(p.need("量"))
    target = p.need("求める").strip()
    target = {"キロメートル毎時": "時速km"}.get(target, target)
    if target not in WORDS:
        raise CannotRead(f"単位「{target}」は知りません")
    if WORDS[target][0] != kind:
        raise CannotRead(f"{kind}を{WORDS[target][0]}の単位「{target}」には直せません")
    if value < 0:
        raise CannotRead("量はマイナスにできません")
    out = value / WORDS[target][1]
    same(out * WORDS[target][1] == value, "戻して確かめる")
    a = Answer()
    a.say(KAKUTEI, f"{p.need('量')} は " + (f"{target[:2]}{amount(out)}{target[2:]}" if kind == "速さ" else f"{amount(out)}{target}"))
    if kind == "時間" and out.denominator != 1:
        a.say(KAKUTEI, f"時間で書くと {clock_text(value)}")
    rate = [f"1{WORDS[u][2]} = {amount(WORDS[u][1] / WORDS[target][1])}{target}" for u in dict.fromkeys(used + [target]) if u != target]
    a.why.append("使った換算: " + "、".join(rate) if rate else "同じ単位なので、そのまま")
    a.checks.append("答えを元の単位に戻して、元の量とちょうど同じになることを確かめた")
    a.data = {"答え": show(out), "単位": target}
    return a


# ---------------------------------------------------------------- 速さ

def solve_speed(p, _):
    check_keys(p, ["速さ", "時間", "道のり", "求める"])
    no_table(p)
    what = p.need("求める")
    given = {k: quantity(p.get(k)) for k in ("速さ", "時間", "道のり") if p.get(k) is not None}
    for k, (kind, _, _) in given.items():
        if kind != {"速さ": "速さ", "時間": "時間", "道のり": "長さ"}[k]:
            raise CannotRead(f"「{k}」の単位が{kind}の単位になっています「{p.get(k)}」")
    if what not in ("速さ", "時間", "道のり") or what in given or len(given) != 2:
        raise CannotRead("速さ・時間・道のりのうち2つを書き、残りの1つを「求める」に書いてください")
    v, t, d = (given[k][1] if k in given else None for k in ("速さ", "時間", "道のり"))
    if any(x is not None and x <= 0 for x in (v, t, d)):
        raise CannotRead("速さ・時間・道のりは0より大きくしてください")
    a = Answer()
    km = any(u.endswith("km") or u == "キロメートル" for k in given for u in given[k][2])
    if what == "道のり":
        d = v * t
        a.say(KAKUTEI, f"道のりは {amount(d / 1000)}km" if km else f"道のりは {amount(d)}m")
        a.why.append("道のり = 速さ × 時間")
    elif what == "時間":
        t = d / v
        other = f"{amount(t / 3600)}時間" if t >= 3600 else f"{amount(t / 60)}分"
        a.say(KAKUTEI, f"かかる時間は {clock_text(t)}" + ("" if other == clock_text(t) else f"(= {other})"))
        a.why.append("時間 = 道のり ÷ 速さ")
    else:
        v = d / t
        a.say(KAKUTEI, f"速さは 時速{amount(v * 3600 / 1000)}km(分速{amount(v * 60)}m、秒速{amount(v)}m)")
        a.why.append("速さ = 道のり ÷ 時間")
    same(v * t == d, "速さ×時間=道のり")
    a.checks.append("速さ × 時間 が道のりとちょうど同じになることを確かめた")
    a.data = {"速さ_秒速m": show(v), "時間_秒": show(t), "道のり_m": show(d)}
    return a


SOLVERS = {"日付": solve_date, "単位": solve_unit, "速さ": solve_speed}
