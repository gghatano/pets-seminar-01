"""case04（再構築デモ）固定データの自動テスト。

- 決定的生成（乱数なし）→ residents/published がモジュール定数と一致
- スキーマ・値域
- **公表統計が真の個票 residents から再計算した値と整合する**（独立検算。
  公表表と論文解が同じ間違いをしていないことを別経路で確認）
- コミット済み CSV とスキーマの整合
"""

from __future__ import annotations

import statistics
from pathlib import Path

import pandas as pd

from dummy_data import case04_reconstruction as gen

RAW = Path(__file__).resolve().parents[1] / "data" / "case04_reconstruction" / "raw"

RESIDENT_COLS = ["住民ID", "年齢", "性別", "人種", "配偶関係"]
PUBLISHED_COLS = ["表番号", "グループ", "人数", "中央値", "平均"]


def test_residents_match_paper_solution():
    """residents は論文の唯一解（7人）。"""
    assert len(gen.RESIDENTS) == 7
    codes = [p.code() for p in gen.RESIDENTS]
    assert codes == ["8FBS", "18MWS", "24FWS", "30MWM", "36FBM", "66FBM", "84MBM"]


def test_generated_tables_schema_and_domains():
    residents = pd.DataFrame(gen.residents_rows(), columns=RESIDENT_COLS)
    published = pd.DataFrame(gen.published_rows(), columns=PUBLISHED_COLS)
    assert list(residents.columns) == RESIDENT_COLS
    assert list(published.columns) == PUBLISHED_COLS
    assert set(residents["性別"]) <= {"女性", "男性"}
    assert set(residents["人種"]) <= {"黒人", "白人"}
    assert set(residents["配偶関係"]) <= {"既婚", "独身"}
    assert len(published) == 14


def test_seven_rows_are_suppressed():
    """14行中7行が秘匿（人数の少ない欄を伏せても再構築できる、というデモの前提）。"""
    suppressed = [r for r in gen.PUBLISHED if r.suppressed]
    assert len(suppressed) == 7


def test_published_statistics_are_consistent_with_residents():
    """公表統計（人数・中央値・平均）が真の個票から再計算した値と一致する（独立検算）。"""
    res = gen.RESIDENTS
    for row in gen.PUBLISHED:
        if row.suppressed:
            continue
        members = [p for p in res if gen.GROUP_PREDICATES[row.group](p)]
        ages = sorted(p.age for p in members)
        assert len(members) == row.count, row.label
        assert abs(statistics.median(ages) - row.median) < 1e-9, row.label
        assert abs(round(sum(ages) / len(members), 1) - row.mean) < 1e-9, row.label


def test_committed_csv_matches_generated():
    residents = pd.read_csv(RAW / "residents.csv")
    published = pd.read_csv(RAW / "published_statistics.csv")
    assert list(residents.columns) == RESIDENT_COLS
    assert list(published.columns) == PUBLISHED_COLS
    assert len(residents) == 7
    assert len(published) == 14
    # 生成器の出力とコミット済み CSV が一致（再生成一致）
    gen_res = pd.DataFrame(gen.residents_rows(), columns=RESIDENT_COLS)
    pd.testing.assert_frame_equal(residents.reset_index(drop=True), gen_res)
