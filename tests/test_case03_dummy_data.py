"""case03（再識別デモ / タクシー走行履歴）ダミーデータ生成の自動テスト。

- 固定 seed による再現性（同一 seed → 同一データ）
- スキーマ・主キーの一意性・参照整合性・値域
- 運転者IDの形式（公知フォーマット）と、総当りの候補空間（10^6）に収まること
- 「無ソルト SHA-256 は総当りで可逆」という本デモの核となる性質
- コミット済み CSV とスキーマの整合
"""

from __future__ import annotations

import hashlib
from pathlib import Path

import numpy as np
import pandas as pd

from dummy_data import case03_reidentification as gen

RAW = Path(__file__).resolve().parents[1] / "data" / "case03_reidentification" / "raw"

DRIVER_COLS = ["運転者ID", "氏名", "営業所"]
TRIP_COLS_FULL = ["走行ID", "運転者ID", "乗車日時", "乗車地", "降車地", "走行距離km", "料金"]

OFFICE_NAMES = {name for _, name in gen.OFFICES}


def _generate():
    rng = np.random.default_rng(gen.SEED)
    drivers = gen._make_drivers(rng)
    trips = gen._make_trips(rng, drivers)
    return drivers, trips


def test_reproducible_with_fixed_seed():
    a = _generate()
    b = _generate()
    pd.testing.assert_frame_equal(a[0], b[0])
    pd.testing.assert_frame_equal(a[1], b[1])


def test_schema():
    drivers, trips = _generate()
    assert list(drivers.columns) == DRIVER_COLS
    assert list(trips.columns) == TRIP_COLS_FULL


def test_primary_keys_unique():
    drivers, trips = _generate()
    assert drivers["運転者ID"].is_unique
    assert trips["走行ID"].is_unique
    assert len(drivers) == gen.N_DRIVERS


def test_referential_integrity():
    drivers, trips = _generate()
    assert set(trips["運転者ID"]).issubset(set(drivers["運転者ID"]))


def test_value_domains():
    drivers, trips = _generate()
    assert set(drivers["営業所"]).issubset(OFFICE_NAMES)
    assert set(trips["乗車地"]).issubset(set(gen.AREAS))
    assert set(trips["降車地"]).issubset(set(gen.AREAS))
    assert (trips["乗車地"] != trips["降車地"]).all()  # 乗車地と降車地は必ず異なる
    assert (trips["料金"] > 0).all()
    assert (trips["走行距離km"] > 0).all()


def test_driver_id_public_format_and_low_entropy():
    """運転者IDは公知フォーマット `100-NNN-NNN`。事業者コードが固定のため候補空間は 10^6。"""
    drivers, _ = _generate()
    assert drivers["運転者ID"].str.match(rf"^{gen.OPERATOR_CODE}-\d{{3}}-\d{{3}}$").all()
    # 事業者コードが公知・固定である＝総当りの候補は 100-000-000 〜 100-999-999 の 10^6 通り。
    assert drivers["運転者ID"].str[:3].eq(gen.OPERATOR_CODE).all()


def test_unsalted_sha256_is_reversible_by_brute_force():
    """本デモの核: 無ソルト SHA-256 は、公知フォーマットの全列挙（10^6）で元IDに復元できる。

    運転者ハッシュ→運転者IDの対応表を総当りで構築し、全ハッシュが一意に復元でき、
    かつ元の運転者IDと一致することを確認する（数秒で完了する規模）。
    """
    drivers, _ = _generate()
    id_to_hash = {i: hashlib.sha256(i.encode()).hexdigest() for i in drivers["運転者ID"]}
    hashes = set(id_to_hash.values())
    assert len(hashes) == len(drivers)  # ハッシュ衝突なし＝1対1

    # 公知フォーマットの候補空間 100-{000..999}-{000..999} を全列挙して逆引き表を作る
    recovered: dict[str, str] = {}
    for a in range(1000):
        prefix = f"{gen.OPERATOR_CODE}-{a:03d}-"
        for b in range(1000):
            cid = f"{prefix}{b:03d}"
            h = hashlib.sha256(cid.encode()).hexdigest()
            if h in hashes:
                recovered[h] = cid

    assert len(recovered) == len(drivers)  # 全ハッシュを復元
    for did, h in id_to_hash.items():
        assert recovered[h] == did  # 復元IDが元IDと一致


def test_committed_csv_matches_schema():
    drivers = pd.read_csv(RAW / "drivers.csv")
    trips = pd.read_csv(RAW / "trips.csv")
    assert list(drivers.columns) == DRIVER_COLS
    assert list(trips.columns) == TRIP_COLS_FULL
    assert len(drivers) == gen.N_DRIVERS
    assert set(trips["運転者ID"]).issubset(set(drivers["運転者ID"]))
