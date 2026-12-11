import os
from dotenv import load_dotenv

load_dotenv()

API_ENDPOINT = "/analyze_recruitment_fraud"
MAX_RECRUITMENT_TEXT_LENGTH = 32000
SHORT_TEXT_WARNING_THRESHOLD = 50
REQUEST_TIMEOUT_SECONDS = 300

DEFAULT_MAX_NEW_TOKENS = 768
DEFAULT_TEMPERATURE = 0.2

CONTEXT_TYPES = [
    "Job Posting / Recruiter Message",
    "Email / Direct Message",
    "Offer Letter / Onboarding",
    "Company / Domain Details",
    "Other",
]
DEFAULT_CONTEXT_TYPE = "Job Posting / Recruiter Message"

VALID_RISK_LEVELS = (
    "LOW",
    "MEDIUM",
    "HIGH",
    "CRITICAL",
    "INSUFFICIENT_INFORMATION",
)
TECHNICAL_ERROR_RISK_LEVEL = "UNKNOWN"

MANDATORY_DISCLAIMER = (
    "HireShield AI provides preliminary AI-assisted recruitment risk assessments. "
    "It does not confirm fraud or guarantee employer legitimacy. Always verify "
    "recruitment opportunities independently before sharing personal information, "
    "making payments or accepting offers."
)


def _read_setting(key: str, default: str = "") -> str:
    """Reads a setting from .env / environment variables, or Streamlit Secrets."""
    env_value = os.getenv(key)
    if env_value is not None and env_value.strip() != "":
        return env_value.strip()

    try:
        import streamlit as st
        if key in st.secrets:
            return str(st.secrets[key]).strip()
    except Exception:
        pass

    return default


def get_backend_settings() -> dict:
    """Loads backend connection and generation settings safely."""
    raw_tokens = _read_setting("HIRESHIELD_MAX_NEW_TOKENS", str(DEFAULT_MAX_NEW_TOKENS))
    raw_temp = _read_setting("HIRESHIELD_TEMPERATURE", str(DEFAULT_TEMPERATURE))

    try:
        max_new_tokens = int(raw_tokens)
    except ValueError:
        max_new_tokens = DEFAULT_MAX_NEW_TOKENS

    try:
        temperature = float(raw_temp)
    except ValueError:
        temperature = DEFAULT_TEMPERATURE

    return {
        "backend_url": _read_setting("HIRESHIELD_BACKEND_URL", "").rstrip("/"),
        "username": _read_setting("HIRESHIELD_BACKEND_USERNAME", ""),
        "password": _read_setting("HIRESHIELD_BACKEND_PASSWORD", ""),
        "max_new_tokens": max_new_tokens,
        "temperature": temperature,
    }