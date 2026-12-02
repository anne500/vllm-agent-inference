import json
from pathlib import Path
import unittest
from unittest.mock import patch

import run_extensions as runner


def reply(answer=None, error=None):
    return {"answer": answer, "error": error}


class BriWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.case = runner.CASES[0]
        self.record = json.dumps(self.case)
        self.sentence = "Build MAPLE-207 check signing reported FAIL: certificate expired."

    def test_accepts_bare_and_fenced_json(self):
        fence = chr(96) * 3
        for response in (self.record, f"{fence}json\n{self.record}\n{fence}"):
            with self.subTest(response=response), patch.object(
                runner, "chat", side_effect=[reply(response), reply(self.sentence)]
            ) as chat:
                row = runner.triage(self.case)
                self.assertEqual(chat.call_count, 2)
                self.assertIs(chat.call_args_list[0].kwargs["response_schema"], runner.BRI_EXTRACTION_SCHEMA)
                self.assertTrue(row["extraction_exact"])
                self.assertTrue(row["draft_matches_fields"])
                self.assertEqual(row["outcome"], "accepted")
                self.assertEqual(row["published_draft"], self.sentence)

    def test_blocks_archived_failures_before_drafting(self):
        archive = Path(__file__).resolve().parents[1] / "docs" / "bri-workflow-run.json"
        runs = json.loads(archive.read_text())["runs"]
        rows = [row for run in runs for row in run["requests"]]
        self.assertEqual(len(rows), 32)
        for old in rows:
            with patch.object(runner, "chat", return_value=reply(old["extraction"])) as chat:
                row = runner.triage(old["case"])
                chat.assert_called_once()
                self.assertEqual(row["outcome"], "extraction_validation_failed")
                self.assertEqual(row["validation_error"], "evidence must be a nonempty string")
                self.assertFalse(row["draft_attempted"])
                self.assertIsNone(row["published_draft"])
                self.assertEqual(row["extraction"], old["extraction"])

    def test_rejects_malformed_and_unverified_records(self):
        for candidate, outcome in [
            ('{"build":"one","build":"two"}', "extraction_parse_failed"),
            ("Example:\n" + self.record, "extraction_parse_failed"),
            (json.dumps([self.case]), "extraction_validation_failed"),
            (json.dumps({**self.case, "status": "UNKNOWN"}), "extraction_validation_failed"),
            (json.dumps({**self.case, "evidence": "disk full"}), "extraction_validation_failed"),
            (json.dumps({**self.case, "extra": "metadata"}), "extraction_validation_failed"),
        ]:
            with self.subTest(candidate=candidate), patch.object(
                runner, "chat", return_value=reply(candidate)
            ) as chat:
                row = runner.triage(self.case)
                chat.assert_called_once()
                self.assertEqual(row["outcome"], outcome)
                self.assertIsNone(row["published_draft"])

    def test_retains_draft_with_unsupported_claim_and_blocks_it(self):
        unsupported = self.sentence + " Release approval was granted."
        with patch.object(runner, "chat", side_effect=[reply(self.record), reply(unsupported)]):
            row = runner.triage(self.case)
        self.assertTrue(row["draft_matches_fields"])
        self.assertEqual(row["outcome"], "draft_validation_failed")
        self.assertEqual(row["draft"], unsupported)
        self.assertIsNone(row["published_draft"])

    def test_records_request_failures_at_each_stage(self):
        for responses, outcome in [
            ([reply(error="timeout")], "extraction_error"),
            ([reply(self.record), reply(error="timeout")], "draft_error"),
        ]:
            with self.subTest(outcome=outcome), patch.object(runner, "chat", side_effect=responses):
                row = runner.triage(self.case)
                self.assertEqual(row["outcome"], outcome)
                self.assertEqual(row["error"], "timeout")
                self.assertIsNone(row["published_draft"])

    def test_repeats_original_workload_and_counts_accepted_throughput(self):
        def fake_triage(case):
            valid = case["status"] == "PASS"
            return {
                "case": case, "latency_ms": 10, "ttft_ms": None, "error": None,
                "extraction_exact": valid, "draft_attempted": valid,
                "draft_matches_fields": valid,
                "outcome": "accepted" if valid else "extraction_validation_failed",
            }

        with patch.object(runner, "warmup"), patch.object(runner, "triage", side_effect=fake_triage):
            runs = runner.bri()["runs"]
        self.assertEqual([run["concurrency"] for run in runs], [1, 4])
        for run in runs:
            summary = run["summary"]
            self.assertEqual([row["case"] for row in run["requests"]], runner.CASES * 4)
            self.assertEqual(summary["outcomes"], {"accepted": 4, "extraction_validation_failed": 12})
            self.assertEqual(summary["ok"], 16)
            self.assertAlmostEqual(summary["accepted_workflows_per_second"], summary["workflows_per_second"] / 4)
