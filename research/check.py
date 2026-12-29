"""Run from repository root. Fail before release if inputs or archived filings drift."""

import csv
import hashlib
import shutil
import sqlite3
import subprocess
import sys
from math import isclose
from pathlib import Path

import formulas
import openpyxl
from lxml import html
from reproduce import run
from workbook import build

if not __debug__:
    raise RuntimeError("Checks require assertions")
sys.path.insert(0, "scripts")
from forecast_gate import all_periods, gate_report

root = Path("research")
out = Path(sys.argv[1])
out.mkdir(exist_ok=True, parents=True)
final = Path("outputs/final-package")


def read(path):
    with path.open() as f:
        return list(csv.DictReader(f))


subprocess.run(["sha256sum", "-c", root / "inputs.sha256"], check=True)
register = {r["source_id"]: r for r in read(final / "source-register.csv")}
gate = gate_report()
assert all_periods() == 12 and not gate["gate_open"] and gate["required_quarters"] == 12
assert {
    r["definition_family"]: int(r["comparable_quarters"])
    for r in read(final / "forecast-gate.csv")
} == gate["by_family"]
print(gate)
db = sqlite3.connect(":memory:")
db.execute(
    "create table inputs(q text,family text,r real,v real,primary key(q,family))"
)
panels = []
observations = []
results = []


def source(sid):
    src = register[sid]
    file = Path("data/raw") / Path(src["local_path"]).name
    assert hashlib.sha256(file.read_bytes()).hexdigest() == src["sha256"], file
    return " ".join(" ".join(html.parse(str(file)).getroot().itertext()).split())


for year, suffix, periods, label, name, n in [
    (
        2024,
        "",
        ["2024-Q3", "2024-Q4"],
        "Q3 to Q4 2024   /   Matched consumer spot volume before the routed-trade change",
        "bridge-attribution",
        9,
    ),
    (
        2026,
        "-post-2025q4",
        ["2026-Q1", "2026-Q2"],
        "Q1 to Q2 2026   /   Crypto spot excluding stablecoin trading volume, half of routed value",
        "latest-bridge",
        5,
    ),
]:
    rows = read(Path(f"data/processed/analytics-ready-metric-observations{suffix}.csv"))
    (family,) = {r["definition_family"] for r in rows}
    assert gate["by_family"][family] == n and len(rows) == 2 * n
    inputs = []
    for item in rows:
        src = register[item["source_id"]]
        assert src["accepted_at_utc"] == item["published_at"]
        observations.append(
            dict(
                item,
                source_url=src["source_url"],
                archive="https://raw.githubusercontent.com/RahilBhavan/coin-revenue-bridge/ca2e910b3ffeea88b56b1423919aed85f98c6ce6/data/raw/"
                + Path(src["local_path"]).name,
                sha256=src["sha256"],
            )
        )
    for q in periods:
        rev, vol = sorted(
            [r for r in rows if r["period"] == q],
            key=lambda r: r["scale"],
            reverse=True,
        )
        assert (rev["scale"], vol["scale"]) == ("millions", "billions")
        r, v = float(rev["value_decimal"]), float(vol["value_decimal"])
        letter = source(rev["source_id"])
        deck = source(vol["source_id"])
        if year == 2024:
            index = 4  # fifth quarterly column in each letter
            revenues = (
                letter.split("Consumer, net 1 ", 1)[1]
                .split(" Institutional")[0]
                .split()
            )
            marker = "Consumer 11 29" if q == "2024-Q3" else "Consumer 29 56"
            volumes = deck[deck.index(marker) :].split(" Institutional")[0].split()[1:]
            assert (
                float(revenues[index].replace(",", "")) == r
                and float(volumes[index]) == v
            )
        else:
            assert f"Consumer, net $ {r * 1000:,.0f} $" in letter
            volumes = (
                deck.split("Consumer 41.5 57.4 53.7 ", 1)[1]
                .split(" Institutional")[0]
                .split()
            )
            assert float(volumes[periods.index(q)]) == v
            assert (
                "excluding Stablecoin Trading Volume" in deck
                and "plus half of the value" in deck
            )
        inputs.append([q, r, v, rev["source_id"], vol["source_id"]])
        db.execute("insert into inputs values(?,?,?,?)", (q, family, r, v))
    panels.append(dict(year=year, label=label, inputs=inputs))
    calculated = db.execute(
        (root / "pair.sql").read_text(), (*periods, family)
    ).fetchall()
    reference = read(final / (name + ".csv"))
    assert len(calculated) == len(reference) == 3
    for (a, b, c), row in zip(calculated, reference):
        expected = [
            float(row[k])
            for k in (
                "volume_effect_mm",
                "yield_effect_mm",
                "total_change_mm" if year == 2024 else "revenue_change_mm",
            )
        ]
        assert max(abs(x - y) for x, y in zip((a, b, c), expected)) <= (
            0.00000051 if year == 2024 else 0.000501
        )
        assert abs(c - a - b) < 1e-10
        print(year, row["method"], a, b, c, "residual", c - a - b)
    results.append(calculated)
