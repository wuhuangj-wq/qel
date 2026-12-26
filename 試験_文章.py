# -*- coding: utf-8 -*-
"""文章を読む所の試験。使い方: python 試験_文章.py [1種類あたりの問題数]

1. 数・名前・言い回しを変えた文章を作り、同じ中身を決まった形で書いた物と、答えが同じかを見る。
2. 意味が変わる文や知らない条件を入れ、どれも断るかを見る。
"""
import random
import sys

import shiki

sys.stdout.reconfigure(encoding="utf-8")
N = int(sys.argv[1]) if len(sys.argv) > 1 else 200
R = random.Random(1204)
score, bad = {}, []
REFUSED = ({"読めない"}, {"未対応"})


def check(group, ok, detail=""):
    good, total = score.get(group, (0, 0))
    score[group] = (good + bool(ok), total + 1)
    if not ok:
        bad.append(f"{group}: {detail}"[:700])


def marks(r):
    return {m for m, _ in r["項目"] if m}


def core(r):
    return r["項目"], r["データ"]


def one_of(*xs):
    return R.choice(xs)


NAMES = ["掃除", "買い物", "洗濯", "読書", "料理", "散歩", "動画編集", "メール返信", "A", "B2", "はみがき", "ふろそうじ", "おはぎ作り", "かたづけ", "まとめ",
         "とじこみ", "部屋の掃除", "机の上"]


def clock(x):
    h, m = divmod(x, 60)
    if not h:
        return f"{m}分"
    return one_of(f"{x}分", f"{h}時間" + (f"{m}分" if m else "")) if m != 30 else one_of(f"{x}分", f"{h}時間半")


def join(parts):
    """文の順番を変え、全角の数字や空きを混ぜる。"""
    parts = list(parts)
    R.shuffle(parts)
    text = "".join(p + one_of("。", "。", "。\n", "。 ") for p in parts)
    if R.random() < 0.2:
        text = text.translate({48 + i: 0xFF10 + i for i in range(10)})
    return text


# ------------------------------------------------ 1 文章と決まった形で、同じ答えになるか
for _ in range(N):
    names = R.sample(NAMES, R.randint(2, 7))
    jobs = [(n, R.choice([R.randint(5, 100), R.randint(5, 100), 90]), R.randint(1, 100)) for n in names]
    limit = R.choice([R.randint(30, 300), 90, 150, 210])
    best = one_of("得点が最大になる組合せ", "得点が一番高くなる組み合わせ", "一番点数が高い組み合わせ", "得点が一番高い選び方", "合計得点が最も高くなる選び方")
    ask = one_of("を求める", "を教えて", "を選んでください", "は?", "を出してほしい")
    whole = R.random() < 0.5
    parts = [f"{n}は{one_of('', '、')}{clock(t)}{one_of('で', '、', 'かかって')}{p}点{one_of('', 'です')}" for n, t, p in jobs]
    if R.random() < 0.3:
        parts = ["、".join(parts)]
    parts.append(f"{one_of('', '合計')}{clock(limit)}以内で{best}{ask}" if whole else f"{best}{ask}")
    if not whole:
        parts.append(one_of(f"制限時間は{clock(limit)}{one_of('', 'です')}", f"使える時間は{clock(limit)}", f"使える時間が{clock(limit)}ある"))
    parts += R.sample(["分割はできない", "各作業は一度だけ選択できる", "準備・切替時間はゼロ", "合計時間と合計得点も教えて", "根拠も示す"], R.randint(0, 3))
    tie = R.random() < 0.5
    if tie:
        parts.append(one_of("同点なら所要時間が短い組合せを選ぶ", "同点のときは、時間の短い方にする"))
    text = join(parts)
    r = shiki.solve_text(text)[0]
    form = (f"種類: 作業選択\n制限時間: {limit}分\n" + ("同点なら: 短い時間\n" if tie else "") + "| 作業 | 所要時間 | 得点 |\n"
            + "".join(f"| {n} | {t}分 | {p} |\n" for n, t, p in jobs))
    want = shiki.solve_text(form)[0]
    d, w = r["データ"], want["データ"]
    unit = {"分": 1, "時間": 60}.get(d.get("単位"), 0)
    key = lambda x: sorted(sorted(s) for s in x["選んだ作業"])
    check("作業選択の文章", marks(r) == {"確定"} and key(d) == key(w) and d["合計得点"] == w["合計得点"]
          and float(d["合計時間"]) * unit == float(w["合計時間"]), f"{text} → {r['項目']} / 正 {want['項目']}")

