# -*- coding: utf-8 -*-
"""決まった言い回しの文章を読み、式の決まった形に直す。

AIは使わない。守ること
- 文の最初から最後まで、知っている言い回しに合ったときだけ読む。一部だけ読んで残りを捨てない。
- 知らない文が1つでもあれば、その問題は解かない。
- 読み方が2通りあれば、どちらかに決めずに断る。
- どう読んだかを、答えと一緒に必ず見せる。
"""
import re

from hibi import UNIT_RE
from kihon import NUM, TO_HALF, CannotRead, Problem, number, show
from toku import needed

CALC, PICK, PLAN, RANGE, SEEN, CHANGE, TEST, NEXT = "計算", "作業選択", "作業計画", "範囲", "観測", "条件変更", "検定", "予測"
INT, EQ, PROB, STAT, DAY, UNIT, SPEED, CMP = "整数", "方程式", "確率", "集計", "日付", "単位", "速さ", "比べる検定"
ALL_KINDS = frozenset((CALC, PICK, PLAN, RANGE, SEEN, CHANGE, TEST, NEXT, INT, EQ, PROB, STAT, DAY, UNIT, SPEED, CMP))

# ---------------------------------------------------------------- 言い回しの部品

N = NUM
T = rf"(?:{N}時間(?:{N}分)?(?:{N}秒)?|{N}分(?:{N}秒)?|{N}秒)"
LIST = rf"-?{N}(?:、-?{N})+"
P = rf"(?:{N}%|[0-9]+/[0-9]+|[0-9]+分の[0-9]+)"
SET = r"(?:組み?合わ?せ|選び方)"
POINT = r"(?:得点|点数|点|スコア)"
MOST = r"(?:一番|いちばん|もっとも|最も)"
EVERY = r"(?:すべて|全て|全部|ぜんぶ)"
IS = r"(?:です|だ|である|とする|とします)?"
WAS = r"(?:だった|でした|です|だ|である)?"
CANNOT = r"(?:できない|できません|できず)"
VERB = (r"(?:求める|求めて|求めよ|示す|示して|教えて|出す|出して|選ぶ|選んで|作る|作って|知りたい|調べる|調べて|計算する|計算して|添える|添えて"
        r"|判断する|判断して|確認する|確認して|確かめる|確かめて|予測する|予測して)(?:ください|下さい|ほしい|欲しい)?")
WHAT = r"(?:は|って)(?:何|なに|どれ|いくつ|いくら|何分|何時間|何秒|どのくらい|どれくらい)?(?:ですか|になりますか|になる|かかりますか|かかる|か)?"
ASK = rf"(?:(?:を|も)?(?:短く)?{VERB}|{WHAT})"
REF = r"(課題[0-9]+|問題[0-9]+|前の問題|「[^「」]+」)"
CHANGE_TO = r"(?:変更する|変更して|変更したら|変える|変えて|変えたら|する|して|したら)(?:ください|下さい)?"
NAME = r"([^、。「」]{1,20}?)"
# 作業の名前に入っていたら、名前ではなく条件の言葉とみなして断る
NOT_NAME = re.compile(r"時間|時刻|各|以内|以上|以下|合計|すべて|全て|全部|必ず|もし|なら|ただし|以外|ほか|他の|それ|これ|この|その|仮説|割合|同時|または|だけ|しか|ない|最短|最長|値$"
                      r"|[0-9](?:分|秒|点|%|円|割|回)|は[0-9]"        # 「Aは32分で55点Bは…」のように「。」が抜けた文
                      r"|ごと|毎|たび|ずつ|それぞれ|とき|場合|くらい|ほど|^(?:約|およそ|平均|だいたい|または|計)"
                      r"|[=+*/^<>≤≥×÷√]")                              # 式の記号が入っていたら、名前ではなく式の書き間違いとみなす
# 「洗濯と掃除は60分」は、合わせてか、それぞれか決められない
JOINED = re.compile(r"[一-龯ァ-ヶーA-Za-z0-9][とやか][一-龯ァ-ヶーA-Za-z0-9]")

RULES = []


def rule(pattern, *kinds):
    def add(f):
        RULES.append((re.compile(pattern), frozenset(kinds) or ALL_KINDS, f))
        return f
    return add


def fact(pattern, kinds, *facts):
    """いつも同じ意味になる言い回し。"""
    RULES.append((re.compile(pattern), frozenset(kinds), lambda m: list(facts)))


def key(name, value):
    return ("鍵", name, value)


def goal(kind):
    return ("目的", kind)


def given(text):
    return ("前提", text)


def row(name, **cells):
    if NOT_NAME.search(name) or JOINED.search(name):
        return None
    return ("行", name, tuple(sorted(cells.items())))


# ---------------------------------------------------------------- 式がもともと守っている前提

WORK = (PICK, PLAN)
fact(r"(?:次の|以下の)(?:作業|仕事)を(?:順番に|1つずつ)(?:処理|作業)?(?:する|します)", [PICK], given("1つずつ順番に行う"))
fact(r"(?:次の|以下の)(?:作業|仕事)が(?:ある|あります)", WORK, given("作業は書いてある物だけ"))
fact(rf"(?:各|どの)作業(?:は|も)(?:一度だけ|1度だけ|1回だけ|一回だけ)(?:選択|選ぶことが|選べ)?(?:でき|できる|できます|る|ます)", [PICK], given("同じ作業は1回だけ"))
fact(rf"(?:作業の)?分割は{CANNOT}|分割{CANNOT}|途中で分け(?:られない|られません)", WORK, given("作業を途中で分けない"))
fact(rf"(?:各作業の|作業の)?途中(?:での)?中断は{CANNOT}|途中で(?:止め|やめ)(?:られない|られません|ない)", WORK, given("作業を途中で止めない"))
fact(r"(?:準備・切替時間|準備時間|切替時間|準備や切り?替えの時間)は(?:ゼロ|0|0分|0秒|なし|ない|ありません|かからない)" + IS, WORK, given("準備や切り替えの時間は0"))
fact(r"開始時刻は0(?:分|秒|時間)?" + IS + r"|0分から(?:始める|始めます)", [PLAN], given("0から始める"))
fact(r"その他の(?:待ち時間や処理|待ち時間|処理|時間)は(?:発生しない|ない|ありません|かからない)", [RANGE], given("ほかの時間はかからない"))
fact(r"(?:処理時間の)?(?:確率分布|ばらつき方|分布)(?:や過去の記録)?は(?:与えられていない|分からない|わからない|不明|ない)" + IS, [RANGE], key("分布", "なし"))
fact(r"(?:それ以外|ほか|その他)の(?:情報|条件)は(?:ない|ありません)", [SEEN], key("規則", "なし"))
fact(r"(?:それ|これ)以外(?:の条件)?は(?:同じ|そのまま|変えない|変わらない)" + IS, [CHANGE], given("ほかの条件は前の問題と同じ"))

# ---------------------------------------------------------------- 作業選択

