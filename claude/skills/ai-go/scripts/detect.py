#!/usr/bin/env python3
"""AI 語の候補を拾う（ai-go skill）。

使い方:
  detect.py <file>                 型ごとの候補を、場所と抜粋つきで出す
  detect.py --summary <file>       件数と統計だけ
  detect.py --extract <file>       HTML/Markdown から本文だけを取り出して出す（textlint 用）
  detect.py --compare <a> <b>      直す前 a と後 b で、数字・否定・ヘッジの差を出す（直しすぎの点検）
  detect.py --words <tsv> ...      造語辞書を足す（「悪い語<TAB>直す語」。.ai-go-words.txt は自動で探す）

入力: .md / .txt / .html。HTML は <section> ごとに分け、<aside class="notes"> は読み原稿（話す文）として別に扱う。
出力は「候補」。誤検出を含むので、patterns.md の基準で人が判断する。標準ライブラリだけで動く。
"""
from __future__ import annotations

import argparse
import html as htmlmod
import re
import statistics
import sys
from dataclasses import dataclass, field
from pathlib import Path

# ---------------------------------------------------------------- 入力の分解


@dataclass
class Unit:
    label: str            # 「スライド 3」「スライド 3（原稿）」「L12-20」など
    kind: str             # body / heading / spoken
    text: str


def _strip_tags(s: str) -> str:
    s = re.sub(r"<br\s*/?>", "\n", s, flags=re.I)
    s = re.sub(r"</(p|div|li|h[1-6]|tr|td|th|figcaption|section|aside)>", "\n", s, flags=re.I)
    s = re.sub(r"<[^>]+>", "", s)
    s = htmlmod.unescape(s)
    s = re.sub(r"[ \t　]+", " ", s)
    return "\n".join(line.strip() for line in s.splitlines() if line.strip())


def units_from_html(src: str) -> list[Unit]:
    src = re.sub(r"<(style|script|svg)\b.*?</\1>", lambda m: _svg_text(m.group(0)) if m.group(1) == "svg" else "", src, flags=re.S | re.I)
    sections = re.findall(r"<section\b[^>]*>.*?</section>", src, flags=re.S | re.I) or [src]
    out: list[Unit] = []
    for i, sec in enumerate(sections, 1):
        appx = re.search(r'data-appx="([^"]+)"', sec[:300])
        name = f"スライド {i}" + (f"（予備 {appx.group(1)}）" if appx else "") if len(sections) > 1 else "本文"
        notes = re.findall(r"<aside\b[^>]*class=\"[^\"]*notes[^\"]*\"[^>]*>(.*?)</aside>", sec, flags=re.S | re.I)
        body = re.sub(r"<aside\b[^>]*class=\"[^\"]*notes[^\"]*\"[^>]*>.*?</aside>", "", sec, flags=re.S | re.I)
        heads = re.findall(r"<h[12]\b[^>]*>(.*?)</h[12]>", body, flags=re.S | re.I)
        for h in heads:
            out.append(Unit(f"{name} 見出し", "heading", _strip_tags(h).replace("\n", "")))
        body = re.sub(r"<h[12]\b[^>]*>.*?</h[12]>", "", body, flags=re.S | re.I)
        out.append(Unit(name, "body", _strip_tags(body)))
        for n in notes:
            out.append(Unit(f"{name}（原稿）", "spoken", _strip_tags(n)))
    return out


def _svg_text(svg: str) -> str:
    # SVG の <text> は本文として残す（図のラベルも文）
    texts = re.findall(r"<text\b[^>]*>(.*?)</text>", svg, flags=re.S | re.I)
    return "\n".join(_strip_tags(t) for t in texts)


def units_from_markdown(src: str) -> list[Unit]:
    out: list[Unit] = []
    in_code = False
    buf: list[str] = []
    start = 1
    lines = src.splitlines()
    for ln, line in enumerate(lines, 1):
        if line.strip().startswith("```"):
            in_code = not in_code
            continue
        if in_code:
            continue
        if re.match(r"^#{1,6}\s", line):
            if buf:
                out.append(Unit(f"L{start}-{ln - 1}", "body", "\n".join(buf)))
                buf = []
            out.append(Unit(f"L{ln} 見出し", "heading", re.sub(r"^#{1,6}\s*", "", line).strip()))
            start = ln + 1
            continue
        if not buf:
            start = ln
        buf.append(line)
    if buf:
        out.append(Unit(f"L{start}-{len(lines)}", "body", "\n".join(buf)))
    return out


