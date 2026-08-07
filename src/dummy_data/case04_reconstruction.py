"""case04（データベース再構築デモ）の固定データ生成＋再構築ソルバ。

米国センサス局が公表した架空ブロック（7人）の例を、公表数値のまま再現する教材。
攻撃者は元の個票を一切見られず、**公表された集計統計だけ**から個票を復元する
（Database Reconstruction Attack）。集計統計を多数・高精度に公表すると、連立制約を
解くように個票が一意に定まってしまう——差分プライバシー導入（米国2020年国勢調査）の
動機になった事例。

出典（受講者向け本文には出典区分ラベルを付けず、各ページ末に出典を示す）:
- Simson Garfinkel, John M. Abowd, Christian Martindale,
  "Understanding Database Reconstruction Attacks on Public Data",
  Communications of the ACM 62(3), 46–53, 2019. https://doi.org/10.1145/3287287

このモジュールは2つの役割を持つ:
1. 固定データ（residents＝真の個票 / published_statistics＝公表統計表）を出力する。
   乱数を使わない決定的な生成なので、再生成は常にバイト一致する。
2. 公表統計だけから個票を再構築する CP-SAT ソルバ（notebook と対称。テストが import する）。

**技術的なポイント**: 公表統計が人数だけでなく中央値・平均を含む点が肝。
- 平均は線形。「グループの年齢の合計 = 平均 × 人数」。公表値は丸めてあるので合計は区間に落ちる。
- 中央値は順序統計量なので線形に書けない。人を年齢の昇順に並べ（同じ集合の並べ替えは
  対称性の除去にすぎない）、「グループの k 番目の人」を指せるようにする。

注意: 属性（性別・人種・配偶関係）は原典（米国センサスの例）の区分をそのまま用いた
教材用の固定データであり、実在の個人とは無関係。
"""

from __future__ import annotations

import math
import statistics
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Sequence

from ortools.sat.python import cp_model

MAX_AGE = 115
ADULT_AGE = 18

OUT_DIR = Path(__file__).resolve().parents[2] / "data" / "case04_reconstruction" / "raw"


@dataclass(frozen=True)
class Person:
    age: int
    female: bool
    black: bool
    married: bool

    def code(self) -> str:
        """論文と同じ `8FBS` 形式（年齢＋性別F/M＋人種B/W＋配偶M/S）。"""
        return (
            f"{self.age}"
            f"{'F' if self.female else 'M'}"
            f"{'B' if self.black else 'W'}"
            f"{'M' if self.married else 'S'}"
        )


# 論文が示した唯一解（＝真の個票 residents）。再現できたかの答え合わせに使う。
RESIDENTS: tuple[Person, ...] = (
    Person(8, True, True, False),
    Person(18, False, False, False),
    Person(24, True, False, False),
    Person(30, False, False, True),
    Person(36, True, True, True),
    Person(66, True, True, True),
    Person(84, False, True, True),
)

# 「7人だから解けたのでは？」を検証するための、同じ属性構造をもつ25人の固定個票。
# 乱数で作った後に凍結したもの（再生成不要・バイト固定）。同じ“種類”の統計を公表しても、
# 未知数が増えるぶん解が一意に定まらないことを示すために使う。
RESIDENTS_25: tuple[Person, ...] = (
    Person(26, False, False, True),
    Person(55, False, False, True),
    Person(37, True, False, False),
    Person(41, False, False, False),
    Person(34, True, True, True),
    Person(32, True, False, True),
    Person(55, True, True, False),
    Person(17, True, True, False),
    Person(69, True, False, False),
    Person(56, False, True, False),
    Person(60, True, False, True),
    Person(71, False, True, False),
    Person(26, False, True, True),
    Person(74, True, False, False),
    Person(33, True, False, True),
    Person(68, True, True, False),
    Person(22, True, True, False),
    Person(24, False, True, False),
    Person(18, False, False, True),
    Person(87, True, True, True),
    Person(39, True, True, True),
    Person(73, True, False, False),
    Person(43, False, True, False),
    Person(29, False, False, True),
    Person(54, True, False, False),
)

# 25人それぞれの年収（万円・固定値）。RESIDENTS_25 と同じ並び。
# 差分攻撃の題材。この25人には「未婚の白人男性」がちょうど1人（下記 index 3）だけおり、
# 「白人男性の平均年収」と「既婚の白人男性の平均年収」の差で、その1人の年収が丸裸になる。
# その1人の年収を意図的に低く（180万）してあり、低所得＝貧困層と名指しされる例にする。
INCOMES_25: tuple[int, ...] = (
    680,
    720,
    420,
    180,
    520,
    610,
    300,
    0,
    280,
    540,
    660,
    150,
    720,
    330,
    580,
    260,
    210,
    190,
    300,
    120,
    640,
    350,
    470,
    520,
    300,
)