TIE = key("同点なら", "短い時間")
fact(rf"同点(?:なら|のときは|の場合は)、?(?:所要時間|時間|合計時間)(?:が|の)短い(?:{SET}|方|ほう)(?:を選ぶ|を選んで|にする|にして|を優先する)?", [PICK], TIE)


@rule(rf"(?:制限時間|使える時間|持ち時間)は、?({T}){IS}", PICK)
def _(m):
    return [key("制限時間", m[1])]


@rule(rf"(?:使える|持てる)?時間が({T})(?:ある|あります)", PICK)
def _(m):
    return [key("制限時間", m[1])]


@rule(rf"{NAME}は、?({T})(?:かかって|かかり|で|、)?、?({N})点{IS}", PICK)
def _(m):
    r = row(m[1], 所要時間=m[2], 得点=m[3])
    return r and [r]


# ---------------------------------------------------------------- 作業計画

@rule(rf"同時に({N})(?:作業|個|つ|人)?まで(?:処理|作業|実行|進めることが)?(?:でき|できる|できます|進められる|する)?", PLAN)
def _(m):
    return [key("同時に", m[1])]


@rule(rf"({N})人で(?:やる|やります|行う|作業する|進める|分担する|手分けする)", PLAN)
def _(m):
    return [key("同時に", m[1]), given("1つの作業は1人で行う")]


@rule(rf"{NAME}は、?({T})(?:かかる|かかります|必要|です|だ)?", PLAN)
def _(m):
    r = row(m[1], 所要時間=m[2])
    return r and [r]


AFTER = r"(?:の両方|の全部)?(?:の完了後|の後|のあと|が終わってから|が終わった後|が終わったあと)"


@rule(rf"([^。「」]+?は、?[^。「」]+?){AFTER}(?:に|で)?(?:始める|始めます|始められる|する|やる|行う)?{IS}", PLAN)
def _(m):
    return None if NOT_NAME.search(m[1]) else [("後", m[1])]


@rule(rf"([^。「」]+?)が終わったら、?{NAME}を(?:始める|始められる|する|やる|行う)", PLAN)
def _(m):
    return None if NOT_NAME.search(m[1]) or NOT_NAME.search(m[2]) else [("後", f"{m[2]}は{m[1]}")]


# ---------------------------------------------------------------- 範囲

@rule(rf"(?:({N})([^0-9、。をは]{{1,10}}?)|([^0-9、。をは]{{1,10}}?)({N})(枚|個|本|件|回|通|冊))を、?(?:順番に|1つずつ|1(?:枚|個|本|件|回|通|冊)ずつ)、?(?:処理|作成|確認|変換|印刷|計算|実行)(?:する|します)", RANGE)
def _(m):
    return [("まとまり", m[2] or m[5], m[1] or m[4], m[2] or m[3])]


@rule(rf"(?:最初の|はじめの|最後の)?{NAME}に、?({T})(?:かかる|かかります)", RANGE)
def _(m):
    r = row(m[1], 回数="1", 最短=m[2], 最長=m[2])
    return r and not re.search("[0-9]", m[1]) and [r]


@rule(rf"(?:最初の|はじめの|最後の)?{NAME}に、?({T})(?:から|~|以上)({T})(?:以下|まで)?(?:かかる|かかります)", RANGE)
def _(m):
    r = row(m[1], 回数="1", 最短=m[2], 最長=m[3])
    return r and not re.search("[0-9]", m[1]) and [r]


@rule(rf"(?:各|1)([^0-9、。は]{{1,10}}?)(?:の処理時間|の時間)?は、?(?:必ず)?({T})(?:(?:以上|から|~)({T})(?:以下|まで)?)?(?:かかる|かかります|です|だ|である)?", RANGE)
def _(m):
    return [("1つの時間", m[1], m[2], m[3] or m[2])]


@rule(rf"(?:また)?(?:この情報で)?「?({N})%の(?:確率|見込み)で(?:完了する|終わる)時間」?(?:を|が|は)?(?:(?:算出できる|計算できる|求められる|決められる|分かる)か(?:どうか)?(?:も)?(?:{VERB})?|{ASK})", RANGE)
def _(m):
    return [key("求める", f"{m[1]}%で終わる時間"), goal(RANGE)]


# ---------------------------------------------------------------- 観測と予測

COUNTER = r"(日目|回目|番目|か月目|ヶ月目|年目|週目)"


@rule(rf"時刻t=({LIST})で、?観測値(?:が|は)それぞれ({LIST}){WAS}", SEEN)
def _(m):
    t, v = m[1].split("、"), m[2].split("、")
    if len(t) != len(v):
        raise CannotRead(f"時刻は{len(t)}個、観測値は{len(v)}個で、数が合いません")
    return [("観測", a, b) for a, b in zip(t, v)]


@rule(rf"({N}){COUNTER}は、?(-?{N}){WAS}", SEEN, NEXT)
def _(m):
    return [("数え方", m[2]), ("観測", m[1], m[3])]


@rule(rf"t=(-?{N})の値(?:(?:を|が|は)?(?:一意に|1つに)?(?:確定できる|決められる|決まる|分かる)か(?:どうか)?(?:{VERB})?|{ASK})", SEEN)
def _(m):
    return [key("求める", m[1]), goal(SEEN)]


@rule(rf"({N}){COUNTER}(?:の値)?(?:(?:を|が|は)(?:一意に|1つに)?(?:確定できる|決められる|決まる|分かる)か(?:どうか)?(?:{VERB})?|{ASK})", SEEN)
def _(m):
    return [("数え方", m[2]), key("求める", m[1]), goal(SEEN)]


@rule(rf"(?:確定できない|決められない|決まらない)場合は、?観測済みの値には一致し、?t=(-?{N})では(?:異なる|違う)値を出す規則を2つ{VERB}", SEEN)
def _(m):
    return [key("求める", m[1]), given("決まらなければ、違う値になる規則を2つ出す")]


@rule(rf"規則は([0-9]{{1,2}}次式){IS}", SEEN)
def _(m):
    return [key("規則", m[1])]


@rule(rf"(?:これまで|過去|今まで)の[^0-9、。は]{{1,10}}は、?({LIST}){WAS}", NEXT)
def _(m):
    return [key("値", m[1])]


fact(rf"次(?:の値|の回|の記録|の数)?を予測(?:する|して)(?:ください|下さい|ほしい)?|次(?:の値|の回|の記録|の数)?は(?:いくつ|いくら|何|どのくらい)に?なりそう(?:ですか|か)?", [NEXT],
     key("求める", "次"), goal(NEXT))


@rule(rf"({P})の見込みで入る範囲(?:も|を){VERB}", NEXT)
def _(m):
    return [key("入る見込み", m[1])]


# ---------------------------------------------------------------- 検定

HAPPEN = r"(?:が出る|が当たる|が起きる|が成功する|になる|の)"
REJECT = r"(?:棄てられる|捨てられる|棄却できる)か(?:どうか)?"