def load_units(path: Path) -> list[Unit]:
    src = path.read_text(encoding="utf-8", errors="replace")
    if path.suffix.lower() in (".html", ".htm") or re.search(r"<section\b|<html\b", src[:5000], re.I):
        return units_from_html(src)
    return units_from_markdown(src)


def sentences(text: str) -> list[str]:
    """文に分ける。句点のない行（スライドの句・表のセル）は行を 1 単位にする。"""
    out: list[str] = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        parts = re.split(r"(?<=[。！？!?])", line)
        out.extend(p.strip() for p in parts if p.strip())
    return out


# ---------------------------------------------------------------- 型

KANJI = r"一-鿿々〆"
EMOJI = re.compile("[\U0001F300-\U0001FAFF☀-➿⭐✅❌]")


@dataclass
class Rule:
    id: str
    name: str
    pattern: re.Pattern | None = None
    kinds: tuple[str, ...] = ("body", "heading", "spoken")
    check: object = None   # (sentence, unit) -> bool  pattern の代わり / 追加条件


def R(rid, name, pat, kinds=("body", "heading", "spoken"), flags=0):
    return Rule(rid, name, re.compile(pat, flags), kinds)


RULES: list[Rule] = [
    R("A1", "誇張・ハイプ語", r"革命的|革新的|画期的|ゲームチェンジャー|パラダイムシフト|最先端の|次世代の|劇的に|飛躍的に"),
    R("A2", "空疎な評価", r"重要な役割|不可欠|極めて重要|計り知れない|注目に値する|欠かせない存在|鍵を握る|鍵となる"),
    R("A3", "「〜を行う」の重ね", r"を行[うっいわ]|を実施(する|した|し)|を実現(する|した|でき)"),
    R("A4", "することができる", r"することが(でき|可能)"),
    R("A6", "無生物主語", r"[がは][^。、]{0,18}(を明らかにした|をもたら[すし]|を可能にす|を可能にし|を決めた|を支え|を生[むん]|につながった)"),
    R("A8", "比喩動詞・擬人化", r"静かに(壊|崩|失)|黙って|側に倒|時間を溶か"),
    R("A9", "具体を装う語", r"解像度|手触り|肌感|腹落ち|言語化|温度感|本質的|落とし込"),
    R("A10", "決まった比喩", r"羅針盤|架け橋|車の両輪|の鍵[だでとは。]|第一歩|土台とな"),
    R("A11", "カタカナ語", r"ソリューション|レバレッジ|インサイト|シームレス|ロバスト|ユースケース|ステークホルダー|エンパワー|コミット(する|し)|アジャイル"),
    R("A12", "曖昧な出典", r"専門家によると|多くの研究で|研究が示す(ように|とおり)|一般に言われ|と言われています"),
    R("A13", "文末の誇張の枠", r"と言えるでしょう|と言っても過言では|に他なりません|というわけです"),
    R("A14", "判断者の抜けた言い回し", r"見立て(です|だ)。|に潜む|が潜[むん]"),
    R("A15", "「である」を避ける言い回し", r"として機能(する|し)|の役割を担|を誇[るり]"),
    R("A16", "偽の範囲", r"から[^。、]{1,15}まで幅広"),
    R("A17", "曖昧な関連づけ", r"と深く関わ|と結びついて|と密接に関"),
    R("B18", "自問自答", r"[^。]{2,20}(は何か|なぜか|とは？|は？)。"),
    R("C13", "情報の有無への予防線", r"情報は限られ|入手できる情報に基づ|現時点で分かっている範囲では"),
    R("B4", "接続詞の型", r"これにより|^また、|^さらに、|^まず、|^最後に、|^第[一二三]に"),
    R("B5", "否定の対比「〜ではなく〜」", r"ではなく|単なる[^。]{1,15}ではな|だけでなく|ではない。[^。]{1,24}(だ|である|です)。"),
    R("B6", "反論への先回り", r"^もちろん、|を意味しません|を意味するものではない|と思われがちですが|と誤解され"),
    R("B7", "前置き", r"(重要|大切|大事|必要)なのは|注目すべきは|結論から(言う|言え|申し上げ)|言うまでもなく|^実は、|ポイントは"),
    R("B9", "キャッチコピーの読点", r"な、[^、。]{1,6}。"),
    R("B10", "述語を落とした報告", r"て、[^。]{1,20}を[" + KANJI + r"]{2,4}。?$", kinds=("body", "spoken")),
    R("B11", "名詞の連鎖", r"(の[^の、。\s]{1,6}){3,}|[" + KANJI + r"]{8,}"),
    R("B14", "意義の付け足し", r"ことを示しており|を物語って|が期待されます。|が期待される。|と言えます。"),
    R("B15", "コロンで割る見出し・文", r"[ぁ-んァ-ヶー" + KANJI + r"A-Za-z0-9）」]\s?[：:](?!\s*$)"),
    R("B16", "ダッシュ（——・―・— と罫線 ─ の流用）", r"(?<![├└│┃┣┗])[—―–─]{1,2}(?![─┤┐┘])"),
    R("C1", "何でも3つ・数の宣言", r"(ポイント|理由|観点|特徴|要点|点)は(3|三|３)つ|(3|三|３)点[：:、は]|(3|三|３)つの(ポイント|理由|観点|条件|点)"),
    R("C3", "太字の乱用（Markdown）", r"\*\*(注意|重要|ポイント|メモ|補足|非常に)"),
    R("C6", "定型の導入", r"^(本記事|この記事)では|近年、[^。]{0,24}(注目|急速|急増)|について解説します"),
    R("C7", "定型の結び・決め台詞", r"いかがでしたか|参考になれば幸い|^このように、|今後の(展開|動向)が(注目|期待)|は置ける|[^。]{2,}へ$"),
    R("C8", "チャットの名残", r"ご質問ありがとうございます|必要であれば[^。]{0,20}(します|できます)|お気軽に|もちろんです！|具体的に知りたいこと"),
    R("C10", "仮置きの残り", r"XXX|TODO|【要確認】|\[ここに"),
    R("E2", "耳で通じない英字略語", r"(?<![A-Za-z])[A-Z]{2,}[A-Za-z0-9.-]*", kinds=("spoken",)),
]