for _ in range(N):
    names = R.sample(NAMES, R.randint(2, 6))
    dur = {n: R.randint(1, 50) for n in names}
    need = {n: R.sample(names[:i], R.randint(1, min(i, 3))) if i and R.random() < 0.6 else [] for i, n in enumerate(names)}
    m = R.randint(1, 3)
    parts = [f"{n}は{dur[n]}分{one_of('', 'かかる', 'です')}" for n in names]
    for n in names:
        if need[n]:
            q = one_of("と", "、") .join(need[n])
            parts.append(one_of(f"{n}は{q}の後", f"{n}は{q}が終わってから始める", f"{q}が終わったら{n}を始める", f"{n}は、{q}の後にする"))
    parts.append(one_of(f"{m}人で{one_of('やる', '分担する', '作業する')}", f"同時に{m}{one_of('作業', 'つ', '個')}まで{one_of('できる', '処理できる')}"))
    parts.append(one_of("一番早く終わる計画を作って", "すべてを終える最短時間を求める", "全部終わるまでの最短時間は?", "一番早く終わる順番を教えて", "すべての作業を終える最短時間と、各作業の開始・終了時刻を求める"))
    parts += R.sample(["途中で止められない", "開始時刻は0分、準備・切替時間はゼロ", "その時間より短くできない根拠も示す"], R.randint(0, 2))
    text = join(parts)
    r = shiki.solve_text(text)[0]
    order = [x.split(" ")[0][3:] for x in r["読み取り"] if x.startswith("作業=")] or names
    form = f"種類: 作業計画\n同時に: {m}\n| 作業 | 所要時間 | 先に終える作業 |\n" + "".join(f"| {n} | {dur[n]}分 | {'、'.join(need[n]) or 'なし'} |\n" for n in order)
    want = shiki.solve_text(form)[0]
    check("作業計画の文章", marks(r) == {"確定"} and r["データ"] == want["データ"], f"{text} → {r['項目']} / 正 {want['項目']}")

for _ in range(N):
    n, lo, extra = R.randint(1, 99), R.randint(1, 50), R.choice([0, R.randint(1, 30)])
    thing, unit = one_of(("写真", "枚"), ("メール", "通"), ("資料", "冊"), ("ファイル", None))
    prep, pct = R.randint(0, 60), one_of(None, 50, 90, 95)
    count = f"{n}{thing}を順番に処理する" if unit is None else f"{thing}{n}{unit}を{one_of('順番に', f'1{unit}ずつ')}{one_of('処理', '確認', '印刷')}する"
    each = thing if unit is None else unit
    span = one_of(f"{lo}秒以上{lo + extra}秒以下", f"{lo}秒から{lo + extra}秒かかる") if extra else f"{lo}秒かかる"
    parts = [count, f"{one_of('各', '1')}{each}{one_of('の処理時間', '')}は{one_of('必ず', '')}{span}", f"最初の準備に{prep}秒かかる"]
    parts.append(f"{pct}%の確率で{one_of('終わる', '完了する')}時間{one_of('は?', 'を算出できるか判断する', 'を教えて')}" if pct else one_of("完了までの最短・最長時間を求める", "全部終わるまでにかかる最短・最長時間を教えて"))
    if pct and R.random() < 0.5:
        parts.append(one_of("処理時間の確率分布は与えられていない", "ばらつき方は分からない"))
    parts += R.sample(["その他の待ち時間は発生しない"], R.randint(0, 1))
    text = join(parts)
    r = shiki.solve_text(text)[0]
    want = shiki.solve_text("種類: 範囲\n" + (f"求める: {pct}%で終わる時間\n" if pct else "") +
                            f"| 段階 | 回数 | 最短 | 最長 |\n| 準備 | 1 | {prep}秒 | {prep}秒 |\n| x | {n} | {lo}秒 | {lo + extra}秒 |\n")[0]
    check("範囲の文章", r["データ"] == want["データ"] and r["データ"] and marks(r) == marks(want), f"{text} → {r['項目']} / 正 {want['項目']}")

