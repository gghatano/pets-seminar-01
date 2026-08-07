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
