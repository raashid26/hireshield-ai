"""HireShield Recruitment Fraud Detection Gradio Space (ZeroGPU / CUDA / Colab compatible)."""

from __future__ import annotations

import importlib.util
import os
import traceback
from time import monotonic
from typing import Any, Callable

if os.name != "nt":
    os.environ.setdefault("PYTORCH_CUDA_ALLOC_CONF", "expandable_segments:True")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")

if os.environ.get("HIRESHIELD_LOCAL") != "1":
    import spaces  # Must precede torch, transformers, and peft imports for ZeroGPU
import gradio as gr
import torch
from peft import PeftModel
from transformers import (
    AutoModelForImageTextToText,
    AutoTokenizer,
    BitsAndBytesConfig,
)

from hireshield_schema import (
    build_error_response,
    build_messages,
    format_report_markdown,
    parse_model_output,
    validate_recruitment_input,
)

BASE_MODEL_ID = os.environ.get("HIRESHIELD_BASE_MODEL", "Qwen/Qwen3.5-4B")
ADAPTER_REPO_ID = os.environ.get(
    "HIRESHIELD_ADAPTER_REPO", "vidurvarshan-07/adaption_hireshield_final_v1_raw_215d"
)
HF_TOKEN = os.environ.get("HF_TOKEN") or os.environ.get("HUGGING_FACE_HUB_TOKEN")
LOAD_IN_4BIT = os.environ.get("HIRESHIELD_LOAD_IN_4BIT", "false").lower() in {"1", "true", "yes"}
DEFAULT_DTYPE_NAME = os.environ.get("HIRESHIELD_DTYPE", "bfloat16").lower()
DEFER_LOAD = os.environ.get("HIRESHIELD_DEFER_LOAD", "false").lower() in {"1", "true", "yes"}

DTYPE_MAP = {
    "bfloat16": torch.bfloat16,
    "bf16": torch.bfloat16,
    "float16": torch.float16,
    "fp16": torch.float16,
    "float32": torch.float32,
    "fp32": torch.float32,
}


def resolve_compute_dtype(dtype_name: str | None = None) -> torch.dtype:
    """Resolve compute dtype, favoring float16 on pre-Ampere GPUs (e.g. T4) when 'auto'."""
    choice = (dtype_name or DEFAULT_DTYPE_NAME).lower()
    if choice == "auto":
        if not torch.cuda.is_available():
            return torch.float32
        if os.environ.get("SPACES_ZERO_GPU") == "1":
            return torch.bfloat16
        major, _ = torch.cuda.get_device_capability(0)
        return torch.bfloat16 if major >= 8 else torch.float16
    if not torch.cuda.is_available() and choice in {"float16", "fp16"}:
        return torch.float32
    return DTYPE_MAP.get(choice, torch.bfloat16)


