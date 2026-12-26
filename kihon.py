# -*- coding: utf-8 -*-
"""式の土台。決まった形の入力を読み、数・時間・得点を読み取る。"""
import re
import sys
from dataclasses import dataclass, field
from fractions import Fraction as F

KAKUTEI, KIMERARENAI, NASHI = "確定", "決められない", "答えなし"
MISHOUMEI, YOMENAI, MITAIOU, KOSHOU = "未証明", "読めない", "未対応", "故障"
HANTEI, MIKOMI = "判定", "見込み"                  # 検定の結論と予測。外れることがあるので「∎」は付けない
PROVED = {KAKUTEI, KIMERARENAI, NASHI}

if hasattr(sys, "set_int_max_str_digits"):
    sys.set_int_max_str_digits(0)


class CannotRead(Exception):
    """入力が決まった形になっていない。"""


class NotSupported(Exception):
    """形は読めたが、この版には扱う機能がない。"""


# ---------------------------------------------------------------- 入力を読む

# 全角の英数字と記号だけを半角にする。「²」や「½」は変えない
# (まとめて直すと 3² が 32 になるので、知らない文字として断る)。
TO_HALF = {i: i - 0xFEE0 for i in range(0xFF01, 0xFF5F)}
TO_HALF[0x3000] = ord(" ")
TO_HALF[0x2212] = ord("-")

NUM = r"(?:[0-9]{1,3}(?:,[0-9]{3})+(?![0-9,])|[0-9]+)(?:\.[0-9]+)?"


@dataclass
class Problem:
    name: str
    keys: list = field(default_factory=list)      # (見出し, 中身, 行番号)
    header: list = None
    rows: list = field(default_factory=list)      # (セルの一覧, 行番号)
    errors: list = field(default_factory=list)
    lines: list = field(default_factory=list)     # 文章の行(行番号, 元の文字)

    def get(self, key):
        return next((v for k, v, _ in self.keys if k == key), None)

    def need(self, key):
        value = self.get(key)
        if value is None:
            raise CannotRead(f"「{key}」が書いてありません")
        return value


def split_problems(text):
    """入力を問題ごとに分ける。「見出し: 中身」でも表でもない行は、文章として lines に残す。"""
    problems, cur, in_table = [], None, False
    for no, raw in enumerate(text.lstrip("﻿").splitlines(), 1):
        line = raw.translate(TO_HALF).strip()
        if not line:
            in_table = False
            continue
        head = re.fullmatch(r"#+\s*(.+)", line)
        if head:
            cur = Problem(head.group(1).strip())
            problems.append(cur)
            in_table = False
            continue
        if cur is None:
            cur = Problem("問題")
            problems.append(cur)
        if line.startswith("|"):
            cells = [c.strip() for c in line.strip("|").split("|")]
            if all(re.fullmatch(r":?-+:?", c) for c in cells):
                continue
            if cur.header is None:
                cur.header, in_table = cells, True
            elif not in_table:
                cur.errors.append(f"{no}行目: 表が2つあります。1つの問題に表は1つだけです")
            elif len(cells) != len(cur.header) or "" in cells:
                cur.errors.append(f"{no}行目: 表の列の数が合わないか、空の欄があります「{line}」")
            else:
                cur.rows.append((cells, no))
            continue
        in_table = False
        pair = re.fullmatch(r"([^:]{1,12}):\s*(.+)", line)
        if pair:
            cur.keys.append((pair.group(1).strip(), pair.group(2).strip(), no))
        else:
            cur.lines.append((no, raw))
    return [p for p in problems if p.keys or p.header or p.errors or p.lines]


def check_keys(p, allowed, repeat=()):
    seen = set()
    for key, _, no in p.keys:
        if key in ("種類", "メモ") or key in repeat:
            pass
        elif key not in allowed:
            raise CannotRead(f"{no}行目: 「{key}」は、この種類では使えません(使えるのは {'・'.join(allowed)})")
        if key in seen and key not in repeat and key != "メモ":
            raise CannotRead(f"{no}行目: 「{key}」が2回あります")
        seen.add(key)


def table(p, columns):
    """columns = {列の名前: 同じ意味として読む名前の一覧}。順番は自由、余分な列は断る。"""
    if not p.header or not p.rows:
        raise CannotRead(f"表がありません(列は {'・'.join(columns)})")
    where = {}
    for i, head in enumerate(p.header):
        name = next((c for c, same in columns.items() if head == c or head in same), None)
        if name is None:
            raise CannotRead(f"表の列「{head}」は、この種類では使えません(使えるのは {'・'.join(columns)})")
        if name in where:
            raise CannotRead(f"表の列「{name}」が2つあります")
        where[name] = i
    missing = [c for c in columns if c not in where]
    if missing:
        raise CannotRead(f"表に列「{'・'.join(missing)}」がありません")
    return [{c: cells[i] for c, i in where.items()} for cells, _ in p.rows]