@rule(rf"(?:[^0-9、。]{{1,12}}?を)?({N})回(?:投げて|投げたら|振って|振ったら|引いて|引いたら|試して|試したら|行って|やって)、?([^、。]{{1,12}}?)(?:が|は)({N})回(?:出た|当たった|起きた|成功した|あった|だった)", TEST)
def _(m):
    return [key("回数", m[1]), ("事柄", m[2]), key("当たり", m[3])]


@rule(rf"([^、。]{{1,12}}?){HAPPEN}割合(?:は|が)({P})(以下|以上)?(?:という|だという|である)?(?:帰無)?仮説(?:を|が){REJECT}(?:{VERB})?", TEST)
def _(m):
    return [("事柄", m[1]), key("帰無仮説", f"割合は{m[2]}{m[3] or ''}"), goal(TEST)]


@rule(rf"(?:帰無)?仮説は、?「?([^、。「」]{{1,12}}?){HAPPEN}割合(?:は|が)({P})(以下|以上)?」?{IS}", TEST)
def _(m):
    return [("事柄", m[1]), key("帰無仮説", f"割合は{m[2]}{m[3] or ''}")]


fact(rf"(?:この)?(?:帰無)?仮説(?:を|が){REJECT}(?:{VERB})?", [TEST], goal(TEST))


@rule(rf"(?:棄却の線|有意水準)は、?({P}){IS}", TEST, NEXT)
def _(m):
    return [key("棄却の線", m[1])]


# ---------------------------------------------------------------- 条件変更

@rule(rf"{REF}の制限時間を、?({T})に{CHANGE_TO}", CHANGE)
def _(m):
    return [("もと", m[1]), key("制限時間", m[2]), goal(CHANGE)]


@rule(rf"{REF}(?:の|で)、?同時に(?:できる|処理できる|進められる)(?:作業の)?数を、?({N})に{CHANGE_TO}", CHANGE)
def _(m):
    return [("もと", m[1]), key("同時に", m[2]), goal(CHANGE)]


@rule(rf"{REF}で選んだ{SET}が、?新しい制限(?:時間)?(?:を満たす|に入る|に収まる)か(?:どうか)?も?(?:{VERB})?", CHANGE)
def _(m):
    return [("もと", m[1]), given("前の答えが使えるかも見る")]



# ---------------------------------------------------------------- 作業選択の条件

@rule(r"([^、。]+?)は、?(?:一緒に|同時に|両方(?:は|とも)?)(?:選べない|選べません|選ばない|選択できない|入れられない|入れない)", PICK)
def _(m):
    return [("条件", "一緒に選べない", m[1])]


@rule(r"([^、。]+?)は、?必ず(?:選ぶ|選びます|入れる|入れます|やる|やります|行う)", PICK)
def _(m):
    return [("条件", "必ず選ぶ", m[1])]


@rule(r"([^、。]+?)は、?(?:選ばない|選びません|選べない|選べません|入れない|やらない|やりません)", PICK)
def _(m):
    return None if re.search("一緒|同時|両方", m[1]) else [("条件", "選ばない", m[1])]


@rule(r"([^、。]+?)を(?:選ぶなら|選ぶときは|選ぶ場合は|選んだら|選んだときは|選んだ場合は)、?([^、。]+?)も(?:必ず)?(?:選ぶ|選びます|選ばなければならない|選ぶこと)", PICK)
def _(m):
    return [("条件", "選ぶなら", f"{m[1]}、{m[2]}")]


@rule(rf"(?:選べるのは|選ぶのは|選べる作業は|選ぶ作業は)、?({N})(?:個|つ)まで{IS}|({N})(?:個|つ)まで(?:しか)?(?:選べる|選べます|選ぶ)", PICK)
def _(m):
    return [key("個数", m[1] or m[2])]


# ---------------------------------------------------------------- 文章で聞く、新しい種類の問題

ASK2 = rf"(?:(?:は|って)(?:何|なに|いくつ|いくら|どれ|どれくらい|どのくらい)?(?:ですか|でしょうか|になりますか|になる|か)?|を?{VERB})?"
NL = rf"{N}(?:(?:、|と){N})+"


def numbers(text):
    return "、".join(x for x in re.split("、|と", text) if x)


@rule(rf"({N})を({N})で割った(?:とき|時)?の?(商と)?余り{ASK2}|({N})÷({N})の(商と)?余り{ASK2}", INT)
def _(m):
    a, b, both = (m[1], m[2], m[3]) if m[1] else (m[4], m[5], m[6])
    return [key("求める", "商と余り" if both else "余り"), key("数", f"{a}、{b}"), goal(INT)]


@rule(rf"({N})(?:は|が)素数(?:です)?か(?:どうか)?(?:を?{VERB})?|({N})(?:は|って)素数(?:ですか|なの)?", INT)
def _(m):
    return [key("求める", "素数か"), key("数", m[1] or m[2]), goal(INT)]


@rule(rf"({N})を素因数分解(?:する|して|すると|せよ)(?:ください|下さい)?(?:どうなる(?:か|ですか)?)?|({N})の素因数分解{ASK2}", INT)
def _(m):
    return [key("求める", "素因数分解"), key("数", m[1] or m[2]), goal(INT)]


@rule(rf"({N})の約数(?:を)?(?:全部|すべて|ぜんぶ)?{ASK2}", INT)
def _(m):
    return [key("求める", "約数"), key("数", m[1]), goal(INT)]


@rule(rf"({NL})の(最大公約数|最小公倍数){ASK2}", INT)
def _(m):
    return [key("求める", m[2]), key("数", numbers(m[1])), goal(INT)]


EQ_BODY = r"[0-9a-zA-Z.,+\-*/×÷^()=<>≦≧≤≥⁰¹²³⁴⁵⁶⁷⁸⁹ ]+"


@rule(rf"(?:方程式|不等式|連立方程式)?、?({EQ_BODY}(?:、{EQ_BODY})*?)(?:を解いて|を解く|を解け|を解くと|の解{ASK2}|を満たす([a-zA-Z])(?:の値)?{ASK2}|(?:の|のとき|なら)、?([a-zA-Z])(?:の値)?{ASK2})(?:ください|下さい)?", EQ)
def _(m):
    parts = m[1].split("、")
    if not all(re.search("[a-zA-Z]", x) and re.search("[=<>≦≧≤≥]", x) for x in parts):
        return None
    asked = m[2] or m[3]
    if asked and not any(asked in x for x in parts):
        return None
    return [*[key("式", x) for x in parts], goal(EQ)]


DICE = r"(?:サイコロ|さいころ)"


@rule(rf"{DICE}を、?({N})(?:個|回|つ)(?:同時に)?(?:振る|振って|振った|ふる|ふって|投げる|投げて)(?:とき|時)?(?:に|、)?", PROB)
def _(m):
    return [key("サイコロ", m[1])]


@rule(rf"(?:コイン|硬貨)を、?({N})(?:回|枚)(?:同時に)?(?:投げる|投げて|投げた|トスする|トスして)(?:とき|時)?(?:に|、)?", PROB)
def _(m):
    return [key("コイン", m[1])]


