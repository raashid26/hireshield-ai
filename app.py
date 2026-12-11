import streamlit as st

from ai_service import analyze_recruitment, validate_inputs
from config import (
    CONTEXT_TYPES,
    DEFAULT_CONTEXT_TYPE,
    EVENT_NAME,
    MANDATORY_DISCLAIMER,
    MAX_RECRUITMENT_TEXT_LENGTH,
    PAGE_ABOUT,
    PAGE_ANALYZER,
    PAGE_EXAMPLES,
    PAGE_GUIDE,
    PAGE_HOME,
    PAGES,
    PROBLEM_LABEL,
    SHORT_TEXT_WARNING_THRESHOLD,
    TEAM_MEMBERS,
    TEAM_NAME,
)
from sections import (
    render_about_page,
    render_examples_page,
    render_home_page,
    render_safety_guide_page,
)
from utils import (
    RISK_DISPLAY_CONFIG,
    build_json_report,
    build_txt_report,
    classify_evidence_item,
    format_additional_metadata,
)

st.set_page_config(
    page_title="HireShield AI — Analyze Before You Apply",
    page_icon="🛡️",
    layout="wide",
)

SHIELD_SVG_LARGE = """
<svg width="58" height="58" viewBox="0 0 64 64" fill="none" xmlns="http://www.w3.org/2000/svg">
  <path d="M32 4L10 13V30C10 44.5 19.4 57.1 32 60C44.6 57.1 54 44.5 54 30V13L32 4Z" fill="#0D9488" stroke="#99F6E4" stroke-width="2.5"/>
  <path d="M32 10L15 17V30C15 41.3 22.3 51.2 32 53.8C41.7 51.2 49 41.3 49 30V17L32 10Z" fill="#0F172A"/>
  <path d="M23 32L29.5 38.5L42 25" stroke="#2DD4BF" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>
</svg>
"""

SHIELD_SVG_SIDEBAR = """
<svg width="62" height="62" viewBox="0 0 64 64" fill="none" xmlns="http://www.w3.org/2000/svg">
  <path d="M32 4L10 13V30C10 44.5 19.4 57.1 32 60C44.6 57.1 54 44.5 54 30V13L32 4Z" fill="#0D9488" stroke="#0F766E" stroke-width="2"/>
  <path d="M32 10L15 17V30C15 41.3 22.3 51.2 32 53.8C41.7 51.2 49 41.3 49 30V17L32 10Z" fill="#0F172A"/>
  <path d="M23 32L29.5 38.5L42 25" stroke="#2DD4BF" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>
</svg>
"""