def load_model_and_tokenizer(
    *,
    base_model_id: str = BASE_MODEL_ID,
    adapter_repo_id: str = ADAPTER_REPO_ID,
    hf_token: str | None = HF_TOKEN,
    load_in_4bit: bool = LOAD_IN_4BIT,
    dtype_name: str = DEFAULT_DTYPE_NAME,
):
    """Load Qwen/Qwen3.5-4B (Qwen3_5ForConditionalGeneration) and attach/merge LoRA."""
    if not hf_token:
        raise RuntimeError(
            "HF_TOKEN is not set. Configure a Hugging Face Read token with access to "
            f"'{adapter_repo_id}' as a Space Secret or Colab Secret named HF_TOKEN."
        )

    compute_dtype = resolve_compute_dtype(dtype_name)
    use_cuda = torch.cuda.is_available()

    print(
        f"[hireshield] Loading tokenizer from {adapter_repo_id} "
        f"(base={base_model_id}, cuda={use_cuda}, 4bit={load_in_4bit}, dtype={compute_dtype})",
        flush=True,
    )
    tokenizer = AutoTokenizer.from_pretrained(adapter_repo_id, token=hf_token)

    if load_in_4bit and use_cuda:
        bnb_config = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_quant_type="nf4",
            bnb_4bit_use_double_quant=True,
            bnb_4bit_compute_dtype=compute_dtype,
        )
        base_model = AutoModelForImageTextToText.from_pretrained(
            base_model_id,
            quantization_config=bnb_config,
            device_map="cuda",
            dtype=compute_dtype,
            attn_implementation="sdpa",
            low_cpu_mem_usage=True,
            token=hf_token,
        )
        loaded_model = PeftModel.from_pretrained(
            base_model,
            adapter_repo_id,
            is_trainable=False,
            token=hf_token,
        )
        loaded_model.eval()
        print("[hireshield] Loaded 4-bit quantized base + LoRA adapter.", flush=True)
        return tokenizer, loaded_model

    # Load onto CPU first so ZeroGPU's .to("cuda") hijack intercepts weights cleanly.
    base_model = AutoModelForImageTextToText.from_pretrained(
        base_model_id,
        dtype=compute_dtype,
        attn_implementation="sdpa",
        low_cpu_mem_usage=True,
        token=hf_token,
    )
    peft_model = PeftModel.from_pretrained(
        base_model,
        adapter_repo_id,
        is_trainable=False,
        token=hf_token,
    )
    merged_model = peft_model.merge_and_unload()
    merged_model.eval()
    if use_cuda:
        merged_model = merged_model.to("cuda")
    print("[hireshield] Merged LoRA adapter into base model and prepared device placement.", flush=True)
    return tokenizer, merged_model