@rule(rf"({N})本のくじ(?:の中|のうち)?に?、?当たり(?:くじ)?(?:が|は)({N})本(?:ある|あります|入っている|入っています|含まれる|含まれている)?", PROB)
def _(m):
    return [key("くじ", m[1]), key("当たり", m[2])]


@rule(rf"({N})本中({N})本(?:が)?当たりの(?:くじ|クジ)(?:が(?:ある|あります))?", PROB)
def _(m):
    return [key("くじ", m[1]), key("当たり", m[2])]


@rule(rf"(?:(?:その|この)?(?:くじ|クジ)(?:を|から)、?)?({N})本(?:を)?(同時に)?(?:引く|引いて|ひく|ひいて)(?:とき|時|と)?", PROB)
def _(m):
    return [key("引く", m[1])] + ([key("引き方", "戻さない")] if m[2] else [])


@rule(rf"({N})本中({N})本(?:が)?当たりの(?:くじ|クジ)(?:を|から)、?({N})本(?:を)?(同時に)?(?:引く|引いて|ひく|ひいて)(?:とき|時|と)?", PROB)
def _(m):
    return [key("くじ", m[1]), key("当たり", m[2]), key("引く", m[3])] + ([key("引き方", "戻さない")] if m[4] else [])


fact(r"引いた(?:くじ|クジ)は(?:元に)?戻さない|(?:くじ|クジ)は戻さずに引く|戻さずに引く", [PROB], key("引き方", "戻さない"))
fact(r"引いた(?:くじ|クジ)は(?:毎回)?(?:元に)?戻す|1本ずつ(?:元に)?戻して引く|戻してから次を引く", [PROB], key("引き方", "戻す"))

CHANCE = rf"(?:になる|が出る|出る|となる)?確率{ASK2}"
EVENTS = (
    (rf"(?:目の)?合計が({N})(以上|以下|未満|より大きい|より小さい)?", lambda m: f"合計が{m[1]}{m[2] or ''}"),
    (r"(?:全部|すべて|全て)(?:が)?同じ目|ぞろ目|ゾロ目", lambda m: "全部同じ目"),
    (r"(?:全部|すべて|全て)(?:が)?(?:違う|異なる)目", lambda m: "全部違う目"),
    (r"(?:少なくとも1(?:個|回|つ)は|1(?:個|回|つ)以上)([1-6])(?:の目)?が|([1-6])(?:の目)?が少なくとも1(?:個|回|つ)", lambda m: f"{m[1] or m[2]}が少なくとも1個"),
    (r"([1-6])(?:の目)?が1(?:個|回|つ)も出ない", lambda m: f"{m[1]}が1個も出ない"),
    (rf"([1-6])(?:の目)?がちょうど({N})(?:個|回|つ)", lambda m: f"{m[1]}がちょうど{m[2]}個"),
    (rf"(表|裏)が(ちょうど)?({N})回(以上|以下)?", lambda m: f"{m[1]}がちょうど{m[3]}回" if not m[4] else f"{m[1]}が{m[3]}回{m[4]}"),
    (r"少なくとも1回(?:は)?(表|裏)が|(表|裏)が少なくとも1回", lambda m: f"{m[1] or m[2]}が少なくとも1回"),
    (r"少なくとも1本(?:は)?当たる|1本以上当たる", lambda m: "少なくとも1本当たる"),
    (rf"(?:ちょうど)?({N})本(?:だけ)?当たる", lambda m: f"ちょうど{m[1]}本当たる"),
    (r"(?:2本とも|全部|すべて|全て)当たる", lambda m: "全部当たる"),
    (r"1本も当たらない|(?:全部|すべて|2本とも)(?:はずれる|外れる|はずれ|外れ)", lambda m: "1本も当たらない"),
)
for _pattern, _make in EVENTS:
    @rule(rf"(?:{_pattern}){CHANCE}", PROB)
    def _(m, make=_make):
        return [key("求める", make(m)), goal(PROB)]

UNITS_IN_LIST = r"点|円|人|個|回|kg|g|cm|m|分|秒|歳|度|℃|本|冊|枚"
LISTU = rf"-?{N}(?:{UNITS_IN_LIST})?(?:、-?{N}(?:{UNITS_IN_LIST})?)+"
STAT_WORDS = {"合計": "合計", "平均": "平均", "平均値": "平均", "中央値": "中央値", "最大": "最大", "最大値": "最大", "最小": "最小", "最小値": "最小",
              "最頻値": "最頻値", "分散": "分散", "標準偏差": "標準偏差", "範囲": "範囲"}
STAT_W = "|".join(sorted(STAT_WORDS, key=len, reverse=True))


def plain_list(text):
    """「70点、80点、90点」を「70、80、90」にする。単位がそろっていなければ None(値の一覧としては読まない)。"""
    units = [re.sub(rf"^-?{N}", "", x) for x in text.split("、")]
    if len(set(units)) > 1:
        return None
    return "、".join(x[:len(x) - len(u)] if u else x for x, u in zip(text.split("、"), units))


@rule(rf"({LISTU})の({STAT_W}){ASK2}", STAT)
def _(m):
    values = plain_list(m[1])
    return values and [key("値", values), key("求める", STAT_WORDS[m[2]]), goal(STAT)]


@rule(rf"[^0-9、。]{{1,15}}?は、?({LISTU}){WAS}", STAT)
def _(m):
    values = plain_list(m[1])
    return values and [key("値", values)]


@rule(rf"(?:その|これらの|この|これの|それらの)?(?:値の|数の|点数の|記録の)?({STAT_W}){ASK2}", STAT)
def _(m):
    return [key("求める", STAT_WORDS[m[1]]), goal(STAT)]


DT = r"[0-9]{1,4}年[0-9]{1,2}月[0-9]{1,2}日|[0-9]{1,4}/[0-9]{1,2}/[0-9]{1,2}"


@rule(rf"({DT})は、?何曜日(?:ですか|でしたか|だった|でしょうか|か|になる)?|({DT})の曜日{ASK2}", DAY)
def _(m):
    return [key("求める", "曜日"), key("日", m[1] or m[2]), goal(DAY)]


@rule(rf"({DT})から、?({DT})まで(?:は|って)?、?(?:何日|何日間|何日ある|の日数)(?:ですか|あります|ありますか|か|を?{VERB})?", DAY)
def _(m):
    return [key("求める", "日数"), key("日", m[1]), key("終わりの日", m[2]), goal(DAY)]


@rule(rf"({DT})の({N})日(後|前)(?:は|って)?(?:何月何日|いつ|何日|何曜日|何年何月何日)?(?:ですか|でしょうか|か)?", DAY)
def _(m):
    return [key("求める", f"何日{m[3]}"), key("日", m[1]), key("日数", m[2]), goal(DAY)]


@rule(r"([0-9]{1,4})年は、?(?:うるう年|閏年)(?:ですか|か|かどうか|なの)?(?:を?" + VERB + ")?", DAY)
def _(m):
    return [key("求める", "うるう年"), key("年", m[1]), goal(DAY)]


