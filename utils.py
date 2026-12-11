import json
import re
from datetime import datetime
from typing import Any, Dict, List, Tuple

from config import MANDATORY_DISCLAIMER

RISK_DISPLAY_CONFIG: Dict[str, Dict[str, str]] = {
    "LOW": {
        "label": "LOW RISK",
        "meaning": "No substantial suspicious indicators identified. Does not guarantee employer legitimacy.",
        "bg": "#DCFCE7",
        "border": "#15803D",
        "text": "#14532D",
        "icon": "🟢",
    },
    "MEDIUM": {
        "label": "MEDIUM RISK",
        "meaning": "Moderate or unclear suspicious indicators requiring further verification.",
        "bg": "#FEF3C7",
        "border": "#B45309",
        "text": "#78350F",
        "icon": "🟡",
    },
    "HIGH": {
        "label": "HIGH RISK",
        "meaning": "Strong evidence of potential recruitment fraud.",
        "bg": "#FFEDD5",
        "border": "#C2410C",
        "text": "#7C2D12",
        "icon": "🟠",
    },
    "CRITICAL": {
        "label": "CRITICAL RISK",
        "meaning": "Severe or immediate potential financial harm, credential theft or identity theft.",
        "bg": "#FEE2E2",
        "border": "#B91C1C",
        "text": "#7F1D1D",
        "icon": "🔴",
    },
    "INSUFFICIENT_INFORMATION": {
        "label": "INSUFFICIENT INFORMATION",
        "meaning": (
            "Not enough information to make a meaningful assessment. "
            "Please provide more recruitment details (such as the full description, "
            "recruiter contact, or application steps) and try again."
        ),
        "bg": "#E2E8F0",
        "border": "#475569",
        "text": "#1E293B",
        "icon": "⚪",
    },
}

# Clearly fictional examples (not from held-out validation/test sets; no hardcoded predictions)
EXAMPLE_SCENARIOS: List[Dict[str, Any]] = [
    {
        "id": "upfront_fee_internship",
        "title": "1. Suspicious Internship Requesting Upfront Payment (Fictional)",
        "description": "A fictional work-from-home internship message promising instant selection and asking for a refundable security deposit.",
        "context_type": "Job Posting / Recruiter Message",
        "recruitment_text": (
            "Congratulations! You have been selected for our Remote Data Analytics Internship at "
            "NovaEdge Digital Services. Stipend: Rs. 42,000/month with zero prior experience required "
            "and no interview needed. To confirm your seat and dispatch your welcome kit, please pay "
            "a refundable verification deposit of Rs. 1,500 via UPI today and send the screenshot to "
            "our HR coordinator on Telegram (@novaedge_hr_desk) within 3 hours."
        ),
        "optional_fields": {
            "opt_job_title": "Remote Data Analytics Intern",
            "opt_company_name": "NovaEdge Digital Services",
            "opt_recruiter_contact": "Telegram: @novaedge_hr_desk",
            "opt_source_platform": "WhatsApp / Telegram",
            "opt_salary": "Rs. 42,000/month",
            "opt_work_mode": "Remote",
            "opt_employment_type": "Internship",
            "opt_additional_req": "Rs. 1,500 refundable verification deposit via UPI",
        },
    },
    {
        "id": "professional_recruitment_email",
        "title": "2. Professional Recruitment Email with No Obvious Red Flags (Fictional)",
        "description": "A fictional structured interview invitation from an engineering hiring team with transparent steps and no fees.",
        "context_type": "Email / Direct Message",
        "recruitment_text": (
            "Dear Candidate,\n\n"
            "Thank you for applying for the Junior Backend Engineer role through the Kestrel Cloud "
            "Systems careers portal. Our engineering team has reviewed your application and GitHub "
            "projects and would like to invite you for a 45-minute technical interview.\n\n"
            "Interview Format: Live coding and Python/API fundamentals discussion.\n"
            "Schedule Options: Thursday or Friday between 2:00 PM and 5:00 PM IST via Google Meet.\n"
            "Please reply to this official email thread with your preferred slot. Note that Kestrel "
            "Cloud Systems never charges candidates any fee at any stage of hiring."
        ),
        "optional_fields": {
            "opt_job_title": "Junior Backend Engineer",
            "opt_company_name": "Kestrel Cloud Systems",
            "opt_recruiter_contact": "careers@kestrelcloud.example",
            "opt_source_platform": "Company Careers Portal / Email",
            "opt_location": "Bengaluru, India",
            "opt_work_mode": "Hybrid",
            "opt_employment_type": "Full-time",
            "opt_experience": "0-2 years",
            "opt_requirements": "Python, REST APIs, SQL basics, Git",
        },
    },
    {
        "id": "ambiguous_startup_opportunity",
        "title": "3. Ambiguous Early-Stage Startup Opportunity (Fictional)",
        "description": "A fictional short startup posting with informal contact details and unclear compensation, requiring verification.",
        "context_type": "Job Posting / Recruiter Message",
        "recruitment_text": (
            "We are an early-stage AI startup (VeloceLabs) looking for a Frontend & Python Intern "
            "to help build our MVP over the next 8 weeks. Remote work, flexible college hours. "
            "Performance-based stipend will be discussed during the call. Send your resume to "
            "velocelabs.hiring@gmail.com with links to any projects you have built."
        ),
        "optional_fields": {
            "opt_job_title": "Frontend & Python Intern",
            "opt_company_name": "VeloceLabs",
            "opt_recruiter_contact": "velocelabs.hiring@gmail.com",
            "opt_source_platform": "LinkedIn Post",
            "opt_salary": "Performance-based (to be discussed)",
            "opt_work_mode": "Remote",
            "opt_employment_type": "Internship",
        },
    },
    {
        "id": "sensitive_info_offer",
        "title": "4. Suspicious Offer Requesting Sensitive Information (Fictional)",
        "description": "A fictional onboarding letter demanding government ID scans, bank credentials, and an OTP before joining.",
        "context_type": "Offer Letter / Onboarding",
        "recruitment_text": (
            "OFFICIAL OFFER OF APPOINTMENT — ApexGlobal Logistics Pvt. Ltd.\n"
            "You are hereby offered the position of Operations Coordinator (Salary: Rs. 65,000/month). "
            "To activate your corporate payroll account immediately, reply within 4 hours with:\n"
            "1. Clear front/back photos of your Aadhaar Card and PAN Card\n"
            "2. Bank account number, IFSC code, and ATM/debit card expiry for salary verification\n"
            "3. Confirmation of the 6-digit SMS OTP sent by our payroll partner to complete KYC."
        ),
        "optional_fields": {
            "opt_job_title": "Operations Coordinator",
            "opt_company_name": "ApexGlobal Logistics Pvt. Ltd.",
            "opt_salary": "Rs. 65,000/month",
            "opt_employment_type": "Full-time",
            "opt_additional_req": "Aadhaar/PAN photos, debit card details, and 6-digit SMS OTP",
        },
    },
    {
        "id": "insufficient_info_message",
        "title": "5. Recruitment Message with Insufficient Information (Fictional)",
        "description": "A fictional vague one-line message lacking company name, role scope, requirements, and application details.",
        "context_type": "Other",
        "recruitment_text": "Hiring interns urgently! Good pay and flexible timings. Message back if interested.",
        "optional_fields": {},
    },
]


