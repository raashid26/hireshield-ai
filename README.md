\# HireShield AI — Analyze Before You Apply



\*\*AI BuildFest 2026 (Frontend Arena × Adaption Labs)\*\*  

\*\*Track 01 – AI for Trust \& Security | PS01: Intelligent Detection of Fraudulent Job \& Internship Opportunities\*\*  

\*\*Team Tech G:\*\* Vidurvarshan (AI/ML Lead \& Technical Coordinator), Abhinav (Data Science \& Research Lead), Raashid (Application Development \& Frontend Integration Lead)



\---



\## Overview



HireShield AI is a Streamlit web application that helps students, job seekers, and internship applicants evaluate suspicious recruitment messages, job postings, emails, and offer letters \*before\* applying, paying fees, or sharing sensitive personal data.



\## Key Features



\- \*\*Recruitment Analyzer:\*\* Accepts job/internship text (up to 32,000 characters) with context type selection and optional contextual metadata.

\- \*\*Five-Level Risk Framework:\*\* Supports `LOW`, `MEDIUM`, `HIGH`, `CRITICAL`, and `INSUFFICIENT\_INFORMATION` (plus `UNKNOWN` reserved for technical errors only).

\- \*\*Explainable Output:\*\* Displays assessment summary, detected red flags, supporting evidence (distinguishing exact excerpts from model interpretations), and recommended safety actions.

\- \*\*Fictional Example Scenarios:\*\* Pre-built fictional cases that run live through the AI backend.

\- \*\*Recruitment Safety Guide:\*\* Practical fraud-awareness guide, research context, dataset limitations, and verified reporting links.

\- \*\*Optional Report Export:\*\* Downloadable `.TXT` and `.JSON` assessment reports.



\## Architecture



1\. \*\*Frontend (`app.py`, `sections.py`, `utils.py`):\*\* Streamlit UI, input validation, session state persistence, and accessible risk visualization.

2\. \*\*Backend Service (`ai\_service.py`, `config.py`):\*\* Authenticated `gradio\_client` calling `/analyze\_recruitment\_fraud`, strict JSON schema validation, and graceful error handling.

3\. \*\*Model \& Inference Host:\*\* `Qwen/Qwen3.5-4B` fine-tuned via Adaption AutoScientist (LoRA SFT), stored privately on Hugging Face, and served for pilot testing via Gradio on Google Colab (T4 GPU, 4-bit NF4).



\## Local Setup (Windows)



```bash

git clone <your-repo-url>

cd hireshield-ai

python -m venv venv

venv\\Scripts\\activate

pip install -r requirements.txt