@dataclass(frozen=True)
class PublishedRow:
    """公表された統計表の1行。秘匿された欄は None。"""

    label: str
    group: str
    count: int | None = None
    median: float | None = None
    mean: float | None = None

    @property
    def suppressed(self) -> bool:
        return self.count is None and self.median is None and self.mean is None


# 論文の Table 1 をそのまま写したもの。秘匿された欄は None。
# 性別 female=1 / 人種 black=1 / 配偶 married=1 で符号化。
PUBLISHED: tuple[PublishedRow, ...] = (
    PublishedRow("1A", "総人口", count=7, median=30, mean=38),
    PublishedRow("2A", "女性", count=4, median=30, mean=33.5),
    PublishedRow("2B", "男性", count=3, median=30, mean=44),
    PublishedRow("2C", "黒人", count=4, median=51, mean=48.5),
    PublishedRow("2D", "白人", count=3, median=24, mean=24),
    PublishedRow("3A", "独身の成人"),
    PublishedRow("3B", "既婚の成人", count=4, median=51, mean=54),
    PublishedRow("4A", "黒人女性", count=3, median=36, mean=36.7),
    PublishedRow("4B", "黒人男性"),
    PublishedRow("4C", "白人男性"),
    PublishedRow("4D", "白人女性"),
    PublishedRow("5A", "5歳未満"),
    PublishedRow("5B", "18歳未満"),
    PublishedRow("5C", "64歳以上"),
)

# グループ名 → 個票（Person）がそのグループに属するかの述語。統計の再計算と、
# 攻撃者が持つ「表ラベルの意味」を表す。年齢しきい値のグループは秘匿されているので
# 制約には使わないが、公表表の整合検算のために定義しておく。
GROUP_PREDICATES = {
    "総人口": lambda p: True,
    "女性": lambda p: p.female,
    "男性": lambda p: not p.female,
    "黒人": lambda p: p.black,
    "白人": lambda p: not p.black,
    "独身の成人": lambda p: p.age >= ADULT_AGE and not p.married,
    "既婚の成人": lambda p: p.age >= ADULT_AGE and p.married,
    "黒人女性": lambda p: p.black and p.female,
    "黒人男性": lambda p: p.black and not p.female,
    "白人男性": lambda p: not p.black and not p.female,
    "白人女性": lambda p: not p.black and p.female,
    "5歳未満": lambda p: p.age < 5,
    "18歳未満": lambda p: p.age < ADULT_AGE,
    "64歳以上": lambda p: p.age >= 64,
}

# 7人版の公表統計と“同じ種類”のグループ（＝秘匿されず数値が出ている7区分）。
# 任意の個票集合に対して、この形の統計を計算するのに使う（25人版の実験など）。
SAME_SHAPE_GROUPS = ("総人口", "女性", "男性", "黒人", "白人", "既婚の成人", "黒人女性")


def published_stats(
    residents: Sequence[Person], groups: Sequence[str] = SAME_SHAPE_GROUPS
) -> list[PublishedRow]:
    """個票集合から、指定グループの人数・中央値・平均（小数第1位）を計算して公表行にする。"""
    rows = []
    for i, g in enumerate(groups):
        members = [p for p in residents if GROUP_PREDICATES[g](p)]
        if not members:
            continue
        ages = sorted(p.age for p in members)
        rows.append(
            PublishedRow(
                f"S{i}", g, len(members), statistics.median(ages), round(statistics.mean(ages), 1)
            )
        )
    return rows


# ---- 固定データの出力 ------------------------------------------------------
def residents_rows(residents: Sequence[Person] = RESIDENTS) -> list[list]:
    rows = []
    for i, p in enumerate(residents, start=1):
        rows.append(
            [
                f"P{i:02d}",
                p.age,
                "女性" if p.female else "男性",
                "黒人" if p.black else "白人",
                "既婚" if p.married else "独身",
            ]
        )
    return rows


def residents25_rows() -> list[list]:
    """25人版（差分攻撃の題材）。年齢に加えて年収（万円）の列を持つ。"""
    rows = []
    for i, (p, income) in enumerate(zip(RESIDENTS_25, INCOMES_25), start=1):
        rows.append(
            [
                f"P{i:02d}",
                p.age,
                "女性" if p.female else "男性",
                "黒人" if p.black else "白人",
                "既婚" if p.married else "独身",
                income,
            ]
        )
    return rows


