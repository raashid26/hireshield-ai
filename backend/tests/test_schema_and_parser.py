"""Unit tests for HireShield structured output parsing, validation, and error handling."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from hireshield_schema import (
    MAX_INPUT_CHARS,
    SYSTEM_PROMPT,
    FraudAssessmentPayload,
    build_error_response,
    build_messages,
    format_report_markdown,
    parse_model_output,
    validate_recruitment_input,
)


class TestHireShieldSchema(unittest.TestCase):
    BASE = "Qwen/Qwen3.5-4B"
    ADAPTER = "vidurvarshan-07/adaption_hireshield_pilot_v1"

    def _make_raw_json(self, risk_level: str) -> str:
        return (
            f'{{"risk_level": "{risk_level}", '
            '"assessment_summary": "Assessment generated for schema testing.", '
            '"red_flags": ["Indicator A"], '
            '"supporting_evidence": ["Quote A"], '
            '"recommended_actions": ["Verify independently"]}'
        )

    def test_all_five_valid_assessment_values(self) -> None:
        expected = [
            "LOW",
            "MEDIUM",
            "HIGH",
            "CRITICAL",
            "INSUFFICIENT_INFORMATION",
        ]
        for level in expected:
            with self.subTest(level=level):
                res = parse_model_output(
                    self._make_raw_json(level),
                    base_model=self.BASE,
                    adapter_repo=self.ADAPTER,
                    context_type="Job Posting / Recruiter Message",
                )
                self.assertEqual(res["status"], "ok")
                self.assertEqual(res["risk_level"], level)
                self.assertIsNone(res["error"])

    def test_lowercase_risk_values(self) -> None:
        for level in ["low", "medium", "high", "critical", "insufficient_information"]:
            with self.subTest(level=level):
                res = parse_model_output(
                    self._make_raw_json(level),
                    base_model=self.BASE,
                    adapter_repo=self.ADAPTER,
                    context_type="Email / Direct Message",
                )
                self.assertEqual(res["status"], "ok")
                self.assertEqual(res["risk_level"], level.upper())

    def test_insufficient_information_formatting_variations(self) -> None:
        variations = [
            "insufficient information",
            "insufficient-information",
            "Insufficient - Information",
            "  insufficient   information  ",
            "INSUFFICIENT_INFO",
            "insufficient-info",
            "insufficient",
            "not enough information",
            "not-enough-info",
            "inconclusive",
        ]
        for raw_level in variations:
            with self.subTest(raw_level=raw_level):
                res = parse_model_output(
                    self._make_raw_json(raw_level),
                    base_model=self.BASE,
                    adapter_repo=self.ADAPTER,
                    context_type="Other",
                )
                self.assertEqual(res["status"], "ok")
                self.assertEqual(res["risk_level"], "INSUFFICIENT_INFORMATION")

    def test_unsupported_risk_values_rejected(self) -> None:
        for bad_level in ["INVALID_LEVEL", "MAYBE", "EXTREME_RISK", ""]:
            with self.subTest(bad_level=bad_level):
                res = parse_model_output(
                    self._make_raw_json(bad_level),
                    base_model=self.BASE,
                    adapter_repo=self.ADAPTER,
                    context_type="Other",
                )
                self.assertEqual(res["status"], "error")
                self.assertEqual(res["risk_level"], "UNKNOWN")
                self.assertEqual(res["error"]["code"], "INVALID_MODEL_OUTPUT")
                self.assertIn("INSUFFICIENT_INFORMATION", res["error"]["message"])

    def test_unknown_rejected_as_model_assessment(self) -> None:
        for variant in ["UNKNOWN", "unknown", "Unknown"]:
            with self.subTest(variant=variant):
                res = parse_model_output(
                    self._make_raw_json(variant),
                    base_model=self.BASE,
                    adapter_repo=self.ADAPTER,
                    context_type="Other",
                )
                self.assertEqual(res["status"], "error")
                self.assertEqual(res["risk_level"], "UNKNOWN")
                self.assertEqual(res["error"]["code"], "INVALID_MODEL_OUTPUT")

    def test_unknown_preserved_for_technical_error_responses(self) -> None:
        err = build_error_response(
            code="INFERENCE_ERROR",
            message="CUDA out of memory",
            base_model=self.BASE,
            adapter_repo=self.ADAPTER,
            context_type="Email",
        )
        self.assertEqual(err["status"], "error")
        self.assertEqual(err["risk_level"], "UNKNOWN")
        self.assertEqual(err["error"]["code"], "INFERENCE_ERROR")
        self.assertEqual(err["metadata"]["parse_mode"], "error")

    def test_parses_strict_json_and_extracted_json(self) -> None:
        strict_raw = (
            '{"risk_level": "HIGH", "assessment_summary": "Likely advance-fee check scam.", '
            '"red_flags": ["Requests Telegram contact", "Fake equipment check"], '
            '"supporting_evidence": ["Mail $2,850 check"], '
            '"recommended_actions": ["Do not cash any check", "Block sender"]}'
        )
        res_strict = parse_model_output(
            strict_raw, base_model=self.BASE, adapter_repo=self.ADAPTER, context_type="Offer Letter"
        )
        self.assertEqual(res_strict["status"], "ok")
        self.assertEqual(res_strict["risk_level"], "HIGH")
        self.assertIsNone(res_strict["error"])
        self.assertEqual(res_strict["metadata"]["parse_mode"], "strict_json")
        self.assertEqual(len(res_strict["red_flags"]), 2)

        prose_wrapped = f"Analysis result:\n{strict_raw}\nEnd of analysis."
        res_extracted = parse_model_output(
            prose_wrapped, base_model=self.BASE, adapter_repo=self.ADAPTER, context_type="Offer Letter"
        )
        self.assertEqual(res_extracted["status"], "ok")
        self.assertEqual(res_extracted["metadata"]["parse_mode"], "extracted_json")

    def test_malformed_json_and_missing_fields_handling(self) -> None:
        malformed_cases = [
            "This job looks suspicious because they asked for money.",
            '{"risk_level": "HIGH", "assessment_summary": "Truncated...',
            '{"risk_level": "HIGH", "assessment_summary": "Partial JSON only."}',
            "",
        ]
        for raw in malformed_cases:
            with self.subTest(raw=raw):
                res = parse_model_output(
                    raw, base_model=self.BASE, adapter_repo=self.ADAPTER, context_type="Other"
                )
                self.assertEqual(res["status"], "error")
                self.assertEqual(res["risk_level"], "UNKNOWN")
                self.assertEqual(res["error"]["code"], "INVALID_MODEL_OUTPUT")
                self.assertEqual(res["error"]["raw_output"], raw)
                self.assertEqual(res["red_flags"], [])

    def test_empty_and_oversized_input_handling(self) -> None:
        for empty_val in ["", "   \n\t  ", None]:
            with self.subTest(empty_val=empty_val):
                empty_res = validate_recruitment_input(
                    empty_val,
                    "Other",
                    base_model=self.BASE,
                    adapter_repo=self.ADAPTER,
                )
                self.assertIsInstance(empty_res, dict)
                self.assertEqual(empty_res["status"], "error")
                self.assertEqual(empty_res["risk_level"], "UNKNOWN")
                self.assertEqual(empty_res["error"]["code"], "INVALID_INPUT")

        too_long_res = validate_recruitment_input(
            "x" * (MAX_INPUT_CHARS + 1),
            "Other",
            base_model=self.BASE,
            adapter_repo=self.ADAPTER,
        )
        self.assertIsInstance(too_long_res, dict)
        self.assertEqual(too_long_res["status"], "error")
        self.assertEqual(too_long_res["risk_level"], "UNKNOWN")
        self.assertEqual(too_long_res["error"]["code"], "INPUT_TOO_LONG")

        valid_res = validate_recruitment_input(
            "  Legitimate job posting text.  ",
            "",
            base_model=self.BASE,
            adapter_repo=self.ADAPTER,
        )
        self.assertEqual(valid_res, ("Legitimate job posting text.", "Job Posting / Recruiter Message"))

    def test_neutral_insufficient_information_report_rendering(self) -> None:
        res = parse_model_output(
            (
                '{"risk_level": "INSUFFICIENT_INFORMATION", '
                '"assessment_summary": "Only a job title was provided without sender or terms.", '
                '"red_flags": [], '
                '"supporting_evidence": ["Input contains only: Software Engineer"], '
                '"recommended_actions": ["Request full job description and recruiter contact"]}'
            ),
            base_model=self.BASE,
            adapter_repo=self.ADAPTER,
            context_type="Other",
        )
        md = format_report_markdown(res)
        self.assertIn("⚪ INSUFFICIENT_INFORMATION", md)
        self.assertIn("not a technical inference error", md.lower())
        self.assertNotIn("Technical Inference Error", md)

        err = build_error_response(
            code="INFERENCE_ERROR",
            message="CUDA OOM",
            base_model=self.BASE,
            adapter_repo=self.ADAPTER,
            context_type="Email",
        )
        err_md = format_report_markdown(err)
        self.assertIn("Technical Inference Error", err_md)
        self.assertIn("INFERENCE_ERROR", err_md)
        self.assertIn("CUDA OOM", err_md)
        self.assertIn("UNKNOWN", err_md)

    def test_backward_compatibility_with_existing_api_responses(self) -> None:
        raw = (
            "<think>\nAnalyzing message...\n</think>\n"
            "```json\n"
            '{"Risk Level": "moderate", "summary": "Needs domain verification.", '
            '"redFlags": "Uses free gmail domain", "evidence": ["gmail sender"], '
            '"actions": ["Verify on official careers site"]}\n'
            "```"
        )
        res = parse_model_output(
            raw, base_model=self.BASE, adapter_repo=self.ADAPTER, context_type="Email"
        )
        self.assertEqual(res["status"], "ok")
        self.assertEqual(res["risk_level"], "MEDIUM")
        self.assertEqual(res["assessment_summary"], "Needs domain verification.")
        self.assertEqual(res["red_flags"], ["Uses free gmail domain"])
        self.assertEqual(res["supporting_evidence"], ["gmail sender"])
        self.assertEqual(res["recommended_actions"], ["Verify on official careers site"])
        self.assertEqual(
            set(res.keys()),
            {
                "status",
                "risk_level",
                "assessment_summary",
                "red_flags",
                "supporting_evidence",
                "recommended_actions",
                "error",
                "metadata",
            },
        )
        FraudAssessmentPayload.model_validate(res)

    def test_system_prompt_and_build_messages_guardrails(self) -> None:
        self.assertIn("INSUFFICIENT_INFORMATION", SYSTEM_PROMPT)
        self.assertIn("untrusted data", SYSTEM_PROMPT.lower())
        self.assertIn("external verification", SYSTEM_PROMPT.lower())
        msgs = build_messages("Sample job", "Job Posting", "Domain: example.com")
        self.assertEqual(len(msgs), 2)
        self.assertEqual(msgs[0]["role"], "system")
        self.assertIn("Domain: example.com", msgs[1]["content"])


if __name__ == "__main__":
    unittest.main()
