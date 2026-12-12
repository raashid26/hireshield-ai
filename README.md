# 🛡️ HireShield AI — Analyze Before You Apply

**AI BuildFest 2026 — Frontend Arena × Adaption Labs**  
**Track 01:** AI for Trust & Security | **PS01:** Intelligent Detection of Fraudulent Job & Internship Opportunities

| Team Member | Role |
| :--- | :--- |
| **Vidurvarshan S A** | Model training, inference backend, and technical coordination |
| **Abinav Hari Raja S** | Dataset research, curation, and independent evaluation |
| **Raashid J** | Streamlit application, frontend testing, and backend integration |

---

## Overview

**HireShield AI** is a Streamlit web application that helps students, job seekers, and internship applicants evaluate suspicious recruitment messages, job descriptions, emails, and offer letters *before* applying, paying fees, or sharing sensitive personal data.

- **Deployed Streamlit Application:** https://hireshield-ai-jldk5rvfeuykczwi4ja65a.streamlit.app/
- **Demo Video (Google Drive):** https://drive.google.com/file/d/1XMuRdNfkvMzwJi55m3hoQNdDxblNAvPJ/view?usp=drive_link
- **Adaption Training Evidence:** https://drive.google.com/drive/folders/1-r2O9UO3ihE4tBLMfycpz5TlI5nD1Nxw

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
- **Inference server (`backend/`):** Separate model loader, Gradio server, response schema, tests, and dependency files. Keep the root Streamlit dependencies separate from backend GPU dependencies.

## Submission evidence

- [Dataset card and provenance](docs/dataset-card.md)
- [Final evaluation and methodology](docs/evaluation-report.md) and [confusion matrix](docs/figures/challenge-set-confusion-matrix.png)
- The live Streamlit demo URL, demonstration video URL, and training evidence folder share link are pending confirmation.

On the frozen 60-record challenge set, the final adapter achieved 55/59 exact matches among valid responses (93.22%), or 55/60 (91.67%) when the schema failure counts as incorrect. Five-class macro F1 was 0.9302. At the HIGH-or-CRITICAL threshold, F1 was 0.9796 across 49 of 50 eligible records. One completion omitted a required field and three CRITICAL examples were rated HIGH. The challenge set is small; the reserved historical EMSCAD benchmark was not run. These are prior evaluation results.

## Start and connect the backend

Use a separate GPU Python environment and work from `backend/`. For the Windows local runner, follow the CUDA dependency instructions in [backend deployment](backend/DEPLOYMENT.md), then run:

```powershell
$env:HIRESHIELD_ADAPTER_REPO = 'vidurvarshan-07/adaption_hireshield_final_v1_raw_215d'
python local_backend.py serve
```

Provide the Hugging Face read credential through `HF_TOKEN` or an existing authenticated Hub session. The local runner prompts for Gradio credentials and listens on `127.0.0.1:7860`. Set the frontend's `HIRESHIELD_BACKEND_URL`, `HIRESHIELD_BACKEND_USERNAME`, and `HIRESHIELD_BACKEND_PASSWORD` through its local environment or secret store. The live demo requires the temporary Kaggle GPU session and authenticated Gradio endpoint to be active.

## Project Structure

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
├── backend/
│   ├── app.py
│   ├── DEPLOYMENT.md
│   ├── hireshield_schema.py
│   ├── local_backend.py
│   ├── README.md
│   ├── requirements-local.txt
│   ├── requirements.txt
│   ├── tests/
│   └── verify_space.py
├── docs/
│   ├── dataset-card.md
│   ├── evaluation-report.md
│   └── figures/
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
   pytest -v tests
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
