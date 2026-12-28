"""Synthetic regression cases. All changes are isolated from the frozen panel."""

import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import test_analytics as fixtures
from test_analytics import ROOT, _gate_rows, _quarters

from strategic_finance.core import AnalysisError, descriptive_bridge, forecast_target

sys.path.insert(0, str(ROOT / "scripts"))
import build_latest_bridge as latest
from forecast_gate import gate_report
from validate_final_evidence import site_number_problems


class Controls(unittest.TestCase):
    def test_forecast_admission(self):
        def run(periods, use):
            rows = (
                _gate_rows(periods)
                .replace("descriptive_only", use)
                .replace("2030-01-01", "2023-04-01")
            )
            return forecast_target(
                fixtures.ForecastGateTests().load(rows),
                "2023-06-30",
                "2023-04-01",
                "PAIR-TEST",
            )

        q = _quarters(13)
        self.assertEqual(len(run(q[1:], "forecast_eligible").input_periods), 12)
        for periods, use in [
            (q[:5] + q[6:], "forecast_eligible"),
            (q[-4:], "typo"),
            (q[:-1], "forecast_eligible"),
            (q, "synthetic_test"),
        ]:
            with self.assertRaises(AnalysisError):
                run(periods, use)

    def test_actual_units(self):
        for change in ("currency='EUR'", "value_decimal='0'", "value_decimal='-5'"):
            db = fixtures.ForecastGateTests().load(_gate_rows(_quarters(2)))
            db.execute(
                "UPDATE reported_metric_observation SET "
                + change
                + " WHERE metric_name='consumer_trading_volume'"
            )
            with self.assertRaises(AnalysisError):
                descriptive_bridge(
                    db, "2020-03-31", "2020-06-30", "2030-01-01", "PAIR-TEST"
                )

    def test_gap_refused(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "gap.csv"
            path.write_text(_gate_rows(_quarters(3)[::2]))
            with (
                patch.object(latest, "SOURCE", path),
                patch.object(latest, "TARGET", Path(td) / "out.csv"),
                self.assertRaises(AnalysisError),
            ):
                latest.main()

    def test_split_family(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "sql").symlink_to(ROOT / "sql")
            data = root / "data/processed"
            data.mkdir(parents=True)
            lines = _gate_rows(_quarters(12)).splitlines()
            for i in range(2):
                (data / f"analytics-ready-metric-observations{i}.csv").write_text(
                    "\n".join([lines[0]] + lines[1 + 12 * i : 13 + 12 * i])
                )
            self.assertEqual(gate_report(root)["comparable_quarters"], 12)

    def test_swapped_labels(self):
        page = (ROOT / "outputs/public-case-study/index.html").read_text()
        self.assertTrue(
            site_number_problems(
                page.replace("Volume first", "Yield first"),
                ROOT / "outputs/final-package",
            )
        )

    def test_transcription_error(self):
        with tempfile.TemporaryDirectory() as td:
            dest = Path(td)
            for f in (
                "analytics-ready-metrics.csv",
                "analysis.sql",
                "schema.sql",
                "reproduce.py",
            ):
                shutil.copy(ROOT / "outputs/final-package" / f, dest)
            file = dest / "analytics-ready-metrics.csv"
            file.write_text(file.read_text().replace(",1347.1,", ",1447.1,"))
            r = subprocess.run(
                [sys.executable, dest / "reproduce.py"], capture_output=True, text=True
            )
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("changed input", r.stderr)

    def test_eight_plus_four_point_in_time(self):
        from strategic_finance.core import chronological_holdouts

        periods = [end for _, end in _quarters(12)]
        db = fixtures.ForecastGateTests().load(
            _gate_rows(_quarters(12)).replace("descriptive_only", "forecast_eligible")
        )
        db.execute("UPDATE reported_metric_observation SET published_at=period_end")
        folds = chronological_holdouts(db, "PAIR-TEST", periods, periods[7:11])
        self.assertEqual([len(f.input_periods) for f in folds], [8, 9, 10, 11])
        db.execute(
            "UPDATE reported_metric_observation SET published_at='2023-01-01' WHERE period_end='2021-12-31'"
        )
        with self.assertRaises(AnalysisError):
            chronological_holdouts(db, "PAIR-TEST", periods, periods[7:11])

    def test_updated_page_labels_and_caveats(self):
        page = (ROOT / "study/index.html").read_text()
        for token in [
            "Volume first",
            "Yield first",
            "cannot isolate a fee change",
            "No forecast",
            "178.7%",
            "Q3 to Q4 2024 · USD millions",
        ]:
            self.assertTrue(
                site_number_problems(
                    page.replace(token, "incorrect"), ROOT / "outputs/final-package"
                ),
                token,
            )

    def test_forecast_cutoff_excludes_later_disclosures(self):
        db = fixtures.ForecastGateTests().load(
            _gate_rows(_quarters(13))
            .replace("descriptive_only", "forecast_eligible")
            .replace("2030-01-01", "2023-01-01")
        )
        db.execute(
            "UPDATE reported_metric_observation SET analysis_use='descriptive_only', published_at='2023-07-01' WHERE period_end='2023-03-31'"
        )
        self.assertEqual(
            len(
                forecast_target(
                    db, "2023-03-31", "2023-01-31", "PAIR-TEST"
                ).input_periods
            ),
            12,
        )
