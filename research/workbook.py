"""Public workbook builder. Cache values from the independently verified SQL run."""

from datetime import datetime

import xlsxwriter


def build(file, panels, results, path):
    with xlsxwriter.Workbook(file) as book:
        book.set_properties(
            {
                "title": "Coinbase | Consumer revenue quality",
                "author": "Rahil Bhavan",
                "created": datetime(2026, 12, 28),
            }
        )

        def style(**kw):
            return book.add_format(
                dict(font_name="Calibri", font_size=11, valign="vcenter", **kw)
            )

        dark = style(bg_color="#142E28", font_color="white", bold=True)
        light = style(bg_color="#E9EEE6", font_color="#142E28")
        accent = style(bg_color="#DFFF5E", bold=True)

        def num(fmt, editable=False):
            return style(
                num_format=fmt,
                locked=not editable,
                font_color="#125997" if editable else "#142E28",
                bg_color="#EBF4FA" if editable else "#F4F5EF",
            )

        money = num("#,##0.000;[Red](#,##0.000);0.000")

        def sheet(name, title):
            s = book.add_worksheet(name)
            s.hide_gridlines(2)
            s.set_column("A:E", 22)
            s.set_column("A:A", 26)
            s.set_default_row(23)
            s.freeze_panes(4, 1)
            s.fit_to_pages(1, 1)
            s.set_landscape()
            s.merge_range("A1:E1", title, dark)
            return s

        t = sheet(
            "Persistence",
            "COIN   /   Matched consumer spot volume   •   Q3 2024 to Q3 2025",
        )
        t.merge_range(
            "A2:E2",
            "Share of the Q3 to Q4 increase still above Q3 2024. Negative or >100% values are possible.",
            light,
        )
        t.write_row(
            "A4",
            ["Quarter", "Revenue ($M)", "Spot ($B)", "Revenue share", "Volume share"],
            dark,
        )
        for i, (q, r, v) in enumerate(path, 5):
            t.write("A" + str(i), q)
            for col, x in [("B", r), ("C", v)]:
                t.write(
                    col + str(i),
                    x,
                    num(
                        "#,##0.0" if col == "B" or q in ("2025-Q1", "2024-Q4") else "0"
                    ),
                )
            for col, source, j in [("D", "B", 1), ("E", "C", 2)]:
                t.write_formula(
                    col + str(i),
                    f"=({source}{i}-{source}$5)/({source}$6-{source}$5)",
                    num("0.0%"),
                    (path[i - 5][j] - path[0][j]) / (path[1][j] - path[0][j]),
                )
        t.merge_range(
            "A11:E11",
            "These are aggregate quarterly comparisons. No customer cohort or retention measure is available.",
            light,
        )
        t.merge_range(
            "A12:E12",
            "Sources   /   Coinbase quarterly letters, Consumer, net and Trading Volume. See observations.csv.",
            light,
        )
        t.protect()
        for panel, checks in zip(panels, results):
            year = panel["year"]
            s = sheet(
                f"COIN {year}", f"COIN   /   Consumer transaction revenue   •   {year}"
            )
            s.merge_range("A2:E2", panel["label"], light)
            s.write_row(
                "A4",
                [
                    "Quarter",
                    "Revenue ($M)",
                    "Volume ($B)",
                    "Effective yield",
                    "Change (bp)",
                ],
                dark,
            )
            for i, (q, r, v, rev, vol) in enumerate(panel["inputs"], 5):
                s.write("A" + str(i), q)
                s.write(
                    "B" + str(i), r, num("#,##0.0" if year == 2024 else "#,##0.000")
                )
                s.write("C" + str(i), v, num("0" if q == "2024-Q3" else "0.0"))
                s.write_formula(
                    f"D{i}", f"=B{i}/(1000*C{i})", num("0.0000%"), r / (1000 * v)
                )
                s.merge_range(
                    f"A{i + 9}:E{i + 9}",
                    f"{q}    Revenue  {rev}     Volume  {vol}",
                    light,
                )
            y = [r / (v * 1000) for _, r, v, *_ in panel["inputs"]]
            s.write_formula("E6", "=(D6-D5)*10000", num("0.00"), (y[1] - y[0]) * 10000)
            s.write_row(
                "A8",
                ["Order", "Volume ($M)", "Yield ($M)", "Change ($M)", "Residual ($M)"],
                dark,
            )
            for i, (label, a, b) in enumerate(
                [
                    ("Volume first", "(C6-C5)*D5*1000", "C6*(D6-D5)*1000"),
                    ("Yield first", "(C6-C5)*D6*1000", "C5*(D6-D5)*1000"),
                    ("Average", "(B9+B10)/2", "(C9+C10)/2"),
                ],
                9,
            ):
                s.write("A" + str(i), label, light)
                for col, formula, val in zip(
                    "BCDE", [a, b, "B6-B5", f"D{i}-B{i}-C{i}"], (*checks[i - 9], 0)
                ):
                    s.write_formula(col + str(i), "=" + formula, money, val)
            s.merge_range(
                "A13:E13",
                "Historical inputs locked   /   Source IDs in observations.csv",
                accent,
            )
            s.merge_range(
                "A17:E17",
                "Effective yield includes mix and non-spot revenue. Zero residual checks arithmetic only.",
                light,
            )
            s.merge_range(
                "A18:E18",
                "Use the sensitivity tab for assumptions. Do not compare yields across the two definitions.",
                light,
            )
            s.protect()
        s = sheet(
            "Sensitivity",
            "Q4 2024   /   Illustrative planning sensitivity   •   No forecast",
        )
        s.merge_range(
            "A2:E2",
            "Blue cells are editable assumptions. Volume must stay positive. Yield shifts are in basis points.",
            light,
        )
        s.write_row(
            "A4",
            [
                "Scenario",
                "Volume change",
                "Yield shift (bp)",
                "Revenue ($M)",
                "Input status",
            ],
            dark,
        )
        for i, (label, d, b) in enumerate(
            [("Downside", -0.2, -10), ("Reference", 0, 0), ("Upside", 0.2, 10)], 5
        ):
            s.write("A" + str(i), label)
            s.write(f"B{i}", d, num("0.0%", True))
            s.write(f"C{i}", b, num("0.0", True))
            s.write_formula(
                f"E{i}",
                f'=IF(OR(COUNT(B{i}:C{i})<>2,B{i}<=-1,B{i}>1,ABS(C{i})>100),"Invalid",IF(AND(B{i}={d},C{i}={b}),"Default","Changed"))',
                light,
                "Default",
            )
            s.write_formula(
                f"D{i}",
                f"""=IF(E{i}="Invalid","Check inputs",'COIN 2024'!C6*1000*(1+B{i})*('COIN 2024'!D6+C{i}/10000))""",
                money,
                (1 + d) * (1347.1 + 9.4 * b),
            )
        for rg, lo, hi in [("B5:B7", -0.9999, 1), ("C5:C7", -100, 100)]:
            s.data_validation(
                rg,
                dict(
                    validate="decimal",
                    criteria="between",
                    minimum=lo,
                    maximum=hi,
                    ignore_blank=False,
                    error_title="Invalid assumption",
                    error_message=f"Enter a number between {lo} and {hi}.",
                ),
            )
        s.merge_range(
            "A10:E10",
            "Default cases are chosen stresses around Q4 2024. No probabilities or investment guidance.",
            light,
        )
        s.protect()
