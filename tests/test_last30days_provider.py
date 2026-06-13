import json
from pathlib import Path
from unittest import mock
import unittest

from signal_garden_core.last30days_provider import (
    build_command,
    import_last30days_report,
    render_last30days_note_body,
    run_last30days,
)


PROJECT_PATH = Path(__file__).resolve().parents[1]
FIXTURE_PATH = PROJECT_PATH / "tests" / "fixtures"


class Last30DaysProviderTests(unittest.TestCase):
    def test_build_command_includes_json_emit_and_plan(self):
        command = build_command(
            "Signal Garden",
            python_bin="python3.12",
            script_path="/tmp/last30days.py",
            plan="/tmp/plan.json",
            extra_args=["--mock"],
        )

        self.assertEqual(
            command,
            [
                "python3.12",
                "/tmp/last30days.py",
                "Signal Garden",
                "--emit",
                "json",
                "--days",
                "30",
                "--plan",
                "/tmp/plan.json",
                "--mock",
            ],
        )

    def test_run_last30days_parses_json_stdout(self):
        payload = (FIXTURE_PATH / "last30days_sample.json").read_text(encoding="utf-8")

        class Completed:
            returncode = 0
            stdout = payload
            stderr = ""

        with mock.patch("signal_garden_core.last30days_provider.subprocess.run", return_value=Completed()) as run:
            result = run_last30days(
                "Signal Garden",
                python_bin="python3.12",
                script_path="/tmp/last30days.py",
                plan="/tmp/plan.json",
                timeout_seconds=5,
            )

        self.assertTrue(result.ok)
        self.assertEqual(result.report["topic"], "Signal Garden integration test")
        self.assertTrue(run.called)

    def test_import_last30days_report_translates_high_value_candidates(self):
        report = json.loads(
            (FIXTURE_PATH / "last30days_sample.json").read_text(encoding="utf-8")
        )

        imported = import_last30days_report(
            report,
            topic="Signal Garden",
            max_candidates=5,
            minimum_score=45,
        )

        self.assertEqual(imported["topic"], "Signal Garden")
        self.assertEqual(imported["diagnostics"]["plan_source"], "deterministic")
        self.assertEqual(len(imported["source_records"]), 1)
        record = imported["source_records"][0]
        self.assertEqual(record["source_type"], "last30days")
        self.assertEqual(record["cluster_id"], "cluster-1")
        self.assertEqual(record["external_item_id"], "https://di.gg/ai/mock1abc")
        self.assertEqual(record["platforms"], ["digg"])
        self.assertEqual(record["engagement"]["postCount"], 8)

    def test_render_last30days_note_body_includes_provenance(self):
        report = json.loads(
            (FIXTURE_PATH / "last30days_sample.json").read_text(encoding="utf-8")
        )
        imported = import_last30days_report(report, topic="Signal Garden")
        body = render_last30days_note_body(imported["source_records"][0])

        self.assertIn("# Digg cluster about Signal Garden", body)
        self.assertIn("- Source: digg", body)
        self.assertIn("- Cluster: cluster-1", body)
        self.assertIn("## Provenance", body)
        self.assertIn("- digg / primary rank 1 (mock1abc)", body)


if __name__ == "__main__":
    unittest.main()
