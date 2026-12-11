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
- **AI Model & Inference:** `Qwen/Qwen3.5-4B` fine-tuned via Adaption AutoScientist (LoRA SFT), stored privately on Hugging Face, and hosted for pilot testing on Google Colab (Tesla T4 GPU, 4-bit NF4) via Gradio.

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