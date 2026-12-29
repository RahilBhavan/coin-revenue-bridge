"""Generate one static edition from the checked inputs."""

import csv
import hashlib
import shutil
import sys
import zipfile
from pathlib import Path

from playwright.sync_api import sync_playwright
from pypdf import PdfReader
from reproduce import run

out = Path(sys.argv[1]).resolve()


def digest(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()


def records(name):
    with (out / name).open() as f:
        return list(csv.DictReader(f))


def make_table(name, precision, caption):
    lines = []
    for row in records(name):
        cells = [
            float(row[k])
            for k in [
                "volume_effect_mm",
                "yield_effect_mm",
                "total_change_mm" if precision == 1 else "revenue_change_mm",
            ]
        ]
        label = row["method"].replace("Symmetric Shapley", "Average")
        lines.append(
            f'<tr><th scope="row">{label}</th>'
            + "".join(f"<td>{x:.{precision}f}</td>" for x in cells)
            + "</tr>"
        )
    return (
        f'<table><caption>{caption} · USD millions</caption><thead><tr><th scope="col">Order</th><th scope="col">Volume</th><th scope="col">Yield</th><th scope="col">Total</th></tr></thead><tbody>'
        + "".join(lines)
        + "</tbody></table>"
    )


assets = [
    "observations.csv",
    "original-volume.csv",
    "pair.sql",
    "reproduce.py",
    "bridge-attribution.csv",
    "latest-bridge.csv",
    "definition-reconciliation.csv",
    "forecast-gate.csv",
]
with zipfile.ZipFile(out / "evidence.zip", "w", compression=zipfile.ZIP_DEFLATED) as z:
    for file in assets:
        z.write(out / file, file)
    z.writestr("SHA256SUMS", "".join(f"{digest(out / f)}  {f}\n" for f in assets))
path = run(out)
bars = []
for i, (q, r, v) in enumerate(path):
    label = q[-2:] + " " + q[:4]
    tag = "peak" if i == 1 else "end" if i == 4 else ""
    vol = f"{v:.1f}" if i in (1, 2) else f"{v:.0f}"
    bars.append(
        f'<div role="listitem" class="bar {tag}"><span>{label}</span><span class="amount"><b>${r:,.1f}M</b><i aria-hidden="true" style="--share:{100 * r / path[1][1]:.5f}%"></i></span><span>${vol}B</span></div>'
    )
urls = {r["source_id"]: r["source_url"] for r in records("observations.csv")}


def links(items):
    return " · ".join(
        f'<a href="{urls["SRC-" + sid]}">{text}</a>' for sid, text in items
    )


page = Path("research/index.html").read_text()
for key, text in dict(
    BARS="".join(bars),
    TABLE24=make_table("bridge-attribution.csv", 1, "Q3 to Q4 2024"),
    TABLE26=make_table("latest-bridge.csv", 3, "Q1 to Q2 2026"),
    LETTERS=links(
        [
            (f"Q{q}-{y}", f"Q{q} {y}")
            for y, q in [
                (2024, 2),
                (2024, 3),
                (2024, 4),
                (2025, 1),
                (2025, 2),
                (2025, 3),
            ]
        ]
    ),
    FILINGS=links(
        [
            ("Q1-2026-10Q", "Q1 10-Q"),
            ("Q2-2026-10Q", "Q2 10-Q"),
            ("Q2-2026-DECK", "Q2 deck, slide 25"),
        ]
    ),
).items():
    page = page.replace("{{" + key + "}}", text)
(out / "index.html").write_text(page)
shutil.copy("research/style.css", out)
shutil.copytree("research/fonts", out / "fonts", dirs_exist_ok=True)
with sync_playwright() as pw:
    b = pw.chromium.launch(
        **(
            {"executable_path": "/usr/bin/chromium"}
            if Path("/usr/bin/chromium").exists()
            else {}
        )
    )
    p = b.new_page()
    p.emulate_media(media="print")
    p.goto((out / "index.html").as_uri())
    p.evaluate("document.fonts.ready")
    p.pdf(
        path=out / "decision-memo.pdf",
        prefer_css_page_size=True,
        print_background=True,
        tagged=True,
        outline=True,
    )
    p.emulate_media(media="screen")
    p.set_viewport_size({"width": 1200, "height": 630})
    p.add_style_tag(
        content="""
        main{padding-top:40px} header{padding:20px 0}
        nav,.details,#evidence,footer,.hero section p{display:none}
        .hero{align-items:center;gap:4%}
        h1{font-size:60px}
        figure{padding:26px} .bar{margin:10px 0}
        .tag{font-size:19px}
    """
    )
    p.evaluate("document.fonts.ready")
    assert p.locator("figure").bounding_box()["height"] < 510
    p.screenshot(path=out / "social-card.png")
    b.close()
pdf = PdfReader(out / "decision-memo.pdf")
print(len(pdf.pages), "pages")
assert len(pdf.pages) == 1