HEDGE = re.compile(r"かもしれ|と考えられ|可能性が|傾向が|と思われ|と推察")
NEG = re.compile(r"ない|ません|ず[、。]|なし|無し|未[" + KANJI + r"]|不[" + KANJI + r"]")
NUM = re.compile(r"\d[\d,.]*\s?(%|％|件|例|人|名|台|基|秒|分|時間|日|か月|年|倍|点|問|回|GB|TB|TiB|W|kW|トークン)?")
FUNCWORD = re.compile(r"において|における|に関して|に対して|によって")
TOPIC_COMMA = re.compile(r"^([^、。「」（）]{1,14}?)(は|が|も|では|には|とは|を|で|でも|なら)、(.*)$")
# 読点が役割を持つ前置き（接続詞・逆接・条件・理由）は B1 にしない
def legit_comma(head: str, particle: str) -> bool:
    """読点が役割を持つ前置きなら True（B1 の対象外）。"""
    whole = head + particle
    if re.fullmatch(r"(一方で?|そこで|また|ただし|しかし|なお|さらに|まず|次に|つまり|例えば|たとえば|特に|最後に|同時に"
                    r"|結果として|このため|そのため|ところが|それでも|今後は|現在は|本院では)", whole):
        return True
    if particle == "が" and re.search(r"(です|ます|でした|ました|だ|た|ない|る|い)$", head):
        return True   # 逆接の「〜ですが、」
    if re.search(r"(ので|ため|ても|でも|なら|のは)$", whole) or re.search(r"(ので|ため)$", head):
        return True   # 理由・譲歩・条件・「〜のは、」の強調構文（後者は別途 B7 で見る）
    return False


# 声に出して通じる略語（E2 にしない）
SPOKEN_OK = {"AI", "IT", "ICT", "COI", "PC", "OS", "PDF", "CSV", "URL", "API", "LLM", "AMED", "NCD", "DPC", "CT", "MRI",
             "ICU", "NVIDIA", "GPU", "CPU", "DX", "QR", "SNS", "HP", "OK", "NG", "USB", "VPN", "ID", "PRISM-HU", "PHR", "EHR"}