st.markdown(
    """
    <link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@500;600;700;800&family=Space+Grotesk:wght@600;700&display=swap" rel="stylesheet">
    <style>
    html, body, [class*="css"] {
        font-family: 'Plus Jakarta Sans', sans-serif;
    }
    .hs-banner {
        background-color: #0F172A;
        color: #FFFFFF;
        padding: 1.5rem 1.85rem;
        border-radius: 0.9rem;
        border-left: 7px solid #0D9488;
        box-shadow: 0 4px 14px rgba(15, 23, 42, 0.08);
        margin-bottom: 1.35rem;
        display: flex;
        align-items: center;
        gap: 1.25rem;
    }
    .hs-logo-wrap {
        display: flex;
        align-items: center;
        justify-content: center;
        flex-shrink: 0;
    }
    .hs-badge {
        display: inline-block;
        background-color: #134E4A;
        color: #99F6E4;
        font-size: 0.74rem;
        font-weight: 700;
        letter-spacing: 0.06em;
        padding: 0.22rem 0.65rem;
        border-radius: 0.35rem;
        margin-bottom: 0.4rem;
    }
    .hs-banner h1 {
        font-family: 'Space Grotesk', sans-serif;
        margin: 0;
        font-size: 2.3rem;
        font-weight: 700;
        color: #FFFFFF;
        line-height: 1.15;
    }
    .hs-banner p {
        margin: 0.35rem 0 0 0;
        color: #CBD5E1;
        font-size: 1.02rem;
    }
    .hs-card {
        background-color: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 0.75rem;
        padding: 1.1rem 1.2rem;
        box-shadow: 0 1px 4px rgba(15, 23, 42, 0.04);
    }
    .hs-card-title {
        font-family: 'Space Grotesk', sans-serif;
        font-size: 1.05rem;
        font-weight: 700;
        color: #0F172A;
        margin-bottom: 0.45rem;
    }
    .hs-card-text {
        color: #334155;
        font-size: 0.9rem;
        line-height: 1.45;
        margin: 0;
    }
    .hs-step-pill {
        display: inline-block;
        background-color: #CCFBF1;
        color: #0F766E;
        font-size: 0.72rem;
        font-weight: 700;
        letter-spacing: 0.05em;
        padding: 0.18rem 0.55rem;
        border-radius: 0.3rem;
    }
    .hs-clean-list {
        margin: 0.4rem 0 0 0;
        padding-left: 0;
        list-style: none;
        color: #1E293B;
        line-height: 1.85;
        font-size: 0.95rem;
    }
    .hs-footer {
        margin-top: 2.5rem;
        padding-top: 1rem;
        border-top: 1px solid #CBD5E1;
        color: #64748B;
        font-size: 0.85rem;
        text-align: center;
    }
    [data-testid="stSidebar"] {
        font-family: 'Plus Jakarta Sans', sans-serif;
    }
    [data-testid="stSidebar"] .hs-sidebar-title {
        font-family: 'Space Grotesk', sans-serif;
        font-size: 1.7rem;
        font-weight: 700;
        letter-spacing: -0.02em;
        color: #0F172A;
        margin-top: 0.45rem;
    }
    [data-testid="stSidebar"] .stButton > button {
        font-family: 'Plus Jakarta Sans', sans-serif;
        font-size: 0.95rem;
        font-weight: 600;
        padding: 0.62rem 0.95rem;
        border-radius: 0.55rem;
    }
    [data-testid="stSidebar"] .stButton > button > div {
        display: flex;
        justify-content: flex-start;
        width: 100%;
    }
    @media (max-width: 640px) {
        .hs-banner {
            flex-direction: column;
            align-items: flex-start;
            padding: 1.15rem 1.2rem;
            gap: 0.75rem;
        }
        .hs-banner h1 {
            font-size: 1.7rem;
        }
        .hs-banner p {
            font-size: 0.95rem;
        }
    }

    </style>
    """,
    unsafe_allow_html=True,
)

OPTIONAL_FIELD_KEYS = [
    "opt_job_title",
    "opt_company_name",
    "opt_company_profile",
    "opt_requirements",
    "opt_recruiter_contact",
    "opt_source_platform",
    "opt_salary",
    "opt_location",
    "opt_work_mode",
    "opt_employment_type",
    "opt_experience",
    "opt_application_url",
    "opt_additional_req",
]


