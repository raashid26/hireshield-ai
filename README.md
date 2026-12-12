# 🛡️ HireShield AI — Analyze Before You Apply

**AI BuildFest 2026 — Frontend Arena × Adaption Labs**  
**Track 01:** AI for Trust & Security | **PS01:** Intelligent Detection of Fraudulent Job & Internship Opportunities

| Team Member | Role |
| :--- | :--- |
| **Vidurvarshan S A** | AI/ML Lead & Technical Coordinator |
| **Abinav Hari Raja S** | Data Science & Research Lead |
| **Raashid J** | Application Development & Frontend Integration Lead |

---

## Overview

**HireShield AI** is a Streamlit web application that helps students, job seekers, and internship applicants evaluate suspicious recruitment messages, job descriptions, emails, and offer letters *before* applying, paying fees, or sharing sensitive personal data.

## Key Features

- **Recruitment Analyzer:** Accepts job/internship content (up to 32,000 characters), recruitment context selection, and optional contextual metadata.
- **Five-Level Risk Framework:** Supports `LOW`, `MEDIUM`, `HIGH`, `CRITICAL`, and `INSUFFICIENT_INFORMATION` (with `UNKNOWN` reserved strictly for technical failures).
- **Explainable Results:** Displays assessment summaries, detected red flags, supporting evidence (distinguishing input excerpts from model interpretations), and recommended safety actions.
- **Fictional Demo Scenarios:** Five clearly labeled fictional scenarios that run live through the backend model.
- **Recruitment Safety Guide:** Covers common scam tactics, exploratory research context, dataset limitations, and verified fraud reporting portals.
- **Report Export:** Optional `.TXT` and `.JSON` downloadable assessment reports (never stored or published automatically).

## Architecture

- **Frontend (`app.py`, `sections.py`, `utils.py`):** Streamlit interface, input validation, session-state persistence, duplicate-submit prevention, and accessible risk rendering.
- **Backend Service (`ai_service.py`, `config.py`):** Authenticated `gradio_client` calling `/analyze_recruitment_fraud`, strict JSON/dict schema validation, and safe error handling.
- **AI Model & Inference:** Final `Qwen/Qwen3.5-4B` model fine-tuned via Adaption AutoScientist (LoRA SFT), stored privately on Hugging Face, and **temporarily hosted on Kaggle** via an authenticated Gradio API (`/analyze_recruitment_fraud`).

## Project Structure

```text
hireshield-ai/
├── app.py
├── ai_service.py
├── config.py
├── sections.py
├── utils.py
├── requirements.txt
├── README.md
├── .env.example
├── .gitignore
├── .streamlit/
│   └── config.toml
└── tests/
    ├── test_ai_service.py
    ├── test_response_validation.py
    └── test_ui_app.py

```

## Local Setup (Windows / macOS / Linux)

1. **Clone the repository and enter the folder:**
   ```bash
   git clone https://github.com/raashid26/hireshield-ai.git
   cd hireshield-ai
   ```
2. **Create and activate a virtual environment:**
   * Windows:
     ```bash
     python -m venv venv
     venv\Scripts\activate
     ```
   * macOS / Linux:
     ```bash
     python3 -m venv venv
     source venv/bin/activate
     ```
3. **Install pinned dependencies:**
   ```bash
   pip install -r requirements.txt
   ```
4. **Configure local secrets (`.env`):**
   Copy `.env.example` to `.env` (`copy .env.example .env` on Windows) and fill in the active backend details provided by the team coordinator:
   ```env
   HIRESHIELD_BACKEND_URL=
   HIRESHIELD_BACKEND_USERNAME=
   HIRESHIELD_BACKEND_PASSWORD=
   HIRESHIELD_MAX_NEW_TOKENS=768
   HIRESHIELD_TEMPERATURE=0.2
   ```
5. **Run automated tests:**
   ```bash
   pytest -v
   ```
6. **Launch the application:**
   ```bash
   streamlit run app.py
   ```

## Deployment Notes (Streamlit Community Cloud)

- Never commit `.env` or `.streamlit/secrets.toml` to GitHub.
- Configure `HIRESHIELD_BACKEND_URL`, `HIRESHIELD_BACKEND_USERNAME`, `HIRESHIELD_BACKEND_PASSWORD`, `HIRESHIELD_MAX_NEW_TOKENS`, and `HIRESHIELD_TEMPERATURE` in **App Settings → Secrets**.
- **Temporary Backend Notice:** The AI inference backend (`Qwen/Qwen3.5-4B` trained via Adaption AutoScientist) is temporarily hosted on **Kaggle** via an authenticated Gradio API. Confirm an active backend URL and credentials in Streamlit Secrets before live demos.

## Disclaimer

HireShield AI provides preliminary AI-assisted recruitment risk assessments. It does not confirm fraud or guarantee employer legitimacy. Always verify recruitment opportunities independently before sharing personal information, making payments, or accepting offers.