import os
import sys

import pytest
from streamlit.testing.v1 import AppTest

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
APP_PATH = os.path.join(PROJECT_ROOT, "app.py")
sys.path.insert(0, PROJECT_ROOT)

import ai_service
from config import (
    PAGE_ABOUT,
    PAGE_ANALYZER,
    PAGE_EXAMPLES,
    PAGE_GUIDE,
    PAGE_HOME,
    VALID_RISK_LEVELS,
)


def _find_button(at: AppTest, *, key: str = None, label_contains: str = None):
    for btn in at.button:
        if key and btn.key == key:
            return btn
        if label_contains and label_contains in btn.label:
            return btn
    raise AssertionError(f"Button not found (key={key}, label_contains={label_contains})")


def test_all_five_pages_render_without_errors():
    at = AppTest.from_file(APP_PATH, default_timeout=15)
    at.run()
    assert not at.exception

    for page in (PAGE_HOME, PAGE_ANALYZER, PAGE_EXAMPLES, PAGE_GUIDE, PAGE_ABOUT):
        _find_button(at, key=f"nav_{page}").click().run()
        assert not at.exception


def test_empty_input_validation_and_reset():
    at = AppTest.from_file(APP_PATH, default_timeout=15)
    at.run()

    _find_button(at, key=f"nav_{PAGE_ANALYZER}").click().run()
    _find_button(at, label_contains="Analyze Recruitment Risk").click().run()
    assert not at.exception
    warnings = "\n".join(w.value for w in at.warning)
    assert "Please enter recruitment content" in warnings

    text_area = [t for t in at.text_area if t.key == "recruitment_text"][0]
    text_area.input("Fictional test internship text").run()
    _find_button(at, label_contains="Clear / Reset").click().run()
    assert not at.exception
    text_area_after = [t for t in at.text_area if t.key == "recruitment_text"][0]
    assert text_area_after.value == ""


def test_load_fictional_example_into_analyzer():
    at = AppTest.from_file(APP_PATH, default_timeout=15)
    at.run()

    _find_button(at, key=f"nav_{PAGE_EXAMPLES}").click().run()
    _find_button(at, key="load_upfront_fee_internship").click().run()
    assert not at.exception

    text_area = [t for t in at.text_area if t.key == "recruitment_text"][0]
    assert "NovaEdge Digital Services" in text_area.value


@pytest.mark.parametrize("risk_level", VALID_RISK_LEVELS)
def test_ui_renders_all_five_risk_categories_from_test_fixtures(monkeypatch, risk_level):
    fixture_response = {
        "ok": True,
        "risk_level": risk_level,
        "assessment_summary": f"Test fixture summary for {risk_level}.",
        "red_flags": [] if risk_level == "LOW" else ["Test fixture red flag"],
        "supporting_evidence": ["Test fixture evidence"],
        "recommended_actions": ["Test fixture recommended action"],
        "error_message": None,
        "processing_time_seconds": 1.25,
        "metadata": {
            "base_model": "Qwen/Qwen3.5-4B",
            "context_type": "Job Posting / Recruiter Message",
            "parse_mode": "strict_json",
        },
    }
    monkeypatch.setattr(ai_service, "analyze_recruitment", lambda **kwargs: fixture_response)

    at = AppTest.from_file(APP_PATH, default_timeout=15)
    at.run()
    _find_button(at, key=f"nav_{PAGE_ANALYZER}").click().run()

    text_area = [t for t in at.text_area if t.key == "recruitment_text"][0]
    text_area.input("Fictional QA test posting for fixture verification.").run()
    _find_button(at, label_contains="Analyze Recruitment Risk").click().run()

    assert not at.exception
    markdown_text = "\n".join(m.value for m in at.markdown)
    assert risk_level.replace("_", " ") in markdown_text
    assert f"Test fixture summary for {risk_level}." in markdown_text
    assert "Download Assessment Report" in markdown_text


@pytest.mark.parametrize(
    "error_msg",
    [
        "The AI analysis request timed out because the model took too long to respond. Please try again.",
        "Authentication with the AI analysis service failed. Please verify the backend credentials.",
        "The AI analysis service is temporarily unavailable. Please try again later.",
    ],
)
def test_ui_handles_backend_failures_without_crashing(monkeypatch, error_msg):
    monkeypatch.setattr(
        ai_service,
        "analyze_recruitment",
        lambda **kwargs: {
            "ok": False,
            "risk_level": "UNKNOWN",
            "assessment_summary": "",
            "red_flags": [],
            "supporting_evidence": [],
            "recommended_actions": [],
            "error_message": error_msg,
            "processing_time_seconds": 0.5,
            "metadata": {},
        },
    )

    at = AppTest.from_file(APP_PATH, default_timeout=15)
    at.run()
    _find_button(at, key=f"nav_{PAGE_ANALYZER}").click().run()

    text_area = [t for t in at.text_area if t.key == "recruitment_text"][0]
    text_area.input("Fictional QA failure handling test posting.").run()
    _find_button(at, label_contains="Analyze Recruitment Risk").click().run()

    assert not at.exception
    error_text = "\n".join(e.value for e in at.error)
    assert "UNKNOWN" in error_text
    assert error_msg in error_text