QTY = rf"(?:(?:秒速|分速|時速){N}(?:km|m)|(?:{N}(?:{UNIT_RE}))+)"


@rule(rf"({QTY})は、?(?:何|なん)({UNIT_RE})(?:ですか|か|になりますか|になる|でしょうか)?|({QTY})を、?({UNIT_RE})に(?:直して|直すと|すると|換算して|換算すると|変換して)(?:ください|下さい)?(?:何|いくつ)?(?:ですか)?", UNIT)
def _(m):
    return [key("量", m[1] or m[3]), key("求める", m[2] or m[4]), goal(UNIT)]


@rule(rf"({QTY})は、?(秒速|分速|時速)(?:何|なん)(km|m)(?:ですか|か)?", UNIT)
def _(m):
    return [key("量", m[1]), key("求める", m[2] + m[3]), goal(UNIT)]


SPD = rf"(?:時速|分速|秒速){N}(?:km|m)"
DIST = rf"{N}(?:km|m)(?:{N}m)?"
MOVE = r"(?:走る|進む|歩く|走った|進んだ|歩いた|移動する|移動した)"


@rule(rf"({SPD})で、?({T}){MOVE}と、?(?:何(?:km|m)(?:進む|進みます|走る|走ります|歩く|歩きます|になる)?(?:か|ですか)?|道のり{ASK2}|どれだけ進む(?:か|ですか)?)", SPEED)
def _(m):
    return [key("速さ", m[1]), key("時間", m[2]), key("求める", "道のり"), goal(SPEED)]


@rule(rf"({DIST})を、?({SPD})で{MOVE}と、?(?:何時間|何分|何秒|どのくらい|どれくらい|何時間何分)(?:かかる|かかります)?(?:か|ですか)?", SPEED)
def _(m):
    return [key("道のり", m[1]), key("速さ", m[2]), key("求める", "時間"), goal(SPEED)]


@rule(rf"({DIST})を、?({T})で{MOVE}(?:ときの|時の|と)?、?(?:速さ|時速|分速|秒速)(?:は|を)?(?:何km|何m|いくつ)?(?:ですか|か|求めて|教えて)?(?:ください)?", SPEED)
def _(m):
    return [key("道のり", m[1]), key("時間", m[2]), key("求める", "速さ"), goal(SPEED)]


@rule(rf"{NAME}は、?({N})(人|回|件|個|日|本)(?:中|のうち)、?({N})\3(?:が|で|は)?([^、。0-9]{{0,15}})", CMP)
def _(m):
    if NOT_NAME.search(m[1]) or JOINED.search(m[1]):
        return None
    return [("組", m[1], m[2], m[4], m[3]), ("事柄", m[5] or "(書いてない)")]


@rule(rf"(?:([^、。]{{1,12}}?)の)?(?:[^、。]{{1,10}}?(?:割合|率)に|(?:割合|率)に)?差(?:が|は)?(?:ある|あります)(?:と言える)?か(?:どうか)?(?:を?{VERB})?", CMP)
def _(m):
    return [goal(CMP)]


# ---------------------------------------------------------------- 計算の文(ルート・円周率・図形・割合)

def unit_of(*texts):
    us = {re.sub(rf"^{N}", "", t) for t in texts}
    if len(us) > 1:
        raise CannotRead(f"長さの単位がそろっていません({'・'.join(sorted(us))})")
    return us.pop()


LEN = rf"{N}(?:cm|m|mm|km)?"


def shape(formula_text, unit, power, note=None):
    facts = [key("式", formula_text), goal(CALC)]
    if unit:
        facts.append(given(f"答えの単位は {unit}{'²' if power == 2 else '³' if power == 3 else ''}"))
    if note:
        facts.append(given(note))
    return facts


def bare(t):
    return re.sub(r"(cm|mm|km|m)$", "", t)


@rule(rf"(?:ルート|√)\(?({N})\)?の?(?:値)?{ASK2}|({N})の(?:正の)?平方根{ASK2}", CALC)
def _(m):
    if m[2]:
        return [key("式", f"√{m[2]}"), goal(CALC), given(f"平方根は √{m[2]} と -√{m[2]} の2つ。ここでは正の方を計算する")]
    return [key("式", f"√{m[1]}"), goal(CALC)]


@rule(rf"円周率(?:を|は)?、?(?:小数第?({N})位まで|({N})桁(?:目)?まで)?{ASK2}", CALC)
def _(m):
    out = [key("式", "π"), goal(CALC)]
    return out + ([key("けた", m[1] or m[2])] if (m[1] or m[2]) else [])


@rule(rf"(半径|直径)(?:が)?({LEN})の円の(面積|円周|周りの長さ|周の長さ|周囲の長さ){ASK2}", CALC)
def _(m):
    r = bare(m[2]) if m[1] == "半径" else f"({bare(m[2])}÷2)"
    u = unit_of(m[2])
    if m[3] == "面積":
        return shape(f"{r}^2×π", u, 2)
    return shape(f"2×{r}×π", u, 1)


@rule(rf"(半径|直径)(?:が)?({LEN})の球の(体積|表面積){ASK2}", CALC)
def _(m):
    r = bare(m[2]) if m[1] == "半径" else f"({bare(m[2])}÷2)"
    return shape(f"4÷3×π×{r}^3" if m[3] == "体積" else f"4×π×{r}^2", unit_of(m[2]), 3 if m[3] == "体積" else 2)


@rule(rf"底辺(?:が)?({LEN})、?高さ(?:が)?({LEN})の三角形の面積{ASK2}", CALC)
def _(m):
    return shape(f"{bare(m[1])}×{bare(m[2])}÷2", unit_of(m[1], m[2]), 2)


@rule(rf"(?:縦|たて)(?:が)?({LEN})、?(?:横|よこ)(?:が)?({LEN})の長方形の面積{ASK2}", CALC)
def _(m):
    return shape(f"{bare(m[1])}×{bare(m[2])}", unit_of(m[1], m[2]), 2)


@rule(rf"1辺(?:が|の長さが)?({LEN})の(正方形の面積|立方体の体積){ASK2}", CALC)
def _(m):
    return shape(f"{bare(m[1])}^{2 if m[2].startswith('正方形') else 3}", unit_of(m[1]), 2 if m[2].startswith("正方形") else 3)


@rule(rf"上底(?:が)?({LEN})、?下底(?:が)?({LEN})、?高さ(?:が)?({LEN})の台形の面積{ASK2}", CALC)
def _(m):
    return shape(f"({bare(m[1])}+{bare(m[2])})×{bare(m[3])}÷2", unit_of(m[1], m[2], m[3]), 2)


@rule(rf"直角をはさむ2辺(?:の長さ)?が({LEN})と({LEN})の直角三角形の斜辺(?:の長さ)?{ASK2}", CALC)
def _(m):
    return shape(f"√({bare(m[1])}^2+{bare(m[2])}^2)", unit_of(m[1], m[2]), 1, "三平方の定理(斜辺² = 2辺の2乗の和)を使う")


YEN = rf"(?:{N}(?:万)?{N}?)円"


