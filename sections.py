from typing import Any, Callable, Dict
import streamlit as st

from config import EVENT_NAME, MANDATORY_DISCLAIMER, TEAM_MEMBERS, TEAM_NAME
from utils import EXAMPLE_SCENARIOS, RISK_DISPLAY_CONFIG


def render_home_page(on_start_analysis: Callable[[], None]) -> None:
    col_left, col_right = st.columns([3, 2], gap="large")

    with col_left:
        st.markdown("### Protect Yourself Before You Apply")
        st.write(
            "Online job portals, emails, and messaging apps make it easy for scammers to target "
            "students and job seekers with fake job offers, bogus internships, registration-fee traps, "
            "and identity theft schemes."
        )
        st.write(
            "**HireShield AI** evaluates recruitment messages using our fine-tuned AI model and "
            "highlights clear red flags, supporting evidence, and practical safety steps."
        )
        st.write("")
        btn_col, _ = st.columns([2, 2])
        with btn_col:
            st.button(
                "🔍 Start Analysis",
                type="primary",
                use_container_width=True,
                on_click=on_start_analysis,
            )

    with col_right:
        st.markdown(
            """
            <div class="hs-card">
                <div class="hs-card-title">What You Can Analyze</div>
                <ul class="hs-clean-list">
                    <li>📄 <strong>Job &amp; Internship Postings</strong></li>
                    <li>✉️ <strong>Recruiter Emails &amp; DMs</strong></li>
                    <li>📑 <strong>Offer &amp; Onboarding Letters</strong></li>
                    <li>💬 <strong>WhatsApp / Telegram Messages</strong></li>
                    <li>🌐 <strong>Company &amp; Domain Details</strong></li>
                </ul>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.divider()
    st.markdown("### How HireShield AI Works")
    c1, c2, c3, c4 = st.columns(4)
    steps = [
        ("STEP 01", "📋 Submit Content", "Paste a job posting, message, or offer letter and add optional details."),
        ("STEP 02", "🧠 AI Risk Check", "Our fine-tuned model inspects suspicious patterns and recruitment context."),
        ("STEP 03", "🔎 Review Evidence", "See the risk tier, detected red flags, and supporting evidence."),
        ("STEP 04", "✅ Act Safely", "Follow recommended verification actions before applying or paying."),
    ]
    for col, (step_tag, title, desc) in zip((c1, c2, c3, c4), steps):
        with col:
            st.markdown(
                f"""
                <div class="hs-card" style="min-height: 165px;">
                    <span class="hs-step-pill">{step_tag}</span>
                    <div class="hs-card-title" style="margin-top: 0.55rem;">{title}</div>
                    <p class="hs-card-text">{desc}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )

    st.divider()
    st.markdown("### Five-Level Risk Assessment Framework")
    r_cols = st.columns(5)
    for col, level_key in zip(
        r_cols,
        ("LOW", "MEDIUM", "HIGH", "CRITICAL", "INSUFFICIENT_INFORMATION"),
    ):
        cfg = RISK_DISPLAY_CONFIG[level_key]
        with col:
            st.markdown(
                f"""
                <div style="
                    background-color: {cfg['bg']};
                    border-top: 4px solid {cfg['border']};
                    color: {cfg['text']};
                    padding: 0.85rem 0.9rem;
                    border-radius: 0.6rem;
                    min-height: 145px;
                ">
                    <div style="font-weight: 700; font-size: 0.9rem; margin-bottom: 0.4rem;">
                        {cfg['icon']} {cfg['label']}
                    </div>
                    <div style="font-size: 0.82rem; line-height: 1.4;">
                        {cfg['meaning']}
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    st.divider()
    st.info(f"**Preliminary Assessment Disclaimer:** {MANDATORY_DISCLAIMER}")


def render_examples_page(on_load_example: Callable[[Dict[str, Any]], None]) -> None:
    st.markdown("### 🧪 Fictional Demonstration Scenarios")
    st.write(
        "These scenarios are **fictional examples** created for demonstration and testing. "
        "Click **Load into Analyzer** on any scenario to send it to the live AI model—predictions "
        "are generated dynamically and never hardcoded."
    )

    for idx in range(0, len(EXAMPLE_SCENARIOS), 2):
        cols = st.columns(2, gap="medium")
        for col, scenario in zip(cols, EXAMPLE_SCENARIOS[idx : idx + 2]):
            with col:
                with st.container(border=True):
                    st.caption(f"FICTIONAL EXAMPLE • {scenario['context_type'].upper()}")
                    st.markdown(f"#### {scenario['title']}")
                    st.write(scenario["description"])
                    with st.expander("Preview Scenario Text"):
                        st.text(scenario["recruitment_text"])
                    st.button(
                        "🔍 Load into Analyzer",
                        key=f"load_{scenario['id']}",
                        type="primary",
                        use_container_width=True,
                        on_click=on_load_example,
                        args=(scenario,),
                    )


def render_safety_guide_page() -> None:
    st.markdown("### 📘 Recruitment Safety Guide")
    st.write(
        "Use this guide alongside HireShield AI to recognize common recruitment fraud tactics "
        "and verify opportunities safely."
    )

    topics = [
        (
            "1. 💳 Upfront Recruitment Fees",
            "Legitimate employers do not ask applicants to pay registration fees, security deposits, "
            "laptop dispatch charges, or mandatory paid training before hiring.",
        ),
        (
            "2. 💰 Unrealistic Salary Promises",
            "Be cautious of high stipends or salaries offered for minimal effort, vague tasks, or "
            "zero qualifications. Legitimate specialized roles can still pay well when backed by real screening.",
        ),
        (
            "3. 🎯 Fake Placement Guarantees",
            "Claims of '100% guaranteed placement' or 'selected without an interview' are major warning "
            "signs—genuine companies evaluate skills before extending offers.",
        ),
        (
            "4. 🔐 Requests for OTPs & Banking Credentials",
            "Never share SMS OTPs, UPI PINs, internet banking passwords, or debit/credit card details "
            "for 'KYC', 'salary activation', or 'background verification'.",
        ),
        (
            "5. 🏢 Company Impersonation",
            "Scammers often copy real company names and logos while communicating from lookalike "
            "domains or free webmail accounts (e.g., Gmail/Yahoo). Check the official careers page.",
        ),
        (
            "6. ⏳ Urgency & Pressure Tactics",
            "Artificial deadlines like 'pay or send documents within 2 hours or lose your offer' are "
            "designed to stop you from verifying the offer calmly.",
        ),
        (
            "7. 💬 Suspicious Communication Channels",
            "Be careful when recruiters move quickly to WhatsApp or Telegram with no official company "
            "email or verifiable corporate profile.",
        ),
        (
            "8. 📄 Fake Offer Letters",
            "A PDF with a logo is not proof of legitimacy. Verify offer letters directly through the "
            "company's official HR email or campus placement cell.",
        ),
        (
            "9. 🪪 Identity Theft",
            "Do not send Aadhaar, PAN, passport, or driver's license scans before confirming the employer "
            "and interview process are authentic.",
        ),
        (
            "10. ✅ Independent Employer Verification",
            "Search the company independently, verify its official domain, check LinkedIn employee "
            "profiles, and consult your college placement cell or trusted peers.",
        ),
    ]

    col_left, col_right = st.columns(2, gap="medium")
    for idx, (title, body) in enumerate(topics):
        target_col = col_left if idx % 2 == 0 else col_right
        with target_col:
            with st.container(border=True):
                st.markdown(f"**{title}**")
                st.write(body)

    st.divider()
    st.markdown("### 📊 Research Context & Dataset Limitations")
    st.write(
        "During exploratory research on the EMSCAD recruitment dataset (`train.csv`), our team "
        "observed statistical patterns—such as missing company profiles appearing more often in "
        "fraudulent postings (66.3% vs. 16.0%) and high-lift phrases like `'earn / make money'`, "
        "`'data entry'`, `'no experience'`, and `'work from home'`."
    )
    st.warning(
        "**Important:** Individual indicators are **NOT proof of fraud**. In the same research dataset, "
        "**93.6% of remote postings were genuine**, and **84.4% of genuine postings did not list a "
        "salary range**. Early-stage startups and unpaid academic/NGO internships can also look informal "
        "while still being legitimate."
    )
    st.write(
        "**Known Baseline Dataset Limitations:** The baseline EMSCAD dataset is heavily skewed toward "
        "historical US postings, contains very few Indian postings or registration-fee/UPI/WhatsApp scams, "
        "and masks raw URLs/emails/phones. Our fine-tuned pilot model works to improve pattern analysis, "
        "but human verification remains essential."
    )

    st.divider()
    st.markdown("### 🚨 Official Fraud Reporting Resources")
    st.markdown(
        "- **India — National Cyber Crime Reporting Portal:** [https://www.cybercrime.gov.in](https://www.cybercrime.gov.in) "
        "(Financial Fraud Helpline: **1930**)\n"
        "- **United States — FTC Fraud Reporting:** [https://reportfraud.ftc.gov](https://reportfraud.ftc.gov)\n"
        "- **Platform Reporting:** Also report suspicious postings directly on LinkedIn, Internshala, WhatsApp, or your email provider."
    )


def render_about_page() -> None:
    st.markdown("### 🛡️ About HireShield AI")
    st.write(
        "**Problem Statement (PS01 — Track 01: AI for Trust & Security):** "
        "Intelligent Detection of Fraudulent Job & Internship Opportunities."
    )
    st.write(
        "**Objective:** Provide students, job seekers, and internship applicants with an accessible, "
        "explainable AI-assisted tool to assess suspicious recruitment opportunities before applying, "
        "paying fees, or sharing personal data."
    )

    st.divider()
    st.markdown(f"### 👥 {TEAM_NAME} — {EVENT_NAME}")
    cols = st.columns(max(1, len(TEAM_MEMBERS)), gap="medium")
    for col, member in zip(cols, TEAM_MEMBERS):
        with col:
            with st.container(border=True):
                st.markdown(f"#### {member['name']}")
                st.caption(member["role"])
                st.write(member["summary"])

    st.divider()
    st.markdown("### ⚙️ High-Level Technical Architecture")
    with st.container(border=True):
        st.markdown(
            "- **Adaption AutoScientist:** Fine-tuned our final `Qwen/Qwen3.5-4B` model using Supervised Fine-Tuning (LoRA).\n"
            "- **Hugging Face:** Stores the trained private LoRA adapter weights securely.\n"
            "- **Kaggle (Temporary Backend Host):** Currently hosts live GPU model inference for demonstration and testing.\n"
            "- **Gradio (`gradio_client`):** Provides authenticated API communication via the `/analyze_recruitment_fraud` endpoint.\n"
            "- **Streamlit:** Delivers the responsive frontend, structured risk display, safety guide, and optional report export."
        )

    st.info(
        "**Backend & Evaluation Notice:** HireShield AI runs on our final Adaption AutoScientist-trained "
        "`Qwen/Qwen3.5-4B` model, with the inference API temporarily hosted on Kaggle. "
        "Official benchmark evaluation metrics will be added once finalized by our ML and Data Science leads."
    )