@dataclass
class Hit:
    rid: str
    name: str
    unit: str
    text: str


@dataclass
class Report:
    hits: list[Hit] = field(default_factory=list)
    stats: dict = field(default_factory=dict)


def load_words(paths: list[Path]) -> list[tuple[str, str]]:
    words: list[tuple[str, str]] = []
    for p in paths:
        for line in p.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            bad, _, good = line.partition("\t")
            words.append((bad.strip(), good.strip()))
    return words


def find_word_files(target: Path) -> list[Path]:
    found = []
    for d in [target.resolve().parent, *target.resolve().parents]:
        f = d / ".ai-go-words.txt"
        if f.is_file():
            found.append(f)
    return found


def excerpt(s: str, m: re.Match | None = None, width: int = 34) -> str:
    if m is None:
        return s if len(s) <= width * 2 else s[: width * 2] + "…"
    a, b = max(0, m.start() - width), min(len(s), m.end() + width)
    return ("…" if a else "") + s[a:b] + ("…" if b < len(s) else "")


def analyze(units: list[Unit], words: list[tuple[str, str]]) -> Report:
    rep = Report()
    all_sents: list[str] = []
    ten_counts: list[int] = []
    for u in units:
        sents = sentences(u.text) if u.kind != "heading" else [u.text]
        short_run: list[str] = []
        prev_end, end_run = None, 0
        for s in sents:
            if u.kind != "heading":
                all_sents.append(s)
                if s.endswith(("。", "？", "！")):
                    ten_counts.append(s.count("、"))
            for r in RULES:
                if u.kind not in r.kinds:
                    continue
                if r.id == "E2":
                    bad = [w for w in r.pattern.findall(s) if w.rstrip(".-") not in SPOKEN_OK]
                    if bad:
                        rep.hits.append(Hit(r.id, f"{r.name}（{'・'.join(dict.fromkeys(bad))}）", u.label, excerpt(s)))
                    continue
                m = r.pattern.search(s)
                if not m:
                    continue
                if r.id == "B15" and u.kind != "heading" and m.start() < 7:
                    continue  # 「筆頭演者：」「注：」のような短いラベルは対象外
                rep.hits.append(Hit(r.id, r.name, u.label, excerpt(s, m)))
            # B1 主題＋読点＋短い言い切り
            m = TOPIC_COMMA.match(s)
            if m and len(m.group(3).rstrip("。")) <= 32 and "、" not in m.group(3)[:6] and not legit_comma(m.group(1), m.group(2)):
                rep.hits.append(Hit("B1", "主題＋読点（間を作る読点）", u.label, excerpt(s)))
            # B2 読点が多い
            if s.count("、") >= 3:
                rep.hits.append(Hit("B2", f"読点が多い（{s.count('、')} 個）", u.label, excerpt(s)))
            # A5 機能語の直訳調
            if len(FUNCWORD.findall(s)) >= 2:
                rep.hits.append(Hit("A5", "機能語の直訳調（において・に関して…が 2 つ以上）", u.label, excerpt(s)))
            # B13 ヘッジの重ね
            if len(HEDGE.findall(s)) >= 2:
                rep.hits.append(Hit("B13", "ヘッジの重ね", u.label, excerpt(s)))
            # C5 絵文字
            if EMOJI.search(s):
                rep.hits.append(Hit("C5", "絵文字・装飾記号", u.label, excerpt(s)))
            # D 造語辞書
            for bad, good in words:
                if bad and bad in s:
                    rep.hits.append(Hit("D", f"造語・直訳語「{bad}」→「{good}」", u.label, excerpt(s, re.search(re.escape(bad), s))))
            # E1 長い話し言葉
            if u.kind == "spoken" and len(s) > 60:
                rep.hits.append(Hit("E1", f"長い一文（{len(s)} 字）", u.label, excerpt(s)))
            # 見出しの尻切れ
            if u.kind == "heading" and re.search(r"[をにへ]$", s):
                rep.hits.append(Hit("F", "尻切れの見出し（〜を／〜に／〜へ）", u.label, s))
            # B8 短文の連打
            if len(s.rstrip("。")) <= 10 and s.endswith("。"):
                short_run.append(s)
                if len(short_run) == 3:
                    rep.hits.append(Hit("B8", "短文の連打", u.label, "".join(short_run)))
            else:
                short_run = []
            # B3 同じ文末の連続
            end = s.rstrip("。")[-2:] if s.endswith("。") else None
            if end and end == prev_end:
                end_run += 1
                if end_run == 2:
                    rep.hits.append(Hit("B3", f"同じ文末「{end}」が 3 文続く", u.label, excerpt(s)))
            else:
                end_run = 0
            prev_end = end
    lens = [len(s) for s in all_sents if s.endswith(("。", "？", "！"))]
    rep.stats = {
        "文の数（句点で終わるもの）": len(lens),
        "読点 / 文（平均）": round(statistics.mean(ten_counts), 2) if ten_counts else None,
        "文長の平均（字）": round(statistics.mean(lens), 1) if lens else None,
        "文長の変動係数": round(statistics.pstdev(lens) / statistics.mean(lens), 2) if len(lens) > 2 else None,
    }
    return rep