@rule(rf"({N})(円|人|個|点|kg|g|m|cm)?は、?({N})\2?の何(%|割|パーセント)(?:ですか|か|になりますか)?", CALC)
def _(m):
    if m[4] == "割":
        return [key("式", f"{m[1]}÷{m[3]}×10"), goal(CALC), given("答えは割(1割 = 10%)")]
    return [key("式", f"{m[1]}÷{m[3]}×100"), goal(CALC), given("答えは%")]


@rule(rf"({N})円が、?({N})円になったら、?何(%|パーセント)(引き|オフ|安くなった|値下がり|上がった|値上がり|高くなった)(?:ですか|か|したか)?", CALC)
def _(m):
    down = m[4] in ("引き", "オフ", "安くなった", "値下がり")
    return [key("式", f"({m[1]}-{m[2]})÷{m[1]}×100" if down else f"({m[2]}-{m[1]})÷{m[1]}×100"), goal(CALC), given("答えは%")]


@rule(rf"(?:消費)?税(?:率)?({N})%(?:で|のとき)、?税込み?({N})円の税抜き(?:価格|の値段|の金額)?{ASK2}|税込み?({N})円の税抜き(?:価格|の値段|の金額)?(?:は)?、?(?:消費)?税(?:率)?({N})%(?:のとき|なら|で)?(?:は|って)?(?:いくら)?(?:ですか|か)?", CALC)
def _(m):
    rate, price = (m[1], m[2]) if m[1] else (m[4], m[3])
    return [key("式", f"{price}×100÷(100+{rate})"), goal(CALC), given(f"消費税{rate}%を含む値段から、税を抜く")]


@rule(rf"({N})円の税込み(?:価格|の値段|の金額)?(?:は)?、?(?:消費)?税(?:率)?({N})%(?:のとき|なら|で)?(?:は|って)?(?:いくら)?(?:ですか|か)?|(?:消費)?税(?:率)?({N})%(?:で|のとき)、?({N})円の税込み(?:価格|の値段|の金額)?{ASK2}", CALC)
def _(m):
    price, rate = (m[1], m[2]) if m[1] else (m[4], m[3])
    return [key("式", f"{price}×(100+{rate})÷100"), goal(CALC), given(f"消費税{rate}%を足す")]


# ---------------------------------------------------------------- 「〜と〜を示す」の形(目的と、出してほしい物)

GOALS = [(re.compile(x), k) for x, k in (
    (rf"(?:(?:合計で?|全部で)?({T})以内(?:で|に)、?)?(?:合計)?{POINT}(?:の合計)?が(?:{MOST}(?:高く|多く|大きく)|最大に|最高に)なる(?:{SET}|作業)", PICK),
    (rf"(?:(?:合計で?|全部で)?({T})以内(?:で|に)、?)?{MOST}{POINT}(?:の合計)?が(?:高い|多い|大きい)(?:{SET}|作業)", PICK),
    (rf"(?:(?:合計で?|全部で)?({T})以内(?:で|に)、?)?(?:合計)?{POINT}(?:の合計)?が{MOST}(?:高い|多い|大きい)(?:{SET}|作業)", PICK),
    (rf"{EVERY}(?:の作業)?(?:を|が)?(?:終える|終わる|終わらせる|済ませる)(?:までの|のにかかる)?(?:最短の?時間|{MOST}(?:早い|短い)時間)", PLAN),
    (rf"{MOST}(?:早く|短く)(?:{EVERY})?終わる(?:計画|順番|やり方|予定)", PLAN),
    (rf"(?:完了|{EVERY}?終わる)まで(?:の|にかかる)(?:最短・最長時間|最短時間と最長時間|最短と最長の時間)", RANGE))]
OUTPUTS = {re.compile(x): frozenset(k) for x, k in (
    (r"計算方法|検算結果|検算", [CALC]),
    (rf"選んだ作業|(?:新しい)?最適な{SET}|{SET}|合計時間|合計得点|得点|最大と判断した根拠", [PICK, CHANGE]),
    (r"各作業の開始・終了時刻|開始・終了時刻|始まりと終わりの時刻|その時間より短くできない根拠", [PLAN]),
    (r"根拠|理由", ALL_KINDS))}
fact(r"結果は(?:既約分数|分数)で(?:示す|出す|書く)|整数の全桁を(?:示す|出す|書く)", [CALC], given("丸めず、全部のけたを書く"))


@rule(rf"(.+?)({ASK})?", *ALL_KINDS)
def _(m):
    """「A、B、Cと、Dを示す」。1つでも知らない物が混じっていたら読まない。"""
    pieces = re.split(r"(、|と、?|および)", m[1])     # 「最大と判断した根拠」のように、言葉の中の「と」もある

    def go(i):
        if i >= len(pieces):
            return ALL_KINDS, []
        for j in range(len(pieces), i, -2):
            x = "".join(pieces[i:j])
            one = noun(x, m[2])
            rest = one and go(j + 1)
            if rest and one[0] & rest[0]:
                return one[0] & rest[0], one[1] + rest[1]
        return None
    return go(0)


def noun(x, asked):
    for g, kind in GOALS:
        m = g.fullmatch(x)
        if m:
            return frozenset([kind]), [goal(kind)] + ([key("制限時間", m[1])] if g.groups and m[1] else [])
    kinds = next((k for o, k in OUTPUTS.items() if o.fullmatch(x)), None)
    return (kinds, [given(f"{x}を出す")]) if kinds and asked else None


# ---------------------------------------------------------------- 計算の文

UNITS = (("兆", 10 ** 12), ("億", 10 ** 8), ("万", 10 ** 4), ("千", 1000), ("百", 100))
JN = rf"(?:{N}(?:兆|億|万|千|百))*(?:{N})?"
WORDS = {"たす": "+", "足す": "+", "プラス": "+", "ひく": "-", "引く": "-", "マイナス": "-", "かける": "×", "掛ける": "×", "わる": "÷", "割る": "÷"}
STEPS = ((rf"({JN})(円?)に({JN})(円?)を(?:たす|足す|たした|足した)", "+"), (rf"({JN})(円?)から({JN})(円?)を(?:ひく|引く|ひいた|引いた)", "-"),
         (rf"({JN})(円?)に({JN})()を(?:かける|掛ける|かけた|掛けた)", "×"), (rf"({JN})(円?)を({JN})()で(?:わる|割る|わった|割った)", "÷"))
CALC_END = re.compile(
    r"(?:(?:は|って)(?:何|なに|いくつ|いくら)?(?:ですか|になりますか|になる|か)?|=|"
    r"(?:の答え)?を(?:計算する|計算して|求める|求めて|出して|教えて)(?:ください|下さい|ほしい)?|の答えは(?:何|いくつ|いくら)?(?:ですか|か)?)?$")


def big_number(s):
    """「1億2000万」「3千5百」「1.5万」を数字だけに直す。大きい単位から順でなければ None。"""
    total, last, rest = 0, None, s
    if not s:
        return None
    for unit, size in UNITS:
        m = re.match(rf"({N}){unit}", rest)
        if m:
            part = number(m[1])
            if last is not None and part * size >= last:
                return None
            total, last, rest = total + part * size, size, rest[m.end():]
            if part.denominator != 1 and rest:
                return None
    if rest:
        if not re.fullmatch(N, rest) or (last is not None and (number(rest) >= last or "." in rest)):
            return None
        total += number(rest)
    return show(total)


def formula(s):
    """計算の文を、記号の式に直す。読めなければ None。"""
    s = re.sub(r"^十進数を厳密な値として扱った、", "", s)
    s = s[:CALC_END.search(s).start()].replace("ルート", "√")
    if re.fullmatch(r"[0-9.,+\-*/×÷^() √π⁰¹²³⁴⁵⁶⁷⁸⁹]+", s):
        if re.fullmatch(r"[0-9]{4}([-/])[0-9]{1,2}\1[0-9]{1,2}", s) or not re.search(r"[0-9)π]\s*[+\-*/×÷^]|[√π⁰¹²³⁴⁵⁶⁷⁸⁹]", s):
            return None                            # 日付や、ただの数
        return s
    m = re.fullmatch(rf"({JN})円?の(?:({N})(%|割)(引き|オフ|割引|増し)?|({N})倍|([0-9]+)分の([0-9]+)|([0-9]+)乗)", s)
    if m:
        x = big_number(m[1])
        if x is None:
            return None
        if m[2]:
            rate = show(number(m[2]) * (10 if m[3] == "割" else 1))
            if m[4] in ("引き", "オフ", "割引"):
                if number(rate) > 100:
                    raise CannotRead(f"{rate}%の割引は100%をこえているので、読み間違いか書き間違いかもしれません")
                return f"{x}×(100-{rate})÷100"
            return f"{x}×(100+{rate})÷100" if m[4] else f"{x}×{rate}÷100"
        return f"{x}×{m[5]}" if m[5] else f"{x}×{m[7]}÷{m[6]}" if m[6] else f"{x}^{m[8]}"
    for pattern, sign in STEPS:
        m = re.fullmatch(pattern + "(?:数|答え|と)?", s)
        if m and big_number(m[1]) and big_number(m[3]) and (sign in "×÷" or m[2] == m[4]):
            return big_number(m[1]) + sign + big_number(m[3])
    parts = re.split("(" + "|".join(WORDS) + ")", s)
    if len(parts) < 3:
        return None
    values, signs = parts[::2], [WORDS[w] for w in parts[1::2]]
    yen = [v.endswith("円") for v in values]
    numbers = [big_number(v[:-1] if y else v) for v, y in zip(values, yen)]
    if None in numbers:
        return None
    if {"+", "-"} & set(signs) and {"×", "÷"} & set(signs):
        raise CannotRead(f"「{s}」は、どちらを先に計算するか決められません。「1+2×3」か「(1+2)×3」のように、記号とかっこで書いてください")
    if any(yen) and not all(yen) if {"+", "-"} & set(signs) else any(yen[1:]):
        raise CannotRead(f"「{s}」は、円が付く数と付かない数の組み合わせがおかしいので読めません")
    return "".join(a + b for a, b in zip(numbers, signs + [""]))


# ---------------------------------------------------------------- 文を読む

def tidy(line):
    s = line.translate(TO_HALF).replace("〜", "~").strip()
    s = re.sub(r"^(?:[-*]\s+|・\s*)", "", s)
    s = re.sub(r"(?<=[^\x00-\x7f])\s+|\s+(?=[^\x00-\x7f])", "", s)        # 数字どうしの間の空きは残す(1 2 を 12 にしない)
    return re.sub(rf"({N})時間半", lambda m: f"{m[1]}時間30分" if "." not in m[1] else m[0], s)


def sentences(p):
    for no, raw in p.lines:
        for s in re.split(r"[。?]", tidy(raw)):
            if s.strip():
                yield no, re.sub(r"^(?:また|なお|そして|それと|あと|次に|まず)、", "", s.strip())


def match_rules(s):
    found = []
    for pattern, kinds, f in RULES:
        m = pattern.fullmatch(s)
        got = f(m) if m else None
        if got:
            found.append((kinds, tuple(got)) if isinstance(got, list) else (frozenset(got[0]), tuple(got[1])))
    calc = formula(s)
    if calc:
        found.append((frozenset([CALC]), (key("式", calc), goal(CALC))))
    return found


def readings(s):
    """文の読み方を全部集める。「、」で区切った1つ1つが、それだけで読めるときも含む。"""
    pieces = s.split("、")
    memo = {len(pieces): [(ALL_KINDS, ())]}
    for i in range(len(pieces) - 1, -1, -1):
        out = []
        for j in range(i + 1, len(pieces) + 1):
            if not memo.get(j) or (j - i > 12 and (i, j) != (0, len(pieces))):
                continue
            for k1, f1 in match_rules("、".join(pieces[i:j])):
                for k2, f2 in memo[j]:
                    if k1 & k2 and (k1 & k2, f1 + f2) not in out:
                        out.append((k1 & k2, f1 + f2))
        memo[i] = out[:50]
    return memo[0]


SAME_COLUMN = {"得られる得点": "得点", "開始に必要な条件": "先に終える作業", "観測値": "値"}
TABLE_KINDS = ((("作業", "所要時間", "得点"), {PICK}), (("作業", "所要時間", "先に終える作業"), {PLAN}), (("作業", "所要時間"), {PICK, PLAN}),
               (("段階", "回数", "最短", "最長"), {RANGE}), (("時刻", "値"), {SEEN, NEXT}))


def translate(p, problems):
    """文章の問題を、決まった形の問題に直す。戻り値: (問題, 読み取りの説明)"""
    if any(k != "メモ" for k, _, _ in p.keys):
        raise CannotRead("「種類」が書いてありません(文章で書くときは、「見出し: 中身」の行を混ぜないでください)")
    kinds = ALL_KINDS
    header = [SAME_COLUMN.get(h, h) for h in p.header or []]
    if header:
        kinds = next((frozenset(k) for cols, k in TABLE_KINDS if sorted(cols) == sorted(header)), None)
        if kinds is None:
            raise CannotRead(f"表の列「{'・'.join(p.header)}」の組み合わせは知りません")
    read, unknown = [], []
    for no, s in sentences(p):
        ways = [(k & kinds, f) for k, f in readings(s) if k & kinds]
        if not ways:
            unknown.append(f"{no}行目: この文は読めません「{s}」")
        read.append((no, s, ways))
    if unknown:
        raise CannotRead(" / ".join(unknown))
    if not read:
        raise CannotRead("何を求めるかが書いてありません")
    possible = []
    for kind in sorted(kinds):
        choice = []
        for no, s, ways in read:
            fs = {tuple(x for x in f if x != goal(kind)) + ((goal(kind),) if goal(kind) in f else ()) for k, f in ways if kind in k}
            if len(fs) > 1:
                raise CannotRead(f"{no}行目: 読み方が2通りあるので決められません「{s}」")
            choice.append(fs.pop() if fs else None)
        if None not in choice and any(goal(kind) in f for f in choice):
            possible.append((kind, [x for f in choice for x in f]))
    if not possible:
        raise CannotRead("1つ1つの文は読めましたが、何を求める問題か、1つに決められません(求める物の文が無いか、別の種類の文が混じっています)")
    if len(possible) > 1:
        raise CannotRead("問題の種類が2つ以上に読めるので決められません: " + "・".join(k for k, _ in possible))
    return build(p, problems, header, *possible[0])


