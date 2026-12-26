# -*- coding: utf-8 -*-
"""式をわざと1か所ずつ壊し、試験(下の TESTS の6つ)が気づくかを確かめる(元のファイルは変えない)。"""
import os
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
FILES = ("kihon.py", "toku.py", "bun.py", "yosoku.py", "shiki.py", "kazu.py", "houtei.py", "kakuritsu.py", "hibi.py")
SOURCE = {f: open(os.path.join(HERE, f), encoding="utf-8").read() for f in FILES}
TESTS = (("試験.py", "100"), ("試験_文章.py", "80"), ("試験_予測.py", "60"), ("試験_追加.py", "60"),
         ("問題集.py", ""), ("試験_言い換え.py", ""))
BREAKS = [
    ("引き算が足し算になる", "                a -= b\n", "                a += b\n"),
    ("÷と×の順番が右からになる", 'PRIORITY[stack[-1]] == PRIORITY[c] and c != "^"', 'PRIORITY[stack[-1]] == PRIORITY[c] and c == "^"'),
    ("-2^2 を (-2)^2 と読む", '"neg": 3, "^": 4', '"neg": 5, "^": 4'),
    ("² を 2 として読む", "line = raw.translate(TO_HALF).strip()", 'line = __import__("unicodedata").normalize("NFKC", raw).strip()'),
    ("けた区切りがおかしい数を通す", r'(?:[0-9]{1,3}(?:,[0-9]{3})+(?![0-9,])|[0-9]+)', r'(?:[0-9][0-9,]*)'),
    ("制限ちょうどを入れない", "if a + t <= limit]", "if a + t < limit]"),
    ("同点で長い方を残す", "or st[1] > kept[-1][1]:", "or st[1] >= kept[-1][1]:"),
    ("同じ結果の数を数えない", "old[2] + st[2]", "old[2]"),
    ("時間の書き方で時間を60秒と読む", '("時間", 3600)', '("時間", 60)'),
    ("わざと待つ計画を調べない", "min(m - len(running), len(ready)), -1, -1", "min(m - len(running), len(ready)), min(m - len(running), len(ready)) - 1, -1"),
    ("全部調べずに詰めただけの計画を最短と言う", "if best > low:\n        stack", "if False:\n        stack"),
    ("下限を高く見積もる", "return max(worst, t - (-left // m))", "return max(worst, t - (-left // m)) + 1"),
    ("同じ状態の扱いを間違える", "if seen.get(key, t2 + 1) <= t2:", "if key in seen:"),
    ("上限で止めても証明したと言う", "                proved = False\n", "                proved = True\n"),
    ("同時の数を1つ多く許す", "busy < m and", "busy <= m and"),
    ("できた計画を調べ直さない+同時の数を1つ多く許す", ("busy < m and", "same(not plan_errors(names, times, pre, m, real), \"計画の条件\")"), ("busy <= m and", "pass")),
    ("AとBの「と」で片方だけ読む", "dict.fromkeys(ways[0][0])", "ways[0][0][:1]"),
    ("知らない見出しを無視する", "elif key not in allowed:", "elif False:"),
    ("読めない行を無視する", "            if p.errors:\n", "            if False:\n"),
    ("準備の回数を無視する", "low + n * lo, high + n * hi", "low + n * lo, high + hi"),
    ("ばらつきがあっても95%の時間を言い切る", "if low == high or number(pct) == 100:", "if True:"),
    ("2つ目の規則が1つ目と同じ値になる", "        return rule1(t) + extra\n", "        return rule1(t) + extra * (t - x)\n"),
    ("規則の文字の符号が逆", "(t{'-' if xi > 0 else '+'}", "(t{'+' if xi > 0 else '-'}"),
    ("情報が足りなくても値を言い切る", "if degree is not None and len(pts) > degree:\n        a.say(KAKUTEI", "if True:\n        a.say(KAKUTEI"),
    ("変えた条件を使わずに解く", "[x for x in base.keys if x[0] not in keys] + changes", "list(base.keys)"),
    ("もとの答えがいつも入ると言う", "fits = t <= limit\n", "fits = True\n"),
    # 文章を読む所
    ("割引を割増しと読む", "×(100-{rate})÷100", "×(100+{rate})÷100"),
    ("万を千と読む", '("万", 10 ** 4)', '("万", 10 ** 3)'),
    ("「から引く」を足す", '(?:ひく|引く|ひいた|引いた)", "-")', '(?:ひく|引く|ひいた|引いた)", "+")'),
    ("円の付き方を見ない", "    if any(yen) and not all(yen) if", "    if False if"),
    ("たすとかけるが混ざっても左から計算する", 'if {"+", "-"} & set(signs) and {"×", "÷"} & set(signs):', "if False:"),
    ("数字の間の空きを消す", r's = re.sub(r"(?<=[^\x00-\x7f])\s+|\s+(?=[^\x00-\x7f])", "", s)', r's = re.sub(r"\s+", "", s)'),
    ("「時間半」の半を捨てる", 'f"{m[1]}時間30分"', 'f"{m[1]}時間"'),
    ("名前に条件の言葉が入っていても通す", "if NOT_NAME.search(name) or JOINED.search(name):", "if JOINED.search(name):"),
    ("「洗濯と掃除は60分」を1つの作業と読む", "if NOT_NAME.search(name) or JOINED.search(name):", "if NOT_NAME.search(name):"),
    ("読めない文を無視する(守りが二重なので両方壊す)", ("    if unknown:\n", "fs.pop() if fs else None)"), ("    if False:\n", "fs.pop() if fs else ())")),
    ("別の種類の文を捨てる", "choice.append(fs.pop() if fs else None)", "choice.append(fs.pop() if fs else ())"),
    ("2通りの条件のうち前の物を使う", "if box.setdefault(name, value) != value:", "if box.setdefault(name, value) is None:"),
    ("「以下」「以上」を落とす", "割合は{m[2]}{m[3] or ''}", "割合は{m[2]}"),
    ("先に終える作業を落とす", 'rows[name]["先に終える作業"] = need', 'rows[name]["先に終える作業"] = "なし"'),
    ("1つの時間の最長を最短と同じにする", "m[3] or m[2])]", "m[2])]"),
    ("無い問題を、前の問題だと思う", "    if len(hits) != 1:\n", "    hits = hits or [problems[0].name]\n    if len(hits) != 1:\n"),
    # 検定と予測
    ("両側の検定で、同じ珍しさの結果を数えない", "if w <= weight[hits]), f", "if w < weight[hits]), f"),
    ("以下と以上を逆にする", 'if side == "以下":', 'if side == "以上":'),
    ("線より大きくても棄てる", "reject = pv <= line\n", "reject = pv <= line * 2\n"),
    ("勝ちを1回多く数える", "for k in range(wins, n + 1)), 2 ** n)", "for k in range(wins + 1, n + 1)), 2 ** n)"),
    ("同じ外れ方も勝ちに数える", "wins = sum(a < b for", "wins = sum(a <= b for"),
    ("選ぶときに、確かめ用の記録をのぞく", "key=lambda r: sum(misses(r[1], choose))", "key=lambda r: sum(misses(r[1], confirm))"),
    ("3つのうち1つに勝てば規則ありと言う", "pv = max(r[2] for r in rivals)", "pv = min(r[2] for r in rivals)"),
    ("予測する回の値をのぞく", "past = self.y[t - k::-k]", "past = self.y[min(t, len(self.y) - 1)::-k]"),
    ("範囲を1つ狭くする", "miss[rank - 1] if rank <= late", "miss[max(rank - 2, 0)] if rank <= late"),
    ("範囲を内側に丸める", 'k.__floor__() if way == "下" else k.__ceil__() if way == "上"', 'k.__ceil__() if way == "下" else k.__floor__() if way == "上"'),
    ("時刻の間隔を見ない", "if len({b - a for a, b in zip(x, x[1:])}) > 1", "if False"),
    # 0.3.0 で足した物
    ("素因数を √n ちょうどまで調べない", "    while d * d <= n:\n        for e in (d, d + 2):", "    while d * d < n:\n        for e in (d, d + 2):"),
    ("円周率の公式の 239 を 238 にする", "b, nb = atan_inv(239)", "b, nb = atan_inv(238)"),
    ("ルートの下の端を1つ上げる", "isqrt(lo << k), isqrt(hi << k) + 1", "isqrt(lo << k) + 1, isqrt(hi << k) + 1"),
    ("はさむかけ算で、端の組を2つ忘れる", "c = (la * lb, la * hb, ha * lb, ha * hb)", "c = (la * lb, ha * hb)"),
    ("はさむ引き算の端を取り違える", "(None, la - hb, ha - lb)", "(None, la - lb, ha - hb)"),
    ("上の端を切り捨てで書く", "decimal(hi, places, True)", "decimal(hi, places, False)"),
    ("ルートの中を小さくする時に、外に出す数を間違える", "b *= q ** (e % 2)", "b *= q ** (e // 2 + e % 2)"),
    ("偶数個の中央値で、真ん中の片方だけ使う", "(s[n // 2 - 1] + s[n // 2]) / 2", "s[n // 2]"),
    ("標本の分散も個数で割る", "pop_var * n / (n - 1), n - 1", "pop_var, n - 1"),
    ("解の公式の -b を b にし、確かめもしない", ("found += [(-b - s) / (2 * a), (-b + s) / (2 * a)]", 'same(all(horner(cs, r) == 0 for r in found), "分数の答えを元の式に入れる")'),
     ("found += [(b - s) / (2 * a), (b + s) / (2 * a)]", "pass")),
    ("不等式で、マイナスで割っても向きを変えない(確かめもしない)", ("rel if k > 0 else FLIP[rel]", 'and holds(horner(cs, r), rel) == (out_rel in "≤≥"), "境目と両側で確かめる")'),
     ("rel", 'or True, "境目と両側で確かめる")')),
    ("掃き出しで、引くところを足す", "rows[i] = [v - f * w for v, w in zip(rows[i], rows[at])]", "rows[i] = [v + f * w for v, w in zip(rows[i], rows[at])]"),
    ("「1/2x」を断らない", "                if divided:\n", "                if False:\n"),
    ("「1/2π」を断らない", 'before in (None, "(", "+", "-", "*", "neg")', 'before in (None, "(", "+", "-", "*", "/", "neg")'),
    ("「√2^2」を断らない", 'if stack[-1] == "sqrt" and c == "^":', "if False:"),
    ("「以上」を「より大きい」として数える", '"以上": value >= k,', '"以上": value > k,'),
    ("戻さないくじで、はずれの選び方を間違える", "comb(win, j) * comb(total - win, draw - j), comb(total, draw)", "comb(win, j) * comb(total - win, draw - j), comb(total, draw) + 1"),
    ("比べる検定で、同じ珍しさを数えない", "if v <= w[k1]), whole_w)", "if v < w[k1]), whole_w)"),
    ("答え合わせで、範囲の下の端ちょうどを外れにする", "hits += lo <= v <= hi", "hits += lo < v <= hi"),
    ("コインの「少なくとも1回」を「ちょうど1回」にする", 'else (1, "以上")', "else (1, None)"),
    ("曜日の並びをずらす", 'WEEK = "月火水木金土日"', 'WEEK = "日月火水木金土"'),
    ("1インチを25.4cmにする", '("インチ",): F(254, 10000)', '("インチ",): F(254, 1000)'),
    ("条件つきの作業選択で、個数の上限を両方の方法で見ない", ('return bin(mask).count("1") <= rules.get("個数", 99)', "if t > limit or count > cap:"),
     ("return True", "if t > limit:")),
    ("文章の「合計が10以上」の「以上」を落とす", "f\"合計が{m[1]}{m[2] or ''}\"", "f\"合計が{m[1]}\""),
    ("税込みで税を引く", 'f"{price}×(100+{rate})÷100"', 'f"{price}×(100-{rate})÷100"'),
    ("何%引きを、下げた後の値段で割る", 'f"({m[1]}-{m[2]})÷{m[1]}×100"', 'f"({m[1]}-{m[2]})÷{m[2]}×100"'),
    ("比べる2つの文の中身が違っても読む", '("事柄", m[5] or "(書いてない)")', '("事柄", "")'),
    ("単位のそろわない値の一覧も読む", "    if len(set(units)) > 1:\n        return None", "    if False:\n        return None"),
    ("前提つきの計算が2つあっても読む", 'if sum(k == "式" for k, _, _ in new.keys) > 1 and', "if False and"),
    ("日数の文で、終わりの日を始めの日と同じにする", 'key("日", m[1]), key("終わりの日", m[2])', 'key("日", m[1]), key("終わりの日", m[1])'),
    ("ない日付も読む(2月29日など)", "        return date(y, mo, d)\n    except ValueError:", "        return date(y, mo, min(d, 28))\n    except ValueError:"),
    ("年の書いてない日付を、決まった年で読む(文章と日付の読み方の両方)",
     (r'DT = r"[0-9]{1,4}年[0-9]{1,2}月[0-9]{1,2}日|', "m = re.fullmatch(DATE, text.strip())"),
     (r'DT = r"(?:[0-9]{1,4}年)?[0-9]{1,2}月[0-9]{1,2}日|',
      'm = re.fullmatch(DATE, text.strip() if re.match("[0-9]{1,4}[年/-]", text.strip()) else "2025年" + text.strip())')),
    ("文章の ² を 2 として読む", 's = line.translate(TO_HALF).replace("〜", "~").strip()',
     's = __import__("unicodedata").normalize("NFKC", line).replace("〜", "~").strip()'),
    ("くじを戻すか書いてなくても、片方だけ出す", "ways = [x for x in (False, True) if how is None or x == (how == \"戻す\")]", "ways = [how == \"戻す\"]"),
    ("約数の確かめと、組み立てを両方まちがえる", ("divisors = [d * q ** i for d in divisors for i in range(e + 1)]", 'same(divisors == sorted(set(small + [n // d for d in small])), "約数の確かめ")'),
     ("divisors = [d * q ** i for d in divisors for i in range(e)]", "pass")),
    ("速さの答えで、時速と分速を取り違える", "時速{amount(v * 3600 / 1000)}km(分速{amount(v * 60)}m", "時速{amount(v * 60 / 1000)}km(分速{amount(v * 60)}m"),
    ("ルートのかけ算で、最大公約数の分を掛け忘れる", "    r = r1 * r2 * g\n", "    r = r1 * r2\n"),
    ("ルートのまま計算した答えを確かめない(かけ算も壊す)",
     ("    r = r1 * r2 * g\n", 'same(box[0] <= form[0] <= box[1], "ルートのまま計算した答えが、はさむ範囲に入るか")',
      'same(surd_at_least(r, s, lo) and not surd_at_least(r, s, hi), "ルートのまま計算した答えが、はさむ範囲に入るか")'),
     ("    r = r1 * r2\n", "pass", "pass")),
    ("ルートの割り算で、ルートの中を割らない", "res = surd_mul(x, (1 / (y[0] * y[1]), y[1]))", "res = surd_mul(x, (1 / y[0], y[1]))"),
    ("ルートの偶数乗で、ルートを残す", "(r ** n * s ** (n // 2), s if n % 2 else 1)", "(r ** n * s ** (n // 2), s)"),
    ("0の0乗を、ルートのまま計算でも断らない", "elif x[0] == 0 and r2 == 0:", "elif False:"),
    ("「1時間90分」を断らない", "if above and F(part.replace(\",\", \"\")) * size >= above[1]:", "if False:"),
    ("「1m150cm」を断らない", "if number(n) * WORDS[u][1] >= WORDS[above[1]][1]:", "if False:"),
    ("名前に式の記号があっても断らない", 'r"|[=+*/^<>≤≥×÷√]")', 'r"|(?!x)x")'),
]


