"""③ 結果ページ（docs/case04_reconstruction/09_results.md）の主張が、コミット済み
公表統計に対する再構築の出力と一致することを保証する（spec §25.2）。

コア: **公表された統計表だけ**から再構築すると、解は一意で、真の個票 residents
（＝論文の唯一解）と文字単位で一致する。処理ロジックは
notebooks/case04_reconstruction.ipynb と一致させること。
"""

from __future__ import annotations

import math
from pathlib import Path

import pandas as pd

from dummy_data import case04_reconstruction as gen

RAW = Path(__file__).resolve().parents[1] / "data" / "case04_reconstruction" / "raw"


def _load_published_from_csv() -> list[gen.PublishedRow]:
    """コミット済み published_statistics.csv を PublishedRow 列に読み直す（攻撃者の入力）。"""
    df = pd.read_csv(RAW / "published_statistics.csv")
    rows = []
    for _, r in df.iterrows():
        count = None if pd.isna(r["人数"]) else int(r["人数"])
        median = None if pd.isna(r["中央値"]) else float(r["中央値"])
        mean = None if pd.isna(r["平均"]) else float(r["平均"])
        rows.append(gen.PublishedRow(str(r["表番号"]), str(r["グループ"]), count, median, mean))
    return rows


def test_reconstruction_is_unique_and_matches_residents():
    """公表統計のみからの再構築は一意で、真の個票（論文の解）と全一致する。"""
    published = _load_published_from_csv()
    rec = gen.reconstruct(published)
    assert rec.exhausted
    assert rec.unique, f"解が一意でない: {rec.status}, n={len(rec.solutions)}"
    got = [p.code() for p in rec.solutions[0]]
    paper = [p.code() for p in gen.RESIDENTS]
    assert got == paper
    assert got == ["8FBS", "18MWS", "24FWS", "30MWM", "36FBM", "66FBM", "84MBM"]


def test_mean_interval_pins_black_female_total():
    """09 の例: 黒人女性 平均36.7×3人 → 合計は 110 の一択（丸め区間が整数を1点に絞る）。"""
    mean, size = 36.7, 3
    low = math.ceil((mean - 0.05) * size)
    high = math.floor((mean + 0.05) * size)
    assert low == high == 110


def test_seven_person_is_unique_from_same_shape_stats():
    """09補足の前提: 7人＋同じ7区分の統計 → 一意に確定し、真の個票と一致する。"""
    rec = gen.reconstruct(gen.published_stats(gen.RESIDENTS))
    assert rec.unique
    assert [p.code() for p in rec.solutions[0]] == [p.code() for p in gen.RESIDENTS]


def test_twentyfive_person_is_not_unique_from_same_shape_stats():
    """09補足の主張: 統計は同じ7区分のまま人数を25人に増やすと、解が一意に定まらない。

    同じ統計を満たす別々の個票が複数存在する（＝この統計だけからは復元できない）。
    「7人だから解けた」側面はあるが、本質は『統計量 ÷ 未知数』のバランスであることを示す。
    """
    assert len(gen.RESIDENTS_25) == 25
    rec = gen.reconstruct(gen.published_stats(gen.RESIDENTS_25), max_solutions=5)
    assert not rec.unique
    assert len(rec.solutions) >= 2  # 同じ統計を満たす別個票が複数


def test_twentyfive_person_committed_csv_matches_generator():
    """コミット済み residents_25.csv が生成器の RESIDENTS_25 と一致する（再生成一致）。"""
    df = pd.read_csv(RAW / "residents_25.csv")
    assert len(df) == 25
    expected = pd.DataFrame(
        gen.residents_rows(gen.RESIDENTS_25),
        columns=["住民ID", "年齢", "性別", "人種", "配偶関係"],
    )
    pd.testing.assert_frame_equal(df.reset_index(drop=True), expected)


def test_attribute_disclosure_bounds_hold_even_when_not_unique():
    """09補足の核心: 一意に復元できなくても、特定の人の値は狭く絞られる（部分開示）。

    25人・同じ7区分の統計では個票は一意に定まらないのに、最適化で各人の年齢の
    取りうる範囲を求めると、**最高齢の住民はどの復元でも 60 歳以上**、**最年少の住民は
    33 歳以下**に絞られる。年齢を年収などに置き換えれば「この人は必ず◯◯以下＝貧困層」
    という属性推論が、完全な復元なしに成立してしまう。
    """
    pub = gen.published_stats(gen.RESIDENTS_25)
    n = len(gen.RESIDENTS_25)

    # 一意には定まらない
    assert not gen.reconstruct(pub, max_solutions=3).unique

    # それでも、最高齢の住民の年齢は「どの整合的な復元でも 60 歳以上」に絞られる
    oldest_lo, _ = gen.age_slot_bounds(pub, n - 1)
    assert oldest_lo == 60

    # 最年少の住民の年齢は「どの整合的な復元でも 33 歳以下」に絞られる
    _, youngest_hi = gen.age_slot_bounds(pub, 0)
    assert youngest_hi == 33