def _estimate_gpu_duration(
    recruitment_text: str,
    context_type: str = "Job Posting / Recruiter Message",
    additional_metadata: str = "",
    max_new_tokens: int = 768,
    temperature: float = 0.2,
) -> int:
    """Estimate ZeroGPU reservation seconds tightly to avoid unnecessary quota blocking."""
    tokens = max(128, min(2048, int(max_new_tokens or 768)))
    return min(120, max(30, 20 + tokens // 20))


def make_analyzer(
    tok: Any,
    mdl: Any,
    *,
    base_model_id: str = BASE_MODEL_ID,
    adapter_repo_id: str = ADAPTER_REPO_ID,
    local_limits: bool = False,
) -> Callable[..., dict[str, Any]]:
    """Build the inference handler bound to a loaded tokenizer and model."""

    def _analyze(
        recruitment_text: str,
        context_type: str = "Job Posting / Recruiter Message",
        additional_metadata: str = "",
        max_new_tokens: int = 768,
        temperature: float = 0.2,
    ) -> dict[str, Any]:
        """Analyze recruitment text for fraud indicators and return structured JSON.

        Args:
            recruitment_text: Job posting, recruiter message, email, or offer letter text.
            context_type: Category of recruitment communication being analyzed.
            additional_metadata: Optional extra context (sender domain, URLs, salary claims).
            max_new_tokens: Maximum tokens to generate (128 to 2048).
            temperature: Sampling temperature (0.0 uses greedy decoding).

        Returns:
            Structured JSON dictionary with status, risk_level, assessment_summary,
            red_flags, supporting_evidence, recommended_actions, error, and metadata.
        """
        validated_input = validate_recruitment_input(
            recruitment_text,
            context_type,
            base_model=base_model_id,
            adapter_repo=adapter_repo_id,
        )
        if isinstance(validated_input, dict):
            return validated_input
        text_clean, ctx_clean = validated_input

        tokens_limit = max(128, min(2048, int(max_new_tokens or 768)))
        temp_val = max(0.0, min(1.5, float(temperature if temperature is not None else 0.2)))

        try:
            messages = build_messages(
                recruitment_text=text_clean,
                context_type=ctx_clean,
                additional_metadata=additional_metadata or "",
            )
            prompt_text = tok.apply_chat_template(
                messages,
                tokenize=False,
                add_generation_prompt=True,
                enable_thinking=False,
            )
            inputs = tok([prompt_text], return_tensors="pt")
            prompt_tokens = inputs["input_ids"].shape[1]
            if local_limits and prompt_tokens > 1024:
                return build_error_response(
                    code="INPUT_TOO_LONG",
                    message=f"The formatted request uses {prompt_tokens} tokens. The local limit is 1024, including instructions and metadata. Shorten the recruitment text or metadata and retry.",
                    base_model=base_model_id, adapter_repo=adapter_repo_id, context_type=ctx_clean,
                )
            target_device = mdl.device if hasattr(mdl, "device") else torch.device(
                "cuda" if torch.cuda.is_available() else "cpu"
            )
            inputs = {k: v.to(target_device) for k, v in inputs.items()}

            pad_id = tok.pad_token_id if tok.pad_token_id is not None else tok.eos_token_id
            gen_kwargs: dict[str, Any] = {
                **inputs,
                "max_new_tokens": tokens_limit,
                "pad_token_id": pad_id,
            }
            if local_limits:
                gen_kwargs["max_time"] = 240.0
            if temp_val <= 0.0:
                gen_kwargs["do_sample"] = False
            else:
                gen_kwargs.update(
                    {
                        "do_sample": True,
                        "temperature": temp_val,
                        "top_p": 0.9,
                        "top_k": 20,
                    }
                )

            generation_started = monotonic()
            with torch.inference_mode():
                generated_ids = mdl.generate(**gen_kwargs)
            if local_limits and monotonic() - generation_started >= gen_kwargs["max_time"]:
                return build_error_response(
                    code="INFERENCE_TIMEOUT", message="Local generation reached its time limit.",
                    base_model=base_model_id, adapter_repo=adapter_repo_id, context_type=ctx_clean,
                )

            prompt_len = inputs["input_ids"].shape[1]
            output_ids = generated_ids[0][prompt_len:]
            raw_output = tok.decode(output_ids, skip_special_tokens=True).strip()

            result = parse_model_output(
                raw_output,
                base_model=base_model_id,
                adapter_repo=adapter_repo_id,
                context_type=ctx_clean,
            )
            if local_limits and result["status"] == "error":
                result["error"]["raw_output"] = None
                result["error"]["message"] = (
                    f"Model reached the {tokens_limit}-token generation limit without a complete assessment."
                    if len(output_ids) >= tokens_limit else "Model returned an invalid or incomplete assessment."
                )
            return result
        except Exception as exc:
            if not local_limits:
                traceback.print_exc()
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
            return build_error_response(
                code="CUDA_OUT_OF_MEMORY" if local_limits and isinstance(exc, torch.cuda.OutOfMemoryError) else "INFERENCE_ERROR",
                message=f"Inference failed: {type(exc).__name__}" if local_limits else f"Inference failed: {type(exc).__name__}: {exc}",
                base_model=base_model_id,
                adapter_repo=adapter_repo_id,
                context_type=ctx_clean,
            )

    return _analyze


CSS = """
#col-container { max-width: 1100px; margin: 0 auto; }
.dark .gradio-container { color: var(--body-text-color); }
"""

EXAMPLES = [
    [
        "Congratulations! You have been selected for a Remote Data Entry Specialist role at Apex Global Logistics ($48/hr, no experience required). Because our HR portal is upgrading, please message Hiring Manager David Miller on Telegram (@david_apex_hr) within 2 hours and confirm your home address so we can mail you a $2,850 check to purchase your required MacBook Pro and software from our certified vendor.",
        "Offer Letter / Onboarding",
        "Sender: apex-careers-team@gmail.com",
    ],
    [
        "Hi Alex, thank you for applying to Senior Backend Engineer (Req #4821) via our careers portal. Our engineering manager would like to schedule a 45-minute technical screen on Tuesday or Wednesday via Google Meet. Please reply with your availability or select a slot using the Greenhouse scheduling link in your applicant portal.",
        "Email / Direct Message",
        "Sender: recruiting@acme-robotics.com",
    ],
]


def build_demo(analyze_fn: Callable[..., dict[str, Any]]) -> gr.Blocks:
    """Build the Gradio Blocks UI exposing /analyze_recruitment_fraud."""
    with gr.Blocks(title="HireShield Recruitment Fraud Analyzer") as blocks_demo:
        with gr.Column(elem_id="col-container"):
            gr.Markdown(
                "# 🛡️ HireShield Recruitment Fraud Analyzer\n"
                "Analyze job postings, recruiter outreach, and offer letters using our fine-tuned "
                f"`{BASE_MODEL_ID}` LoRA model (`{ADAPTER_REPO_ID}`).\n\n"
                "**API Endpoint:** `/analyze_recruitment_fraud` (via `gradio_client`)"
            )

            with gr.Row():
                with gr.Column(scale=3):
                    recruitment_text = gr.Textbox(
                        label="Recruitment Text",
                        placeholder="Paste the job posting, recruiter email/DM, interview invite, or offer letter...",
                        lines=10,
                    )
                    context_type = gr.Dropdown(
                        label="Context Type",
                        choices=[
                            "Job Posting / Recruiter Message",
                            "Email / Direct Message",
                            "Offer Letter / Onboarding",
                            "Company / Domain Details",
                            "Other",
                        ],
                        value="Job Posting / Recruiter Message",
                    )
                    additional_metadata = gr.Textbox(
                        label="Additional Metadata (Optional)",
                        placeholder="Sender email/domain, recruiter handle, salary claim, URL...",
                        lines=2,
                    )
                    with gr.Accordion("Inference Settings", open=False):
                        max_new_tokens = gr.Slider(
                            label="Max New Tokens",
                            minimum=128,
                            maximum=2048,
                            step=64,
                            value=768,
                        )
                        temperature = gr.Slider(
                            label="Temperature (0 = greedy)",
                            minimum=0.0,
                            maximum=1.0,
                            step=0.05,
                            value=0.2,
                        )
                    analyze_btn = gr.Button("Analyze Recruitment Fraud", variant="primary")

                with gr.Column(scale=3):
                    report_markdown = gr.Markdown(
                        value="_Submit recruitment text to view the fraud risk assessment._"
                    )
                    json_output = gr.JSON(label="Structured JSON Response")

            gr.Examples(
                examples=EXAMPLES,
                inputs=[recruitment_text, context_type, additional_metadata],
                cache_examples=False,
            )

        analyze_btn.click(
            fn=analyze_fn,
            inputs=[
                recruitment_text,
                context_type,
                additional_metadata,
                max_new_tokens,
                temperature,
            ],
            outputs=[json_output],
            api_name="analyze_recruitment_fraud",
            api_visibility="public",
        )

        json_output.change(
            fn=format_report_markdown,
            inputs=[json_output],
            outputs=[report_markdown],
            api_visibility="private",
        )

    return blocks_demo


if not DEFER_LOAD:
    tokenizer, model = load_model_and_tokenizer()
    _base_analyzer = make_analyzer(tokenizer, model)

    @spaces.GPU(duration=_estimate_gpu_duration)
    def analyze_recruitment_fraud(
        recruitment_text: str,
        context_type: str = "Job Posting / Recruiter Message",
        additional_metadata: str = "",
        max_new_tokens: int = 768,
        temperature: float = 0.2,
    ) -> dict[str, Any]:
        """Analyze recruitment text for fraud indicators and return structured JSON."""
        return _base_analyzer(
            recruitment_text=recruitment_text,
            context_type=context_type,
            additional_metadata=additional_metadata,
            max_new_tokens=max_new_tokens,
            temperature=temperature,
        )

    demo = build_demo(analyze_recruitment_fraud)

    if __name__ == "__main__":
        demo.launch(
            theme=gr.themes.Citrus(),
            css=CSS,
            mcp_server=bool(importlib.util.find_spec("mcp")),
        )
