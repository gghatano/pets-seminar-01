# このディレクトリのスキル

| スキル | 役割 |
|--------|------|
| `case-study` | 事例再現の標準手順（要件整理 → 事例整理 → ダミーデータ → 加工設計 → Notebook → 結果）|

## ダミーデータ生成は手書き生成器で行う

本プロジェクトのダミーデータは、**設計文書を正本とした手書きの生成器**で作ります。

```
docs/<case>/02_dummy_data_spec.md  →  src/dummy_data/<case>.py  →  data/<case>/raw/*.csv
```

seed と基準日（`REFERENCE_DATE`）を固定し、再生成がバイト一致すること、
`groupby` の簡易チェックで狙った傾向を検証すること、が受け入れ条件です（`case-study` スキル参照）。

**手書きにしている理由**は、この教材の価値が「生成コードを読んで分かる」ことにあるためです。
レポートで構造・加工方法が明示された事例を忠実に再現する用途では、自動生成より手書きが適します。
case01〜case04 はすべて手書き生成器で実装しました。

## 合成データ生成パイプラインについて

以前このディレクトリには [gghatano/mockdata-generator](https://github.com/gghatano/mockdata-generator)
由来の合成データ生成パイプライン（`synthesize` PM ＋ 5 ステップ）を vendored で置いていましたが、
**一度も使わないまま上流だけが更新されていた**ため削除しました。

仕様が複雑・未知で、スキーマ推定や制約プランニング・評価ループの恩恵が大きいケースに
遭遇したら、上流の後継である `generation` プラグインを入れて使ってください。
vendored のコピーを抱えるより、こちらのほうが常に新しい状態で使えます。

```bash
claude plugin marketplace add gghatano/skill-repository
claude plugin install generation@gghatano-skills
```

どちらの方法で作っても、最終成果物は `src/dummy_data/` と `data/<case>/raw/`、
seed 固定・再現可能、という受け入れ条件は変わりません。

## 注意

- 個人情報の直接コピーは禁止（本プロジェクトの原則。`docs/spec.md` 第2.1節）。
