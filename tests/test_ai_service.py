import os
import sys
from unittest.mock import MagicMock

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import ai_service
from config import API_ENDPOINT, MAX_RECRUITMENT_TEXT_LENGTH
from utils import build_json_report, build_txt_report, format_additional_metadata


def test_validate_inputs_rejects_empty_and_whitespace():
    ok, _ = ai_service.validate_inputs("")
    assert ok is False
    ok2, _ = ai_service.validate_inputs("   \n\t  ")
    assert ok2 is False


def test_validate_inputs_allows_valid_short_submission():
    ok, err = ai_service.validate_inputs("Hiring intern.")
    assert ok is True
    assert err == ""


def test_validate_inputs_rejects_over_max_length():
    too_long = "a" * (MAX_RECRUITMENT_TEXT_LENGTH + 1)
    ok, _ = ai_service.validate_inputs(too_long)
    assert ok is False


def test_validate_inputs_rejects_invalid_context():
    ok, _ = ai_service.validate_inputs("Legit text", context_type="Invalid Context")
    assert ok is False


def test_analyze_recruitment_calls_exact_endpoint_with_mocked_client(monkeypatch):
    mock_client = MagicMock()
    mock_client.predict.return_value = {
        "status": "ok",
        "risk_level": "INSUFFICIENT_INFORMATION",
        "assessment_summary": "Not enough context to judge.",
        "red_flags": [],
        "supporting_evidence": [],
        "recommended_actions": ["Request full job description"],
        "error": None,
        "metadata": {"base_model": "Qwen/Qwen3.5-4B", "context_type": "Other"},
    }

    monkeypatch.setattr(
        ai_service,
        "get_backend_settings",
        lambda: {
            "backend_url": "https://fake.gradio.live",
            "username": "user",
            "password": "secret",
            "max_new_tokens": 768,
            "temperature": 0.2,
        },
    )
    monkeypatch.setattr(ai_service, "_get_gradio_client", lambda settings: mock_client)

    result = ai_service.analyze_recruitment("Hiring now", "Other", "")
    assert result["ok"] is True
    assert result["risk_level"] == "INSUFFICIENT_INFORMATION"

    mock_client.predict.assert_called_once_with(
        recruitment_text="Hiring now",
        context_type="Other",
        additional_metadata="",
        max_new_tokens=768,
        temperature=0.2,
        api_name=API_ENDPOINT,
    )


def test_backend_unavailable_returns_unknown_and_friendly_message(monkeypatch):
    monkeypatch.setattr(
        ai_service,
        "get_backend_settings",
        lambda: {
            "backend_url": "https://fake.gradio.live",
            "username": "user",
            "password": "secret-password-do-not-leak",
            "max_new_tokens": 768,
            "temperature": 0.2,
        },
    )
    monkeypatch.setattr(
        ai_service,
        "_get_gradio_client",
        lambda settings: (_ for _ in ()).throw(ConnectionError("Colab tunnel closed")),
    )

    result = ai_service.analyze_recruitment("Hiring intern for Python work")
    assert result["ok"] is False
    assert result["risk_level"] == "UNKNOWN"
    assert result["error_message"] == "The AI analysis service is temporarily unavailable. Please try again later."
    assert "secret-password-do-not-leak" not in result["error_message"]


def test_auth_failure_handled_without_leaking_credentials(monkeypatch):
    monkeypatch.setattr(
        ai_service,
        "get_backend_settings",
        lambda: {
            "backend_url": "https://fake.gradio.live",
            "username": "user",
            "password": "secret-password-do-not-leak",
            "max_new_tokens": 768,
            "temperature": 0.2,
        },
    )
    monkeypatch.setattr(
        ai_service,
        "_get_gradio_client",
        lambda settings: (_ for _ in ()).throw(RuntimeError("401 Unauthorized")),
    )

    result = ai_service.analyze_recruitment("Hiring intern for Python work")
    assert result["ok"] is False
    assert result["risk_level"] == "UNKNOWN"
    assert "Authentication" in result["error_message"]
    assert "secret-password-do-not-leak" not in result["error_message"]


def test_timeout_handled_cleanly(monkeypatch):
    mock_client = MagicMock()
    mock_client.predict.side_effect = TimeoutError("ReadTimeout")

    monkeypatch.setattr(
        ai_service,
        "get_backend_settings",
        lambda: {
            "backend_url": "https://fake.gradio.live",
            "username": "user",
            "password": "secret",
            "max_new_tokens": 768,
            "temperature": 0.2,
        },
    )
    monkeypatch.setattr(ai_service, "_get_gradio_client", lambda settings: mock_client)

    result = ai_service.analyze_recruitment("Hiring intern for Python work")
    assert result["ok"] is False
    assert result["risk_level"] == "UNKNOWN"
    assert "timed out" in result["error_message"].lower()


def test_format_additional_metadata_and_reports():
    meta = format_additional_metadata(
        {
            "Job Title": "Python Intern",
            "Work Mode": "Not specified",
            "Location": "  Remote  ",
            "Salary": "",
        }
    )
    assert meta == "Job Title: Python Intern\nLocation: Remote"

    sample_res = {
        "ok": True,
        "risk_level": "LOW",
        "assessment_summary": "Looks standard.",
        "red_flags": [],
        "supporting_evidence": ["Clear interview steps"],
        "recommended_actions": ["Verify official site"],
        "processing_time_seconds": 21.5,
    }
    txt = build_txt_report(sample_res, "Email / Direct Message")
    js = build_json_report(sample_res, "Email / Direct Message")
    assert "LOW" in txt
    assert "always verify" in txt.lower()
    assert '"risk_level": "LOW"' in js