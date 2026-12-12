# HireShield Inference Backend — Deployment & Architecture Guide

## Windows local pilot

### Paused checkpoint (11 December 2026)

The Windows setup is paused while Kaggle T4 inference testing runs. The isolated `.venv-local` has Python 3.14.6 and pip 26.1.2. CUDA PyTorch installation, CUDA/NF4 preflight, model downloads, local inference, and API verification are pending. The saved Hugging Face login previously passed the adapter access check.

When authorized to resume, run the following from the project directory. This uses the existing 918,170,494-byte partial file in Windows Temp. Keep that file until the resumed wheel passes verification.

```powershell
$wheel = Join-Path $env:TEMP 'torch-2.11.0+cu128-cp314-cp314-win_amd64.whl'
$url = 'https://download.pytorch.org/whl/cu128/torch-2.11.0%2Bcu128-cp314-cp314-win_amd64.whl'
$sha = 'd6c21797ff75271b4fbdd905e2d703be4ecea5ea5bbdde4d1c201e9c71bc411d'
if (!(Test-Path -LiteralPath $wheel)) { throw 'Saved partial wheel is missing.' }
for ($attempt = 1; $attempt -le 5; $attempt++) {
    if ((Get-Item -LiteralPath $wheel).Length -eq 2770971557) { break }
    curl.exe --fail --show-error --continue-at - --connect-timeout 20 --speed-limit 16384 --speed-time 90 --output $wheel $url
    if ($LASTEXITCODE -eq 0) { break }
}
if ((Get-Item -LiteralPath $wheel).Length -ne 2770971557 -or (Get-FileHash -LiteralPath $wheel -Algorithm SHA256).Hash -ne $sha) {
    throw 'Wheel is incomplete or its SHA-256 does not match.'
}
$pilotPython = '.\.venv-local\Scripts\python.exe'
& $pilotPython -m pip install --timeout 90 --retries 4 $wheel 'torchvision==0.26.0+cu128' --index-url https://download.pytorch.org/whl/cu128
if ($LASTEXITCODE -ne 0) { throw 'CUDA wheel installation failed.' }
& $pilotPython -m pip install --only-binary=:all: --timeout 90 --retries 4 -r requirements-local.txt
if ($LASTEXITCODE -ne 0) { throw 'Serving dependency installation failed.' }
& $pilotPython -m pip check
if ($LASTEXITCODE -ne 0) { throw 'Dependency check failed.' }
& $pilotPython local_backend.py preflight
if ($LASTEXITCODE -ne 0) { throw 'CUDA/NF4 preflight failed.' }
$env:HF_HUB_CACHE = Join-Path $env:LOCALAPPDATA 'HireShield\hf-hub'
& $pilotPython local_backend.py prompt-budget
& $pilotPython local_backend.py download
if ($LASTEXITCODE -ne 0) { throw 'Checkpoint download failed.' }
& $pilotPython local_backend.py smoke
```

### Fresh setup

From the project directory in PowerShell:

```powershell
python -m venv .venv-local
$pilotPython = '.\.venv-local\Scripts\python.exe'
& $pilotPython -m pip install 'torch==2.11.0+cu128' 'torchvision==0.26.0+cu128' --index-url https://download.pytorch.org/whl/cu128
& $pilotPython -m pip install --only-binary=:all: -r requirements-local.txt
& $pilotPython -m pip check
& $pilotPython local_backend.py preflight
& $pilotPython local_backend.py prompt-budget
& $pilotPython local_backend.py download
& $pilotPython local_backend.py smoke
& $pilotPython local_backend.py serve
```

The launcher uses your saved Hugging Face credentials and the configured Hub cache. Set `$env:HF_HUB_CACHE = Join-Path $env:LOCALAPPDATA 'HireShield\hf-hub'` before `prompt-budget`, `download`, `smoke`, and `serve` to keep weights outside OneDrive and retain the existing login. Rerun `download` with the same cache path to reuse cached data. Allow space for about 9.49 GB of checkpoint weights plus the Python environment. Verify cooling before sustained runs. Monitor temperature and VRAM with `nvidia-smi --query-gpu=temperature.gpu,memory.used,memory.free --format=csv -l 2` in another terminal.

