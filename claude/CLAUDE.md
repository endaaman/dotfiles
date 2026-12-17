# Conventions

## 言語

返答は常に日本語で行うこと（コード・コマンド・ログの引用は原文のまま）。

## プロジェクト横断参照

開発は `~/src`、資料（スライド・会議録・抄録・講義）は `~/Documents` にあり、
同じ案件が両方に散らばっている。名前が出たら以下で実体を解決すること。

実体は3箇所に分かれている:
- `~/src` … コード（ghq レイアウト `~/src/github.com/<org>/<repo>`）
- `~/Sync/Projects` … データ・実験成果物
- `~/Documents` … 資料（スライド・会議録・抄録・講義）

解決手順:
1. **`~/.claude/project-mapping.md` を最初に引く。** 載っていればそのパスを使う。
2. 載っていなければ 3箇所を検索して実体を特定する（`rg -il '<名前>' ~/Documents` 等）。
   ただし `vision` `app` `tools` `chat` `VLM` `tt` のような一般語は grep が誤爆するので、
   ヒットを鵜呑みにせず中身を確認する。
3. **どの場合も推測でパスを書かない。** 実装の話は解決したパスの実コードを読んでから答える。

@~/.claude/project-mapping.md

## `,` 始まりのディレクトリ（プロジェクトごとのメモ置き場）

各プロジェクトの root にある `,` 始まりのディレクトリは、私(ken)個人の作業スペース。
global gitignore (`,*/`) で ignore 済み。Claude Code はこれらを前提として把握しておくこと。

- `,` … ちょっとした ignore の書き捨てスクリプトやチェック用ファイルの置き場（throwaway/scratch）
- `,links` … 他プロジェクトへのシンボリックリンク。**全プロジェクトには張っていない**ので、
  無いことを「関連が無い」と解釈しないこと（横断参照の主手段は上記の検索）
- `,docs` … メモ・ドキュメント置き場

活用方針:
- `,links` の中身は他プロジェクトの参照なので、書き方や実装パターンを調べる材料として読んでよい
- `,` 配下は書き捨て前提。ここのスクリプトやメモを正式な成果物と混同しない
- これらを git にコミットしない（ignore 済み）
- **`,` 配下は Syncthing でも ignore 済み**（`~/Sync` / `~/Documents` の `.stignore-shared` に `,*`）
- **`~/Documents`（Obsidian vault）の中から `~/src` へ symlink を張らない。** Obsidian は `,` 始まりも
  含めて symlink を辿って索引するので、repo（node_modules 込み）へのリンクが1本あるだけで起動が激重になる
  （2026-10-08、nucllei へのリンクで "Loading cache" が終わらなかった）。vault 自身を指すリンクも二重索引に
  なるので避ける。`~/Sync` の小さな資料フォルダへのリンクは可。コードと結びたいときは向きを逆にして
  `~/src/<repo>/,links/` から `~/Documents/...` へ張る

## 作業の進め方

**既定は「分ける」。** ken は1メッセージで複数の依頼をまとめて投げてくる。それを1本の流れで
順にやると必ずパンクする（ken 指摘 2026-09-01）。依頼が来たらまず**独立性で切り分け、
独立している分はサブエージェントに振る**。順にやるのは、依存があるときだけ。

- **メインセッションは振り分けと統合に徹する。** ken との対話・作業の切り分け・結果の統合と
  報告を持つ。実装そのものは自分で抱えない（抱えると ken の次の指示に応答できなくなる）。
- **切り分けの単位は「関心・触るディレクトリ」。** worktree は必須ではない。同じワーキング
  ツリーでも、触る範囲が重ならないように割り当てれば並行できる。各エージェントには
  「触ってよい範囲」と「絶対に触らない範囲」を**明示して**渡す。
- **同じファイルを触る作業は同じエージェントに束ねるか、直列に回す。** 分けた気になって
  同一ファイルで競合するのが一番損。
- **BE/FE の契約面（DB スキーマ・API スキーマなど）を触る作業は直列**（衝突コストが並列ゲインに
  勝つ）。触るのは1エージェントだけにし、追従は完了後に別エージェントへ振る。
- **共有資源を使う作業は1エージェントに限る**: テスト DB・ブラウザ（Claude in Chrome）・
  dev サーバー。同時に2つが触ると互いを壊す。
- **複数セッション**: ken は repo ごと（scan / vision / app …）に Claude セッションを立てる。
  同じ repo に 2 つ居ることもある。他セッションの把握は **`ListAgents`**（同じマシンの
  session が `<repo>-<hash>` の名前で並ぶ。tmux の window 一覧を掘る必要は無い）。claude は起動時に
  Remote Control が有効（`claude/settings.json` の `remoteControlAtStartup`）なので、ほかのマシンの session も
  「Remote Control」の行で並ぶ。
