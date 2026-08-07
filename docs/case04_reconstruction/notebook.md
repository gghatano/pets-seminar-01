# ② 実装（Google Colaboratory） — 6/7

<div class="wizard" markdown="1">
再構築デモの流れ
{ .wizard-cap }

1. [全体概要](01_case_summary.md)
2. [データを見る](03_table_definition_before.md)
3. [弱点の評価](04_column_classification.md)
4. [攻撃の設計](05_processing_design.md)
5. [攻撃の仕様](06_processing_spec.md)
6. **実装**
7. [結果確認](09_results.md)
</div>

攻撃の設計（[④ 攻撃の設計](05_processing_design.md)）にもとづく **公表統計 → 個票の再構築** の実演は、Google Colaboratory 上の Notebook で行います。ブラウザだけで上から順に実行できます（制約ソルバ **CP-SAT / OR-Tools** を `pip install` します）。

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/gghatano/pets-seminar-01/blob/main/notebooks/case04_reconstruction.ipynb){ .md-button }

## Notebook で行うこと

- GitHub 上の公表統計表（と、答え合わせ用の個票）の取得
- 統計を制約に翻訳（人数・平均→合計区間・中央値→順序統計量）
- CP-SAT で**全解を数え尽くし**、解が**一意**であることを確認
- **再構築の成立を確認**（唯一解が真の個票と全員一致・秘匿7行でも成立）
- **対策の理解**（差分プライバシー＝統計にノイズを加える／公表量・精度の制御）

コードは、読めば何をしているか分かる粒度で書いています。実行結果は [③ 結果](09_results.md) にまとめています。

!!! info "この Notebook の位置づけ"
    攻撃コードは、**安易な統計公表がいかに脆いかを具体的に理解し、正しい対策（差分プライバシー等）に結びつける**ための教材です。実在の個人・実データは扱わず、論文が公表した架空ブロック（7人）の数値を用います。
