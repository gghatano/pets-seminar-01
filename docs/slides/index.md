# セミナースライド（16:9）

各事例を、セミナーで投影・配布するための **16:9 スライド**（[Marp](https://marp.app/)）に整理したものです。
サイト本編（① 検討 → ② 実装 → ③ 結果）と同じ内容を、スライドの流れで通しでたどれます。

!!! tip "使い方"
    - リンク先はブラウザで開くスライドです。**←→ キー**でページを送れます。
    - `F` キーでフルスクリーン、`P` キーでプレゼンタービュー（発表者ノート・次スライド）が開きます。
    - 配布用 PDF が要るときは、ブラウザの **印刷 → PDFに保存** か、下記の `marp` コマンドで出力してください。

## スライド一覧

<div class="grid cards" markdown>

-   __case01 ・ 仮名加工情報__

    ---

    食品オンライン通販の顧客・購買データを、実店舗の出店計画に使う。
    施行規則第31条で必須の項目を先に確定し、残りを情報特性から設計する流れ。

    <a href="case01_pseudonymized.html">→ スライドを開く</a>

-   __case02 ・ 匿名加工情報__

    ---

    ID-POS 購買データを、別の事業者に提供して使ってもらう。
    連結符号を断ち、特異な記述を消し、**丸めが足りているかを人数で検証**する。

    <a href="case02_anonymized.html">→ スライドを開く</a>

-   __case03 ・ 再識別デモ__

    ---

    タクシー走行履歴の運転者IDをハッシュ化しただけの公開データ。
    **「ハッシュ化＝匿名化」ではない**ことを、総当りの再識別で確かめる。

    <a href="case03_reidentification.html">→ スライドを開く</a>

-   __case04 ・ 再構築デモ__

    ---

    個票を出さず集計統計だけを公表しても、個票が復元される。
    **「統計にすれば安全」ではない**こと、差分攻撃、そして差分プライバシーの動機。

    <a href="case04_reconstruction.html">→ スライドを開く</a>

</div>

## スライドを手元でビルドする

スライドの正本は `slides/*.md`（Markdown）です。HTML は Marp CLI で生成します（Node.js が必要）。

```bash
npx --yes @marp-team/marp-cli@latest -I slides -o docs/slides && cp -r viz/out/. docs/slides/images/
```

- テーマは `slides/themes/pets.css`、共通設定は `.marprc.yml`。
- 図版 PNG の正本は `viz/out/`（作り方は [`viz/`](https://github.com/gghatano/pets-seminar-01/tree/main/viz) を参照）。
  スライドからは `images/*.png` で参照しているので、**ビルド後に上のコピーが必要**です。
- 生成された `docs/slides/*.html` は **コミットしません**（`.gitignore` 済み）。
  公開サイトのぶんは GitHub Actions が `main` への push 時に生成します。
- PDF で配布したい場合は `--pdf` を付けます（初回は Chromium のダウンロードが発生します）。

```bash
npx --yes @marp-team/marp-cli@latest --pdf -I slides -o docs/slides
```

!!! note "ローカルで `mkdocs serve` したとき"
    上のビルドを実行していないと、このページのリンクは 404 になります。先に `marp` コマンドを実行してください。
