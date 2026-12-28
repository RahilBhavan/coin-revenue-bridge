"""Run after check.py and export.py. Uses a loopback-only ephemeral HTTP port."""

import csv
import functools
import sys
import threading
import time
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import sync_playwright
from pypdf import PdfReader

site, logs, axe = map(Path, sys.argv[1:])
logs.mkdir(exist_ok=True)


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


server = ThreadingHTTPServer(
    ("127.0.0.1", 0), functools.partial(Handler, directory=str(site))
)
threading.Thread(target=server.serve_forever, daemon=True).start()
url = "http://127.0.0.1:%d/" % server.server_port
sources = {r["source_url"] for r in csv.DictReader((site / "observations.csv").open())}
pdf = PdfReader(site / "decision-memo.pdf")
assert len(pdf.pages) == 1 and "/StructTreeRoot" in pdf.trailer["/Root"]
assert {a.get_object()["/A"]["/URI"] for a in pdf.pages[0]["/Annots"]} <= sources
assert len(pdf.pages[0]["/Annots"]) >= 9
with sync_playwright() as pw:
    for engine in [pw.chromium, pw.firefox]:
        b = engine.launch(
            **(
                {"executable_path": "/usr/bin/chromium"}
                if engine == pw.chromium and Path("/usr/bin/chromium").exists()
                else {}
            )
        )
        print(engine.name, b.version, flush=True)
        p = b.new_page(reduced_motion="reduce")
        p.goto(url)
        p.evaluate("document.fonts.ready")
        for w in (320, 390, 640, 768, 1024, 1440):
            p.set_viewport_size({"width": w, "height": 900})
            overflow = p.evaluate(
                """() => [...document.querySelectorAll('html, table, th, td, section, figure, nav')].filter(e=>e.scrollWidth>e.clientWidth+1).map(e=>e.tagName)"""
            )
            print(w, overflow)
            assert not overflow
            if w in [390, 1440] and engine == pw.chromium:
                p.screenshot(path=logs / f"{w}.png", full_page=True)
                p.add_script_tag(path=str(axe))
                findings = p.evaluate(
                    "async()=> (await axe.run(document)).violations.map(v=>[v.id,v.nodes.map(n=>n.target)])"
                )
                print("axe", findings)
                assert not findings
        p.evaluate("document.body.style.zoom='200%'")
        assert p.evaluate("document.documentElement.scrollWidth<=innerWidth")
        p.evaluate("document.body.style.zoom=''")
        links = p.locator("a:visible").all()
        for link in links:
            p.keyboard.press("Tab")
            assert link.evaluate(
                "e=>e===document.activeElement && getComputedStyle(e).outlineStyle!=='none'"
            )
            href = link.get_attribute("href")
            if href.startswith("#"):
                assert p.locator(href).count() == 1
            elif href.startswith("https:"):
                assert href in sources or href.endswith(
                    "ca2e910b3ffeea88b56b1423919aed85f98c6ce6"
                )
            else:
                r = p.request.get(url + href)
                assert r.ok and r.body() == (site / href).read_bytes()
        print("keyboard, targets, downloads and 200% zoom passed", len(links))
        for i, name in enumerate(["bridge-attribution", "latest-bridge"]):
            rows = list(csv.DictReader((site / (name + ".csv")).open()))
            for j, row in enumerate(rows):
                assert p.locator("table").nth(i).locator("tbody th").nth(
                    j
                ).inner_text() == row["method"].replace("Symmetric Shapley", "Average")
                cells = (
                    p.locator("table")
                    .nth(i)
                    .locator("tbody tr")
                    .nth(j)
                    .locator("td")
                    .all_text_contents()
                )
                numbers = [float(c.replace("−", "-")) for c in cells]
                keys = [
                    "volume_effect_mm",
                    "yield_effect_mm",
                    "revenue_change_mm" if i else "total_change_mm",
                ]
                assert numbers == [round(float(row[k]), 3 if i else 1) for k in keys]
        if engine == pw.chromium:
            mobile = b.new_page(viewport={"width": 390, "height": 844})
            c = mobile.context.new_cdp_session(mobile)
            c.send("Network.enable")
            c.send("Network.setCacheDisabled", {"cacheDisabled": True})
            c.send(
                "Network.emulateNetworkConditions",
                {
                    "offline": False,
                    "latency": 150,
                    "downloadThroughput": 200000,
                    "uploadThroughput": 90000,
                },
            )
            start = time.monotonic()
            mobile.goto(url)
            mobile.evaluate("document.fonts.ready")
            print(
                "cold Chromium, 150ms, 200000 B/s, seconds to fonts ready",
                round(time.monotonic() - start, 2),
            )
            print(
                mobile.evaluate(
                    "performance.getEntriesByType('paint').map(e=>[e.name,e.startTime])"
                )
            )
            (logs / "accessibility.txt").write_text(
                mobile.locator("body").aria_snapshot()
            )
        b.close()
server.shutdown()
print("PASS")
