from collections import Counter
import json
from pathlib import Path
import unittest
from unittest.mock import patch

import run_extensions as runner


DOCS = Path(__file__).resolve().parents[1] / "docs"


class BriWorkflowTests(unittest.TestCase):
    def run_case(self, case, answer, error=None):
        with patch.object(runner, "chat", return_value={"answer": answer, "error": error}) as chat:
            result = runner.triage(case)
        chat.assert_called_once()
        self.assertIs(chat.call_args.kwargs["response_schema"], runner.BRI_EXTRACTION_SCHEMA)
        return result

    def test_valid_json_and_complete_fence(self):
        case = runner.CASES[0]
        record = json.dumps(case)
        fence = chr(96) * 3
        for answer in (record, f"{fence}json\n{record}\n{fence}"):
            with self.subTest(answer=answer):
                result = self.run_case(case, answer)
                self.assertTrue(result["extraction_exact"])
                self.assertEqual(result["record_source"], "verified_model")
                self.assertEqual(result["published_draft"],
                                 "Build MAPLE-207 check signing reported FAIL: certificate expired.")

    def test_archived_responses_preserve_model_failures_and_fill_from_source(self):
        for file, counts in [
            ("bri-workflow-run.json", {"source_record_fallback": 32}),
            ("bri-workflow-rerun-v2.json", {"source_record_fallback": 8, "verified_model": 24}),
        ]:
            with self.subTest(file=file):
                archive = json.loads((DOCS / file).read_text())
                rows = [row for run in archive["runs"] for row in run["requests"]]
                results = [self.run_case(row["case"], row["extraction"]) for row in rows]
                self.assertEqual(Counter(row["record_source"] for row in results), counts)
                self.assertEqual([row["extraction"] for row in results], [row["extraction"] for row in rows])
                for row in results:
                    case = row["case"]
                    self.assertEqual(row["outcome"], "accepted")
                    self.assertEqual(row["published_draft"],
                                     "Build {build} check {check} reported {status}: {evidence}.".format(**case))
                    self.assertTrue(row["draft_matches_fields"])
                    self.assertEqual(row["extraction_exact"], row["record_source"] == "verified_model")

    def test_parse_failure_and_wrong_evidence_are_distinct(self):
        case = runner.CASES[0]
        for answer, outcome in [
            ('{"build":"first","build":"second"}', "extraction_parse_failed"),
            (json.dumps({**case, "evidence": "disk full"}), "extraction_validation_failed"),
        ]:
            with self.subTest(outcome=outcome):
                row = self.run_case(case, answer)
                self.assertEqual(row["extraction_outcome"], outcome)
                self.assertFalse(row["extraction_exact"])
                self.assertTrue(row["validation_error"])
                self.assertEqual(row["record_source"], "source_record_fallback")
                self.assertIn("certificate expired", row["published_draft"])
                self.assertNotIn("disk full", row["published_draft"])

    def test_invalid_source_and_request_failure_do_not_publish(self):
        case = {**runner.CASES[0], "evidence": ""}
        invalid = self.run_case(case, json.dumps(case))
        timeout = self.run_case(runner.CASES[0], None, error="timeout")
        self.assertIsNone(invalid["published_draft"])
        self.assertEqual(invalid["outcome"], "extraction_validation_failed")
        self.assertEqual(timeout["outcome"], "extraction_error")
        self.assertIsNone(timeout["published_draft"])

    def test_workload_and_summary_keep_model_and_fallback_counts_separate(self):
        def model_reply(messages, **kwargs):
            prompt = messages[0]["content"]
            case = next(case for case in runner.CASES if case["build"] in prompt)
            return {"answer": json.dumps({**case, "evidence": ""} if case["status"] == "PASS" else case),
                    "error": None}

        with patch.object(runner, "warmup"), patch.object(runner, "chat", side_effect=model_reply):
            experiment = runner.bri()
        self.assertEqual(experiment["protocol"], "bri-source-template-v3")
        self.assertEqual([run["concurrency"] for run in experiment["runs"]], [1, 4])
        for run in experiment["runs"]:
            self.assertEqual([row["case"] for row in run["requests"]], runner.CASES * 4)
            summary = run["summary"]
            self.assertEqual(summary["extraction_exact"], 12)
            self.assertEqual(summary["source_record_fallbacks"], 4)
            self.assertEqual(summary["accepted"], 16)
            self.assertEqual(summary["accepted_workflows_per_second"], summary["workflows_per_second"])
