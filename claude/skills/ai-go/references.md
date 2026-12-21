# 根拠にした資料（2026-11 調査）

## 日本語の型・直し方
- yomiyasu（nanaism、MIT）— 文書の種類ごとに「直さないもの」を持つ日本語の推敲スキル。間を作る読点、比喩動詞、否定の対比、チャットの名残、直しすぎの監査。https://github.com/nanaism/yomiyasu ／解説 https://zenn.dev/algoartis/articles/0b1c731881b25c
- japanese-humanizer（geonwoo-jeong）— 翻訳調・冗長・post-editese の分類と過剰修正ガード。https://github.com/geonwoo-jeong/japanese-humanizer
- humanizer-ja（gonta223）— 20 パターン。一般向けの文には使えるが、論文には不向き（体験・意見を足す指示がある）。https://github.com/gonta223/humanizer-ja
- ai-text-humanizer（takusaotome）— 6 型の正規表現スコア。https://github.com/takusaotome/claude-skills-library
- 大西夢「AI生成文からみた『自然な日本語』についての研究」（広島大学 卒業論文）— 読点の多さ、均一さ、断定の回避、語彙の多様性。印象と実測のずれ。
- 林・相澤（言語処理学会 2026, B9-17）— モデルごとの決まり文句（「結論から申し上げますと」「主な理由は以下の通りです：」など）。https://www.anlp.jp/proceedings/annual_meeting/2026/pdf_dir/B9-17.pdf
- Zaitsu & Jin 2023（PLOS ONE）／Zaitsu et al. 2025（PLOS ONE）— 機能語と読点の位置で日本語の LLM 生成文を高精度に判別できる。人による判別はほぼ偶然。https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0335369
- 解説記事: https://fyve.co.jp/ai-advisor/articles/ai-text-detection-myths-japan 、https://dev.to/kenimo49/we-measured-180-ai-generated-japanese-articles-the-results-were-not-what-we-expected-4k7e 、https://www.pangram.com/ja/signs-of-ai-writing

## lint
- @textlint-ja/textlint-rule-preset-ai-writing（azu）— 誇張、太字ラベルの箇条、機械的な強調、述語＋コロン、技術文の指針。https://github.com/textlint-ja/textlint-rule-preset-ai-writing
- textlint-rule-preset-ja-technical-writing — 文長、読点の数、漢字の連続、冗長表現、接続詞の重複。https://github.com/textlint-ja/textlint-rule-preset-ja-technical-writing

## 英語圏
- Wikipedia: Signs of AI writing — 型の体系と「兆候にならないもの」。兆候は時期とともに変わる。https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing
- blader/humanizer（MIT）— 兆候の強弱、「事実を足さない」、印付け → 下書き → 照合。https://github.com/blader/humanizer
- tropes.fyi — 49 の型。https://tropes.fyi/directory
- Juzek 2026（34 言語）— 英語の過剰語は日本語では確認されない。https://arxiv.org/abs/2605.25358
- Reinhart et al. 2025（PNAS）— 指示チューニングで名詞中心の高密度な文体になる。動作主のない受け身はむしろ人より少ない。https://arxiv.org/abs/2410.16107
- Chakrabarty et al. 2025（CHI）— LLM は問題の箇所を専門家に近い精度で指摘できる。https://arxiv.org/abs/2409.14509
- Shaib et al. 2025 — LLM による slop の全体判定は人とほぼ一致しない。https://arxiv.org/abs/2509.19163
- Russell et al. 2025（ACL）— LLM をよく使う人の目は高精度。https://arxiv.org/abs/2501.15654
- Paech et al. 2025（Antislop）— 禁止すると別の決まり文句が出る。生成時の抑制は API では使えない。https://arxiv.org/abs/2510.15061
- Anthropic のプロンプト指針 — 「何をしないか」より「何をするか」を書き、悪い型は定義で示す。https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices
