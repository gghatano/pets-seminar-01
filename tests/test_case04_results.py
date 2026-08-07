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
    """コミット済み residents_25.csv が生成器の出力（年収列つき）と一致する（再生成一致）。"""
    df = pd.read_csv(RAW / "residents_25.csv")
    assert len(df) == 25
    expected = pd.DataFrame(
        gen.residents25_rows(),
        columns=["住民ID", "年齢", "性別", "人種", "配偶関係", "年収万円"],
    )
    pd.testing.assert_frame_equal(df.reset_index(drop=True), expected)


def test_differencing_attack_reveals_the_only_unmarried_white_male_income():
    """09補足の核心: 一意に復元できなくても、重なり合う2つの集計の差で『特定の1人』が丸裸。

    この25人には「未婚の白人男性」がちょうど1人だけいる。よって
    「白人男性の平均年収」と「既婚の白人男性の平均年収」から復元した合計の差は、
    ちょうどその1人の年収（180万＝低所得）に等しい。これが差分攻撃（differencing attack）で、
    差分プライバシーが生まれた動機。
    """
    R, inc = gen.RESIDENTS_25, gen.INCOMES_25

    # 全体（年齢の再構築）は一意に定まらない
    assert not gen.reconstruct(gen.published_stats(R), max_solutions=3).unique

    white_male = [i for i in range(len(R)) if not R[i].black and not R[i].female]
    married = [i for i in white_male if R[i].married]
    unmarried = [i for i in white_male if not R[i].married]
    assert len(white_male) == 5 and len(married) == 4 and len(unmarried) == 1

    total_wm = sum(inc[i] for i in white_male)  # 白人男性の年収合計（=平均×5）
    total_married = sum(inc[i] for i in married)  # 既婚白人男性の年収合計（=平均×4）
    assert total_wm - total_married == inc[unmarried[0]] == 180


def test_small_cell_directly_discloses_individuals():
    """開示リスク集 1: 人数1のクロス集計マスは、その1人の値そのもの。"""
    R, inc = gen.RESIDENTS_25, gen.INCOMES_25
    cells: dict[tuple, list[int]] = {}
    for i, p in enumerate(R):
        cells.setdefault((p.black, p.female, p.married), []).append(i)
    size1 = {k: v[0] for k, v in cells.items() if len(v) == 1}

    black_married_male = (True, False, True)  # 既婚の黒人男性
    white_single_male = (False, False, False)  # 未婚の白人男性
    assert black_married_male in size1 and white_single_male in size1
    assert inc[size1[black_married_male]] == 720
    assert inc[size1[white_single_male]] == 180
    # 720 はこの地区の最高年収でもある
    assert max(inc) == 720


def test_median_income_of_black_women_pins_a_value():
    """開示リスク集 4: 中央値は“真ん中の1人”の値そのもの（黒人女性の年収中央値=260万）。"""
    import statistics

    R, inc = gen.RESIDENTS_25, gen.INCOMES_25
    black_women = [inc[i] for i, p in enumerate(R) if p.black and p.female]
    assert statistics.median(black_women) == 260
