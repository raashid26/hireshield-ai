from typing import Any, Callable, Dict
import streamlit as st

from config import EVENT_NAME, MANDATORY_DISCLAIMER, TEAM_MEMBERS, TEAM_NAME
from utils import EXAMPLE_SCENARIOS, RISK_DISPLAY_CONFIG


def render_home_page(on_start_analysis: Callable[[], None]) -> None:
    col_left, col_right = st.columns([3, 2], gap="large")

    with col_left:
        st.subheader("Protect Yourself Before You Apply")
        st.write(
            "Online job boards, emails, and messaging apps make it easy for scammers to target "
            "students and job seekers with fake job offers, bogus internships, registration-fee traps, "
            "and identity theft schemes."
        )
        st.write(
            "**HireShield AI** evaluates recruitment messages using our fine-tuned AI model and "
            "presents clear red flags, supporting evidence, and practical safety steps."
        )
        btn_col, _ = st.columns([2, 2])
        with btn_col:
            st.button(
                "🔍 Start Analysis",
                type="primary",
                use_container_width=True,
                on_click=on_start_analysis,
            )

    with col_right:
        with st.container(border=True):
            st.markdown("#### What You Can Analyze")
            st.markdown(
                "- 📄 **Job & Internship Postings**\n"
                "- ✉️ **Recruiter Emails & DMs**\n"
                "- 📑 **Offer & Onboarding Letters**\n"
                "- 💬 **WhatsApp / Telegram Messages**\n"
                "- 🌐 **Company & Domain Details**"
            )

    st.divider()
    st.markdown("### How HireShield AI Works")
    c1, c2, c3, c4 = st.columns(4)
    steps = [
        ("01", "📋 Submit Content", "Paste a job posting, message, or offer letter and add optional context."),
        ("02", "🧠 AI Risk Check", "Our fine-tuned model inspects suspicious patterns and recruitment context."),
        ("03", "🔎 Review Evidence", "See the risk tier, detected red flags, and exact supporting evidence."),
        ("04", "✅ Act Safely", "Follow recommended verification actions before applying or paying."),
    ]
    for col, (num, title, desc) in zip((c1, c2, c3, c4), steps):
        with col:
            with st.container(border=True):
                st.caption(f"STEP {num}")
                st.markdown(f"**{title}**")
                st.write(desc)

    st.divider()
    st.markdown("### Five-Level Risk Assessment Framework")
    r_cols = st.columns(5)
    for col, level_key in zip(
        r_cols,
        ("LOW", "MEDIUM", "HIGH", "CRITICAL", "INSUFFICIENT_INFORMATION"),
    ):
        cfg = RISK_DISPLAY_CONFIG[level_key]
        with col:
            with st.container(border=True):
                st.markdown(f"**{cfg['icon']} {cfg['label']}**")
                st.caption(cfg["meaning"])

    st.divider()
    st.info(f"**Preliminary Assessment Disclaimer:** {MANDATORY_DISCLAIMER}")


def render_examples_page(on_load_example: Callable[[Dict[str, Any]], None]) -> None:
    st.subheader("🧪 Fictional Demonstration Scenarios")
    st.write(
        "These scenarios are **fictional examples** created for demonstration and testing. "
        "Click **Load into Analyzer** on any scenario to send it to the live AI model—predictions "
        "are generated dynamically and never hardcoded."
    )

    for scenario in EXAMPLE_SCENARIOS:
        with st.container(border=True):
            st.markdown(f"#### {scenario['title']}")
            st.write(scenario["description"])
            st.caption(f"Context Type: {scenario['context_type']}")
            with st.expander("Preview Scenario Text"):
                st.text(scenario["recruitment_text"])
            st.button(
                "🔍 Load into Analyzer",
                key=f"load_{scenario['id']}",
                type="primary",
                on_click=on_load_example,
                args=(scenario,),
            )


def render_safety_guide_page() -> None:
    st.subheader("📘 Recruitment Safety Guide")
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

    col_left, col_right = st.columns(2)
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
    st.subheader("🛡️ About HireShield AI")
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
    cols = st.columns(max(1, len(TEAM_MEMBERS)))
    for col, member in zip(cols, TEAM_MEMBERS):
        with col:
            with st.container(border=True):
                st.markdown(f"**{member['name']}**")
                st.caption(member["role"])
                st.write(member["summary"])

    st.divider()
    st.markdown("### ⚙️ High-Level Technical Architecture")
    st.markdown(
        "- **Adaption AutoScientist:** Used to fine-tune the `Qwen/Qwen3.5-4B` base model via Supervised Fine-Tuning (LoRA).\n"
        "- **Hugging Face:** Stores the trained private LoRA adapter weights securely.\n"
        "- **Google Colab (Tesla T4 GPU):** Hosts pilot model inference using 4-bit NF4 quantization.\n"
        "- **Gradio (`gradio_client`):** Provides authenticated API communication via the `/analyze_recruitment_fraud` endpoint.\n"
        "- **Streamlit:** Delivers the responsive frontend, structured risk display, safety guide, and optional report export."
    )

    st.info(
        "**Evaluation Status:** HireShield AI currently runs on our pilot fine-tuned model. "
        "Final model evaluation metrics will be published once verified by our ML and Data Science leads."
    )