def init_session_state() -> None:
    defaults = {
        "current_page": PAGE_HOME,
        "recruitment_text": "",
        "context_type": DEFAULT_CONTEXT_TYPE,
        "analysis_result": None,
        "last_submitted_text": "",
        "last_submitted_context": DEFAULT_CONTEXT_TYPE,
        "is_analyzing": False,
        "pending_analysis": False,
        "validation_error": "",
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value

    for key in OPTIONAL_FIELD_KEYS:
        if key not in st.session_state:
            if key in ("opt_work_mode", "opt_employment_type"):
                st.session_state[key] = "Not specified"
            else:
                st.session_state[key] = ""


def clear_optional_fields() -> None:
    for key in OPTIONAL_FIELD_KEYS:
        if key in ("opt_work_mode", "opt_employment_type"):
            st.session_state[key] = "Not specified"
        else:
            st.session_state[key] = ""


def reset_form() -> None:
    st.session_state.recruitment_text = ""
    st.session_state.context_type = DEFAULT_CONTEXT_TYPE
    st.session_state.analysis_result = None
    st.session_state.last_submitted_text = ""
    st.session_state.last_submitted_context = DEFAULT_CONTEXT_TYPE
    st.session_state.is_analyzing = False
    st.session_state.pending_analysis = False
    st.session_state.validation_error = ""
    clear_optional_fields()


def set_page(page_name: str) -> None:
    st.session_state.current_page = page_name


def go_to_analyzer() -> None:
    st.session_state.current_page = PAGE_ANALYZER


def load_example_into_analyzer(scenario: dict) -> None:
    reset_form()
    st.session_state.recruitment_text = scenario["recruitment_text"]
    st.session_state.context_type = scenario["context_type"]
    for key, value in scenario.get("optional_fields", {}).items():
        if key in OPTIONAL_FIELD_KEYS:
            st.session_state[key] = value
    st.session_state.current_page = PAGE_ANALYZER


def build_optional_metadata() -> str:
    return format_additional_metadata(
        {
            "Job Title": st.session_state.opt_job_title,
            "Company Name": st.session_state.opt_company_name,
            "Company Profile / Description": st.session_state.opt_company_profile,
            "Job Requirements": st.session_state.opt_requirements,
            "Recruiter Email / Contact Details": st.session_state.opt_recruiter_contact,
            "Source Platform": st.session_state.opt_source_platform,
            "Salary or Stipend": st.session_state.opt_salary,
            "Location": st.session_state.opt_location,
            "Work Mode": st.session_state.opt_work_mode,
            "Employment Type": st.session_state.opt_employment_type,
            "Experience Requirements": st.session_state.opt_experience,
            "Application Website / URL": st.session_state.opt_application_url,
            "Additional Application Requirements": st.session_state.opt_additional_req,
        }
    )


def start_analysis_request() -> None:
    text = st.session_state.recruitment_text
    context = st.session_state.context_type
    metadata_str = build_optional_metadata()

    is_valid, err_msg = validate_inputs(text, context, metadata_str)
    if not is_valid:
        st.session_state.validation_error = err_msg
        st.session_state.pending_analysis = False
        st.session_state.is_analyzing = False
    else:
        st.session_state.validation_error = ""
        st.session_state.is_analyzing = True
        st.session_state.pending_analysis = True


def render_risk_banner(risk_level: str) -> None:
    cfg = RISK_DISPLAY_CONFIG[risk_level]
    st.markdown(
        f"""
        <div style="
            background-color: {cfg['bg']};
            border-left: 6px solid {cfg['border']};
            color: {cfg['text']};
            padding: 1.1rem 1.3rem;
            border-radius: 0.65rem;
            margin-bottom: 1rem;
        ">
            <div style="font-size: 1.3rem; font-weight: 700;">
                {cfg['icon']} {cfg['label']}
            </div>
            <div style="margin-top: 0.35rem; font-size: 0.98rem;">
                {cfg['meaning']}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_results(result: dict, submitted_text: str, submitted_context: str) -> None:
    st.divider()
    st.markdown("### Analysis Results")

    if not result.get("ok"):
        st.error(
            f"**Technical Status ({result.get('risk_level', 'UNKNOWN')}):** "
            f"{result.get('error_message', 'The AI analysis service is temporarily unavailable. Please try again later.')}"
        )
        st.info("You can verify your connection or click **Analyze Recruitment Risk** to retry.")
        return

    render_risk_banner(result["risk_level"])

    with st.container(border=True):
        st.markdown("#### 📋 Assessment Summary")
        st.write(result["assessment_summary"])

    red_flags = result.get("red_flags", [])
    actions = result.get("recommended_actions", [])

    col1, col2 = st.columns(2, gap="medium")
    with col1:
        with st.container(border=True):
            st.markdown(f"#### 🚩 Detected Red Flags ({len(red_flags)})")
            if not red_flags:
                st.info("No specific red flags were identified in the submitted content.")
            else:
                for flag in red_flags:
                    st.write(f"- {flag}")

    with col2:
        with st.container(border=True):
            st.markdown(f"#### ✅ Recommended Actions ({len(actions)})")
            if not actions:
                st.info("No specific actions were returned by the model.")
            else:
                for idx, action in enumerate(actions, start=1):
                    st.write(f"{idx}. {action}")

    evidence_items = result.get("supporting_evidence", [])
    with st.container(border=True):
        st.markdown(f"#### 🔎 Supporting Evidence ({len(evidence_items)})")
        if not evidence_items:
            st.info("No supporting evidence items were returned.")
        else:
            for item in evidence_items:
                tag, clean_item = classify_evidence_item(item, submitted_text)
                st.write(f"- **[{tag}]** {clean_item}")

    st.markdown("#### 📥 Download Assessment Report")
    dcol1, dcol2, _ = st.columns([2, 2, 4])
    with dcol1:
        st.download_button(
            label="Download Report (.TXT)",
            data=build_txt_report(result, submitted_context),
            file_name="hireshield_report.txt",
            mime="text/plain",
            use_container_width=True,
        )
    with dcol2:
        st.download_button(
            label="Download Report (.JSON)",
            data=build_json_report(result, submitted_context),
            file_name="hireshield_report.json",
            mime="application/json",
            use_container_width=True,
        )

    with st.expander("Technical Details"):
        meta = result.get("metadata", {})
        st.write(f"**Model:** {meta.get('base_model', 'Not provided')}")
        st.write(f"**Analysis Context:** {meta.get('context_type', submitted_context)}")
        st.write(f"**Processing Time:** {result.get('processing_time_seconds', 0)} seconds")
        if meta.get("parse_mode"):
            st.write(f"**Parse Mode:** {meta['parse_mode']}")


def render_analyzer_page() -> None:
    st.warning(
        "**Privacy Notice:** Do **not** submit OTPs, passwords, bank account numbers, "
        "government ID numbers (such as Aadhaar/PAN/SSN), or other unnecessary sensitive personal information."
    )
    st.info(MANDATORY_DISCLAIMER)

    st.markdown("### 🔍 Recruitment Analyzer")

    with st.container(border=True):
        st.selectbox(
            "Recruitment Context Type",
            options=CONTEXT_TYPES,
            key="context_type",
            disabled=st.session_state.is_analyzing,
        )

        st.text_area(
            "Recruitment Content (Required)",
            key="recruitment_text",
            height=210,
            max_chars=MAX_RECRUITMENT_TEXT_LENGTH,
            placeholder=(
                "Paste the job posting, internship offer, recruiter email, WhatsApp/Telegram message, "
                "or onboarding letter here..."
            ),
            disabled=st.session_state.is_analyzing,
        )

        char_count = len(st.session_state.recruitment_text)
        st.caption(f"Character count: {char_count:,} / {MAX_RECRUITMENT_TEXT_LENGTH:,}")

        if 0 < len(st.session_state.recruitment_text.strip()) < SHORT_TEXT_WARNING_THRESHOLD:
            st.caption(
                "Tip: Very short posting — adding more text or optional recruiter details can help the model make a clearer assessment."
            )

    with st.expander("➕ Add More Details for Higher Accuracy (Optional)"):
        c1, c2 = st.columns(2)
        with c1:
            st.text_input("Job Title", key="opt_job_title", disabled=st.session_state.is_analyzing)
            st.text_input("Company Name", key="opt_company_name", disabled=st.session_state.is_analyzing)
            st.text_input(
                "Recruiter Email or Contact Details",
                key="opt_recruiter_contact",
                placeholder="e.g. hr@company.com or WhatsApp number/handle",
                disabled=st.session_state.is_analyzing,
            )
            st.text_input(
                "Source Platform",
                key="opt_source_platform",
                placeholder="e.g. LinkedIn, Internshala, Email, WhatsApp",
                disabled=st.session_state.is_analyzing,
            )
            st.text_input(
                "Salary or Stipend",
                key="opt_salary",
                placeholder="e.g. ₹15,000/month, Unpaid, $60k/year",
                disabled=st.session_state.is_analyzing,
            )
            st.text_input("Location", key="opt_location", disabled=st.session_state.is_analyzing)

        with c2:
            st.selectbox(
                "Work Mode",
                options=["Not specified", "Remote", "On-site", "Hybrid"],
                key="opt_work_mode",
                disabled=st.session_state.is_analyzing,
            )
            st.selectbox(
                "Employment Type",
                options=["Not specified", "Internship", "Full-time", "Part-time", "Contract", "Freelance"],
                key="opt_employment_type",
                disabled=st.session_state.is_analyzing,
            )
            st.text_input(
                "Experience Requirements",
                key="opt_experience",
                placeholder="e.g. Entry level, Fresher, 2+ years",
                disabled=st.session_state.is_analyzing,
            )
            st.text_input(
                "Application Website or URL",
                key="opt_application_url",
                disabled=st.session_state.is_analyzing,
            )
            st.text_input(
                "Additional Application Requirements (e.g., fees/documents asked)",
                key="opt_additional_req",
                disabled=st.session_state.is_analyzing,
            )

        st.text_area(
            "Company Profile or Description",
            key="opt_company_profile",
            height=85,
            disabled=st.session_state.is_analyzing,
        )
        st.text_area(
            "Job Requirements / Qualifications",
            key="opt_requirements",
            height=85,
            disabled=st.session_state.is_analyzing,
        )

    btn_col1, btn_col2, _ = st.columns([2, 1, 5])
    with btn_col1:
        st.button(
            "🔍 Analyze Recruitment Risk",
            type="primary",
            use_container_width=True,
            on_click=start_analysis_request,
            disabled=st.session_state.is_analyzing,
        )
    with btn_col2:
        st.button(
            "🔄 Clear / Reset",
            use_container_width=True,
            on_click=reset_form,
            disabled=st.session_state.is_analyzing,
        )

    if st.session_state.validation_error:
        st.warning(st.session_state.validation_error)

    if st.session_state.pending_analysis:
        submitted_text = st.session_state.recruitment_text
        context_val = st.session_state.context_type
        metadata_val = build_optional_metadata()

        with st.spinner(
            "Analyzing with HireShield AI... Please wait — GPU inference may take 30 seconds to several minutes."
        ):
            try:
                result = analyze_recruitment(
                    recruitment_text=submitted_text,
                    context_type=context_val,
                    additional_metadata=metadata_val,
                )
                st.session_state.analysis_result = result
                st.session_state.last_submitted_text = submitted_text
                st.session_state.last_submitted_context = context_val
            finally:
                st.session_state.is_analyzing = False
                st.session_state.pending_analysis = False

        st.rerun()

    if st.session_state.analysis_result is not None:
        render_results(
            st.session_state.analysis_result,
            st.session_state.last_submitted_text,
            st.session_state.last_submitted_context,
        )


init_session_state()

with st.sidebar:
    st.markdown(
        f"""
        <div style="text-align: center; padding: 0.4rem 0 0.25rem 0;">
            <div style="display: flex; justify-content: center;">{SHIELD_SVG_SIDEBAR}</div>
            <div class="hs-sidebar-title">HireShield AI</div>
            <div style="font-size: 0.88rem; color: #0D9488; font-weight: 600;">
                Analyze Before You Apply
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.divider()
    st.caption("NAVIGATION")
    for page in PAGES:
        is_active = st.session_state.current_page == page
        st.button(
            page,
            key=f"nav_{page}",
            type="primary" if is_active else "secondary",
            use_container_width=True,
            on_click=set_page,
            args=(page,),
            disabled=st.session_state.is_analyzing,
        )

    st.divider()
    with st.container(border=True):
        st.markdown(f"**{TEAM_NAME}**")
        st.caption(EVENT_NAME)
        st.caption(PROBLEM_LABEL)
        member_names = ", ".join(m["name"] for m in TEAM_MEMBERS)
        st.caption(f"Members: {member_names}")

st.markdown(
    f"""
    <div class="hs-banner">
        <div class="hs-logo-wrap">{SHIELD_SVG_LARGE}</div>
        <div>
            <div class="hs-badge">PS01 • AI FOR TRUST &amp; SECURITY</div>
            <h1>HireShield AI</h1>
            <p><strong>Analyze Before You Apply</strong> — Intelligent Detection of Fraudulent Job &amp; Internship Opportunities</p>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

if st.session_state.current_page == PAGE_HOME:
    render_home_page(go_to_analyzer)
elif st.session_state.current_page == PAGE_ANALYZER:
    render_analyzer_page()
elif st.session_state.current_page == PAGE_EXAMPLES:
    render_examples_page(load_example_into_analyzer)
elif st.session_state.current_page == PAGE_GUIDE:
    render_safety_guide_page()
elif st.session_state.current_page == PAGE_ABOUT:
    render_about_page()

st.markdown(
    f'<div class="hs-footer">HireShield AI • {TEAM_NAME} ({EVENT_NAME}) • Preliminary AI-assisted recruitment risk assessment</div>',
    unsafe_allow_html=True,
)