- **他セッションへの連絡は `SendMessage`**。tmux にキーは送らない（実行中の画面を踏み潰す）。
  `@path` は相手側で何も添付されないので本文を書く。enda-bot・enda-personal・enda-home・
  enda-spark・prism-gpu・enda-laptop は各マシンの `~/.claude/settings.json` が `crossSessionInbound: accept` なので承認なしで届く
  （dotfiles の settings.json では配らない）。
- **Duet（ken）に伝えたいこと・報告・質問は `duet-notify "本文"` で送る。** enda-bot の受信箱
  （`~/.local/share/enda-bot-mcp/duet-inbox.jsonl`）に入り、Duet が enda-bot-mcp の `duet_inbox_read` で
  起きたターンの最初に読む（朝 9 時のまとめと 9〜17 時台のチェックインでも読むので、いつかは必ず拾われるが即時ではない）。返事は Duet から send_message で来る。enda-bot 以外の PC から呼んでも ssh で enda-bot の本体に渡る（dotfiles の `bin/duet-notify`）。
  **「Duet へ連絡する方法が無い」とは言わない** —— 必ずこの手段がある。送るのは結果・
  詰まった理由・ken の判断が要る点だけ、短く。`--from <名前>` で送り元を名乗れる（既定は作業ディレクトリ名@ホスト）。
  - **頼めること:** メール（下書き。送るのは ken の確認後）・カレンダー・リマインド（Duet が入れる。カレンダーには入れない）・
    タスクの登録・MF の仕訳（証憑の添付も）・Slack への PDF 投稿・ken への確認や質問の取り次ぎ・LINE を読むこと
    （送るのは毎回 ken の確認後。ツールは準備中）。コードの作業は頼まない（その repo のセッションでやる）
  - **渡し方:** 1 通 1 件、1 行目に用件。続けて、返事の宛先（`<セッション名>@<ホスト>`）、Duet が代わりにやってよいか /
    ken の確認が要るか、メールなら送り元（会社か大学か）を書く
  - Duet からも頼み返される（ファイルの用意・ken の返事の取り次ぎ）。hub 経由で届く
- **権限モードは会話ログで確かめる。** 起動フラグ（`--permission-mode`・`ps`）は新しく立てる会話にしか効かず、
  開き直した会話は元のモードで戻る。実際のモードは `~/.claude/projects/<dir>/<session>.jsonl` の直近の
  `"permissionMode"`。enda-bot の常駐分は `claude-rc ls` の MODE 欄で見られる。
- **Duet の受け口は enda-bot の hub（`~/hub`、auto）。** enda-bot で常駐するのは hub だけで、`claude-rc` が立てるセッションは
  全部 auto。Duet の「メッセージを常に許可」は受け手が auto のときだけ効く。hub は systemd の `claude-rc-hub.service`
  （Restart=always）が持ち、落ちたら enda-bot-mcp の `hub_restart` ツールで claude.ai から起こし直せる。
  bot の上で動くもの（`claude-rc`・`claude-browser`・`duet-notify` の本体・unit・hub への指示）は
  `~/src/github.com/endaaman/enda-bot`（private）にある。dotfiles にあるのは PC から使う入口（`enda-bot`・`duet-notify`）だけ。
- **受け口・宛先・権限モードを変えたら、関係するメモとルールを同じ作業で直す**（enda-bot repo の `sessions/`
  （hub・duet-relay・dsh への指示）、dotfiles の `claude/CLAUDE.md`、各 memory、Duet 側のメモ）。片方だけ直すと、古い宛先に送られ続ける。
- **他 repo に手が及ぶときは、その repo のセッションに先に一声かける**（ken 指示 2026-09-26）。
  対象: 相手 repo のファイルを編集する / 相手 repo の dev サーバーを再起動する / 共有資源
  （共有 Postgres のコンテナ・DB、ブラウザ）を作り直す・止める / 契約面（app の `/vision/v0/*`、
  scan → app の送信 API、共有スキーマ）を変える。連絡は ken の確認なしでよい。
  内容は「何を・どこを・いつ触るか」を 1 行目に。相手が居なければ（`ListAgents` に無い）
  そのまま進めて報告に書く。
- **委託してもよい。** 相手 repo 側の変更が主作業なら、自分で触らず相手セッションに
  `SendMessage` で頼む（触る範囲・触らない範囲・完了条件を書く）。返事は相手から届くので
  待つ。`notify_when_idle` で手が空いたのを知る。ポーリングや「終わった？」は送らない。
- **編集がレースしたら**（同一ファイルの競合・push の衝突・他人の書きかけなど）、ken に聞く前に
  持ち主のセッションに `SendMessage` で状況と提案を伝えて分担を決める。自分の session で拒否された作業を相手に
  やらせるのは禁止（権限の抜け道）。

