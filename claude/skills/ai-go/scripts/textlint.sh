#!/usr/bin/env bash
# textlint の AI 文体プリセットと技術文書プリセットで補助的に検査する（ai-go skill）。
# 使い方: textlint.sh <file>   （.md/.txt はそのまま、.html は detect.py --extract で本文を取り出してから）
# 初回だけ ~/.cache/ai-go-textlint に npm でインストールする（ネットワークが要る）。
set -euo pipefail
here="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
cache="${XDG_CACHE_HOME:-$HOME/.cache}/ai-go-textlint"
if [[ ! -x "$cache/node_modules/.bin/textlint" ]]; then
  mkdir -p "$cache"
  (cd "$cache" && npm init -y >/dev/null 2>&1 && npm i --silent textlint \
    @textlint-ja/textlint-rule-preset-ai-writing textlint-rule-preset-ja-technical-writing >/dev/null)
fi
f="$1"
tmp=""
case "${f,,}" in
  *.html|*.htm)
    tmp="$(mktemp --suffix=.md)"
    python3 -I "$here/detect.py" --extract "$f" > "$tmp"
    f="$tmp" ;;
esac
status=0
"$cache/node_modules/.bin/textlint" --config "$here/textlintrc.json" --rules-base-directory "$cache/node_modules" "$f" || status=$?
[[ -n "$tmp" ]] && rm -f "$tmp"
exit $status