def published_rows() -> list[list]:
    rows = []
    for r in PUBLISHED:
        rows.append(
            [
                r.label,
                r.group,
                "" if r.count is None else r.count,
                "" if r.median is None else r.median,
                "" if r.mean is None else r.mean,
            ]
        )
    return rows


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    import csv

    with open(OUT_DIR / "residents.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["住民ID", "年齢", "性別", "人種", "配偶関係"])
        w.writerows(residents_rows())

    with open(OUT_DIR / "published_statistics.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["表番号", "グループ", "人数", "中央値", "平均"])
        w.writerows(published_rows())

    with open(OUT_DIR / "residents_25.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["住民ID", "年齢", "性別", "人種", "配偶関係", "年収万円"])
        w.writerows(residents25_rows())

    print(f"residents:             {len(RESIDENTS):>3} rows -> {OUT_DIR / 'residents.csv'}")
    print(
        f"published_statistics:  {len(PUBLISHED):>3} rows -> {OUT_DIR / 'published_statistics.csv'}"
    )
    print(f"residents_25:          {len(RESIDENTS_25):>3} rows -> {OUT_DIR / 'residents_25.csv'}")


# ---- 公表統計だけからの再構築（CP-SAT） ------------------------------------
@dataclass
class Reconstruction:
    solutions: list[list[Person]] = field(default_factory=list)
    exhausted: bool = False
    status: str = ""

    @property
    def unique(self) -> bool:
        return self.exhausted and len(self.solutions) == 1

    def to_json(self) -> dict[str, Any]:
        return {
            "n_solutions": len(self.solutions),
            "exhausted": self.exhausted,
            "unique": self.unique,
            "status": self.status,
            "solutions": [[p.code() for p in s] for s in self.solutions],
        }


def _members_for(model, people, group: str, adult, everyone) -> list:
    """グループに属するかどうかを、人ごとの CP-SAT リテラルで返す。"""
    n = len(people)
    if group == "総人口":
        return everyone
    if group == "女性":
        return [people[i]["female"] for i in range(n)]
    if group == "男性":
        return [people[i]["female"].Not() for i in range(n)]
    if group == "黒人":
        return [people[i]["black"] for i in range(n)]
    if group == "白人":
        return [people[i]["black"].Not() for i in range(n)]
    flags = []
    for i in range(n):
        flag = model.new_bool_var(f"g_{group}_{i}")
        if group == "既婚の成人":
            model.add_bool_and([adult[i], people[i]["married"]]).only_enforce_if(flag)
            model.add_bool_or([adult[i].Not(), people[i]["married"].Not()]).only_enforce_if(
                flag.Not()
            )
        elif group == "独身の成人":
            model.add_bool_and([adult[i], people[i]["married"].Not()]).only_enforce_if(flag)
            model.add_bool_or([adult[i].Not(), people[i]["married"]]).only_enforce_if(flag.Not())
        elif group == "黒人女性":
            model.add_bool_and([people[i]["black"], people[i]["female"]]).only_enforce_if(flag)
            model.add_bool_or(
                [people[i]["black"].Not(), people[i]["female"].Not()]
            ).only_enforce_if(flag.Not())
        else:
            raise ValueError(f"グループ {group!r} の membership 定義がない")
        flags.append(flag)
    return flags


def _kth_age(model, ages, members, k: int, name: str):
    """グループの中で k 番目（1始まり）に若い人の年齢を表す変数。

    年齢は全体で昇順なので、グループ内順位は添字順。「i がグループの k 番目」＝
    「i はグループ員 かつ 先行するグループ員が k-1 人」。
    """
    n = len(ages)
    value = model.new_int_var(0, MAX_AGE, name)
    flags = []
    for i in range(n):
        is_kth = model.new_bool_var(f"{name}_{i}")
        flags.append(is_kth)
        model.add(members[i] == 1).only_enforce_if(is_kth)
        model.add(sum(members[:i]) == k - 1).only_enforce_if(is_kth)
        model.add(value == ages[i]).only_enforce_if(is_kth)
    model.add(sum(flags) == 1)
    return value


def _contribution(model, age, member, name: str):
    """グループに属していれば年齢、属していなければ 0（変数どうしの積を避ける）。"""
    value = model.new_int_var(0, MAX_AGE, name)
    model.add(value == age).only_enforce_if(member)
    model.add(value == 0).only_enforce_if(member.Not())
    return value


def _apply(model, ages, row: PublishedRow, members: Sequence) -> None:
    """公表された1行を制約に翻訳する。"""
    n = len(ages)
    size = row.count
    if size is not None:
        model.add(sum(members) == size)

    if row.mean is not None and size:
        # 公表値は小数第1位に丸め。真の合計が取りうる範囲を区間で書く。
        low = math.ceil((row.mean - 0.05) * size)
        high = math.floor((row.mean + 0.05) * size)
        total = sum(
            _contribution(model, ages[i], members[i], f"c_{row.label}_{i}") for i in range(n)
        )
        model.add(total >= low)
        model.add(total <= high)

    if row.median is not None and size:
        if size % 2 == 1:
            middle = _kth_age(model, ages, members, size // 2 + 1, f"m_{row.label}")
            model.add(middle == int(row.median))
        else:
            lower = _kth_age(model, ages, members, size // 2, f"lo_{row.label}")
            upper = _kth_age(model, ages, members, size // 2 + 1, f"hi_{row.label}")
            model.add(lower + upper == int(round(row.median * 2)))


class _Collector(cp_model.CpSolverSolutionCallback):
    def __init__(self, ages, people, cap: int):
        super().__init__()
        self._ages = ages
        self._people = people
        self._cap = cap
        self.solutions: list[list[Person]] = []

    def on_solution_callback(self) -> None:
        n = len(self._ages)
        self.solutions.append(
            [
                Person(
                    age=int(self.value(self._ages[i])),
                    female=bool(self.value(self._people[i]["female"])),
                    black=bool(self.value(self._people[i]["black"])),
                    married=bool(self.value(self._people[i]["married"])),
                )
                for i in range(n)
            ]
        )
        if len(self.solutions) > self._cap:
            self.stop_search()


def _build_model(published: Sequence[PublishedRow]):
    """公表統計を制約に落とし込んだ CP-SAT モデルを組み立てる。

    返り値の (model, ages, people) は、再構築（全解列挙）にも、個人の値の
    上限・下限を求める最適化にも使える。
    """
    total_row = next(r for r in published if r.group == "総人口")
    n_people = int(total_row.count)

    model = cp_model.CpModel()
    ages = [model.new_int_var(0, MAX_AGE, f"age_{i}") for i in range(n_people)]
    people = [
        {
            "female": model.new_bool_var(f"female_{i}"),
            "black": model.new_bool_var(f"black_{i}"),
            "married": model.new_bool_var(f"married_{i}"),
        }
        for i in range(n_people)
    ]

    # 年齢の昇順に並べる（人の集合は同じなので対称性の除去にすぎない）。
    for i in range(n_people - 1):
        model.add(ages[i] <= ages[i + 1])

    # 未成年は独身として記録される。
    for i in range(n_people):
        is_child = model.new_bool_var(f"child_{i}")
        model.add(ages[i] < ADULT_AGE).only_enforce_if(is_child)
        model.add(ages[i] >= ADULT_AGE).only_enforce_if(is_child.Not())
        model.add(people[i]["married"] == 0).only_enforce_if(is_child)

    adult = []
    for i in range(n_people):
        flag = model.new_bool_var(f"adult_{i}")
        model.add(ages[i] >= ADULT_AGE).only_enforce_if(flag)
        model.add(ages[i] < ADULT_AGE).only_enforce_if(flag.Not())
        adult.append(flag)

    everyone = []
    for i in range(n_people):
        flag = model.new_bool_var(f"all_{i}")
        model.add(flag == 1)
        everyone.append(flag)

    for row in published:
        if row.suppressed:
            continue  # 秘匿された欄は制約を1本も与えない
        members = _members_for(model, people, row.group, adult, everyone)
        _apply(model, ages, row, members)

    return model, ages, people


def reconstruct(
    published: Sequence[PublishedRow] = PUBLISHED,
    max_solutions: int = 20,
    time_limit: float = 60.0,
    seed: int = 0,
) -> Reconstruction:
    """公表統計だけからブロックの個票を再構築する（全解を数え尽くす）。"""
    model, ages, people = _build_model(published)

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = time_limit
    solver.parameters.random_seed = seed
    solver.parameters.num_workers = 1
    solver.parameters.enumerate_all_solutions = True
    collector = _Collector(ages, people, max_solutions)
    status = solver.solve(model, collector)

    solutions = collector.solutions
    truncated = len(solutions) > max_solutions
    if truncated:
        solutions = solutions[:max_solutions]
    return Reconstruction(
        solutions=solutions,
        exhausted=status in (cp_model.OPTIMAL, cp_model.FEASIBLE, cp_model.INFEASIBLE)
        and not truncated,
        status=solver.status_name(status),
    )


if __name__ == "__main__":
    main()