for _ in range(N):
    k, start = R.randint(2, 6), R.randint(1, 3)
    ts, ys = list(range(start, start + k)), [R.randint(0, 50) for _ in range(k)]
    q, degree = start + k + R.randint(0, 3), one_of(None, 1, 2)
    if R.random() < 0.5:
        parts = [f"時刻 t={'、'.join(map(str, ts))}で、観測値がそれぞれ{'、'.join(map(str, ys))}だった", one_of(f"t={q}の値を一意に確定できるか判断する", f"t={q}の値は?")]
    else:
        c = one_of("日目", "回目", "年目")
        parts = ["、".join(f"{t}{c}は{y}" for t, y in zip(ts, ys)) + one_of("だった", "でした"), one_of(f"{q}{c}はいくつ?", f"{q}{c}の値を教えて")]
    parts.append(f"規則は{degree}次式" if degree else "それ以外の情報はない")
    text = join(parts)
    r = shiki.solve_text(text)[0]
    want = shiki.solve_text(f"種類: 観測\n求める: {q}\n規則: {f'{degree}次式' if degree else 'なし'}\n| 時刻 | 値 |\n" + "".join(f"| {t} | {y} |\n" for t, y in zip(ts, ys)))[0]
    check("観測の文章", core(r) == core(want) and r["データ"], f"{text} → {r['項目']} / 正 {want['項目']}")

for _ in range(N):
    n = R.randint(10, 300)
    k, pct, side = R.randint(0, n), R.randint(1, 99), one_of("", "以下", "以上")
    act, event = one_of(("コインを{}回投げて", "表"), ("サイコロを{}回振って", "6"), ("くじを{}回引いて", "当たり"), ("{}回試して", "成功"))
    claim = one_of(f"{event}が出る割合は{pct}%{side}という仮説を棄てられるか{one_of('', '調べて', 'どうか')}", f"帰無仮説は{event}の割合が{pct}%{side}。仮説を棄却できるか調べる")
    parts = [f"{act.format(n)}、{event}が{k}回出た", claim, f"{one_of('棄却の線', '有意水準')}は{one_of(1, 5, 10)}%"]
    line = parts[-1].split("は")[1]
    text = "。".join(parts) + "。"
    r = shiki.solve_text(text)[0]
    want = shiki.solve_text(f"種類: 検定\n帰無仮説: 割合は{pct}%{side}\n回数: {n}\n当たり: {k}\n棄却の線: {line}")[0]
    check("検定の文章", core(r) == core(want) and r["データ"], f"{text} → {r['項目']} / 正 {want['項目']}")