with (out / "observations.csv").open("w") as f:
    writer = csv.DictWriter(f, lineterminator="\n", fieldnames=list(observations[0]))
    writer.writeheader()
    writer.writerows(observations)
for row in register.values():
    assert (
        hashlib.sha256(
            (Path("data/raw") / Path(row["local_path"]).name).read_bytes()
        ).hexdigest()
        == row["sha256"]
    )
for sid, patterns in {
    "SRC-Q4-2024": ["94.0 billion", "up 176% Q/Q", "largely consistent with Q3 levels"],
    "SRC-Q2-2024": ["935.2 664.8 Institutional", "56 37 Institutional"],
    "SRC-Q1-2025": ["1,347.1 1,095.5 Institutional", "78.1 billion"],
    "SRC-Q2-2025": ["1,095.5 649.9 Institutional", "78 43 Institutional"],
    "SRC-Q3-2025": ["649.9 843.5 Institutional", "43 59 Institutional"],
    "SRC-Q1-2026-10Q": ["Consumer $ 36 $ 79"],
    "SRC-Q2-2026-DECK": ["continued growth in prediction markets"],
}.items():
    text = source(sid)
    for pattern in patterns:
        assert pattern in text, (sid, pattern)
(original,) = [
    r
    for r in read(Path("data/processed/reported-metric-observations.csv"))
    if r["observation_id"] == "OBS-2026Q1-VOL-ORIG"
]
with (out / "original-volume.csv").open("w") as f:
    w = csv.DictWriter(f, lineterminator="\n", fieldnames=original.keys())
    w.writeheader()
    w.writerow(original)
for name in [
    "forecast-gate",
    "definition-reconciliation",
    "bridge-attribution",
    "latest-bridge",
]:
    shutil.copy(final / (name + ".csv"), out)
for name in ["reproduce.py", "pair.sql"]:
    shutil.copy(root / name, out)
path = run(out)
book = out / "revenue-analysis.xlsx"
build(book, panels, results, path)
wb = openpyxl.load_workbook(book)
cached = openpyxl.load_workbook(book, data_only=True)
assert not wb._external_links and len(wb.sheetnames) == 4
model = formulas.ExcelModel().loads(str(book)).finish()
values = model.calculate()
for sheet, panel, checks in zip(wb.worksheets[1:3], panels, results):
    y0, y1 = [r / (v * 1000) for q, r, v, *_ in panel["inputs"]]
    expected = {"D5": y0, "D6": y1, "E6": (y1 - y0) * 10000}
    for i, row in enumerate(checks, 9):
        expected.update({f"{col}{i}": x for col, x in zip("BCDE", (*row, 0))})
    assert {c.coordinate for line in sheet for c in line if c.data_type == "f"} == set(
        expected
    )
    for addr, ref in expected.items():
        (val,) = [
            v.value[0, 0]
            for k, v in values.items()
            if str(k).replace("'", "").endswith(sheet.title.upper() + "!" + addr)
        ]
        for x in (val, cached[sheet.title][addr].value):
            assert isclose(float(x), ref, abs_tol=1e-9), (addr, x, ref)
    print(
        sheet.title,
        len(expected),
        "formulas, independent engine and exported caches agree",
    )

for sheet in wb:
    for row in sheet:
        for cell in row:
            if cell.data_type != "f":
                continue
            key = sheet.title.upper() + "!" + cell.coordinate
            (val,) = [
                v.value[0, 0]
                for k, v in values.items()
                if str(k).replace("'", "").endswith(key)
            ]
            ref = cached[sheet.title][cell.coordinate].value
            assert (
                val == ref
                if isinstance(ref, str)
                else isclose(float(val), ref, abs_tol=1e-9)
            ), (key, val, ref)
print("All workbook formulas independently recalculated")


# Exercise author-facing edits without changing any historical observations.
def address(cell):
    return next(k for k in values if str(k).endswith("SENSITIVITY'!" + cell))


for change, status, expected in [
    (0.1, "Changed", 1481.81),
    (-1, "Invalid", "Check inputs"),
]:
    simulated = model.calculate(inputs={address("B6"): change})
    assert simulated[address("E6")].value[0, 0] == status
    x = simulated[address("D6")].value[0, 0]
    assert x == expected if isinstance(expected, str) else isclose(x, expected)
    print("Synthetic sensitivity control", change, status, x)
