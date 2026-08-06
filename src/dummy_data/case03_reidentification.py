"""case03（再識別デモ）ダミーデータ生成スクリプト。

タクシー運転者の走行履歴を題材に、「運転者IDを単純ハッシュ（無ソルト SHA-256）で
仮名化しただけの履歴データ」が、①ID形式の公知性（低エントロピー）と②ハッシュ方法の
単純さによって再識別（元IDの復元）されてしまう過程を体験するための教材用ダミーデータ。

参考にした実在事例（受講者向け本文には出典区分ラベルを付けず、各ページ末に出典を示す）:
- 2014年 NYC タクシーデータの再識別（Vijay Pandurangan）。メダリオン番号・運転者ライセンス
  番号を MD5 でハッシュ化して公開したが、番号形式が公知で候補が少なかったため全列挙で復元。
- ハッシュ化は仮名化であって匿名化ではない（EU 第29条作業部会 意見05/2014 等）。

方針（spec.md / .claude/skills/case-study）:
- 生成仕様は docs/case03_reidentification/02_dummy_data_spec.md を正本とする。
- 乱数 seed を固定し、同一データを再生成可能にする（バイト一致）。
- 2テーブル（運転者マスタ／走行履歴）を運転者IDで関連づける。
- 運転者IDは「事業者コード（公知・固定）＋営業所コード＋連番」の9桁。事業者コードが公知で
  固定のため、総当りの候補空間は約100万通り（10^6）に収まる＝数秒で全列挙できる（弱点①）。
- 走行履歴は再識別後に「営業所 × 立ち寄りエリア」の傾向が見えるよう、一様乱数にせず
  人工的な傾向を持たせる（レポート未記載の設定は教材用の独自設定）。

出力: data/case03_reidentification/raw/{drivers,trips}.csv

注意: 生成される氏名・運転者ID・走行履歴はすべて教材用の架空データであり、実在の個人・
車両・事業者とは無関係。ハッシュ化と再識別（総当り）は Notebook 側（層②）で行う。
"""

from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

# ---- 再現性のための固定値 --------------------------------------------------
SEED = 20260807
HISTORY_START = datetime(2026, 1, 1)  # 走行履歴の期間（約半年）
HISTORY_DAYS = 180
N_DRIVERS = 2000

# 運転者IDの形式（公知）: <事業者コード>-<営業所コード>-<連番>（各3桁）。
# 事業者コードはこの事業者では "100" で固定・公表されている（弱点①: 候補空間が 10^6 に縮む）。
OPERATOR_CODE = "100"

OUT_DIR = Path(__file__).resolve().parents[2] / "data" / "case03_reidentification" / "raw"

# ---- マスタ定義（すべて教材用の独自設定） ----------------------------------
# 営業所（営業所コード・名称・主な担当エリアの重み付け用インデックス）。
# 営業所コードは運転者IDの真ん中3桁になる。
OFFICES = [
    ("001", "丸の内営業所"),
    ("002", "品川営業所"),
    ("003", "新宿営業所"),
    ("004", "渋谷営業所"),
    ("005", "池袋営業所"),
    ("006", "上野営業所"),
    ("007", "羽田営業所"),
    ("008", "世田谷営業所"),
    ("009", "北千住営業所"),
    ("010", "吉祥寺営業所"),
]
DRIVERS_PER_OFFICE = N_DRIVERS // len(OFFICES)  # 200

# 乗降エリア（都内の代表エリア）。営業所ごとに立ち寄りやすいエリアに偏りを持たせる。
AREAS = [
    "丸の内",
    "品川",
    "新宿",
    "渋谷",
    "池袋",
    "上野",
    "羽田空港",
    "銀座",
    "六本木",
    "東京駅",
    "浅草",
    "吉祥寺",
]