def run(item):
    name, old, new = item
    olds, news = ((old,), (new,)) if isinstance(old, str) else (old, new)
    text = dict(SOURCE)
    for o, n in zip(olds, news):
        where = [f for f in FILES if o in text[f]]
        if not where:
            return name, "壊す場所が見つからない"
        text[where[0]] = text[where[0]].replace(o, n)
    failed = []
    with tempfile.TemporaryDirectory() as d:
        shutil.copytree(os.path.join(HERE, "例"), os.path.join(d, "例"))
        for f in FILES:
            with open(os.path.join(d, f), "w", encoding="utf-8") as out:
                out.write(text[f])
        for test, size in TESTS:
            shutil.copy(os.path.join(HERE, test), d)
            try:
                r = subprocess.run([sys.executable, test, size], cwd=d, capture_output=True, timeout=300)
            except subprocess.TimeoutExpired:
                return name, f"気づいた({test} が終わらない)"
            failed += [x.split("  ")[-1] for x in r.stdout.decode("utf-8", "replace").splitlines() if x.startswith("不合格")]
            if r.returncode and not failed:
                return name, f"気づいた({test} が止まった): " + r.stderr.decode("utf-8", "replace").strip().splitlines()[-1][:80]
            if failed:
                return name, "気づいた: " + "、".join(failed)
    return name, "気づかなかった"


base = run(("壊していない式", "VERSION =", "VERSION ="))[1]
if base != "気づかなかった":                        # 試験そのものが動かないと、全部「気づいた」に見えてしまう
    sys.exit(f"壊していない式で試験が通りません。先にこちらを直してください: {base}")
print("壊していない式: 試験は全部合格")
with ThreadPoolExecutor(6) as pool:
    results = list(pool.map(run, BREAKS))
for name, what in results:
    print(("○" if what.startswith("気づいた") else "×"), name, "→", what)
missed = sum(not w.startswith("気づいた") for _, w in results)
print(f"{len(results) - missed} / {len(results)} 通りに気づいた")
sys.exit(bool(missed))