The smoke test requests 256 generated tokens. The server retains the existing API signature and defaults and rejects formatted prompts over 1,024 tokens. The smoke test prints available, allocated, reserved, and peak GPU memory. Compare all three results before starting the server. Use Ctrl+C to stop it.

In a second terminal, verify the loopback endpoint using the username chosen at startup. The script prompts for the password.

```powershell
.\.venv-local\Scripts\python.exe verify_space.py --space-id http://127.0.0.1:7860 --username your-username --max-new-tokens 256
```

## 1. Adapter & Base Model Inspection Findings

Inspecting `vidurvarshan-07/adaption_hireshield_pilot_v1` revealed:

- **Base model (`adapter_config.json`)**: `Qwen/Qwen3.5-4B`
- **Model architecture (`config.json`)**: `Qwen3_5ForConditionalGeneration` (`model_type: "qwen3_5"`, hybrid 24× Gated DeltaNet `linear_attention` + 8× `full_attention` layers, saved under `transformers` `5.13.0`).
- **LoRA target modules**: `q_proj`, `k_proj`, `v_proj`, `o_proj`, `gate_proj`, `up_proj`, `down_proj` (`r=32`, `lora_alpha=64`, `lora_dropout=0`, `model.visual.*` excluded).
- **Critical loader compatibility detail**: Inspecting `adapter_model.safetensors` shows tensor names prefixed with `base_model.model.model.language_model.layers.*`. In `transformers>=5.x`, `AutoModelForCausalLM` maps `qwen3_5` to `Qwen3_5ForCausalLM` (`model.layers.*`), which does **not** match `model.language_model.layers.*`. Loading via **`AutoModelForImageTextToText`** (`Qwen3_5ForConditionalGeneration`) matches the adapter's exact layer hierarchy.

## 2. Hardware & Memory Assessment

### Can Free CPU (`cpu-basic`: 2 vCPU / 16 GB RAM) Run This Model?

**No — both for platform policy and technical reasons:**

1. **Platform gating on `vidurvarshan-07` (`isPro=false`, `canPay=false`)**:
   - Attempting `hf repos create ... --flavor cpu-basic --private` returns **`402 Payment Required`** (`hosting Gradio and Docker Spaces on free cpu-basic requires a PRO subscription`).
   - Attempting `hf repos create ... --flavor zero-a10g --private` also returned **`402 Payment Required`** (`Your account is not eligible to host ZeroGPU Spaces for free. Subscribe to PRO to host Spaces with ZeroGPU, or request a community grant` — free ZeroGPU slots require an eligible account in good standing, e.g. >30 days old / verified, or PRO).
2. **RAM & latency limits on `cpu-basic` (16 GB RAM, 2 vCPU)**:
   - `Qwen/Qwen3.5-4B` base weights are **9.34 GB** on disk (`bfloat16`), plus **169.91 MB** LoRA weights.
   - Loading weights + tokenizer + PyTorch runtime + KV cache on CPU risks exceeding 16 GB RAM (especially if any op falls back to `float32`, pushing memory ~16–18 GB and triggering OOM kills).
   - Generating a 300–700 token structured JSON response across 32 layers on 2 vCPUs runs at ~1–3 tokens/sec (~2–6 minutes per call), causing `gradio_client` / Streamlit timeouts.

### Recommended Hardware & Memory Optimizations