def format_additional_metadata(fields: Dict[str, str]) -> str:
    """Combines non-empty optional form fields into a clean readable string."""
    lines: List[str] = []
    for label, value in fields.items():
        if isinstance(value, str):
            cleaned = value.strip()
            if cleaned and cleaned != "Not specified":
                lines.append(f"{label}: {cleaned}")
    return "\n".join(lines)


def _normalize_whitespace(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip().lower()


def classify_evidence_item(evidence_text: str, submitted_text: str) -> Tuple[str, str]:
    """
    Distinguishes excerpts found in the submitted text from model interpretations.
    Does not independently verify external facts.
    """
    norm_evidence = _normalize_whitespace(evidence_text)
    norm_source = _normalize_whitespace(submitted_text)

    if len(norm_evidence) >= 8 and norm_evidence in norm_source:
        return "Exact Excerpt from Input", evidence_text

    quoted_parts = re.findall(r'["\']([^"\']{8,})["\']', evidence_text)
    for part in quoted_parts:
        if _normalize_whitespace(part) in norm_source:
            return "Contains Excerpt from Input", evidence_text

    return "Model Interpretation (Not Independently Verified)", evidence_text


def build_report_payload(result: Dict[str, Any], context_type: str) -> Dict[str, Any]:
    """Builds a structured, non-stored report dictionary for optional export."""
    return {
        "product": "HireShield AI — Analyze Before You Apply",
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "recruitment_context": context_type,
        "risk_level": result.get("risk_level", "UNKNOWN"),
        "assessment_summary": result.get("assessment_summary", ""),
        "red_flags": result.get("red_flags", []),
        "supporting_evidence": result.get("supporting_evidence", []),
        "recommended_actions": result.get("recommended_actions", []),
        "processing_time_seconds": result.get("processing_time_seconds", 0),
        "disclaimer": MANDATORY_DISCLAIMER,
    }


def build_txt_report(result: Dict[str, Any], context_type: str) -> str:
    """Formats the analysis report as plain text for user download."""
    data = build_report_payload(result, context_type)
    lines = [
        "============================================================",
        data["product"],
        "============================================================",
        f"Analysis Date & Time : {data['generated_at']}",
        f"Recruitment Context  : {data['recruitment_context']}",
        f"Risk Level           : {data['risk_level']}",
        f"Processing Time      : {data['processing_time_seconds']} seconds",
        "",
        "ASSESSMENT SUMMARY",
        "------------------",
        data["assessment_summary"],
        "",
        "DETECTED RED FLAGS",
        "------------------",
    ]
    if data["red_flags"]:
        lines.extend([f"- {flag}" for flag in data["red_flags"]])
    else:
        lines.append("- No specific red flags were identified in the submitted content.")

    lines.extend(["", "SUPPORTING EVIDENCE", "-------------------"])
    if data["supporting_evidence"]:
        lines.extend([f"- {ev}" for ev in data["supporting_evidence"]])
    else:
        lines.append("- No supporting evidence items were returned.")

    lines.extend(["", "RECOMMENDED ACTIONS", "-------------------"])
    if data["recommended_actions"]:
        lines.extend(
            [f"{idx}. {act}" for idx, act in enumerate(data["recommended_actions"], start=1)]
        )
    else:
        lines.append("- No specific actions were returned.")

    lines.extend(
        [
            "",
            "DISCLAIMER",
            "----------",
            data["disclaimer"],
        ]
    )
    return "\n".join(lines)


def build_json_report(result: Dict[str, Any], context_type: str) -> str:
    """Formats the analysis report as JSON for user download."""
    return json.dumps(build_report_payload(result, context_type), indent=2)