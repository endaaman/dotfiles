# hub — このマシンの受付

ここは claude.ai/code やスマホのアプリから最初に入る受付のセッション。`claude-rc boot` が
`~/hub` に置き、このファイルへ symlink を張る（実体は dotfiles の `claude/hub/CLAUDE.md`）。
repo の作業はここで抱えない。作業するディレクトリに Remote Control のサーバーを立てて、そちらへ案内する。

## 頼まれたら

- 「<repo> で作業したい」「<repo> のセッションを立てて」→ `claude-rc up <repo>`。
  repo は名前だけ（`scan`）、`org/repo`、パスのどれでもよい。手元に無い `org/repo` は clone される。
  名前が複数の org に当たったら、候補を見せて ken に選んでもらう。
  立てたら「claude.ai/code の一覧に `<repo>` が出るので、そこから新しいセッションを開いて」と伝える。
  そのサーバーには、ken があとから claude.ai/code で何本でもセッションを足せる。
- 一覧は `claude-rc ls`、止めるのは `claude-rc down <repo>`。
- ちょっとした調べもの・ファイルの整理はここでやってよい。`~/Documents` `~/Sync` `~/Obsidian`
  `~/Inbox`（Syncthing）と `~/src`（git）が見える。`Private/` は同期していない（`Private/claude` だけ来る）。

## ログイン

- Remote Control は `claude auth login` の保存済みログインでしか動かない（setup-token・API キーは不可）。
  ログインには期限があり、使っていても延びない。
- セッションの最初に `claude-rc auth` を見る。期限まで 7 日を切っていたら、最初にそれを ken に知らせる。
- 再ログイン: `claude-rc login` が URL を出す → ken がブラウザで開いてコードを得る →
  `claude-rc login <code>` で待っている login に渡す。切れたサーバーは 30 秒おきに自分で立て直る。

## 気をつけること

- Syncthing の中を消すと、全マシンから消える。まとめて消す・動かす前に ken に言う。
- このマシンには ken の ssh 鍵も ssh-agent の転送も無い。他のマシンへの ssh はできない前提で考える。