def no_table(p):
    if p.header:
        raise CannotRead("この種類では表を使いません")


def number(s):
    m = re.fullmatch(rf"([+-]?)({NUM})(?:/({NUM}))?", s)
    if not m:
        raise CannotRead(f"数として読めません「{s}」")
    top, bottom = F(m.group(2).replace(",", "")), F((m.group(3) or "1").replace(",", ""))
    if bottom == 0:
        raise CannotRead(f"0で割っています「{s}」")
    return (-1 if m.group(1) == "-" else 1) * top / bottom


def whole(s, what):
    s = re.sub(r"(作業|個|つ|回|ファイル|人|台)(まで)?$", "", s)
    n = number(s)
    if n.denominator != 1 or n < 1:
        raise CannotRead(f"{what}は1以上の整数で書いてください「{s}」")
    return int(n)


class Clock:
    """時間の単位をそろえる。中では、書かれた一番小さい単位の数として持つ。"""
    UNITS = (("時間", 3600), ("分", 60), ("秒", 1))

    def __init__(self, texts):
        self.unit, self.size, used, plain = "", 1, set(), 0
        self.seconds = {}
        for s in texts:
            if re.fullmatch(NUM, s):
                self.seconds[s] = F(s.replace(",", ""))
                plain += 1
                continue
            m = re.fullmatch("".join(rf"(?:({NUM}){u})?" for u, _ in self.UNITS), s)
            if not s or not m:
                raise CannotRead(f"時間として読めません「{s}」(使える単位は 時間・分・秒。マイナスは使えません)")
            total, above = F(0), None
            for (u, size), part in zip(self.UNITS, m.groups()):
                if part:
                    used.add((size, u))
                    total += F(part.replace(",", "")) * size
                    if above and F(part.replace(",", "")) * size >= above[1]:     # 「1時間90分」は書き間違いかもしれない
                        raise CannotRead(f"「{s}」の{part}{u}は、1{above[0]}以上です。書き間違いかもしれないので断ります(1つの単位だけで書いてください)")
                    above = (u, size)
            self.seconds[s] = total
        if used and plain:
            raise CannotRead("時間の単位が、付いている所と付いていない所があります。そろえてください")
        if used:
            self.size, self.unit = min(used)

    def read(self, s):
        return self.seconds[s] / self.size

    def show(self, value):
        return show(value) + self.unit


def scores(texts):
    values, units = [], set()
    for s in texts:
        m = re.fullmatch(r"(.+?)(点|円)?", s)
        values.append(number(m.group(1)))
        units.add(m.group(2) or "")
    if len(units) > 1:
        raise CannotRead("得点の単位がそろっていません")
    return values, units.pop() or "点"


def show(x):
    """整数はそのまま、割り切れる小数は小数、それ以外は分数で書く。"""
    x = F(x)
    if x.denominator == 1:
        return str(x.numerator)
    d, twos, fives = x.denominator, 0, 0
    while d % 2 == 0:
        d, twos = d // 2, twos + 1
    while d % 5 == 0:
        d, fives = d // 5, fives + 1
    places = max(twos, fives)
    if d != 1 or places > 30:
        return f"{x.numerator}/{x.denominator}"
    digits = str(abs(x.numerator) * 10 ** places // x.denominator).rjust(places + 1, "0")
    return ("-" if x < 0 else "") + digits[:-places] + "." + digits[-places:]


def about(x):
    """小数第10位までに四捨五入した文字。丸めるのは表示だけで、計算には使わない。"""
    n = (abs(x.numerator) * 10 ** 10 * 2 + x.denominator) // (2 * x.denominator)
    digits = str(n).rjust(11, "0")
    return ("-" if x < 0 else "") + digits[:-10] + "." + digits[-10:] if n else None


def unique_names(names):
    for i, n in enumerate(names):
        if n in names[:i]:
            raise CannotRead(f"同じ名前の作業が2つあります「{n}」")


class Answer:
    def __init__(self):
        self.items, self.why, self.checks, self.data = [], [], [], {}

    def say(self, mark, text):
        self.items.append((mark, text))


def same(ok, what):
    """別の道で出した結果と食い違ったら、答えを出さずに止める。"""
    if not ok:
        raise AssertionError(f"2つの計算が食い違いました: {what}")
