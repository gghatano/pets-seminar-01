"""③ 結果ページ（docs/case03_reidentification/09_results.md）の数値が、コミット済み
データに対する Notebook の仮名化・再識別処理の出力と一致することを保証する
（spec §25.2「サイト上の結果 = 実際の実行結果」）。

09_results.md の表・本文はサイトに手書きで載っているため、生成器・seed・処理ロジックを
変えると静かに乖離しうる。ここで再計算して照合し、乖離を CI で検出する。

注: 処理ロジックは notebooks/case03_reidentification.ipynb と一致させること。Notebook を
変更したら本テストの期待値も見直す。case02 の test_case02_results.py と対称。
"""

from __future__ import annotations

import hashlib
import hmac
from pathlib import Path

import pandas as pd

RAW = Path(__file__).resolve().parents[1] / "data" / "case03_reidentification" / "raw"
OPERATOR_CODE = "100"
SECRET_KEY = b"operator-secret-key-demo"  # Notebook の対策デモと同じ鍵


def _sha256(s: str) -> str:
    return hashlib.sha256(s.encode()).hexdigest()


def _load():
    drivers = pd.read_csv(RAW / "drivers.csv")
    trips = pd.read_csv(RAW / "trips.csv")
    return drivers, trips


def _publish_pseudonymized(trips: pd.DataFrame) -> pd.DataFrame:
    """事業者が公開した「仮名化済み走行履歴」（運転者ID → 無ソルト SHA-256）。"""
    pseudo = trips.drop(columns=["運転者ID", "走行ID"]).copy()
    pseudo.insert(0, "運転者ハッシュ", trips["運転者ID"].map(_sha256))
    return pseudo


def _bruteforce_table(target_hashes: set[str]) -> dict[str, str]:
    """公知フォーマット 100-NNN-NNN（10^6）を全列挙して ハッシュ→運転者ID の対応表を作る。"""
    recovered: dict[str, str] = {}
    for a in range(1000):
        prefix = f"{OPERATOR_CODE}-{a:03d}-"
        for b in range(1000):
            cid = f"{prefix}{b:03d}"
            h = _sha256(cid)
            if h in target_hashes:
                recovered[h] = cid
    return recovered


def test_record_counts_match_results_doc():
    """09「データ規模」: drivers 2,000 / trips 17,950 / 公開履歴の運転者ハッシュ 2,000種。"""
    drivers, trips = _load()
    assert len(drivers) == 2000
    assert len(trips) == 17950
    pseudo = _publish_pseudonymized(trips)
    assert pseudo["運転者ハッシュ"].nunique() == 2000
    assert len(pseudo) == 17950


def test_step1_known_driver_confirms_method():
    """09「攻撃①」: 既知の運転者ID 100-001-001 のハッシュが公開データに一致する。"""
    drivers, trips = _load()
    pseudo = _publish_pseudonymized(trips)
    known_id = "100-001-001"
    assert drivers["運転者ID"].iloc[0] == known_id
    known_hash = _sha256(known_id)
    assert known_hash == "87145a713eecd1e3b9e383ca754cbc1c11d48322c9469eb29f86d1135a542d79"
    assert known_hash in set(pseudo["運転者ハッシュ"])


def test_step2_full_recovery_matches_results_doc():
    """09「攻撃②」: 総当りで 2,000 種すべてを復元し、全 17,950 行の運転者IDが原データと一致。"""
    drivers, trips = _load()
    pseudo = _publish_pseudonymized(trips)
    targets = set(pseudo["運転者ハッシュ"])
    recovered = _bruteforce_table(targets)
    assert len(recovered) == 2000
    restored = pseudo["運転者ハッシュ"].map(recovered)
    assert (restored.to_numpy() == trips["運転者ID"].to_numpy()).all()


def test_office_top_area_examples_match_results_doc():
    """09「再識別で分かること」: 復元後、営業所別の最頻乗車地の例が一致する。"""
    drivers, trips = _load()
    m = trips.merge(drivers, on="運転者ID")
    top = m.groupby("営業所")["乗車地"].agg(lambda s: s.value_counts().index[0]).to_dict()
    assert top["新宿営業所"] == "新宿"
    assert top["渋谷営業所"] == "渋谷"
    assert top["羽田営業所"] == "品川"


def test_hmac_countermeasure_defeats_bruteforce():
    """09「対策」: 秘密鍵付きハッシュ（HMAC）にすると、同じ総当りでは1件も復元できない。"""
    drivers, trips = _load()
    # 事業者が HMAC-SHA256（鍵つき）で仮名化した場合の公開ハッシュ
    hmac_hashes = {
        hmac.new(SECRET_KEY, i.encode(), hashlib.sha256).hexdigest() for i in trips["運転者ID"]
    }
    # 攻撃者は鍵を知らないので、素の SHA-256 で総当りする
    recovered = _bruteforce_table(hmac_hashes)
    assert len(recovered) == 0
