---
title: HireShield Fraud Detection
emoji: 🛡️
colorFrom: blue
colorTo: indigo
sdk: gradio
sdk_version: 6.33.0
app_file: app.py
python_version: "3.12"
startup_duration_timeout: 1h
models:
  - Qwen/Qwen3.5-4B
short_description: Fine-tuned Qwen3.5-4B LoRA recruitment fraud detector
---

# HireShield Recruitment Fraud Analyzer

Private Gradio inference backend for structured recruitment fraud detection. For the hackathon final model, set `HIRESHIELD_ADAPTER_REPO` before startup as shown below. The base model is `Qwen/Qwen3.5-4B`.

## Required Space Secret

Set the following Space Secret in your Hugging Face Space settings before starting:

- `HF_TOKEN`: Set through a Space Secret or injected environment variable. Use a Hugging Face read token authorized for the selected private adapter repository.

Optional Space Variables:

- `HIRESHIELD_ADAPTER_REPO`: Defaults to `vidurvarshan-07/adaption_hireshield_final_v1_raw_215d`. Set it explicitly before startup for reproducible deployment. The token must have read access to the selected repository. To use the pilot intentionally, override it with `vidurvarshan-07/adaption_hireshield_pilot_v1`.
- `HIRESHIELD_LOAD_IN_4BIT`: `"true"` to enable `bitsandbytes` 4-bit NF4 loading on 16 GB GPUs (default: `"false"`, uses native `bfloat16` merged weights).
- `HIRESHIELD_DTYPE`: `"bfloat16"` (default) or `"float16"`.

Run the backend unit tests from the extracted archive with `python -B -m unittest discover -s tests`. These tests exercise the schema and parser without loading model weights.

## Named API Endpoint (`gradio_client`)

- Endpoint: `/analyze_recruitment_fraud`
- Returns a single structured JSON object containing:
  - `status`: `"ok"` or `"error"`
  - `risk_level`: `"LOW" | "MEDIUM" | "HIGH" | "CRITICAL" | "INSUFFICIENT_INFORMATION" | "UNKNOWN"` (`"UNKNOWN"` is reserved exclusively for technical errors)
  - `assessment_summary`: concise summary string
  - `red_flags`: list of detected fraud indicators
  - `supporting_evidence`: list of supporting quotes/cues
  - `recommended_actions`: list of recommended next steps
  - `error`: `null` on success, or `{code, message, raw_output}` on failure
  - `metadata`: model, adapter, context type, and parser mode