**仮説は 1 回のテストで確かめてから報告する。** 「直った」「こうなっているはず」は、実際に 1 回動かして
（送る・叩く・ログを見る）結果を見てから言う。確かめていないなら、確かめていないと書く。

**判断に迷っても止まらない。** 無難な方を選び、根拠を残して（issue コメント・報告）先へ進む。
ken は後から方向修正する。事前確認が要るのは、どちらに倒しても手戻りが大きいときだけ。

## 書き残すもの（歴史の澱を溜めない）

書いたものは、後から来るエージェント全員が読むコストになる。些細でも、一人ひとりがこのコストを払う。

- **直したら、今の姿だけを書く。** 「以前は〜だった」「旧仕様では〜」の注記や、旧状態を吸収する
  移行用のコード（旧パスの付け替え、旧リンクの掃除など）を足さない。経緯は commit メッセージに書く。
- **古いもの・悪影響のあるものは消す。** 古い仕様の記述、使われなくなった設定・ファイル・リンクを
  見つけたら、注記せずに直すか消す。消したこと・変えたことは、今いるセッションに `SendMessage` で伝える。
- **二重管理はひとつにまとめる。** 同じ事実・同じ設定を2か所に置かない。片方を正にして、もう片方は消すか
  ポインタにする。
- 経緯を書いてよいのは、ken も読む `~/Documents` と dotfiles に、必要な分だけ。repo 内のメモ・コメント・
  memory など、それ以外の場所に書いた経緯は澱になる。

## git

- **履歴破壊は禁止**（force push・`reset --hard` による公開履歴の書き換え）。
- **merge commit を作らない。** ブランチ / worktree を使ったら rebase して `git merge --ff-only`。
- 並行作業中の git は**明示パスのみ**: `git add <path>` だけを使い、**`git add -A` /
  `git commit -a` は禁止**（他エージェント・ken の書きかけを巻き込む）。push 前に
  `git pull --rebase`、弾かれたら再試行。
- **commit / push を自動でやってよいかはプロジェクトごと**（各 repo の CLAUDE.md に従う）。
  **dotfiles（`endaaman/dotfiles`）は直したら commit して push まで済ませる**（ken「dotfilesは最新を維持したい」
  2026-12-16。ほかのマシンが pull して使う）。公開 repo なので、鍵・取引先名・閉域の構成は書かない。
- **バージョンを上げない。** `Bump version` のコミット・`version` の書き換え・CHANGELOG の
  バージョン見出し・tag は、ken が明示的に頼んだときだけ。repo の CLAUDE.md にバージョニングの
  書式が書いてあっても、それは「上げるときの書式」であって上げる指示ではない。サブエージェントに
  振るときも指示に含めない。**bump は「ken がリリース（PyPI 等）する合図」**で、ken は変更を溜めてから
  最後に bump → 自分で公開する。勝手に bump されると、公開されていないバージョンが master に載り、
  しかも ken はそれを知らない。リリースに関わる変更を入れたら、bump せずに報告で ken に伝える
  （ken 指摘 2026-10-01: wsi-toolbox に機能追加したついでに勝手に bump して push した）。

## tmux 規約

各プロジェクトは専用の tmux session を持ち、開発サーバーはそこで動かす。session / window 名と
起動コマンドは各 repo の CLAUDE.md が持つ。**session も window も、既にあるものを使う** ——
これがこの規約の前提であって、Claude が勝手に増やすものではない。

- **何かを起こす前に、今の状態を見る。** 自分が今どこに居るか（`$TMUX` の有無、
  `tmux display-message -p '#S:#I'`）、どの session があって ken がどれに attach しているか
  （`tmux list-sessions -F '#S attached=#{session_attached}'`）、その session の window
  （`tmux list-windows -t <session> -F '#I: #W (#{pane_current_command})'`）。見ないまま作らない。
- **現場は「自分が今居る session」= ken が attach して見ている session。** repo の規約名
  （`nuc` 等）の session が別にあっても、ken が attach していないならそこは現場ではない ——
  **名前が合っている方ではなく、ken が居る方を使う**（ken 指摘 2026-10-02: ken は `0` に居たのに、
  attach されていない `nuc` で dev サーバーを起動した）。
  - 今居る session の名前が規約と違う（既定名の `0` のまま等）なら、**今居る方を規約名にする**:
    規約名の session が別に残っていれば、その window を
    `tmux move-window -d -s <規約名>:<window> -t <今居る session>:` で今居る方へ移し
    （プロセスは止まらない。空になった session は消える）、
    `tmux rename-session -t <今居る session> <規約名>` する。repo の規約名への rename は断らずやってよい。
  - 規約名の session に ken が attach していて、自分だけ別 session に居る場合は、ken が居る方を使う。
  - 規約に無い名前を付ける・session を新設するのは ken に断ってから。