def build(p, problems, header, kind, facts):
    new = Problem(p.name, keys=[("種類", kind, 0)])
    told, givens, words = {}, [], {}

    def once(box, name, value):
        if box.setdefault(name, value) != value:
            raise CannotRead(f"「{name}」が2通り書いてあります(「{box[name]}」と「{value}」)")
    rows = {}
    if header:
        at = header.index("作業") if "作業" in header else 0
        for cells, no in p.rows:
            if cells[at] in rows:
                raise CannotRead(f"{no}行目: 「{cells[at]}」が表に2回あります")
            rows[cells[at]] = dict(zip(header, cells))
    from_table = bool(rows)
    conds, groups = [], {}
    for f in facts:
        if f[0] == "条件":
            if f[1:] not in conds:
                conds.append(f[1:])
        elif f[0] == "組":
            if groups.setdefault(f[1], f[2:]) != f[2:]:
                raise CannotRead(f"「{f[1]}」の数が2通り書いてあります")
        elif f[0] == "鍵" and f[1] == "式":
            new.keys.append(("式", f[2], 0))
        elif f[0] == "鍵":
            once(told, f[1], f[2])
        elif f[0] == "前提" and f[1] not in givens:
            givens.append(f[1])
        elif f[0] in ("事柄", "数え方"):
            once(words, f[0], f[1])
        elif f[0] == "もと":
            once(told, "もと", find_base(f[1], p, problems))
        elif f[0] == "まとまり":
            once(words, "まとまり", f[1:])
        elif f[0] == "1つの時間":
            once(words, "1つの時間", f[1:])
        elif f[0] == "観測":
            once(rows.setdefault(f[1], {"時刻": f[1]}), "値", f[2])
        elif f[0] == "行":
            name_column = "段階" if kind == RANGE else "作業"
            if f[1] not in rows and from_table:
                raise CannotRead(f"「{f[1]}」は表にありません")
            r = rows.setdefault(f[1], {name_column: f[1]})
            for column, value in f[2]:
                if column in r:
                    raise CannotRead(f"「{f[1]}」の{column}が2回書いてあります")
                r[column] = value
    for f in facts:
        if f[0] == "後":
            name, need = split_after(f[1], list(rows))
            if "先に終える作業" in rows[name]:
                raise CannotRead(f"「{name}」の先に終える作業が2回書いてあります")
            rows[name]["先に終える作業"] = need
    if "まとまり" in words or "1つの時間" in words:
        if "まとまり" not in words or "1つの時間" not in words:
            raise CannotRead("いくつ処理するかと、1つにかかる時間の、両方が要ります")
        (unit, count, label), (unit2, low, high) = words["まとまり"], words["1つの時間"]
        if unit != unit2:
            raise CannotRead(f"「{unit}」の数と「{unit2}」の時間が書いてあり、同じ物か分かりません")
        if label in rows:
            raise CannotRead(f"「{label}」の時間が2通り書いてあります")
        once(rows, label, {"段階": label, "回数": count, "最短": low, "最長": high})
    if rows:
        new.header = {PICK: ["作業", "所要時間", "得点"], PLAN: ["作業", "所要時間", "先に終える作業"],
                      RANGE: ["段階", "回数", "最短", "最長"], SEEN: ["時刻", "値"], NEXT: ["時刻", "値"]}.get(kind)
        if new.header is None:
            raise CannotRead("この種類の問題では、表や作業の一覧を使いません")
        for name, r in rows.items():
            if kind == PLAN:
                r.setdefault("先に終える作業", "なし")
            missing = [c for c in new.header if c not in r]
            if missing:
                raise CannotRead(f"「{name}」の{'・'.join(missing)}が書いてありません")
            new.rows.append(([r[c] for c in new.header], 0))
    for what, text in conds:
        try:
            got = needed(text, list(rows)) if rows else []
        except CannotRead:
            got = []
        if not got or (what in ("一緒に選べない", "選ぶなら") and len(got) != 2):
            raise CannotRead(f"「{text}」が、どの作業のことか読めません(作業の名前と時間・点数を先に書いてください)")
        new.keys.append((what, "、".join(list(rows)[i] for i in got), 0))
    if groups:
        if kind != CMP or len(groups) != 2:
            raise CannotRead("比べる組は、ちょうど2つ書いてください")
        new.header = ["組", "回数", "当たり"]
        new.rows = [([g, n, k], 0) for g, (n, k, _) in groups.items()]
    new.keys += [(k, v, 0) for k, v in told.items()]
    if sum(k == "式" for k, _, _ in new.keys) > 1 and any(g.startswith(("答えの単位", "答えは", "消費税", "平方根", "三平方")) for g in givens):
        raise CannotRead("単位や前提のついた計算が2つ以上あると、どの前提がどの式のものか分からなくなります。1つずつ聞いてください")
    said = [f"種類は{kind}"] + [f"{k}: {v}" for k, v, _ in new.keys[1:]]
    if groups:
        said += [f"{g}: {n}{u}中 {k}{u}が「{words.get('事柄', '')}」" for g, (n, k, u) in groups.items()]
    if rows and not (from_table and all(set(r) <= set(header) for r in rows.values())):
        said += [" ".join(f"{c}={x}" for c, x in zip(new.header, cells)) for cells, _ in new.rows]
    if givens:
        said.append("前提: " + "、".join(givens))
    return new, said


def split_after(text, names):
    """「おはぎ作りはまとめ」を、作業の名前と照らして「おはぎ作り」と「まとめ」に分ける。1通りに決まらなければ断る。"""
    ways = []
    for m in re.finditer("は、?", text):
        left, right = text[:m.start()], text[m.end():]
        if left in names:
            try:
                needed(right, names)
                ways.append((left, right))
            except CannotRead:
                pass
    if len(ways) != 1:
        raise CannotRead(f"「{text}」の後先が読めません(どちらの作業も、かかる時間を書いてください)")
    return ways[0]


def find_base(ref, p, problems):
    """「課題2」「前の問題」が指す問題の名前。1つに決まらなければ断る。"""
    if ref == "前の問題":
        i = next(i for i, q in enumerate(problems) if q is p)
        if i == 0:
            raise CannotRead("前の問題がありません")
        return problems[i - 1].name
    ref = ref.strip("「」")
    hits = [q.name for q in problems if q is not p and (q.name == ref or q.name.startswith(ref + " "))]
    if len(hits) != 1:
        raise CannotRead(f"「{ref}」という問題が" + ("ありません" if not hits else "2つ以上あります"))
    return hits[0]
