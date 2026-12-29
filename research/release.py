"""Fail closed on stale output, inconsistent claims or incomplete exports."""

import csv
import json
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

from lxml import html
from manifest import content
from pypdf import PdfReader

sys.path.insert(0, "scripts")
from reproduce import require, run
from validate_final_evidence import site_number_problems


def validate(site):
    require(not any(p.is_symlink() for p in site.rglob("*")), "no external assets")
    require(
        json.loads((site / "manifest.json").read_text()) == content(site),
        "stale build or source",
    )
    subprocess.run(["sha256sum", "-c", "research/inputs.sha256"], check=True)
    text = (site / "index.html").read_text()
    require(
        not site_number_problems(text, Path("outputs/final-package")),
        "incorrect table labels, totals or limitations",
    )
    require(
        (site / "social-card.png").is_file() and "social-card.png" in text,
        "missing preview",
    )
    require(
        (site / "reproduce.py").read_bytes()
        == Path("research/reproduce.py").read_bytes(),
        "outdated loader",
    )
    for filename in [
        "forecast-gate.csv",
        "definition-reconciliation.csv",
        "bridge-attribution.csv",
        "latest-bridge.csv",
    ]:
        require(
            (site / filename).read_bytes()
            == (Path("outputs/final-package") / filename).read_bytes(),
            filename,
        )
    path = run(site)
    tree = html.fromstring(text)
    pdf = PdfReader(site / "decision-memo.pdf")
    require(
        len(pdf.pages) == 1 and "/StructTreeRoot" in pdf.trailer["/Root"],
        "one tagged page required",
    )
    memo = " ".join(pdf.pages[0].extract_text().split())
    for x in [
        "42%",
        "$360.2M",
        "$863.8M",
        "178.7%",
        "176%",
        "$26.4M",
        "$45.392M",
        "$18.948M",
        "No forecast",
        "cannot isolate a fee change",
        "prediction-market",
        "returning customers",
    ]:
        require(x in memo and x in text, "missing finding or limitation " + x)
    require(
        "94.20B" not in text + memo and "1.43% yield" not in text + memo,
        "contradictory rounding example",
    )
    urls = {r["source_url"] for r in csv.DictReader((site / "observations.csv").open())}
    refs = {a.get_object()["/A"]["/URI"] for a in pdf.pages[0]["/Annots"]}
    require(
        len(refs) == 9 and refs == set(tree.xpath("//a/@href")) & urls,
        "unverified filing references",
    )
    for link in tree.xpath("//a/@href"):
        if link.startswith("#"):
            require(tree.get_element_by_id(link[1:], None) is not None, link)
        elif not link.startswith("https://"):
            require((site / link).is_file(), link)
    for (q, r, v), bar in zip(path, tree.xpath('//*[@role="listitem"]'), strict=True):
        require(
            f"${r:,.1f}M" in bar.text_content()
            and q[-2:] + " " + q[:4] in bar.text_content(),
            "chart row mismatch",
        )
    with (
        tempfile.TemporaryDirectory() as td,
        zipfile.ZipFile(site / "evidence.zip") as z,
    ):
        for n in z.namelist():
            require(n == Path(n).name, "unexpected archive path")
            if n != "SHA256SUMS":
                require(z.read(n) == (site / n).read_bytes(), n)
        z.extractall(td)
        subprocess.run([sys.executable, "reproduce.py"], cwd=td, check=True)
    print(
        "PASS • manifest, narrative, chart, table labels, PDF, source links and offline reproduction"
    )


if __name__ == "__main__":
    validate(Path(sys.argv[1]))