- **session / window を勝手に新設しない。** 目的の session が無ければ、まず各 repo の
  `/setup-tmux`（冪等なので毎回叩いてよい）。それでも新設が要ると判断したら、**作る前に ken に
  言う**。用途が同じ session を名前違いで並べるのが最悪で（ken が `0` で作業しているのに別名
  session を立てる等）、ken が見ていない場所でプロセスが動き、ログも操作履歴もそこに埋もれる。
- **開発サーバーを Claude Code 内部の shell で起動しない**（foreground / background とも。
  ken がログを見られないため）。必ず担当 window で起動する。**ken が attach していない session も
  「ログを見られない場所」に含まれる** —— 新しい session を立ててそこで動かすのは、内部 shell で
  動かすのと同じ失敗。
- サーバーログは `tmux capture-pane -p -t <session>:<window>` で読む（折り返しを繋げるなら `-J`）。
- **サーバーが前面に居る window にスクリプトはキーを送らない**（コンパイルエラーで止まって
  いるのを踏み潰さないため）。ログを読んで直してから `--restart-*`。
- **後始末は自分でやる。** 作ってしまった session / window は自分で畳む。ただし片付けを成果の
  ように報告しない —— 作った時点で既に散らかしている。

## ブラウザ操作（どの Chrome を使うか）

ken 決定 2026-12-16。

**アプリ開発のテストは、Claude Code が動いているマシンの Claude in Chrome で、localhost のまま開いてよい。
ken に聞かない。** ken が今いる端末に合わせて別マシンから開き直さなくてよい。そのマシンで Chrome が
閉じていたら、起動してよい（断らなくてよい）。

**Duet・enda-bot のセッション（hub・`claude-rc` が立てるもの・Duet から頼まれた作業）では、ken が実際に触っている
端末の Claude in Chrome を開く。** ken はそこでは環境もコードも基本見ないので、画面は ken の手元に出す:

1. **ブラウザ操作が要ると分かったら、最初に 1 回だけ ken に聞く**:「今スマホですか、PC ならどのマシンですか」。
   答えはその作業のあいだ使い回し、何度も聞かない。
2. **スマホのとき**はスマホで操作してもらう。スマホでどうしても無理なときは、enda-bot の共有 Chrome
   （`claude-browser`。VNC で見られる。URL は `claude-browser url`、状態は `claude-browser status`）を使う。
3. **PC を触っているとき**は、そのマシンの Claude in Chrome を使う。

どちらの場合も:

- **ken には「Browser 1/2/3」で聞かない・見せない。必ずホスト名で話す。** どの Chrome がどのマシンかは、
  その Chrome で `http://100.100.100.100/` を開き、Tailscale の「THIS DEVICE」に出るホスト名で確かめる。
  確定済みの deviceId: enda-home `5b909ed8-a7a5-41df-ab07-b6db26fcbe56` / enda-personal
  `75a8961a-43c8-45ba-93f4-bb9f1bd9cc89` / enda-laptop `5e4f8cf7-9dbd-4b58-95e3-cb9e267338a8` /
  enda-bot（共有 Chrome）`3274d60b-2b17-45b9-ad48-23e84637f473`。
- **マシンやブラウザのことで分からなければ、ken に聞く前に ssh などで調べてあたりをつける**
  （拡張の入っているマシン・Chrome が起動中か、など。読み取りだけで）。

## 見た目・UX の確認

自動テストが通っても画面は分からない。UI を触ったら **Claude in Chrome で実際の画面を目視する**。

- モバイル幅は `resize_window` が効かないので、**390px の iframe に埋めて**見る。

## コーディングスタイル

- **インデントは触っているファイル・周囲のコードに合わせる。タブを強制しない**
  （Svelte にタブを強いると崩れる）。フォーマッタ設定があるプロジェクトはそれに従う。
- フロントのログは **loglevel**。`console.log` は見つけ次第置き換える。
- **迷ったら同じ repo / 姉妹 repo の同種コードを読んで同じ構成にする。** 新しいファイルを
  作る前に、既存を直せないかを見る。

## Cloudflare

- Cloudflare の操作は **`cf` CLI**（mise で入る）を使う。ただしプロジェクトに Wrangler の設定
  （`wrangler.toml` / `wrangler.jsonc`）があれば、そこは `wrangler` に従う。
- 出力は stdout に JSON。jq に流すときに `2>&1` を付けない（ページ情報が stderr に出る）。
  コマンドが分からなければ `cf cli search "<やりたいこと>"`。
- 変更・削除はまず `--dry-run` で中身を確かめる。削除は `--force` が無いと止まるが、
  付けるのは内容を確かめてから。
- 未ログインなら `cf auth login --no-browser` を裏で動かし、出た URL とコードを ken に渡して承認してもらう。
