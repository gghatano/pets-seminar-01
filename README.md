# pets-seminar-01

仮名加工情報・匿名加工情報 事例再現デモプロジェクト

🌐 **公開サイト: <https://gghatano.github.io/pets-seminar-01/>**

個人情報保護委員会事務局が公開している仮名加工情報・匿名加工情報の事例レポートを一次情報として参照し、
掲載事例のデータ加工を Python で再現する **デモ・教材** です。
Jupyter Notebook は Google Colaboratory から実行できる形で提供します。

> 本プロジェクトの中心的な価値は加工コードそのものではなく、
> 「データを見て、利用目的を考え、情報特性を評価し、適切な加工方針を設計し、その結果を実装・確認する」
> という **データ加工設計の思考プロセス** を、具体的な事例を通じて理解できることに置きます。
> 実際の個人データに対する法令適合性を保証するものではありません。

詳細な設計・実装指示は [`docs/spec.md`](docs/spec.md) を正本とします。

## 事例

| 事例 | 種別 | ステータス | Notebook |
|------|------|-----------|----------|
| case01 | 仮名加工情報（オンライン通販の顧客・購買データ） | 実装済み | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/gghatano/pets-seminar-01/blob/main/notebooks/case01_pseudonymized.ipynb) |
| case02 | 匿名加工情報（ID-POS 購買データ） | 実装済み | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/gghatano/pets-seminar-01/blob/main/notebooks/case02_anonymized.ipynb) |
| case03 | 再識別デモ（タクシー走行履歴のハッシュ化＝匿名化ではない） | 実装済み | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/gghatano/pets-seminar-01/blob/main/notebooks/case03_reidentification.ipynb) |
| case04 | 再構築デモ（集計統計から個票を復元／差分プライバシーの動機） | 実装済み | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/gghatano/pets-seminar-01/blob/main/notebooks/case04_reconstruction.ipynb) |

## 開発環境（uv）

依存関係の管理には [uv](https://docs.astral.sh/uv/) を使用します。

```bash
# 依存関係の同期（.venv を作成）
uv sync

# ダミーデータ生成（case01）
uv run python src/dummy_data/case01_pseudonymized.py

# テスト
uv run pytest

# Notebook 編集（ローカル）
uv run jupyter lab

# デモサイト（GitHub Pages 用）をローカルで確認
uv run mkdocs serve

# サイトをビルド（CI と同じ strict モード）
uv run mkdocs build --strict
```

セミナースライド（16:9・Marp）は Node.js の Marp CLI で生成します。

```bash
# slides/*.md → docs/slides/*.html（サイトから参照される。生成物はコミットしない）
npx --yes @marp-team/marp-cli@latest -I slides -o docs/slides

# 配布用 PDF（初回は Chromium のダウンロードが発生します）
npx --yes @marp-team/marp-cli@latest --pdf -I slides -o docs/slides
```

必要環境: Python 3.11+ / uv（スライドをビルドする場合は Node.js 20+）

## ディレクトリ構成

```text
.
├── docs/                     # 設計成果物の正本（Notebook に全文複製しない）
│   ├── spec.md               # プロジェクト設計・実装指示書
│   ├── references/           # 参照した一次資料の整理
│   ├── case01_pseudonymized/ # 仮名加工情報 事例の設計文書
│   ├── case02_anonymized/    # 匿名加工情報 事例の設計文書
│   ├── case03_reidentification/ # 再識別デモ（ハッシュ化≠匿名化）の設計文書
│   └── case04_reconstruction/ # 再構築デモ（集計統計→個票復元）の設計文書
├── slides/                   # セミナースライドの正本（Marp・16:9）
│   ├── case0*.md             # 事例ごとのデッキ（docs/ の設計文書と同じ内容を通しで）
│   └── themes/pets.css       # スライド用テーマ
├── data/                     # 生成済みダミーデータ（Notebook が raw URL 等で取得）
├── notebooks/                # Google Colaboratory 用デモ Notebook
├── src/dummy_data/           # ダミーデータ生成スクリプト（seed 固定・再現可能）
├── tests/                    # ダミーデータ生成等の自動テスト
└── .claude/skills/           # case-study（事例再現の標準手順）
```

## ダミーデータの作り方

設計文書を正本とした**手書きの生成器**で作ります。

```text
docs/<case>/02_dummy_data_spec.md  →  src/dummy_data/<case>.py  →  data/<case>/raw/*.csv
```

seed と基準日を固定し、再生成がバイト一致すること、`groupby` で狙った傾向を検証することが
受け入れ条件です。手書きにしているのは、この教材の価値が「生成コードを読んで分かる」ことに
あるためで、case01〜case04 はすべて手書き生成器で実装しています。詳細は
[`.claude/skills/README.md`](.claude/skills/README.md) を参照してください。

## 配信・公開構成（3層）

デモは媒体を役割で分けて公開します（`docs/spec.md` 第25節）。

| 層 | 媒体 | 内容 |
|----|------|------|
| ① 検討 | GitHub Pages（HTML） | 事例理解・情報特性評価・**加工設計の決定** |
| ② 実装 | Google Colaboratory | 加工処理の**実行** |
| ③ 結果 | GitHub Pages（HTML） | 加工前後比較・**確認テスト結果**・加工後分析 |

- サイトは MkDocs + Material（`mkdocs.yml`）で `docs/` の Markdown から生成します。
- `main` への push で GitHub Actions（`.github/workflows/pages.yml`）が Pages へ自動デプロイします
  （公開先: <https://gghatano.github.io/pets-seminar-01/>）。

## 作業の進め方

`docs/spec.md` 第22節の実装順序に従います。設計成果物間に矛盾がある状態で Notebook 実装に進みません。
タスクは GitHub Issue で管理します。

## ライセンス

本リポジトリは用途に応じて2つのライセンスを併用します（詳細は [`LICENSE`](LICENSE)）。

| 対象 | ライセンス |
|------|-----------|
| 教材コンテンツ（`docs/` の文章・図・表、`data/` の合成データ） | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)（表示すれば改変・再配布可） |
| コード（`src/`・`notebooks/`・`tests/`・設定ファイル） | [MIT License](LICENSE) |

再利用の際は出典として本リポジトリ（`gghatano/pets-seminar-01`）を表示してください。
