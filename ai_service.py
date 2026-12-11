import json
import time
from typing import Any, Dict, List, Optional, Tuple

from gradio_client import Client

from config import (
    API_ENDPOINT,
    CONTEXT_TYPES,
    DEFAULT_CONTEXT_TYPE,
    MAX_RECRUITMENT_TEXT_LENGTH,
    REQUEST_TIMEOUT_SECONDS,
    TECHNICAL_ERROR_RISK_LEVEL,
    VALID_RISK_LEVELS,
    get_backend_settings,
)

# Reuses the authenticated Gradio client per configuration without storing user inputs.
_CLIENT_CACHE: Dict[Tuple[str, str, str], Client] = {}


def _error_result(message: str, elapsed_seconds: float = 0.0) -> Dict[str, Any]:
    """Returns a standardized technical error result (never disguised as LOW risk)."""
    return {
        "ok": False,
        "risk_level": TECHNICAL_ERROR_RISK_LEVEL,
        "assessment_summary": "",
        "red_flags": [],
        "supporting_evidence": [],
        "recommended_actions": [],
        "error_message": message,
        "processing_time_seconds": round(elapsed_seconds, 2),
        "metadata": {},
    }


def validate_inputs(
    recruitment_text: str,
    context_type: str = DEFAULT_CONTEXT_TYPE,
    additional_metadata: str = "",
) -> Tuple[bool, str]:
    """Validates user inputs before sending any request to the backend."""
    if not isinstance(recruitment_text, str) or not recruitment_text.strip():
        return False, "Please enter recruitment content before starting the analysis."

    if len(recruitment_text) > MAX_RECRUITMENT_TEXT_LENGTH:
        return (
            False,
            f"Recruitment text exceeds the maximum limit of {MAX_RECRUITMENT_TEXT_LENGTH:,} characters.",
        )

    if context_type not in CONTEXT_TYPES:
        return False, "Please select a valid recruitment context type."

    if not isinstance(additional_metadata, str):
        return False, "Additional metadata must be text."

    return True, ""


def _get_gradio_client(settings: Dict[str, Any]) -> Client:
    """Initializes or reuses an authenticated Gradio client."""
    backend_url = settings["backend_url"]
    username = settings["username"]
    password = settings["password"]

    if not backend_url or not username or not password:
        raise ValueError("MISSING_CONFIG")

    cache_key = (backend_url, username, password)
    if cache_key not in _CLIENT_CACHE:
        _CLIENT_CACHE[cache_key] = Client(
            backend_url,
            auth=(username, password),
            httpx_kwargs={"timeout": REQUEST_TIMEOUT_SECONDS},
        )
    return _CLIENT_CACHE[cache_key]


def _validate_string_list(value: Any, field_name: str) -> List[str]:
    """Ensures a response field is a list of strings."""
    if not isinstance(value, list):
        raise ValueError(f"Field '{field_name}' must be a list.")
    cleaned_items: List[str] = []
    for item in value:
        if not isinstance(item, str):
            raise ValueError(f"Items in '{field_name}' must be text strings.")
        text = item.strip()
        if text:
            cleaned_items.append(text)
    return cleaned_items


