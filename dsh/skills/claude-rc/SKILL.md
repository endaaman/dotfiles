---
name: claude-rc
description: このマシンで Claude Code のセッションを立てて仕事を渡し、報告を受け取る。「<repo> で X をやって」「Claude に頼んで」「scan を立てて」と言われたとき、Claude のセッションの様子やログインの期限を見るときに使う。
---

# claude-rc で Claude Code に仕事を渡す

`claude-rc`（dotfiles の `bin/claude-rc`、PATH にある）は Claude Code を tmux の `rc` session で動かし、
Remote Control で claude.ai/code やスマホのアプリから見えるようにする。立てたセッションは
bypassPermissions で動くので、渡す仕事の範囲は依頼の中にはっきり書く。

## 仕事を渡す（1 本だけのセッション）

```sh
claude-rc new <repo> <名前> -- - <<'EOF'
<依頼>
EOF
```

- `<repo>` は名前だけ（`scan`）、`org/repo`、パスのどれでもよい。手元に無い `org/repo` は clone される。
  名前が複数の org に当たるとエラーで候補が出るので、ken に選んでもらう
- `<名前>` は tmux の window 名と claude.ai/code のセッション名になる。英数字とハイフンで短く、
  既にあるものと被らないようにする（例 `scan-1215-csv`）。省くと `<repo>-<月日-時分>`
- `-- -` で標準入力の依頼が最初のメッセージになる。短ければ `-- "<依頼>"` でもよい
- 成功すると `<名前>: 起動した (<dir>)` と出る。ken に「claude.ai/code の `<名前>` で進めている」と伝える

依頼の書き方:

```text
<ken の依頼をそのまま。こちらの推測で要件を足さない>

触ってよい範囲: <ken が言った範囲。言っていなければこの repo の中>
終わったら ~/dsh/reports/<名前>.md に報告を書く:
- 何をしたか
- 変えたファイル、commit / push したか
- 残ったこと、ken に決めてほしいこと
```

## 様子を見る

- 報告: `cat ~/dsh/reports/<名前>.md`。まだ無ければ作業中
- 画面: `tmux capture-pane -p -J -t rc:<名前> | grep -v '^\s*$' | tail -40`
- 一覧: `claude-rc ls`（`up` は常駐、`once` は new で立てたもの。MODE は各ディレクトリの直近の会話のログ上の権限モード）
- bash ツールは 60 秒ほどで切れるので、報告を sleep で待ち続けない。ken に聞かれたときに見る
- 立てたセッションの window にキーを送らない（作業中の画面を壊す）。追加で頼みたいことは
  ken に claude.ai/code の `<名前>` で言ってもらうか、報告を踏まえて新しいセッションを立てる

## 信頼の確認で止まったとき

初めてのディレクトリは「Yes, I trust this folder」の確認で止まる。ken が push できる GitHub の repo なら
`claude-rc` が自分で答える。止まったと出たら、そのディレクトリが何かを ken に見せ、了解を得てから
`tmux send-keys -t rc:<名前> Down Enter`。

## ken が自分で触りたいとき（常駐）

- `claude-rc up <repo>` で常駐させる。claude.ai/code のフォルダ欄に `<repo>` が増え、ken はそこで
  新しいセッションを何本でも開ける。登録されるので再起動しても戻る
- 止める: `claude-rc down <repo>`。new で立てたものは `claude-rc down <名前>`。報告が届いて ken が
  要らないと言ったら止めておく

## ログイン

- `claude-rc auth` で期限を見る。7 日を切っていたら ken に知らせる
- 切れたら ken が手元で `claude-rc relogin <このマシン>`。認証コードはこちらで打ち込まない

## 困ったとき

- `rc` の session が無い（`tmux has-session -t rc` が失敗する）: `systemctl --user restart claude-rc`。
  hub と常駐分が立ち直る（何度やっても二重には立たない）
- `立ったが Remote Control が有効にならない` と出た: 続く画面をそのまま ken に見せる
