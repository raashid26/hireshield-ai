"""Windows CUDA preflight, pilot inference smoke test, and loopback server."""

import argparse
from getpass import getpass
import json
import os
from time import perf_counter

os.environ["HIRESHIELD_LOCAL"] = "1"
os.environ["HIRESHIELD_DEFER_LOAD"] = "true"

import torch
from huggingface_hub import get_token, snapshot_download
from peft import PeftConfig
from transformers import AutoConfig, AutoTokenizer

import app


def memory():
    free, total = torch.cuda.mem_get_info()
    values = (free, total, torch.cuda.memory_allocated(), torch.cuda.memory_reserved(),
              torch.cuda.max_memory_allocated(), torch.cuda.max_memory_reserved())
    print(dict(zip(("free", "total", "allocated", "reserved", "peak_allocated", "peak_reserved"),
                   (round(value / 2**20) for value in values))), "MiB", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("preflight", "prompt-budget", "download", "smoke", "serve"))
    args = parser.parse_args()
    available = torch.cuda.is_available()
    print(f"PyTorch {torch.__version__}; CUDA runtime {torch.version.cuda}; available={available}")
    if not available:
        raise SystemExit("CUDA is required for the local NF4 profile.")
    print(torch.cuda.get_device_name())
    memory()
    if args.mode in {"preflight", "download"}:
        from bitsandbytes.functional import quantize_4bit, dequantize_4bit

        packed, state = quantize_4bit(torch.ones(128, device="cuda", dtype=torch.float16), quant_type="nf4", compress_statistics=True)
        torch.testing.assert_close(dequantize_4bit(packed, state), torch.ones(128, device="cuda", dtype=torch.float16))
        print("CUDA NF4 round trip passed.")
        if args.mode == "preflight":
            return

    auth = None
    if args.mode == "serve":
        username = input("Gradio username: ").strip()
        password = getpass("Gradio password (at least 16 characters): ")
        if not username or len(password) < 16:
            raise SystemExit("A username and a strong password are required.")
        auth = username, password

    token = get_token()
    if not token:
        raise SystemExit("Authenticate with `hf auth login` using a read-access token.")
    if args.mode == "prompt-budget":
        from hireshield_schema import build_messages

        tokenizer = AutoTokenizer.from_pretrained(app.ADAPTER_REPO_ID, token=token)
        for metadata in ("", "Sender: recruiting@university.example"):
            prompt = tokenizer.apply_chat_template(
                build_messages("", additional_metadata=metadata), tokenize=False,
                add_generation_prompt=True, enable_thinking=False,
            )
            overhead = len(tokenizer(prompt)["input_ids"])
            print(f"Metadata present={bool(metadata)}: overhead={overhead}, approximate content budget={1024 - overhead} tokens")
        return
    adapter = PeftConfig.from_pretrained(app.ADAPTER_REPO_ID, token=token)
    config = AutoConfig.from_pretrained(app.BASE_MODEL_ID, token=token)
    if adapter.base_model_name_or_path != app.BASE_MODEL_ID or "Qwen3_5ForConditionalGeneration" not in config.architectures:
        raise SystemExit("The checkpoint configuration does not match the verified loader.")
    if args.mode == "download":
        for repo in (app.BASE_MODEL_ID, app.ADAPTER_REPO_ID):
            snapshot_download(repo, token=token, max_workers=2, allow_patterns=["*.json", "*.safetensors", "*.jinja", "*.txt", "*.model"])
            print(f"Checkpoint cached for {repo}", flush=True)
        return
    torch.cuda.reset_peak_memory_stats()
    start = perf_counter()
    try:
        tokenizer, model = app.load_model_and_tokenizer(hf_token=token, load_in_4bit=True, dtype_name="float16")
    except torch.cuda.OutOfMemoryError:
        memory()
        raise SystemExit("CUDA ran out of memory loading the pilot NF4 checkpoint.") from None
    names = [name for name, _ in model.named_parameters() if "language_model.layers" in name]
    counts = [sum(f".lora_{side}." in name for name in names) for side in ("A", "B")]
    if not model.active_adapters or counts != [128, 128]:
        raise SystemExit(f"Pilot adapter validation failed. LoRA A/B counts: {counts}")
    print(f"Loaded in {perf_counter() - start:.2f}s with active adapters {model.active_adapters}, LoRA A/B counts {counts}")
    memory()
    analyze = app.make_analyzer(tokenizer, model, local_limits=True)
    if args.mode == "serve":
        app.build_demo(analyze).queue(default_concurrency_limit=1).launch(
            server_name="127.0.0.1", share=False, auth=auth, mcp_server=False,
        )
        return

    for sample in (
        "A recruiter guarantees a remote internship but requires a refundable INR 1,999 UPI payment before issuing the offer letter.",
        "A university career portal lists a software engineering internship with a documented interview process, official application channel and no recruitment fees.",
        "Hiring Software Engineer.",
    ):
        torch.cuda.reset_peak_memory_stats()
        start = perf_counter()
        result = analyze(sample, max_new_tokens=256, temperature=0)
        print(json.dumps(result), flush=True)
        print(f"Inference took {perf_counter() - start:.2f}s", flush=True)
        memory()
        if result["error"] and result["error"]["code"] == "CUDA_OUT_OF_MEMORY":
            raise SystemExit("Stopping the smoke test after CUDA ran out of memory.")


if __name__ == "__main__":
    main()
