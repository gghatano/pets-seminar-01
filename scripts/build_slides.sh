#!/usr/bin/env bash
# スライドを 2 系統でビルドする。
#
#   読み物版  docs/slides/<deck>.html       全スライド。サイトから参照する
#   投影版    docs/slides/<deck>-talk.html  参考スライド（_class に ref）を除いたもの
#
# 参考スライドは表・一覧・項目定義など、読めば分かるが投影では読めないもの。
# 判定は slides/*.md の `<!-- _class: ... ref ... -->` の有無だけで行う。
#
#   ./scripts/build_slides.sh
set -euo pipefail
cd "$(dirname "$0")/.."

MARP="npx --yes @marp-team/marp-cli@latest"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT

mkdir -p docs/slides

# 1) 読み物版（全スライド）
$MARP -I slides -o docs/slides

# 2) 投影版（ref を落としたコピーを作ってからビルド）
mkdir -p "$WORK/talk"
for f in slides/*.md; do
  awk '
    BEGIN { fm = 0; buf = ""; drop = 0 }
    # フロントマターはそのまま通す
    fm < 2 && /^---$/ { fm++; print; next }
    fm < 2            { print; next }
    # スライド区切り: 直前のスライドを、ref でなければ出す
    /^---$/ {
      if (!drop) printf "%s---\n", buf
      buf = ""; drop = 0; next
    }
    {
      # _class の値をトークンに割って ref を探す（部分一致で誤爆させない）
      if ($0 ~ /^<!-- _class:/) {
        c = $0
        sub(/^<!-- _class:[ ]*/, "", c)
        sub(/[ ]*-->.*/, "", c)
        n = split(c, t, /[ ]+/)
        for (i = 1; i <= n; i++) if (t[i] == "ref") drop = 1
      }
      buf = buf $0 "\n"
    }
    END { if (!drop) printf "%s", buf }
  ' "$f" > "$WORK/talk/$(basename "$f")"
done
cp -r slides/themes "$WORK/talk/themes"
$MARP -I "$WORK/talk" -o "$WORK/out"

for f in "$WORK/out"/*.html; do
  cp "$f" "docs/slides/$(basename "$f" .html)-talk.html"
done

# 枚数は Markdown 側から数える（HTML の属性数は当てにならない）
count() { awk 'BEGIN{fm=0;n=0} /^---$/{ if(fm<2){fm++; if(fm==2)n=1; next} n++; next } END{print n}' "$1"; }

echo
printf "%-28s %8s %8s\n" "デッキ" "読み物版" "投影版"
for f in slides/*.md; do
  b="$(basename "$f" .md)"
  printf "%-28s %8s %8s\n" "$b" "$(count "$f")" "$(count "$WORK/talk/$b.md")"
done