# ---------------------------------------------------------------- 比較（直しすぎの点検）


def compare(a: Path, b: Path) -> int:
    ta = "\n".join(u.text for u in load_units(a))
    tb = "\n".join(u.text for u in load_units(b))

    def nums(t):
        return sorted(m.group(0).replace(" ", "") for m in NUM.finditer(t) if re.search(r"\d", m.group(0)))

    from collections import Counter
    ca, cb = Counter(nums(ta)), Counter(nums(tb))
    lost, gained = ca - cb, cb - ca
    print("## 数字の差（直す前にあって後に無い／後にだけある）")
    print("  消えた:", ", ".join(f"{k}×{v}" for k, v in sorted(lost.items())) or "なし")
    print("  増えた:", ", ".join(f"{k}×{v}" for k, v in sorted(gained.items())) or "なし")
    for name, rx in (("否定", NEG), ("ヘッジ", HEDGE)):
        print(f"## {name}の数: 前 {len(rx.findall(ta))} → 後 {len(rx.findall(tb))}")
    print("（数字の表記を変えただけのもの、意図して消したものは問題ない。中身が変わっていないかを読んで確かめる）")
    return 0


# ---------------------------------------------------------------- main


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="+", type=Path)
    ap.add_argument("--summary", action="store_true")
    ap.add_argument("--extract", action="store_true")
    ap.add_argument("--compare", action="store_true")
    ap.add_argument("--words", action="append", type=Path, default=[])
    ap.add_argument("--only", help="この ID だけ出す（カンマ区切り。例 B1,B5,D）")
    args = ap.parse_args()

    if args.compare:
        if len(args.files) != 2:
            ap.error("--compare には 2 つのファイルを渡す")
        return compare(*args.files)

    for path in args.files:
        units = load_units(path)
        if args.extract:
            for u in units:
                prefix = "# " if u.kind == "heading" else ""
                print(f"<!-- {u.label} -->\n{prefix}{u.text}\n")
            continue
        words = load_words(args.words + find_word_files(path))
        rep = analyze(units, words)
        only = set(args.only.split(",")) if args.only else None
        hits = [h for h in rep.hits if not only or h.rid in only]
        print(f"# {path}")
        from collections import Counter
        cnt = Counter(h.rid for h in hits)
        names = {h.rid: h.name.split("（")[0].split("「")[0] for h in hits}
        print("## 件数: " + "、".join(f"{k} {names[k]} {v}" for k, v in sorted(cnt.items())) if cnt else "## 件数: 0")
        print("## 統計: " + "、".join(f"{k} {v}" for k, v in rep.stats.items() if v is not None))
        print("   （目安: 読点/文が 2 を超える、文長の変動係数が 0.35 未満だと AI 的とされる。学術文は人が書いても均一になりやすい）")
        if args.summary:
            continue
        cur = None
        for h in sorted(hits, key=lambda h: (units.index(next(u for u in units if u.label == h.unit)), h.rid)):
            if h.unit != cur:
                print(f"\n### {h.unit}")
                cur = h.unit
            print(f"- [{h.rid}] {h.name}: {h.text}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
