import json
import os
import sys

import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from ai_service import parse_and_validate_response
from config import VALID_RISK_LEVELS


def _sample_payload(risk_level="LOW", red_flags=None):
    return {
        "status": "ok",
        "risk_level": risk_level,
        "assessment_summary": "Sample model summary for testing.",
        "red_flags": ["Sample flag"] if red_flags is None else red_flags,
        "supporting_evidence": ["Sample evidence"],
        "recommended_actions": ["Verify independently"],
        "error": None,
        "metadata": {
            "base_model": "Qwen/Qwen3.5-4B",
            "adapter_repo": "private-org/private-adapter",
            "context_type": "Job Posting / Recruiter Message",
            "parse_mode": "strict_json",
        },
    }


@pytest.mark.parametrize("risk_level", VALID_RISK_LEVELS)
def test_all_five_valid_risk_levels_dict(risk_level):
    result = parse_and_validate_response(_sample_payload(risk_level=risk_level), elapsed_seconds=12.34)
    assert result["ok"] is True
    assert result["risk_level"] == risk_level
    assert result["processing_time_seconds"] == 12.34
    # Private adapter repository must not be leaked in public metadata
    assert "adapter_repo" not in result["metadata"]
    assert result["metadata"]["base_model"] == "Qwen/Qwen3.5-4B"


def test_json_string_response_supported():
    raw_json = json.dumps(_sample_payload(risk_level="HIGH"))
    result = parse_and_validate_response(raw_json, elapsed_seconds=5.0)
    assert result["ok"] is True
    assert result["risk_level"] == "HIGH"


def test_empty_red_flags_list_allowed():
    result = parse_and_validate_response(_sample_payload(risk_level="LOW", red_flags=[]))
    assert result["ok"] is True
    assert result["red_flags"] == []


def test_long_model_response_supported():
    payload = _sample_payload(risk_level="MEDIUM")
    payload["assessment_summary"] = "Detailed explanation. " * 250
    result = parse_and_validate_response(payload)
    assert result["ok"] is True
    assert len(result["assessment_summary"]) > 4000


def test_unknown_rejected_when_status_ok():
    result = parse_and_validate_response(_sample_payload(risk_level="UNKNOWN"))
    assert result["ok"] is False
    assert result["risk_level"] == "UNKNOWN"


def test_unsupported_risk_level_rejected():
    result = parse_and_validate_response(_sample_payload(risk_level="SUPER_DANGEROUS"))
    assert result["ok"] is False
    assert result["risk_level"] == "UNKNOWN"


def test_error_status_never_converted_to_low():
    payload = _sample_payload(risk_level="LOW")
    payload["status"] = "error"
    result = parse_and_validate_response(payload)
    assert result["ok"] is False
    assert result["risk_level"] == "UNKNOWN"


def test_malformed_json_handled_safely():
    result = parse_and_validate_response("{not valid json")
    assert result["ok"] is False
    assert result["risk_level"] == "UNKNOWN"


def test_missing_required_fields_rejected():
    payload = _sample_payload(risk_level="HIGH")
    del payload["assessment_summary"]
    result = parse_and_validate_response(payload)
    assert result["ok"] is False
    assert result["risk_level"] == "UNKNOWN"

    payload_bad_list = _sample_payload(risk_level="HIGH")
    payload_bad_list["red_flags"] = "not a list"
    result2 = parse_and_validate_response(payload_bad_list)
    assert result2["ok"] is False
    assert result2["risk_level"] == "UNKNOWN"