for _ in range(max(20, N // 4)):
    ys = [R.randint(1, 60) for _ in range(R.randint(12, 60))]
    pct = one_of(None, 80, 95)
    parts = [f"{one_of('これまで', '過去')}の{one_of('値', '売上', '記録')}は{one_of('', '、')}{'、'.join(map(str, ys))}{one_of('だった', 'でした')}", one_of("次を予測して", "次の値はいくつになりそう?", "次の値を予測する")]
    if pct:
        parts.append(f"{pct}%の見込みで入る範囲も示して")
    r = shiki.solve_text(join(parts))[0]
    want = shiki.solve_text(f"種類: 予測\n値: {'、'.join(map(str, ys))}\n" + (f"入る見込み: {pct}%\n" if pct else ""))[0]
    check("予測の文章", core(r) == core(want) and r["データ"], f"{parts} → {r['項目']}")

for _ in range(N):
    a, b = R.randint(0, 9999), R.randint(1, 999)
    text, want = one_of(
        (f"{a}たす{b}", a + b), (f"{a}プラス{b}", a + b), (f"{a}ひく{b}", a - b), (f"{a}かける{b}", a * b), (f"{a}わる{b}", (a, b)), (f"{a}に{b}を足すと", a + b),
        (f"{a}から{b}を引くと", a - b), (f"{a}に{b}をかけると", a * b), (f"{a}を{b}で割ると", (a, b)), (f"{a}円の{b % 100}%", (a * (b % 100), 100)),
        (f"{a}円の{b % 100}%引き", (a * (100 - b % 100), 100)), (f"{a}の{b % 10}割増し", (a * (10 + b % 10), 10)), (f"{a}の{b}倍", a * b), (f"{a}の{b}分の{a}", (a * a, b)),
        (f"{a}万{b}たす{b}万", a * 10000 + b + b * 10000), (f"{b % 100}の3乗", (b % 100) ** 3), (f"{a}円たす{b}円", a + b), (f"{b}億わる{b}", 10 ** 8))
    r = shiki.solve_text(text + one_of("は?", "は", "", "はいくつですか?", "=", "を計算して", "の答えは?"))[0]
    top, bottom = want if isinstance(want, tuple) else (want, 1)
    got = (r["データ"].get("答え") or ["なし"])[0]
    check("計算の文章", got != "なし" and shiki.toku.F(got) == shiki.toku.F(top, bottom), f"{text} → {r['項目']}")

# ------------------------------------------------ 2 断るべき文
SAMPLES = {
    "選択": ["制限時間は120分", "Aは32分で55点", "Bは45分で78点", "Cは55分で95点", "得点が最大になる組合せを求める"],
    "計画": ["同時に2作業まで処理できる", "Aは3分", "Bは4分", "Cは5分", "CはAとBの後", "すべてを終える最短時間を求める"],
    "範囲": ["30ファイルを順番に処理する", "最初の準備に5秒かかる", "各ファイルの処理時間は必ず8秒以上12秒以下", "完了までの最短・最長時間を求める"],
    "観測": ["時刻t=1、2、3で、観測値がそれぞれ2、4、6だった", "t=5の値を一意に確定できるか判断する"],
    "検定": ["コインを100回投げて、表が62回出た", "表が出る割合は50%という仮説を棄てられるか調べる"],
    "予測": ["これまでの値は、3、5、4、6、5、7、6、8、7、9、8、10だった", "次を予測する"],
    "計算": ["1+1は", "100わる7は"]}
for kind, ss in SAMPLES.items():
    assert marks(shiki.solve_text("。".join(ss))[0]) not in REFUSED, (kind, shiki.solve_text("。".join(ss)))

EXTRA = ["AとBは一緒に選べない", "Aは必ず選ぶ", "ただし、Aは使えない", "Aを選んだらBも選ぶ", "Bは午後にしかできない", "Aは2回まで選べる", "分割もできる", "途中で止めてもよい",
         "準備に毎回5分かかる", "作業の間に10分休む", "10ファイルごとに休憩に5秒かかる", "3ファイルは失敗してやり直す", "もしAが遅れたら、Bをやめる", "Aが終わってもBは始められない",
         "1人は途中で帰る", "できれば早い方がいい", "Bは45分くらいかかる", "Cは約55分で95点", "雨の場合はAは5分で3点", "AかBのどちらかは5分で3点", "AとBは5分で3点", "時間は気にしない",
         "コインは途中で取り替えた", "最初の10回は数えない", "値は3倍にして考える", "最後の値は間違い", "急に増えるはず", "だいたいでいい", "ほかの条件は後で言う", "Aの得点は2倍になる",
         "得点は最大ではなくてよい", "合計時間は100分以上にする", "Aより先にCをする", "残りは来週やる", "Aは3分ではない", "例外がある"]
NOW_READ = {"AとBは一緒に選べない": "一緒に選べない: A、B", "Aは必ず選ぶ": "必ず選ぶ: A", "Aを選んだらBも選ぶ": "選ぶなら: A、B"}   # 0.3.0 から読む条件
for kind, ss in SAMPLES.items():
    for x in EXTRA:
        for i in range(len(ss) + 1):
            text = "。".join(ss[:i] + [x] + ss[i:])
            r = shiki.solve_text(text)[0]
            if kind == "選択" and x in NOW_READ:
                form = ("種類: 作業選択\n制限時間: 120分\n" + NOW_READ[x] + "\n| 作業 | 所要時間 | 得点 |\n| A | 32分 | 55 |\n| B | 45分 | 78 |\n"
                        "| C | 55分 | 95 |\n")
                check("足した条件を守って解く", core(r) == core(shiki.solve_text(form)[0]) and NOW_READ[x] in r["読み取り"], f"{text} → {r['読み取り']} {r['項目']}")
            else:
                check("知らない条件が入ったら断る", marks(r) in REFUSED, f"{text} → {r['読み取り']} {r['項目']}")
for kind, ss in SAMPLES.items():                   # 別の種類の問題の文が混ざっても、都合よく捨てない
    for other, xs in SAMPLES.items():
        for x in xs:
            if other != kind:
                r = shiki.solve_text("。".join(ss + [x]))[0]
                check("別の種類の文が混じったら断る", marks(r) in REFUSED, f"{ss} + {x} → {r['読み取り']} {r['項目']}")

CHANGED = {"選択": [("最大", "最小"), ("120分", "120分以上"), ("120分", "約120分"), ("で55点", "で55点か60点"), ("を求める", "を求めない"), ("Aは32分で55点。", "Aは32分で55点"),
                  ("Aは32分", "Aは最低32分"), ("55点", "55点以上"), ("組合せ", "順番"), ("得点が", "時間が"), ("制限時間は120分", "制限時間は120分ではない"), ("Bは45分で78点", "Bは78点"),
                  ("Bは", "Aは"), ("制限時間は120分", "制限時間は120分。制限時間は90分")],
           "計画": [("後", "前"), ("CはAとB", "CはAかB"), ("CはAとB", "CはAとD"), ("まで", "から"), ("最短", "最長"), ("3分", "3分から5分"), ("2作業まで", "2作業以上"), ("CはAとBの後", "CはAとBの途中"),
                  ("Bは4分。", ""), ("CはAとBの後", "CはAとBの後。CはAの後"), ("CはAとBの後", "CはAとBの後ではない"), ("同時に2作業まで処理できる。", "")],
           "範囲": [("順番に", "同時に"), ("必ず", "たぶん"), ("8秒以上", "8秒以下"), ("12秒以下", "12秒以上"), ("最短・最長時間", "平均時間"), ("各ファイル", "各写真"), ("30ファイル", "約30ファイル"),
                  ("最初の準備", "毎回の準備"), ("8秒以上12秒以下", "平均10秒"), ("30ファイルを順番に処理する。", "")],
           "観測": [("2、4、6", "2、4"), ("それぞれ", "だいたい"), ("t=5の値", "t=5の平均"), ("確定できるか", "確定できないか"), ("時刻t=1、2、3", "時刻t=1、2、1")],
           "検定": [("という仮説", "ではないという仮説"), ("50%", "50%くらい"), ("表が出る", "裏が出る"), ("62回出た", "62回くらい出た"), ("100回", "約100回"), ("棄てられるか", "正しいか"), ("62回出た", "620回出た")],
           "予測": [("次を", "10回先を"), ("予測する", "必ず当てる"), ("これまでの値は、", "これまでの値は、約"), ("3、5、4、6、5、7、6、8、7、9、8、10", "たくさん")],
           "計算": [("1+1", "1+1+"), ("1+1は", "1+1は3"), ("わる7", "わるい7"), ("100わる", "100くらいわる"), ("1+1", "1 1"), ("100わる7", "100わる7かける"), ("1+1", "2026-12-04")]}
for kind, edits in CHANGED.items():
    base = "。".join(SAMPLES[kind])
    for a, b in edits:
        assert a in base, a
        r = shiki.solve_text(base.replace(a, b, 1))[0]
        check("意味を変えた文を断る", marks(r) in REFUSED, f"{base.replace(a, b, 1)} → {r['読み取り']} {r['項目']}")
for kind, ss in SAMPLES.items():                   # 文を1つ抜いたら、断るか、抜いたとおりに読む(前と同じ答えを出さない)
    whole = shiki.solve_text("。".join(ss))[0]
    for i in range(len(ss)):
        r = shiki.solve_text("。".join(ss[:i] + ss[i + 1:]))
        check("文を抜いたら答えも変わる", not r or marks(r[0]) in REFUSED or r[0]["読み取り"] != whole["読み取り"], f"{ss} の {i + 1}つ目")
OPEN = ["今日は何曜日?", "明日の天気は?", "宝くじの当たり番号を教えて", "来週の株価を予測して", "一番いいのを選んで", "1たす2かける3は?", "√2πは?", "税込で1000円は?", "今日から100日後は?", "12月25日は何曜日?", "100円たす3は?",
        "2で割ると5になる数は?", "10km走るのに1時間かかる。時速は?", "2万3万たす1は?", "1000円の120%引きは?", "コインはいかさま?", "こんにちは", "はい", "1", "A", "、", "。", "?", "種類", "3かける4円",
        "1 2たす3は?", "1 0+5は?", "1 000円の10%は?", "１ ２＋３は?"]
for text in OPEN:
    rs = shiki.solve_text(text)
    check("読めない文を断る", not rs or marks(rs[0]) in REFUSED, f"{text} → {rs}")

r = shiki.solve_text("√2は?")[0]
check("ルートを読む", r["データ"]["答え"] == [["1.414213562373", "1.414213562374"]], str(r))
check("マイナスのルートは答えなし", marks(shiki.solve_text("ルート-2は?")[0]) == {"答えなし"})

# ------------------------------------------------ 3 前の問題を指す文
BASE = "# 課題2 選ぶ\n制限時間は120分。Aは32分で55点。Bは45分で78点。Cは55分で95点。Dは25分で40点。Eは20分で32点。得点が最大になる組合せを求める。\n\n"
for ref in ("課題2", "前の問題", "「課題2」"):
    r = shiki.solve_text(BASE + f"# 次\n{ref}の制限時間を90分に変更する。それ以外の条件は同じ。\n")[1]
    check("前の問題を変える文章", r["データ"].get("選んだ作業") == [["A", "C"]] and r["データ"]["もとの答えが入るか"] is False, str(r))
r = shiki.solve_text(BASE + "# 次\n課題3の制限時間を90分に変更する。\n")[1]
check("無い問題を指したら断る", marks(r) in REFUSED, str(r))
r = shiki.solve_text(BASE.replace("120分", "たっぷり") + "# 次\n課題2の制限時間を90分に変更する。\n")[1]
check("元が読めないなら断る", marks(r) in REFUSED, str(r))

for group, (good, total) in score.items():
    print(f"{'合格' if good == total else '不合格'} {good}/{total}  {group}")
print("合計", sum(g for g, _ in score.values()), "/", sum(t for _, t in score.values()))
for b in bad[:int(sys.argv[2]) if len(sys.argv) > 2 else 8]:
    print("×", b)
sys.exit(bool(bad))