- **Best cost-controlled option**: **Hugging Face PRO** + **ZeroGPU (`zero-a10g`, 48 GB VRAM)** — zero hourly GPU billing, private Spaces supported, and `Qwen/Qwen3.5-4B` + merged LoRA fits natively in `bfloat16` (~8.5–9.5 GB VRAM) with fast GPU inference.
- **Dedicated GPU alternative (requires billing enabled)**:
  - `l4x1` (24 GB VRAM) or `a10g-small` (24 GB VRAM): runs native `bfloat16` merged weights effortlessly.
  - `t4-small` (16 GB VRAM): set Space Variable `HIRESHIELD_LOAD_IN_4BIT=true` (and optionally `HIRESHIELD_DTYPE=float16`) to use `bitsandbytes` NF4 quantization (~3–4 GB VRAM).
- **Built-in optimizations in `app.py`**:
  - `torch.bfloat16` native weights + `PeftModel.merge_and_unload()` at startup (eliminates runtime LoRA adapter overhead).
  - `low_cpu_mem_usage=True` and `attn_implementation="sdpa"` (PyTorch-native SDPA, avoiding Blackwell `sm_120` FA3 kernel issues).
  - `flash-linear-attention` in `requirements.txt` for fast Triton kernels on Qwen3.5's Gated DeltaNet layers.
  - `PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True` to prevent CUDA allocator fragmentation.
  - `enable_thinking=False` in `tokenizer.apply_chat_template(...)` so responses jump straight to structured JSON without burning tokens/quota on `<think>` chains.

## 3. Step-by-Step Deployment Instructions

> Replace `<SPACE_ID>` with e.g. `vidurvarshan-07/hireshield-fraud-detector`.

### Step A: Create a Read-Only Hugging Face Token for Space Secrets

Do **not** reuse a short-lived `hf auth login` OAuth token (`hf_oauth...`) inside Space Secrets because OAuth access tokens expire.

1. Go to https://huggingface.co/settings/tokens and create a **Fine-grained** (or **Read**) token with read access to `vidurvarshan-07/adaption_hireshield_pilot_v1` (and `Qwen/Qwen3.5-4B`).
2. Keep the `hf_...` token handy; never commit it into files.

### Step B: Create the Private Space (after PRO or billing is enabled)

```powershell
$hf = "$env:APPDATA\Python\Python314\Scripts\hf.exe"

# ZeroGPU (recommended once eligible / PRO):
& $hf repos create vidurvarshan-07/hireshield-fraud-detector `
  --type space --space-sdk gradio --flavor zero-a10g --private `
  --env GRADIO_SSR_MODE=false `
  --env PYTORCH_CUDA_ALLOC_CONF="expandable_segments:True"
```

### Step C: Store `HF_TOKEN` Securely in Space Secrets

For the final model, set the Space variable `HIRESHIELD_ADAPTER_REPO` to `vidurvarshan-07/adaption_hireshield_final_v1_raw_215d` before startup. Configure `HF_TOKEN` through the Space secret UI or inject it into your current process through your secret manager before using the CLI. The earlier Windows pilot instructions are historical.

```powershell
& $hf spaces secrets set vidurvarshan-07/hireshield-fraud-detector HF_TOKEN
```

*(Passing `HF_TOKEN` without `=value` reads it from your environment variable so it stays out of shell history.)*

### Step D: Upload Deployment Files to the Space

```powershell
& $hf upload vidurvarshan-07/hireshield-fraud-detector . --repo-type space `
  --exclude "**/__pycache__/**" --exclude ".venv/**" --exclude "tests/**"
```

### Step E: Monitor Build & Startup Logs

```powershell
& $hf spaces info vidurvarshan-07/hireshield-fraud-detector --expand runtime
& $hf spaces logs vidurvarshan-07/hireshield-fraud-detector --build --follow
& $hf spaces logs vidurvarshan-07/hireshield-fraud-detector --follow
```

Wait until stage is `RUNNING` and logs confirm:
`[hireshield] Merged LoRA adapter into base model and prepared device placement.`

### Step F: Verify Real Inference End-to-End

Inject `HF_TOKEN` into the verifying process with read access to the private Space.

```powershell
python verify_space.py --space-id vidurvarshan-07/hireshield-fraud-detector
```