def parse_and_validate_response(
    raw_response: Any,
    elapsed_seconds: float = 0.0,
) -> Dict[str, Any]:
    """Parses dict or JSON-string responses and strictly validates the schema."""
    if isinstance(raw_response, str):
        try:
            payload = json.loads(raw_response)
        except json.JSONDecodeError:
            return _error_result(
                "The AI analysis service returned an unreadable response. Please try again later.",
                elapsed_seconds,
            )
    elif isinstance(raw_response, dict):
        payload = raw_response
    else:
        return _error_result(
            "The AI analysis service returned an unexpected response format. Please try again later.",
            elapsed_seconds,
        )

    if not isinstance(payload, dict):
        return _error_result(
            "The AI analysis service returned an invalid response structure. Please try again later.",
            elapsed_seconds,
        )

    status = payload.get("status")
    if status != "ok":
        return _error_result(
            "The AI analysis service could not complete this assessment. Please try again later.",
            elapsed_seconds,
        )

    risk_level = payload.get("risk_level")
    if not isinstance(risk_level, str) or risk_level.strip() not in VALID_RISK_LEVELS:
        return _error_result(
            "The AI analysis service returned an unsupported risk level. Please try again later.",
            elapsed_seconds,
        )
    normalized_risk_level = risk_level.strip()

    assessment_summary = payload.get("assessment_summary")
    if not isinstance(assessment_summary, str) or not assessment_summary.strip():
        return _error_result(
            "The AI analysis service returned an incomplete assessment summary. Please try again later.",
            elapsed_seconds,
        )

    try:
        red_flags = _validate_string_list(payload.get("red_flags"), "red_flags")
        supporting_evidence = _validate_string_list(
            payload.get("supporting_evidence"), "supporting_evidence"
        )
        recommended_actions = _validate_string_list(
            payload.get("recommended_actions"), "recommended_actions"
        )
    except ValueError:
        return _error_result(
            "The AI analysis service returned incomplete evidence fields. Please try again later.",
            elapsed_seconds,
        )

    raw_metadata = payload.get("metadata")
    safe_metadata: Dict[str, Any] = {}
    if raw_metadata is not None:
        if not isinstance(raw_metadata, dict):
            return _error_result(
                "The AI analysis service returned invalid metadata. Please try again later.",
                elapsed_seconds,
            )
        # Keep only approved non-sensitive metadata (never expose private repo details)
        for allowed_key in ("base_model", "context_type", "parse_mode"):
            if allowed_key in raw_metadata and raw_metadata[allowed_key] is not None:
                safe_metadata[allowed_key] = str(raw_metadata[allowed_key])

    return {
        "ok": True,
        "risk_level": normalized_risk_level,
        "assessment_summary": assessment_summary.strip(),
        "red_flags": red_flags,
        "supporting_evidence": supporting_evidence,
        "recommended_actions": recommended_actions,
        "error_message": None,
        "processing_time_seconds": round(elapsed_seconds, 2),
        "metadata": safe_metadata,
    }

def _classify_exception(exc: Exception, backend_key: Tuple[str, str, str]) -> str:
    """Maps internal exceptions to safe, user-friendly messages without leaking secrets."""
    msg = str(exc).lower()

    if str(exc) == "MISSING_CONFIG":
        return (
            "Backend configuration is incomplete. Please check your .env or Streamlit Secrets settings."
        )

    # Always reset cached client on backend errors so updated URLs/credentials work cleanly.
    _CLIENT_CACHE.pop(backend_key, None)

    if any(word in msg for word in ("timeout", "timed out", "readtimeout", "connecttimeout")):
        return "The AI analysis request timed out because the model took too long to respond. Please try again."

    if any(
        word in msg
        for word in ("connection", "connecterror", "502", "503", "504", "404", "not found", "tunnel", "offline")
    ):
        return "The AI analysis service is temporarily unavailable. Please try again later."

    if any(
        word in msg
        for word in ("401", "403", "unauthorized", "incorrect credentials", "invalid credentials", "authentication failed")
    ):
        return "Authentication with the AI analysis service failed. Please verify the backend credentials."

    return "The AI analysis service is temporarily unavailable. Please try again later."


def inspect_backend_api() -> str:
    """Helper for Phase 3 verification: inspects the live Gradio API signature."""
    settings = get_backend_settings()
    client = _get_gradio_client(settings)
    return str(client.view_api(return_format="str"))


def analyze_recruitment(
    recruitment_text: str,
    context_type: str = DEFAULT_CONTEXT_TYPE,
    additional_metadata: str = "",
) -> Dict[str, Any]:
    """Validates inputs, calls /analyze_recruitment_fraud, and returns a validated result."""
    is_valid, validation_error = validate_inputs(
        recruitment_text=recruitment_text,
        context_type=context_type,
        additional_metadata=additional_metadata,
    )
    if not is_valid:
        return _error_result(validation_error)

    settings = get_backend_settings()
    backend_key = (settings["backend_url"], settings["username"], settings["password"])
    start_time = time.perf_counter()

    try:
        client = _get_gradio_client(settings)
        raw_response = client.predict(
            recruitment_text=recruitment_text.strip(),
            context_type=context_type,
            additional_metadata=additional_metadata.strip(),
            max_new_tokens=settings["max_new_tokens"],
            temperature=settings["temperature"],
            api_name=API_ENDPOINT,
        )
        elapsed = time.perf_counter() - start_time
        return parse_and_validate_response(raw_response, elapsed_seconds=elapsed)
    except Exception as exc:
        elapsed = time.perf_counter() - start_time
        return _error_result(_classify_exception(exc, backend_key), elapsed_seconds=elapsed)