# -*- coding: utf-8 -*-
"""QEL(旧名:式)— AIを使わず、決まった手順だけで答えを出す仕組み。

使い方:  python shiki.py 入力.txt [--json]
必要な物: Python だけ(追加の部品・通信・GPU は使わない)

守ること
- 数は分数のまま扱い、途中で丸めない。
- 筋道で確かめられた結論にだけ「∎」を付ける。
- 読めない行や知らない条件があれば、無視せずに「読めない」と返す。
- 調べきれなかったら「未証明」と返し、最良とは言わない。
- 同じ入力からは、いつも同じ答えを返す(時計や乱数で答えを変えない)。
"""
import json
import sys
import time

from kihon import CannotRead, KOSHOU, MITAIOU, NotSupported, PROVED, YOMENAI, Answer, split_problems
import bun
import hibi
import houtei
import kakuritsu
import kazu
import toku
import yosoku

VERSION = "0.3.0"
SOLVERS = {**toku.SOLVERS, **yosoku.SOLVERS, **kazu.SOLVERS, **houtei.SOLVERS, **kakuritsu.SOLVERS, **hibi.SOLVERS}


# ---------------------------------------------------------------- まとめて解く

def read_all(text):
    """入力を問題に分け、文章の問題は決まった形に直す。戻り値: [(問題, 読み取りの説明, 読めない理由)]"""
    raw, out = split_problems(text), []
    for p in raw:
        said, trouble = [], None
        try:
            if p.errors:
                raise CannotRead(" / ".join(p.errors))
            if sum(q.name == p.name for q in raw) > 1:
                raise CannotRead(f"「{p.name}」という名前の問題が2つ以上あります")
            kinds = [v for k, v, _ in p.keys if k == "種類"]
            if not kinds:
                p, said = bun.translate(p, raw)
            elif len(kinds) > 1:
                raise CannotRead("「種類」が2回あります")
            elif p.lines:
                raise CannotRead(" / ".join(f"{no}行目: 決まった形ではないので読めません「{line.strip()}」" for no, line in p.lines))
            elif kinds[0] not in SOLVERS:
                raise CannotRead(f"種類「{kinds[0]}」は知りません(使えるのは {'・'.join(SOLVERS)})")
        except CannotRead as e:
            trouble = str(e)
            p.errors = [trouble]
        out.append((p, said, trouble))
    return out


def solve_text(text):
    results = []
    began = time.perf_counter()
    everything = read_all(text)
    problems = [p for p, _, _ in everything]
    for p, said, trouble in everything:
        a = Answer()
        try:
            if trouble:
                raise CannotRead(trouble)
            a = SOLVERS[p.get("種類")](p, problems)
        except CannotRead as e:
            a.say(YOMENAI, str(e))
        except NotSupported as e:
            a.say(MITAIOU, str(e))
        except Exception as e:                     # 途中まで出した答えも捨てる
            a = Answer()
            a.say(KOSHOU, f"QEL の中で問題が起きたので、答えを出しません({type(e).__name__}: {e})")
        now = time.perf_counter()
        results.append({"名前": p.name, "種類": p.get("種類"), "読み取り": said, "項目": a.items, "根拠": a.why, "確かめ": a.checks,
                        "データ": a.data, "ミリ秒": (now - began) * 1000})
        began = now
    return results


def as_text(results):
    if not results:
        return "問題がありません。"
    out = []
    for r in results:
        out.append(f"■ {r['名前']}" + (f"({r['種類']})" if r["種類"] else ""))
        out += [f"  読み取り: {w}" for w in r["読み取り"]]
        for mark, text in r["項目"]:
            out.append(f"  [{mark}{' ∎' if mark in PROVED else ''}] {text}" if mark else f"      {text}")
        out += [f"  根拠: {w}" for w in r["根拠"]]
        out += [f"  確かめ: {c}" for c in r["確かめ"]]
        out.append("")
    return "\n".join(out)


def main(argv):
    sys.stdout.reconfigure(encoding="utf-8")
    files = [x for x in argv if not x.startswith("--")]
    if len(files) != 1 or any(x.startswith("--") and x != "--json" for x in argv):
        print(__doc__)
        return 1
    try:
        with open(files[0], encoding="utf-8-sig") as f:
            text = f.read()
    except (OSError, UnicodeDecodeError) as e:
        print(f"ファイルを読めません: {e}")
        return 1
    results = solve_text(text)
    if "--json" in argv:
        print(json.dumps({"版": VERSION, "結果": results}, ensure_ascii=False, indent=1))
    else:
        print(as_text(results))
    return 0 if all(m not in (YOMENAI, MITAIOU, KOSHOU) for r in results for m, _ in r["項目"]) else 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
