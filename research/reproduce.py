"""Offline Coinbase study. Run python reproduce.py in the extracted directory."""

import csv
import hashlib
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def load(root):
    db = sqlite3.connect(":memory:")
    db.execute(
        "create table inputs(q text,family text,r real,v real,primary key(q,family))"
    )
    groups = {}
    with (root / "observations.csv").open() as f:
        for row in csv.DictReader(f):
            metric = row["metric_name"]
            scale = {
                "consumer_transaction_revenue": "millions",
                "consumer_trading_volume": "billions",
            }[metric]
            require(
                row["currency"] == "USD"
                and row["scale"] == scale
                and row["analysis_use"] == "descriptive_only",
                "units or use changed",
            )
            pair = groups.setdefault((row["period"], row["definition_family"]), {})
            require(scale not in pair, "duplicate metric")
            pair[scale] = float(row["value_decimal"])
    for (q, family), pair in groups.items():
        require(pair["billions"] > 0, "invalid volume")
        db.execute(
            "insert into inputs values(?,?,?,?)",
            (q, family, pair["millions"], pair["billions"]),
        )
    return db


def run(root):
    db = load(root)
    sql = (root / "pair.sql").read_text()
    with (root / "forecast-gate.csv").open() as f:
        old, new = [r["definition_family"] for r in csv.DictReader(f)]

    def calc(q0, q1, family):
        rows = db.execute(sql, (q0, q1, family)).fetchall()
        require(
            len(rows) == 3 and all(abs(a + b - c) < 1e-9 for a, b, c in rows),
            "bridge failure",
        )
        print(
            q0,
            q1,
            "volume / yield / total ($M)",
            [[round(x, 6) for x in row] for row in rows],
        )
        return rows

    for family, n in [(old, 9), (new, 5)]:
        periods = [
            int(q[:4]) * 4 + int(q[-1])
            for (q,) in db.execute(
                "select q from inputs where family=? order by q", (family,)
            )
        ]
        require(
            len(periods) == n and periods == list(range(periods[0], periods[0] + n)),
            "incomplete series",
        )
        print(family, n, "of 12. No forecast.")
    earlier = calc("2024-Q2", "2024-Q3", old)
    first = calc("2024-Q3", "2024-Q4", old)
    second = calc("2026-Q1", "2026-Q2", new)
    for rows, name in [(first, "bridge-attribution"), (second, "latest-bridge")]:
        with (root / (name + ".csv")).open() as f:
            ref = list(csv.DictReader(f))
        require(
            [r["method"] for r in ref]
            == ["Volume first", "Yield first", "Symmetric Shapley"],
            "method order",
        )
        for row, (a, b, c) in zip(ref, rows):
            expected = [
                float(row[k])
                for k in [
                    "volume_effect_mm",
                    "yield_effect_mm",
                    "total_change_mm"
                    if name == "bridge-attribution"
                    else "revenue_change_mm",
                ]
            ]
            require(
                max(abs(x - y) for x, y in zip(expected, (a, b, c)))
                <= (0.00000051 if name == "bridge-attribution" else 0.000501),
                "allocation mismatch",
            )
    path = db.execute(
        "select q,r,v from inputs where family=? and q>='2024-Q3' order by q", (old,)
    ).fetchall()
    print("Quarter, revenue ($M), volume ($B)", path)
    for i in (1, 2):
        share = (path[-1][i] - path[0][i]) / (path[1][i] - path[0][i])
        print("Increment remaining", format(share, ".2%"))
        require(round(share * 100) == 42, "endpoint changed")
    print(
        "Prior decline, volume shares",
        [round(a / c * 100, 1) for a, b, c in earlier[:2]],
    )
    r0 = path[0][1]
    print(
        "Volume first, rounded growth sensitivity ($M)",
        [round(r0 * g, 3) for g in (1.755, 1.765)],
    )
    require(first[0][2] / r0 > 1.765, "review constant yield test")
    r, v = db.execute(
        "select r,v from inputs where q='2026-Q1' and family=?", (new,)
    ).fetchone()
    end = db.execute(
        "select v from inputs where q='2026-Q2' and family=?", (new,)
    ).fetchone()[0]
    with (root / "original-volume.csv").open() as f:
        original = float(next(csv.DictReader(f))["value_decimal"])
    print(
        "Invalid mixed-definition offset ($M)",
        round(second[0][2] - (end - original) * r / original, 3),
    )
    print("Aligned offset ($M)", round(second[0][1], 3))
    return path


if __name__ == "__main__":
    for line in (ROOT / "SHA256SUMS").read_text().splitlines():
        digest, name = line.split("  ", 1)
        require(
            hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == digest,
            "changed file: " + name,
        )
    run(ROOT)