# 営業所インデックス → 立ち寄りやすいエリア（重みを高める）。再識別後に
# 「どの営業所の運転者がどこを流しているか」の傾向が見えるようにするための独自設定。
OFFICE_AREA_BIAS = {
    0: ["丸の内", "東京駅", "銀座"],
    1: ["品川", "羽田空港", "銀座"],
    2: ["新宿", "渋谷", "六本木"],
    3: ["渋谷", "六本木", "新宿"],
    4: ["池袋", "新宿", "上野"],
    5: ["上野", "浅草", "東京駅"],
    6: ["羽田空港", "品川", "銀座"],
    7: ["渋谷", "吉祥寺", "六本木"],
    8: ["浅草", "上野", "池袋"],
    9: ["吉祥寺", "新宿", "渋谷"],
}

SURNAMES = [
    "佐藤",
    "鈴木",
    "高橋",
    "田中",
    "伊藤",
    "渡辺",
    "山本",
    "中村",
    "小林",
    "加藤",
    "吉田",
    "山田",
    "佐々木",
    "松本",
    "井上",
    "木村",
]
GIVEN = [
    "翔太",
    "大輔",
    "直樹",
    "健一",
    "拓也",
    "誠",
    "浩二",
    "隆",
    "聡",
    "彩",
    "美咲",
    "陽子",
    "麻衣",
    "由美",
    "遥",
    "杏",
]


def _make_drivers(rng: np.random.Generator) -> pd.DataFrame:
    rows = []
    for oi, (office_code, office_name) in enumerate(OFFICES):
        for serial in range(1, DRIVERS_PER_OFFICE + 1):
            driver_id = f"{OPERATOR_CODE}-{office_code}-{serial:03d}"
            name = f"{rng.choice(SURNAMES)} {rng.choice(GIVEN)}"
            rows.append([driver_id, name, office_name])
    df = pd.DataFrame(rows, columns=["運転者ID", "氏名", "営業所"])
    return df


def _area_weights(office_index: int) -> np.ndarray:
    w = np.ones(len(AREAS), dtype=float)
    for area in OFFICE_AREA_BIAS.get(office_index, []):
        if area in AREAS:
            w[AREAS.index(area)] += 4.0
    return w / w.sum()


def _make_trips(rng: np.random.Generator, drivers: pd.DataFrame) -> pd.DataFrame:
    office_of = {name: i for i, (_, name) in enumerate(OFFICES)}
    rows: list[list] = []
    trip_counter = 0

    for _, drv in drivers.iterrows():
        oi = office_of[drv["営業所"]]
        area_w = _area_weights(oi)
        n_trips = int(rng.integers(3, 16))  # 3〜15 走行
        for _ in range(n_trips):
            trip_counter += 1
            trip_id = f"R{trip_counter:07d}"

            offset = int(rng.integers(0, HISTORY_DAYS + 1))
            secs = int(rng.integers(5 * 3600, 26 * 3600) % (24 * 3600))  # 早朝〜深夜
            dt = HISTORY_START + timedelta(days=offset, seconds=secs)

            pickup = AREAS[rng.choice(len(AREAS), p=area_w)]
            dropoff = pickup
            while dropoff == pickup:
                dropoff = AREAS[rng.choice(len(AREAS))]

            distance = round(float(np.clip(rng.normal(6.0, 4.0), 0.8, 35.0)), 1)
            fare = int(500 + distance * 400 * rng.uniform(0.9, 1.15))  # 初乗り+距離
            rows.append(
                [
                    trip_id,
                    drv["運転者ID"],
                    dt.strftime("%Y-%m-%d %H:%M:%S"),
                    pickup,
                    dropoff,
                    distance,
                    fare,
                ]
            )

    df = pd.DataFrame(
        rows,
        columns=["走行ID", "運転者ID", "乗車日時", "乗車地", "降車地", "走行距離km", "料金"],
    )
    return df


def main() -> None:
    rng = np.random.default_rng(SEED)
    drivers = _make_drivers(rng)
    trips = _make_trips(rng, drivers)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    drivers.to_csv(OUT_DIR / "drivers.csv", index=False, encoding="utf-8")
    trips.to_csv(OUT_DIR / "trips.csv", index=False, encoding="utf-8")

    print(f"drivers: {len(drivers):>6} rows -> {OUT_DIR / 'drivers.csv'}")
    print(f"trips:   {len(trips):>6} rows -> {OUT_DIR / 'trips.csv'}")


if __name__ == "__main__":
    main()
