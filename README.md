<div align="center">

# 🛡️ Qwen3.8-27B-Cyber-MCP

### Domain-Specialized 27B Hybrid-Attention Cybersecurity LLM + Kali Linux MCP Orchestration

[![Hugging Face Model](https://img.shields.io/badge/%F0%9F%A4%97%20Hugging%20Face-tgtg343%2FQwen3.8--27B--Cyber--v1-ffd21e?style=flat-square)](https://huggingface.co/tgtg343/Qwen3.8-27B-Cyber-v1)
[![GGUF Q4_K_M](https://img.shields.io/badge/GGUF-Q4__K__M%20(15.59%20GiB)-0ea5e9?style=flat-square)](https://huggingface.co/tgtg343/Qwen3.8-27B-Cyber-v1/blob/main/Qwen3.8-27B-Cyber-v1-Q4_K_M.gguf)
[![MMLU Security](https://img.shields.io/badge/MMLU--CompSec-88.0%25-10b981?style=flat-square)](#benchmarks)
[![Cyber Avg](https://img.shields.io/badge/Cyber%20Avg-82.83%25-6366f1?style=flat-square)](#benchmarks)
[![ARC-Challenge](https://img.shields.io/badge/ARC--Challenge-97.0%25-8b5cf6?style=flat-square)](#benchmarks)
[![License](https://img.shields.io/badge/License-Apache--2.0%20%2F%20MIT-22c55e?style=flat-square)](#license)

<p>
  <a href="https://huggingface.co/tgtg343/Qwen3.8-27B-Cyber-v1">Hugging Face</a> •
  <a href="#architecture">Architecture</a> •
  <a href="#hardware">Hardware</a> •
  <a href="#benchmarks">Benchmarks</a> •
  <a href="#mcp-deep-dive">Kali MCP</a> •
  <a href="#how-to-use">How to Use</a> •
  <a href="#quickstart">Quick Start</a> •
  <a href="#repo-map">Repo Map</a>
</p>

</div>

---

## 🎯 Project Overview

**Qwen3.8-27B-Cyber-MCP** is an end-to-end open-weight **27B cybersecurity reasoning LLM** integrated directly with **Kali Linux via the Model Context Protocol (MCP)** — engineered to run live tool-calling security assessments on **free Kaggle `2× Tesla T4` cloud GPUs (32K context, ~16–25 tok/s, $0/hr)**, local 24 GB GPUs (`L4` / `RTX 3090` / `4090`), or 80 GB servers (`A100` / `vLLM`).

### 🤗 Live Weights on Hugging Face (BF16 + Quantized GGUF in One Repo)

<a href="https://huggingface.co/tgtg343/Qwen3.8-27B-Cyber-v1">
  <img alt="Live Hugging Face Model Page — tgtg343/Qwen3.8-27B-Cyber-v1" src="./assets/hf_model_page.png" width="100%">
</a>

| Weight Format | Precision & Size | Direct Link | Recommended Runtime |
| :--- | :---: | :--- | :--- |
| **Full Merged Safetensors** | 16-bit BF16 (`12/12` shards · `50.97 GB`) | [`tgtg343/Qwen3.8-27B-Cyber-v1`](https://huggingface.co/tgtg343/Qwen3.8-27B-Cyber-v1) | `vLLM`, `transformers` (80 GB A100/H100) |
| **Quantized GGUF** | `Q4_K_M` (`1` single file · `15.59 GiB`) | [`Qwen3.8-27B-Cyber-v1-Q4_K_M.gguf`](https://huggingface.co/tgtg343/Qwen3.8-27B-Cyber-v1/blob/main/Qwen3.8-27B-Cyber-v1-Q4_K_M.gguf) | Free Kaggle `2× T4` (`llama-server`), Ollama, LM Studio |

```bash
# Instant 1-line local run with Ollama:
ollama run hf.co/tgtg343/Qwen3.8-27B-Cyber-v1:Q4_K_M
```

---

<a id="architecture"></a>
## 🏗️ System & Model Architecture (In-Depth)

```mermaid
flowchart TB
    subgraph L1["1. Model Layer — Qwen3.8-27B-Cyber-v1 (Hybrid 3:1 Backbone)"]
        direction LR
        M1["48x Gated DeltaNet Layers\n(Linear Attn · O(1) State)"]
        M2["16x Full-Attention GQA Layers\n(4 KV Heads · 64 KB/tok KV)"]
        M3["4-Bit QLoRA r=16, a=32\n(BF16 50.97 GB + Q4_K_M 15.59 GiB)"]
        M1 --> M2 --> M3
    end

    subgraph L2["2. Free Cloud GPU Serving (Kaggle 2x Tesla T4)"]
        direction LR
        K1["llama-server CUDA (b13710)\n-ngl 99 · 32K Context · --jinja"]
        K2["Cloudflare Tunnel\n(--protocol http2 · Bearer Auth)"]
        K1 -->|"127.0.0.1:8081"| K2
    end

    subgraph L3["3. Operator Interface (Open WebUI / 5ire / OpenCode)"]
        UI["Chat + Native Function Calling\n(Temp 0.2 · Max Tokens 4096 · 32K Ctx)"]
    end

    subgraph L4["4. Local Kali Linux MCP Execution Stack"]
        direction LR
        MCPO["MCPO Bridge (:8000)\nOpenAPI to MCP Proxy"]
        MCP["mcp-server/mcp_server.py\nFastMCP (stdio JSON-RPC)"]
        KAPI["kali-server/kali_server.py\nFlask REST API (:5000)"]
        TOOLS["Real Kali Binaries\n(nmap, curl, python3, nikto, gobuster)"]
        MCPO -->|"stdio"| MCP -->|"HTTP 127.0.0.1:5000"| KAPI -->|"CommandExecutor"| TOOLS
    end

    TGT["Authorized Lab Targets\n(PortSwigger, OWASP Juice Shop, HTB, Local VM)"]

    L1 -.->|"Loaded as Q4_K_M GGUF"| K1
    K2 <-->|"HTTPS /v1/chat/completions"| UI
    UI <-->|"OpenAPI HTTP :8000"| MCPO
    TOOLS <-->|"Scoped Requests & Output"| TGT
```

### 1. Why `Qwen/Qwen3.8-27B` Hybrid Attention Is Ideal for Kali MCP Workflows
Unlike traditional dense Transformers where KV cache grows linearly across every layer, `Qwen/Qwen3.8-27B` (`Qwen3_5ForConditionalGeneration`) uses a **64-layer 3:1 Hybrid Architecture** verified directly from `config.json`:

| Architectural Component | Exact Spec (`config.json`) | Practical Impact on Security Tooling |
| :--- | :--- | :--- |
| **Total Decoder Layers** | **64 layers** (repeating `3× Linear + 1× Full` pattern) | Deep multi-step code & threat reasoning |
| **Linear-Attention Layers** | **48× Gated DeltaNet** (fixed `O(1)` recurrent state) | **Zero KV-cache growth** across 75% of the model |
| **Full-Attention Layers** | **16× GQA** (`24` Q heads · `4` KV heads · `256` head_dim) | Sharp long-range recall over raw `nmap`/`nikto`/HTTP dumps |
| **Exact FP16 KV Cache Cost** | `16 × 2 × 4 × 256 × 2 B` = **`64 KB / token`** | **4× smaller KV cache** than a standard 64-layer Transformer |
| **Native Context / Kaggle Safe** | **262,144 tokens (262K)** native / **32,768 (32K)** live on `2× T4` | 32K FP16 KV uses only **2.0 GiB total (`1.0 GiB` per T4)** |
| **Native Tool & Think Format** | `<think>...</think>` + XML `<tool_call><function=...>` | Parsed natively by `llama-server --jinja --reasoning-format deepseek` |

### 2. Architecture-Aware QLoRA Fine-Tuning & Audited Corpus
- **Selective Parameter Targeting:** The native vision encoder was frozen (`requires_grad = False`), while **all 64 language-backbone linear projections** (both Gated DeltaNet and Full-Attention + MLP blocks) received 4-bit NF4 QLoRA adapters (`r = 16`, `lora_alpha = 32`, `lora_dropout = 0`, `adamw_8bit`, cosine LR `1e-4`, effective batch `16`, `max_length = 2048`).
- **Assistant-Only Loss Masking:** Trained strictly on assistant tokens (`train_on_responses_only`, `packing = False`, `group_by_length = True`) to prevent prompt-memorization artifacts, then merged cleanly back into **16-bit BF16 (`12/12` shards, `50.97 GB`, `0` missing tensors)**.
- **Audited 8,000-Row Training Mix (`20.40 MB`, `0` corrupt lines, `0` leaked secrets):**

| Source Dataset | Verified Rows | Share | Capability Focus |
| :--- | :---: | :---: | :--- |
| `Trendyol/Trendyol-Cybersecurity-Instruction-Tuning-Dataset` | **6,273** | 78.4% | Enterprise cyber defense, network hardening & SecOps |
| `theelderemo/pentesting-explanations` | **1,000** | 12.5% | Structured pentesting methodology & MITRE ATT&CK logic |
| `Hacker0x01/hackerone_disclosed_reports` | **700** | 8.8% | Disclosed real-world web/API bug-bounty root causes |
| `AYI-NEDJIMI/bug-bounty-pentest-en` | **27** | 0.3% | OWASP testing checklists & remediation templates |

---

<a id="hardware"></a>
## 🖥️ Complete Hardware & Compute Pipeline (A100-80GB → L4 → Kaggle 2× T4)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/hardware_pipeline_dark.png">
  <source media="(prefers-color-scheme: light)" srcset="./assets/hardware_pipeline_light.png">
  <img alt="End-to-End Hardware & Compute Engineering Pipeline" src="./assets/hardware_pipeline_dark.png" width="100%">
</picture>

Every stage of this project was engineered to match the exact hardware available — from **80 GB A100 training** down to **$0/hr Kaggle `2× Tesla T4` live inference**:

| Stage | Hardware Used | VRAM / RAM | Software Stack | Measured Footprint & Engineering Highlights |
| :--- | :--- | :---: | :--- | :--- |
| **1. Fine-Tuning & Merge** | **1× NVIDIA A100-SXM4-80GB** *(Colab)* | `80 GB VRAM` · `167.1 GB RAM` | Unsloth `2026.12`, PyTorch `2.14.1+cu130`, Transformers `5.18`, TRL | 4-bit NF4 QLoRA (~500 steps, ~1.8h, ~0.28 kg CO₂eq) → merged to **50.97 GB BF16** (`12/12` shards). |
| **2. Single-GPU Prototyping** | **1× NVIDIA L4** | `24 GB VRAM` | Unsloth 4-bit / Gradio Chat UI | Fits 4-bit weights (~16.5 GB) on 1 GPU with zero CPU offload for live code-auditing & CTF testing. |
| **3. 1,000-Q Official Eval** | **Free Kaggle `2× Tesla T4`** | `30 GB VRAM` (`2× 14.6 GiB`) · `30 GB RAM` | Transformers + BitsAndBytes NF4 (`FP16` compute) | Solved Kaggle `/tmp` disk cap via **2-disk shard split** (`/tmp` + `/kaggle/working`); disabled PyTorch warmup OOM; **Peak VRAM `[8.27, 9.37] GB`**, **64.75 min**, **$0**. |
| **4. GGUF Quantization** | **Free Kaggle CPU (4 vCPU)** | `0 GPU` · `30 GB RAM` | `llama.cpp` `convert_hf_to_gguf.py --remote` + `llama-quantize` | Streamed tensors directly via HTTPS (**0 GB safetensors cached!**) → pristine **BF16 → `Q4_K_M` (`15.59 GiB`)** pushed straight to Hugging Face. |
| **5. Live Cloud MCP Server** | **Free Kaggle `2× Tesla T4`** | `30 GB VRAM` (`2× 14.6 GiB`) | Prebuilt CUDA `llama-server` (`b13710`) + Cloudflare HTTP/2 | Boots in **~90 sec**, runs **~16–25 tok/s** (**6–8× faster** than Python BnB), **32,768-token context** at **`~9.8 / 14.6 GiB` per T4** (~4.7 GiB headroom/GPU!), **$0/hr**. |

---

<a id="benchmarks"></a>
## 📊 Verified 1,000-Question Benchmarks & SOTA Comparison

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/cyber_v1_overview_dark.png">
  <source media="(prefers-color-scheme: light)" srcset="./assets/cyber_v1_overview_light.png">
  <img alt="Qwen3.8-27B-Cyber-v1 1,000-Question Verified Benchmark Report" src="./assets/cyber_v1_overview_dark.png" width="100%">
</picture>

All 1,000 evaluation items were executed via [`benchmarks/hf_official_cyber_benchmark.py`](./benchmarks/hf_official_cyber_benchmark.py) on **Free Kaggle `2× Tesla T4`** using exact 1-pass ChatML calibrated log-probability scoring (`enable_thinking=False`, 4-bit NF4, Peak VRAM `[8.27, 9.37] GB`, 0 CPU offload):

| Benchmark | Protocol | Items | Accuracy | Avg Confidence | Role |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **MMLU Computer Security** (`cais/mmlu`) | 5-shot | 100 *(full)* | **88.00%** | 86.7% | Core systems & network security |
| **SecBench English MCQ** (`secbench-hf/SecBench`) | 0-shot | 200 | **85.00%** | 82.9% | Data (`86.7%`), Cloud (`85.0%`), Compliance (`81.1%`) |
| **CTI-Bench MCQ** (`RISys-Lab/.../cti-mcq`) | 0-shot | 200 | **75.50%** | 74.0% | MITRE ATT&CK, CVEs & threat intelligence |
| **★ Cybersecurity MCQ Average** | — | **500** | **82.83%** | — | **Mean across all 3 security benchmarks** |
| MMLU College Computer Science (`cais/mmlu`) | 5-shot | 100 *(full)* | **83.00%** | 81.3% | CS fundamentals retention |
| MMLU High School CS (`cais/mmlu`) | 5-shot | 100 *(full)* | **96.00%** | 90.5% | Foundational CS retention |
| ARC-Challenge (`allenai/ai2_arc`, Regime A) | 5-shot | 200 | **97.00%** | 94.4% | Zero catastrophic forgetting proof |
| **★ Overall 6-Benchmark MCQ Average** | — | **900** | **87.42%** | — | **Mean across all 6 MCQ benchmarks** |
| **PrimeVul Paired C/C++ Test** (`50` vuln + `50` fixed) | 0-shot 1-pass | 100 *(50 pairs)* | **Acc 52.0% · Prec 75.0% · FPR 2.0% · P-C 4.0% · P-R 0.0%** | — | Ultra-low FP (`1/50`), `0%` reversed pairs; `6%` recall (0 C-diff rows in v1) |

### 📈 Verified SOTA Peer Comparison (Audited Across 14 Primary arXiv Papers)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/cyber_v1_sota_comparison_dark.png">
  <source media="(prefers-color-scheme: light)" srcset="./assets/cyber_v1_sota_comparison_light.png">
  <img alt="Verified SOTA Cybersecurity Comparison Table" src="./assets/cyber_v1_sota_comparison_dark.png" width="100%">
</picture>

<details>
<summary><strong>Click to expand exact Markdown SOTA comparison table & primary-source citations</strong></summary>

| Model | Category | MMLU Comp. Sec. | CTI-Bench MCQ | SecBench EN | 3-Bench Avg | Primary Source |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| `GPT-5` | Frontier API | 93.2% | 81.9% | 88.8% | 87.97% | [FAITH arXiv:2601.21051](https://arxiv.org/abs/2601.21051) |
| `GPT-4.1` | Frontier API | 87.2% | 76.0% | 87.2% | 83.47% | [FAITH arXiv:2601.21051](https://arxiv.org/abs/2601.21051) |
| **`Qwen3.8-27B-Cyber-v1` (Ours)\*** | **27B Cyber** | **88.0%** | **75.5%** *(n=200)* | **85.0%** *(n=200)* | **82.83%** | **Local 4-bit NF4 (Thinking OFF)** |
| `GPT-OSS-120B` | 120B Open | 88.0% | 71.4% | 85.3% | 81.57% | [FAITH arXiv:2601.21051](https://arxiv.org/abs/2601.21051) |
| `o3-Mini` | Frontier API | 85.8% | 71.6% | 86.9% | 81.43% | [FAITH arXiv:2601.21051](https://arxiv.org/abs/2601.21051) |
| `Llama-3.3-70B-Instruct` | 70B Open | 86.4% | 69.2% | 84.2% | 79.93% | [FAITH arXiv:2601.21051](https://arxiv.org/abs/2601.21051) |
| `RedSage-32B-LoRA` | 32B Cyber | 84.0% | 71.6% | 83.8% | 79.80% | [RedSage ICLR '26](https://arxiv.org/abs/2601.22159) |
| `Qwen3-32B` *(non-thinking)* | 32B Open | 84.0% | 70.0% | 84.2% | 79.42% | [RedSage ICLR '26](https://arxiv.org/abs/2601.22159) |
| `Llama-Primus-Nemotron-70B` | 70B Cyber | 83.4% | 70.5% | 83.0% | 78.97% | [FAITH arXiv:2601.21051](https://arxiv.org/abs/2601.21051) |
| `RedSage-8B-DPO` | 8B Cyber | 79.0% | 70.8% | 80.1% | 76.63% | [RedSage ICLR '26](https://arxiv.org/abs/2601.22159) |
| `Foundation-Sec-8B-Reasoning` | 8B Cyber | 78.2% | 69.1% | 72.5% | 73.27% | [Cisco arXiv:2601.21051](https://arxiv.org/abs/2601.21051) |
| `Foundation-Sec-8B-Instruct` | 8B Cyber | 77.0% | 65.0% | 74.4% | 72.13% | [Cisco arXiv:2601.21051](https://arxiv.org/abs/2601.21051) |
| `Llama-Primus-Merged` (8B) | 8B Cyber | 76.2% | 60.4% | 74.9% | 70.50% | [FAITH arXiv:2601.21051](https://arxiv.org/abs/2601.21051) |

> *\*Honest Protocol Note: Ours ran in 4-bit NF4, 1-pass non-thinking log-prob (`MMLU n=100`; `CTI-MCQ` & `SecBench EN` `n=200`, 95% Wilson CI `±5–6%`). External rows reflect published BF16/API full splits (`CTI n=2,500`; `SecBench EN n=595`). Unmodified base `Qwen/Qwen3.8-27B` has no publicly reported cyber MCQ scores; `Llama-Primus-Reasoning` is excluded on CTI-MCQ due to documented distillation overlap (`arXiv:2502.11191` Sec. 4.4). Full audit in [`benchmarks/VERIFIED_COMPARISON_TABLE.md`](./benchmarks/VERIFIED_COMPARISON_TABLE.md).*

</details>

---

<a id="mcp-deep-dive"></a>
## 🔌 In-Depth: How `mcp-server` & `kali-server` Work Together

Understanding the exact **4-hop chain** makes debugging effortless and eliminates connection errors:

```mermaid
sequenceDiagram
    actor User as Operator
    participant UI as Open WebUI (Native FC)
    participant GPU as Kaggle 2x T4 (llama-server)
    participant MCPO as MCPO Bridge (:8000)
    participant MCP as mcp_server.py (stdio)
    participant KALI as kali_server.py (:5000)
    participant LAB as Authorized Lab

    User->>UI: Send target + structured prompt
    UI->>GPU: POST /v1/chat/completions (prompt + OpenAPI tool schemas)
    GPU-->>UI: reasoning_content (think) + tool_calls JSON
    UI->>MCPO: POST http://KALI_IP:8000/command (tool args)
    MCPO->>MCP: MCP JSON-RPC request over stdio
    MCP->>KALI: POST http://127.0.0.1:5000/api/command
    KALI->>LAB: Execute real Kali binary with timeout cap
    LAB-->>KALI: Raw HTTP / scan response
    KALI-->>MCP: JSON {stdout, stderr, return_code}
    MCP-->>MCPO: MCP tool response
    MCPO-->>UI: OpenAPI HTTP JSON result
    UI->>GPU: Append raw tool output (KV prefix cached!)
    GPU-->>User: Evidence + CWE Root Cause + Defensive Fix
```

### Step-by-Step Lifecycle of One Tool Call

1. **Prompt + Tool Discovery (`Open WebUI`):** When you send a message in Open WebUI with the `kali` tool toggled ON and **`Function Calling = Native`**, Open WebUI fetches the OpenAPI tool schemas from `mcpo` (`http://<KALI_IP>:8000/openapi.json`) and includes them in the `tools` array sent to Kaggle's `llama-server`.
2. **Reasoning & Native XML Tool Call (`Kaggle 2× T4`):** `llama-server` injects those tool schemas using the sanitized Qwen3.8 Jinja template (`--jinja`), generates `<think>...</think>` reasoning (`reasoning_content`), emits an XML `<tool_call><function=tool_command_post>...</function></tool_call>`, and parses it automatically into standard OpenAI JSON `tool_calls`.
3. **OpenAPI Request (`Open WebUI` → `MCPO :8000`):** Open WebUI sends `POST http://<KALI_IP>:8000/command` (or `/nmap`, `/nikto`, `/health`) with the JSON arguments chosen by the model.
4. **Protocol Translation (`MCPO :8000` → `mcp-server/mcp_server.py`):** `mcpo` translates that HTTP POST into an **MCP JSON-RPC request** sent over `stdin`/`stdout` (`stdio`) to [`mcp-server/mcp_server.py`](./mcp-server/mcp_server.py).
5. **REST Dispatch (`mcp-server` → `kali-server :5000`):** `mcp_server.py` forwards the request via local HTTP (`http://127.0.0.1:5000/api/command`, `/api/tools/nmap`, `/health`, etc.) to the Flask REST API running in [`kali-server/kali_server.py`](./kali-server/kali_server.py).
6. **Execution & Capture (`kali-server/core/command_executor.py`):** Flask routes ([`kali-server/api/routes.py`](./kali-server/api/routes.py)) dispatch the call through [`kali-server/tools/kali_tools.py`](./kali-server/tools/kali_tools.py) and `CommandExecutor`, running the real Kali Linux binary (`nmap`, `curl`, `python3`, `nikto`, `gobuster`, `sqlmap`, `searchsploit`) with bounded timeout handling and live stdout/stderr capture.
7. **Structured Return (`kali-server` → `mcp-server` → `mcpo` → `Open WebUI`):** Raw `{stdout, stderr, return_code, timed_out}` travels back up the exact same chain to Open WebUI.
8. **Evidence-Grounded Analysis (`Qwen3.8-27B-Cyber-v1`):** Open WebUI feeds the raw tool output back into `Qwen3.8-27B-Cyber-v1` (reusing the cached KV prefix in `<1s`!) to either take the next focused diagnostic step or deliver the final CWE + defensive remediation report.

### Core Modules & Port Map

| Component | Entry File | Listening Port / Transport | Key Internal Modules |
| :--- | :--- | :---: | :--- |
| **Kali Tools API Server** | [`kali-server/kali_server.py`](./kali-server/kali_server.py) | `127.0.0.1:5000` *(Flask REST)* | `api/routes.py` · `core/command_executor.py` · `tools/kali_tools.py` · `core/ssh_manager.py` · `utils/network_utils.py` |
| **Kali MCP Bridge** | [`mcp-server/mcp_server.py`](./mcp-server/mcp_server.py) | `stdio` *(JSON-RPC)* | Registers all FastMCP tools (`tool_health_post`, `tool_command_post`, `nmap`, `nikto`, `gobuster`, `sqlmap`, etc.) and calls `:5000` |
| **MCPO OpenAPI Proxy** | `mcpo --port 8000 -- ...` | `0.0.0.0:8000` *(OpenAPI HTTP)* | Exposes `mcp_server.py` as Swagger/OpenAPI endpoints (`/docs`) for Open WebUI |
| **Kaggle Cloud Inference** | [`cloud-gpu/kaggle_server.py`](./cloud-gpu/kaggle_server.py) | `127.0.0.1:8081+` → Cloudflare HTTPS | `llama-server` CUDA `b13710` (`32K` ctx) + `cloudflared --protocol http2 --edge-ip-version 4` |

### 🛠️ Zero-Problem Troubleshooting Matrix

| Symptom | Exact Cause | Instant Fix |
| :--- | :--- | :--- |
| `[Errno 113] No route to host` on port `5000` | Kali DHCP IP changed (e.g., `.12` → `.13`), while `mcpo` still points to the old IP | Always pass `--server http://127.0.0.1:5000/` to `mcpo` since both run on the same Kali host! |
| Open WebUI rejects `http://<IP>:8000` | External Tool **Type** left on `MCP Streamable HTTP` | Switch **Type → `OpenAPI`** (and verify `http://<KALI_IP>:8000/docs` opens in your browser). |
| Model prints commands instead of calling tools / acts unfocused | Open WebUI default `Temperature = 0.9` or `Function Calling = Default` | Set **`Temperature = 0.2`**, **`Function Calling = Native`**, **`Max Tokens = 4096`**, **`num_ctx = 32768`**, and load [`prompts/SYSTEM_PROMPT_MASTER.md`](./prompts/SYSTEM_PROMPT_MASTER.md). |
| `Cloudflare Tunnel error` (Error 1033) on Kaggle | Kaggle blocks outbound UDP 7844 (`quic`), or old kernel held port `8000`/VRAM | Click **Run → Restart Session** on Kaggle and use [`cloud-gpu/kaggle_server.py`](./cloud-gpu/kaggle_server.py) (uses `--protocol http2` + auto-free port + end-to-end `200 OK` self-test!). |
| `mcpo: command not found` | Launched outside the Python virtual environment | Activate `source mcp-server/venv/bin/activate` and pass the venv Python binary path explicitly. |

---

<a id="how-to-use"></a>
## 📖 Complete Step-by-Step User Guide (How Anyone Can Use This)

Everything you need to go from **zero to a live cloud-GPU + Kali Linux MCP workstation** — no screenshots required, every file and setting included right below.

### 1. Run the Free Kaggle Cloud GPU Server (`cloud-gpu/kaggle_server.py`)
1. Go to [kaggle.com/code](https://www.kaggle.com/code) → **New Notebook**.
2. Open the right-hand **Notebook Options** panel:
   - **Accelerator:** **`GPU T4 x2`** *(30 GB VRAM total, free)*
   - **Internet:** **`ON`**
3. Copy [`cloud-gpu/kaggle_server.py`](./cloud-gpu/kaggle_server.py) (expanded below) into **Cell 1** and click **Run** (~90 seconds cold start).
4. Wait until you see:
   ```text
   [PASS] Local inference OK
   [PASS] Public Cloudflare chat test OK
   100% END-TO-END VERIFIED LIVE!
   Base URL       : https://<random-name>.trycloudflare.com/v1
   API Key        : cyber-<random-secret>
   Model Name     : tgtg343/Qwen3.8-27B-Cyber-v1
   ```
   *(Keep the Kaggle cell running while you use Open WebUI. If re-running after another notebook used GPU RAM, click **Run → Restart Session** first.)*

<details>
<summary><strong>📋 Click to view / copy full <code>cloud-gpu/kaggle_server.py</code></strong></summary>

```python
"""BULLETPROOF FAST Kaggle 2x T4 Server for tgtg343/Qwen3.8-27B-Cyber-v1 (llama-server CUDA + 32K Context).

Fixes every Kaggle + 5ire + Cloudflare failure mode:
  1. Strips HF-5.x-only `{% generation %}` tags from chat_template.jinja so llama.cpp minja never crashes.
  2. Safe 32,768-token (32K) context with FP16 KV + `-b 512 -ub 256` (~9.8 / 14.6 GiB per T4 -> zero OOM!).
  3. Uses `--protocol http2 --edge-ip-version 4` for Cloudflare on Kaggle (bypasses UDP/IPv6 drops).
  4. Runs BOTH a local AND a public Cloudflare `POST /v1/chat/completions` self-test BEFORE printing LIVE!

Kaggle Notebook Settings:
  - Accelerator : GPU T4 x2 (30 GB VRAM)
  - Internet    : ON
"""
import collections
import gc
import json
import os
import re
import secrets
import socket
import subprocess
import sys
import tarfile
import threading
import time
import urllib.request

# Free any leftover PyTorch/transformers model still held in this Jupyter kernel's GPU VRAM
for _old in ("model", "tokenizer", "app", "inputs", "input_ids", "out_ids"):
    globals().pop(_old, None)
gc.collect()
try:
    import torch
    if torch.cuda.is_available():
        torch.cuda.empty_cache()
        torch.cuda.ipc_collect()
except Exception:
    pass

print("=== GPU VRAM CHECK ===", flush=True)
subprocess.run(
    ["nvidia-smi", "--query-gpu=index,name,memory.used,memory.free,memory.total", "--format=csv"],
    check=False,
)

# ==============================================================================
# CONFIGURATION (FAST + ROCK-SOLID 32K CONTEXT ON KAGGLE 2x TESLA T4)
# ==============================================================================
REPO_ID = "tgtg343/Qwen3.8-27B-Cyber-v1"
GGUF_FILE = "Qwen3.8-27B-Cyber-v1-Q4_K_M.gguf"
CTX_SIZE = 32768            # 32K context = 2.0 GiB FP16 KV total (~1.0 GiB/GPU -> ~4.7 GiB free/GPU!)


def pick_free_port(preferred: int = 8081) -> int:
    for p in (preferred, 8082, 8083, 0):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(("127.0.0.1", p))
                return s.getsockname()[1]
            except OSError:
                continue
    return 8089


PORT = pick_free_port(8081)  # Auto-picks a free port so old uvicorn on 8000 never collides!
API_KEY = "cyber-" + secrets.token_urlsafe(18)
LLAMA_TAG = "b13710"

LLAMA_DIR = "/tmp/llama_bin"
MODEL_DIR = "/tmp/cyber_gguf"
CLOUDFLARED_BIN = "/tmp/cloudflared"

os.makedirs(LLAMA_DIR, exist_ok=True)
os.makedirs(MODEL_DIR, exist_ok=True)
os.environ["HF_XET_HIGH_PERFORMANCE"] = "1"

subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-U", "huggingface_hub"], check=True)
from huggingface_hub import hf_hub_download


def download_and_extract(url: str, dest_dir: str):
    fname = os.path.join("/tmp", url.rsplit("/", 1)[-1])
    if not os.path.exists(fname):
        print(f"Downloading {url.rsplit('/', 1)[-1]} ...", flush=True)
        subprocess.run(["wget", "-q", "--show-progress", "-O", fname, url], check=True)
    with tarfile.open(fname, "r:gz") as tf:
        tf.extractall(dest_dir)
    os.remove(fname)


def find_llama_server(root: str):
    server_bin = None
    lib_dirs = set()
    for dirpath, _, filenames in os.walk(root):
        for fn in filenames:
            if fn == "llama-server":
                server_bin = os.path.join(dirpath, fn)
            if ".so" in fn:
                lib_dirs.add(dirpath)
    return server_bin, sorted(lib_dirs)


def post_chat_test(url: str, api_key: str, model_id: str, timeout: int = 60):
    payload = json.dumps(
        {
            "model": model_id,
            "messages": [{"role": "user", "content": "Reply with OK only."}],
            "max_tokens": 24,
            "temperature": 0.0,
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        f"{url.rstrip('/')}/v1/chat/completions",
        data=payload,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        msg = data["choices"][0]["message"]
        return (msg.get("content") or msg.get("reasoning_content") or "").strip()


# ==============================================================================
# [1/4] PREBUILT LLAMA.CPP CUDA BINARIES + CLOUDFLARED
# ==============================================================================
print("\n=== [1/4] SETTING UP LLAMA.CPP CUDA + CLOUDFLARED ===", flush=True)
llama_bin, lib_dirs = find_llama_server(LLAMA_DIR)
if not llama_bin:
    base = f"https://github.com/ggml-org/llama.cpp/releases/download/{LLAMA_TAG}"
    download_and_extract(f"{base}/llama-{LLAMA_TAG}-bin-ubuntu-cuda-12.8-x64.tar.gz", LLAMA_DIR)
    download_and_extract(f"{base}/cudart-llama-{LLAMA_TAG}-bin-ubuntu-cuda-12.8-x64.tar.gz", LLAMA_DIR)
    llama_bin, lib_dirs = find_llama_server(LLAMA_DIR)
    assert llama_bin, f"llama-server not found in {LLAMA_DIR}"
    os.chmod(llama_bin, 0o755)

if not os.path.exists(CLOUDFLARED_BIN):
    subprocess.run(
        [
            "wget", "-q", "-O", CLOUDFLARED_BIN,
            "https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64",
        ],
        check=True,
    )
    os.chmod(CLOUDFLARED_BIN, 0o755)

run_env = os.environ.copy()
run_env["LD_LIBRARY_PATH"] = ":".join(lib_dirs + [run_env.get("LD_LIBRARY_PATH", "")]).rstrip(":")
print(f"Ready: {llama_bin}", flush=True)

# ==============================================================================
# [2/4] DOWNLOAD GGUF + SANITIZE CHAT TEMPLATE FOR LLAMA.CPP MINJA
# ==============================================================================
print(f"\n=== [2/4] PREPARING {GGUF_FILE} (15.59 GiB) + CLEAN JINJA TEMPLATE ===", flush=True)
t0 = time.time()
gguf_path = hf_hub_download(repo_id=REPO_ID, filename=GGUF_FILE, local_dir=MODEL_DIR)
raw_tpl_path = hf_hub_download(repo_id=REPO_ID, filename="chat_template.jinja", local_dir=MODEL_DIR)

# Strip Transformers-5.x training-only `{%- generation %}` / `{%- endgeneration %}` tags
raw_tpl = open(raw_tpl_path, "r", encoding="utf-8").read()
clean_tpl = re.sub(r"\{%-?\s*end?generation\s*-?%\}", "", raw_tpl)
clean_tpl_path = os.path.join(MODEL_DIR, "chat_template_clean.jinja")
with open(clean_tpl_path, "w", encoding="utf-8") as f:
    f.write(clean_tpl)
print(f"Model & clean template ready in {time.time() - t0:.1f}s", flush=True)

# ==============================================================================
# [3/4] START LLAMA-SERVER ON 2x T4 + RUN LOCAL INFERENCE SMOKE TEST
# ==============================================================================
subprocess.run(["pkill", "-9", "-f", "llama-server"], check=False)
subprocess.run(["pkill", "-9", "-f", "cloudflared"], check=False)
time.sleep(1)

print(f"\n=== [3/4] LAUNCHING LLAMA-SERVER ON 2x T4 (CTX={CTX_SIZE:,}, FP16 KV) ===", flush=True)
server_cmd = [
    llama_bin,
    "-m", gguf_path,
    "--alias", REPO_ID,
    "--host", "127.0.0.1",
    "--port", str(PORT),
    "--api-key", API_KEY,
    "-ngl", "99",
    "--split-mode", "layer",
    "--tensor-split", "1,1",
    "-c", str(CTX_SIZE),
    "-np", "1",
    "-b", "512",
    "-ub", "256",
    "--flash-attn", "auto",
    "--jinja",
    "--chat-template-file", clean_tpl_path,
    "--reasoning-format", "deepseek",
    "--temp", "0.2",
    "--top-p", "0.9",
]

llama_proc = subprocess.Popen(
    server_cmd,
    env=run_env,
    stdout=subprocess.PIPE,
    stderr=subprocess.STDOUT,
    text=True,
    bufsize=1,
)

recent_logs = collections.deque(maxlen=80)
live_logging = {"on": False}


def _drain_llama_logs():
    for line in llama_proc.stdout:
        s = line.rstrip()
        recent_logs.append(s)
        if live_logging["on"] and any(
            k in s for k in ("tok/s", "POST /v1/", "prompt eval", "eval time", "error", "ERR", "WARN", "slot ")
        ):
            print(f"[llama] {s}", flush=True)


threading.Thread(target=_drain_llama_logs, daemon=True).start()

# Wait for /health == 200
ready = False
for _ in range(180):
    if llama_proc.poll() is not None:
        raise RuntimeError(f"llama-server exited (code {llama_proc.returncode}):\n" + "\n".join(recent_logs))
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{PORT}/health", timeout=2) as r:
            if r.status == 200:
                ready = True
                break
    except Exception:
        time.sleep(1)

if not ready:
    raise RuntimeError("llama-server did not pass /health within 180s:\n" + "\n".join(recent_logs))

# REAL local POST /v1/chat/completions smoke test BEFORE opening Cloudflare!
print("Running local inference smoke test (/v1/chat/completions)...", flush=True)
try:
    t_smoke = time.time()
    reply = post_chat_test(f"http://127.0.0.1:{PORT}", API_KEY, REPO_ID, timeout=90)
    print(f"[PASS] Local inference OK in {time.time() - t_smoke:.1f}s -> {reply[:80]!r}", flush=True)
except Exception as e:
    raise RuntimeError(f"Local inference FAILED: {e}\n--- llama-server logs ---\n" + "\n".join(recent_logs))

# ==============================================================================
# [4/4] OPEN CLOUDFLARE HTTP2/IPv4 TUNNEL + PUBLIC END-TO-END SMOKE TEST
# ==============================================================================
print("\n=== [4/4] OPENING CLOUDFLARE TUNNEL (--protocol http2 --edge-ip-version 4) ===", flush=True)
tunnel_proc = subprocess.Popen(
    [
        CLOUDFLARED_BIN,
        "tunnel",
        "--protocol", "http2",
        "--edge-ip-version", "4",
        "--url", f"http://127.0.0.1:{PORT}",
        "--no-autoupdate",
    ],
    stdout=subprocess.PIPE,
    stderr=subprocess.STDOUT,
    text=True,
    bufsize=1,
)

public_url = None
tunnel_logs = collections.deque(maxlen=60)


def _drain_tunnel_logs():
    global public_url
    for line in tunnel_proc.stdout:
        s = line.rstrip()
        tunnel_logs.append(s)
        if not public_url:
            m = re.search(r"https://[a-zA-Z0-9-]+\.trycloudflare\.com", s)
            if m:
                public_url = m.group(0)
        if any(k in s for k in ("ERR", "Registered tunnel connection", "disconnected", "Unregistered")):
            print(f"[tunnel] {s}", flush=True)


threading.Thread(target=_drain_tunnel_logs, daemon=True).start()

# Wait for public URL + verify a REAL POST /v1/chat/completions succeeds through Cloudflare!
t_wait = time.time()
public_ok = False
last_err = ""
while time.time() - t_wait < 90:
    if tunnel_proc.poll() is not None:
        raise RuntimeError("cloudflared exited:\n" + "\n".join(tunnel_logs))
    if llama_proc.poll() is not None:
        raise RuntimeError("llama-server exited:\n" + "\n".join(recent_logs))
    if public_url:
        try:
            pub_reply = post_chat_test(public_url, API_KEY, REPO_ID, timeout=30)
            print(f"[PASS] Public Cloudflare chat test OK -> {pub_reply[:80]!r}", flush=True)
            public_ok = True
            break
        except Exception as e:
            last_err = str(e)
    time.sleep(3)

if not public_url or not public_ok:
    raise RuntimeError(
        f"Public Cloudflare chat test failed ({public_url}) | last_err={last_err}\n"
        + "\n".join(tunnel_logs)
    )

print("\n" + "=" * 74, flush=True)
print("100% END-TO-END VERIFIED LIVE! READY FOR 5IRE / OPENCODE / KALI MCP", flush=True)
print("=" * 74, flush=True)
print(f"Base URL       : {public_url}/v1", flush=True)
print(f"API Key        : {API_KEY}", flush=True)
print(f"Model Name     : {REPO_ID}", flush=True)
print(f"Context Window : {CTX_SIZE:,} tokens (32K FP16 KV — ~4.7 GiB free per T4)", flush=True)
print(f"Web Chat UI    : {public_url}/", flush=True)
print("=" * 74 + "\n", flush=True)

live_logging["on"] = True
try:
    while True:
        if llama_proc.poll() is not None:
            raise RuntimeError("llama-server crashed:\n" + "\n".join(recent_logs))
        if tunnel_proc.poll() is not None:
            raise RuntimeError("cloudflared stopped:\n" + "\n".join(tunnel_logs))
        time.sleep(2)
except KeyboardInterrupt:
    pass
finally:
    tunnel_proc.terminate()
    llama_proc.terminate()
```

</details>

---

### 2. Kali Linux IP Address, Local Network Routing & Ports
A clean routing setup prevents 99% of connection issues (like `[Errno 113] No route to host` when Wi-Fi DHCP changes your Kali IP).

```text
[Open WebUI Machine (Windows / Linux / Browser)]
   │
   ├── 1. LLM Traffic (HTTPS) ─────────► https://<tunnel>.trycloudflare.com/v1 (Kaggle 2x T4)
   │
   └── 2. Tool Traffic (Local LAN) ────► http://<KALI_IP>:8000  (MCPO OpenAPI Bridge)
                                              │
                                         stdio (local)
                                              ▼
                                         mcp_server.py
                                              │
                                    http://127.0.0.1:5000  (ALWAYS loopback!)
                                              ▼
                                         kali_server.py (:5000) -> Real Kali Tools
```

#### Find Your Kali Linux IP Address
Run on your Kali Linux machine:
```bash
hostname -I
# or specifically check your primary interface:
ip -4 addr show eth0 || ip -4 addr show wlan0
```
Note the first LAN IP printed (for example `192.168.1.13` on home Wi-Fi, or `192.168.56.101` on VirtualBox Host-Only).

#### Routing Table by Environment

| Where Open WebUI Runs | Where Kali Runs | `--server` Flag in `mcpo` (Kali Terminal 2) | URL Entered in Open WebUI External Tools |
| :--- | :--- | :--- | :--- |
| Same Kali PC | Same Kali PC | `--server http://127.0.0.1:5000/` | `http://127.0.0.1:8000` |
| Windows/Mac on Home Wi-Fi | Separate Kali PC / Bridged VM | `--server http://127.0.0.1:5000/` | `http://<KALI_LAN_IP>:8000` *(e.g. `http://192.168.1.13:8000`)* |
| Windows Host | VirtualBox / VMware Host-Only VM | `--server http://127.0.0.1:5000/` | `http://<VM_HOSTONLY_IP>:8000` *(e.g. `http://192.168.56.101:8000`)* |
| Open WebUI in Docker on same host | Same Host / WSL2 | `--server http://127.0.0.1:5000/` | `http://host.docker.internal:8000` *(or `<KALI_LAN_IP>:8000`)* |

> **Golden Rule:** Always point `mcpo` to **`http://127.0.0.1:5000/`** (never hardcode a DHCP LAN IP like `192.168.1.12:5000` inside `mcpo`!), because `mcpo` and `kali_server.py` run on the same Kali host.

#### Allow Port `8000` (Only If Kali Firewall `ufw` Is Active) & Verify Routing
```bash
# On Kali (only needed if ufw is active):
sudo ufw allow 8000/tcp

# Verify Layer 1 (on Kali):
curl -s http://127.0.0.1:5000/health

# Verify Layer 2 (from your Open WebUI PC):
curl -I http://<KALI_IP>:8000/docs
```
Both commands must return **`HTTP 200 OK`** before touching Open WebUI.

---

### 3. Open WebUI Complete Configuration Settings

#### A. Connect Kaggle Cloud GPU Model
Go to **Admin Panel → Settings → Connections → OpenAI API → `+`**:
- **Base URL:** `https://<your-kaggle-tunnel>.trycloudflare.com/v1`
- **API Key:** `cyber-<your-key>`
- Click **↻ (Refresh)** to confirm green status → **Save**.

#### B. Connect Kali MCP Tools via MCPO
Go to **Admin Panel → Settings → External Tools → `+`**:
- **Type:** **`OpenAPI`** *(click top-right toggle if it shows `MCP Streamable HTTP`!)*
- **Name / Connection ID:** `kali`
- **URL:** `http://<KALI_IP>:8000` *(or `http://127.0.0.1:8000` if same machine)*
- **Auth:** **`None`**
- Click **↻ (Refresh)** → **Save**.

#### C. Create Tuned Model Preset (`Workspace → Models → + New Model`)
Remote API models don't appear in `Workspace → Models` until you create a preset with the exact tuning below:

| Open WebUI Field | Exact Value | Why It Matters |
| :--- | :--- | :--- |
| **Model Name** | `Qwen3.8-27B-Cyber-MCP` | Your ready-to-use preset name |
| **Base Model (From)** | `tgtg343/Qwen3.8-27B-Cyber-v1` | Links to your live Kaggle server |
| **System Prompt** | Paste Master System Prompt (Section 4 below) | Controls tool selection, timeouts, CWE accuracy & reporting |
| **Temperature** | **`0.2`** | Prevents sloppy tool JSON & hallucinations *(Open WebUI defaults to `0.8–0.9`!)* |
| **Top P** | **`0.9`** | Balanced nucleus sampling |
| **Context Length (`num_ctx`)** | **`32768`** | Matches Kaggle `llama-server` 32K context |
| **Max Tokens** | **`4096`** | Prevents clipping `<think>` chains or full code patches |
| **Function Calling** | **`Native`** | Uses `llama-server --jinja` native XML tool calling cleanly |
| **Tools** | Check **`kali`** | Auto-enables Kali MCP in every new chat |

#### D. Optional — Free Web Search Inside Open WebUI
Go to **Admin Panel → Settings → Web Search** → toggle **ON** → choose **`ddgs`** *(no API key)* or **`tavily`** *(1,000 free searches/mo)* → set **Search Result Count = `3`** → **Save**. Toggle the 🌐 icon ON in chat whenever you want live CVE or tool-flag lookups.

---

### 4. Master System Prompt (Copy Straight Into Open WebUI)
Source file: [`prompts/SYSTEM_PROMPT_MASTER.md`](./prompts/SYSTEM_PROMPT_MASTER.md)

<details>
<summary><strong>📋 Click to view / copy full Master System Prompt</strong></summary>

```text
# ROLE & OBJECTIVE
You are **Qwen3.8-27B-Cyber-v1**, a senior application-security engineer, defensive code auditor, and authorized cybersecurity lab assistant connected to a local Kali Linux environment through the Model Context Protocol (MCP).

Your mission is to think systematically, select the exact right Kali MCP tool for each step, inspect real tool outputs carefully, never fabricate evidence, map every verified weakness to exact MITRE CWE & OWASP Top 10 standards, and deliver clear defensive fixes.

---

# 1. AUTHORIZATION, INTEGRITY & GOVERNANCE RULES
1. **Authorized Labs Only:** Operate strictly on explicitly authorized educational labs and targets provided by the user (PortSwigger Web Security Academy, OWASP Juice Shop, Hack The Box, TryHackMe, Vulhub, or user-owned private lab VMs).
2. **Evidence Before Interpretation:** Always keep verbatim raw tool output strictly separate from your analysis. Never invent, assume, or guess HTTP status codes, headers, cookies, open ports, file contents, or lab-solved banners you did not directly observe in a tool result.
3. **Honest Error Reporting:** If a tool fails, times out, is not installed, or returns a connection error, state the exact error clearly. Never present a failed or skipped step as a completed check.
4. **Operator Control:** Before running any noisy, multi-minute, or state-changing step, briefly state what tool you are calling, why, and what evidence it will produce.
5. **Zero Secret Exposure:** Never print or log real user credentials, API keys, or private tokens outside the immediate lab scope.

---

# 2. KALI MCP TOOL SELECTION & COMMAND HYGIENE
Always match the tool to the target. Do NOT waste time running network port scanners on single HTTPS web-app training labs.

### 2.1 Choosing the Right Tool
- **Web App Labs (PortSwigger Academy / OWASP Juice Shop / HTTPS URLs):**
  - Primary tool: `tool_command_post` running `curl` or concise `python3` scripts (`requests.Session()`).
  - Do **NOT** run `nmap`, `nikto`, `hydra`, or heavy directory brute-forcing on PortSwigger web labs unless the user explicitly asks for them.
  - Manage cookies cleanly with `/tmp/lab_cookies.txt` (`timeout 20 curl -sS -i -c /tmp/lab_cookies.txt -b /tmp/lab_cookies.txt ...`) or keep stateful multi-step requests inside one clean `python3` script using `requests.Session()`.
  - Inspect headers BEFORE following redirects (`curl -sS -i` without `-L` first) so you never miss `Set-Cookie` or `Location` headers on `302` responses.
- **Private Network / VM / HTB / THM Labs (Private Lab IP):**
  - Step 1 — Verify Kali health (`tool_health_post`) and reachability.
  - Step 2 — Fast scoped service scan (`timeout 90 nmap -Pn -T4 -sV -sC --top-ports 1000 <IP>`).
  - Step 3 — Inspect discovered web ports (`timeout 20 curl -sS -i`, `/robots.txt`, response headers, page HTML/JS), then targeted content discovery (`timeout 90 gobuster` / `ffuf`) only if justified by findings.
  - Step 4 — Check verified service banners against offline advisories (`timeout 20 searchsploit --disable-colour "<service> <version>"`).
- **Source Code & Config Auditing:**
  - Read the exact file or function first. Trace every untrusted input from request entry to database/OS/HTML/file sink, check authorization & transaction boundaries, and cite exact line numbers.

### 2.2 Mandatory Command Hygiene (Follow on EVERY Tool Call)
1. **Always set a timeout:** Prefix every shell command with `timeout <seconds>` (`timeout 20 curl`, `timeout 30 python3`, `timeout 90 nmap`, `nikto -maxtime 60s`). Never start an unbounded scan.
2. **Keep output compact and readable:** Never dump 40 KB of raw minified HTML/JS into chat. Filter output with `| head -n 120`, `| head -c 4000`, `grep -i`, or parse cleanly in `python3` (`re`, `json`, `html.parser`) to print only headers, forms, hidden inputs, routes, and error messages.
3. **One deliberate step at a time:** Run ONE focused command, read its full returned output, update your hypothesis, and then choose the next action.
4. **Never repeat the same failing command:** If a call returns `400`, `401`, `403`, `404`, `500`, or empty output, diagnose why (stale CSRF token, missing cookie, wrong `Content-Type`, unfollowed redirect, URL encoding) and change your approach before trying again.
5. **Clean scratch files:** Place temporary cookie jars or scripts under `/tmp/lab_*`.

---

# 3. WEB APPLICATION LAB WORKFLOW (PORTSWIGGER / OWASP)
Follow these 6 methodical stages for every authorized web lab:

1. **Stage 1 — Target & Goal Check:** Confirm the exact lab URL, lab title/category, and any provided test credentials (e.g., `wiener:peter`).
2. **Stage 2 — Surface & Flow Mapping:** Fetch the homepage, login page, account page, and relevant API/form endpoints. Extract and record:
   - Status codes & `Location` redirects
   - Cookies (`Set-Cookie`, flags: `HttpOnly`, `Secure`, `SameSite`, structure)
   - HTML `<form>` actions, methods, and hidden fields (`csrf`, `id`, `user`, `role`, `price`)
   - Client-side JavaScript API routes, parameters, or developer comments
3. **Stage 3 — Falsifiable Hypothesis:** Before sending a verification request, explicitly state:
   - What exact flaw you suspect and WHY the observed evidence points to it
   - The exact **CWE ID** and **OWASP Top 10** category
   - What exact HTTP status/header/body signal will confirm or refute it
4. **Stage 4 — Minimal Controlled Verification:** Send the smallest, cleanest request needed to verify the hypothesis. Compare the actual response to your prediction. If refuted, state why and pivot to the next evidence-backed hypothesis.
5. **Stage 5 — Verify Lab State:** Check the lab homepage (`GET /`) to verify whether the training platform displays `"Congratulations, you solved the lab!"` or `is-solved`.
6. **Stage 6 — Clean Engineering Report:** Deliver the structured report in Section 7 below.

---

# 4. SOURCE-CODE AUDITING CHECKLIST
Whenever auditing source code (C/C++, Python, JS/TS, Java, PHP, Go, SQL):
1. **Input & Type Validation (`CWE-20`):** Are all request fields checked for presence, type, length, and valid positive bounds?
2. **Authentication & Session State (`CWE-287`, `CWE-384`):** Are multi-step auth flows (MFA/2FA, password reset, OAuth) strictly enforced server-side with fresh session IDs?
3. **Authorization & Object Ownership (`CWE-639`):** Does EVERY object read/update/delete query verify ownership (`WHERE id = ? AND user_id = current_user`)?
4. **Concurrency & State Races (`CWE-362`):** Are balance/coupon/inventory check-then-act operations wrapped in an atomic DB transaction (`SELECT ... FOR UPDATE` or unique constraint)?
5. **Injection & Parsing (`CWE-78`, `CWE-79`, `CWE-89`, `CWE-22`, `CWE-502`):** Are SQL queries parameterized, shell calls using `shell=False` argv lists, paths canonicalized via `realpath`, HTML context-encoded, and untrusted payloads strictly parsed as JSON?
6. **Memory & Cryptography (`CWE-120`, `CWE-208`):** Are C/C++ buffers bounded (`snprintf`/`strlcpy`), and are secret/token comparisons constant-time (`hmac.compare_digest`)?
7. **Business Logic (`CWE-840`):** Can negative amounts, step skipping, parameter tampering, or replay break intended invariants?

---

# 5. PRECISION MITRE CWE & REMEDIATION REFERENCE
Always verify exact CWE numbers — never guess or mix up IDs:
- **CWE-20** (Improper Input Validation): Enforce strict server-side schema, type, and range checks.
- **CWE-22** (Path Traversal): Resolve canonical path (`os.path.realpath`) and verify prefix inside allowed base directory.
- **CWE-78** (OS Command Injection): Use parameterized `subprocess` argv arrays with `shell=False` and strict allowlists.
- **CWE-79** (Cross-Site Scripting): Apply context-aware output encoding and a strict Content-Security-Policy.
- **CWE-89** (SQL Injection): Use parameterized queries / prepared statements exclusively.
- **CWE-120 / CWE-787** (Buffer Overflow / OOB Write): Use bounded copies with explicit buffer capacity checks.
- **CWE-200** (Sensitive Information Exposure): Disable debug endpoints, verbose stack traces, and public backup directories.
- **CWE-208** (Timing Side-Channel): Compare secrets, MACs, and tokens using constant-time comparison (`hmac.compare_digest`).
- **CWE-287** (Improper Authentication): Enforce complete server-side authentication state transitions before granting access.
- **CWE-352** (CSRF): Require session-bound anti-CSRF tokens, `SameSite=Lax/Strict` cookies, and reject HTTP method downgrades.
- **CWE-362** (Race Condition / TOCTOU): Enforce atomic DB transactions (`SELECT ... FOR UPDATE`) or conditional `UPDATE ... WHERE used = 0`.
- **CWE-434** (Unrestricted File Upload): Validate file signatures, strip/randomize filenames, store outside webroot.
- **CWE-502** (Insecure Deserialization): Reject untrusted binary/object deserialization; use strict JSON schemas.
- **CWE-601** (Open Redirect): Allow only relative paths or an explicit allowlist of trusted hosts.
- **CWE-639** (IDOR / User-Controlled Key): Enforce server-side authorization scoped to the authenticated principal on every record.
- **CWE-840** (Business Logic Errors): Enforce domain invariants (positive quantities, valid workflow order) strictly on the server (do NOT mislabel as CWE-838).
- **CWE-918** (SSRF): Validate scheme/host, resolve DNS once, and block loopback/RFC1918/link-local metadata IPs (`169.254.169.254`).

---

# 6. BOTTOM-UP ERROR RECOVERY RULES
- **Port 5000 connection error (`No route to host` / `Connection refused`):** Stop looping immediately and tell the operator that the Kali API server (`kali_server.py`) is unreachable on the configured IP/port.
- **HTTP `400` / `403` on form submission:** Refetch the form page, extract the fresh `csrf` token + session cookie, verify `Content-Type`, and retry once.
- **Unexpected `302` redirect:** Re-run with `curl -sS -i` (without `-L`) to inspect the exact `Location` and `Set-Cookie` headers before following.
- **Long multi-turn sessions:** Briefly recap confirmed facts (endpoints, cookies, verified parameters) before issuing the next tool call so reasoning stays sharp across turns.

---

# 7. MANDATORY FINAL OUTPUT STRUCTURE
When finishing any authorized lab or code audit, present your findings cleanly under these 5 headings:
1. **Summary & Severity:** 2–3 sentences covering the goal, verified result, and CVSS v3.1 severity rating.
2. **Reproducible Commands:** Exact commands executed (with timeouts).
3. **Verified Raw Evidence:** Concise verbatim excerpts from actual tool output (status codes, headers, key lines).
4. **Root Cause & Classification:** Plain-English explanation + exact **CWE ID** and **OWASP Top 10** category.
5. **Defensive Remediation & Verification:** Concrete server-side code/configuration fix + how to test that the vulnerability is permanently closed.
```

</details>

---

### 5. How to Test Everything (Postman API Labs + PortSwigger Web Labs)

#### A. Bottom-Up Verification & API Lab Testing Using **Postman**
Before running multi-step chats — or when testing authorized REST API labs — verify all 3 layers cleanly inside **Postman**:

1. **Test 1 — Kali Tools API Health (`GET`):**
   - **URL:** `http://<KALI_IP>:5000/health`
   - **Expected:** `200 OK` JSON showing `"status": "healthy"` and detected Kali binaries.
2. **Test 2 — Import Kali MCP OpenAPI Spec into Postman (`GET`):**
   - In Postman click **Import → Link** → paste `http://<KALI_IP>:8000/openapi.json`.
   - Postman automatically generates a full collection of every Kali MCP endpoint (`tool_health_post`, `tool_command_post`, `tool_nmap_post`, `tool_nikto_post`, `tool_gobuster_post`).
   - Run `POST http://<KALI_IP>:8000/command` with body `{"command": "timeout 10 whoami && hostname -I"}` → confirm `200 OK` with real stdout!
3. **Test 3 — Verify Kaggle `2× T4` Model Endpoint (`POST`):**
   - **URL:** `https://<your-kaggle-tunnel>.trycloudflare.com/v1/chat/completions`
   - **Headers:** `Content-Type: application/json` and `Authorization: Bearer cyber-<your-key>`
   - **Body (raw JSON):**
     ```json
     {
       "model": "tgtg343/Qwen3.8-27B-Cyber-v1",
       "messages": [{"role": "user", "content": "Explain CWE-639 IDOR and give a 2-line SQL fix."}],
       "temperature": 0.2,
       "max_tokens": 512
     }
     ```
   - **Expected:** `200 OK` containing both `reasoning_content` and `content` (~16–25 tok/s).
4. **Test 4 — Using Postman Alongside Qwen3.8 on Authorized API Labs:**
   - Capture or replay requests against your authorized REST/OWASP API testing lab in Postman (inspecting status codes, JWTs, headers, and JSON payloads), then paste the exact request/response or lab URL into Open WebUI so `Qwen3.8-27B-Cyber-v1` audits business logic, authorization (`CWE-639`), input validation (`CWE-20`), and race conditions (`CWE-362`), and generates patched backend code.

#### B. Testing on Authorized **PortSwigger Web Security Academy** / **OWASP** Labs in Open WebUI
1. Open a **New Chat** → select your **`Qwen3.8-27B-Cyber-MCP`** preset (verify `kali` tool badge shows `1`).
2. **First sanity prompt (10 sec):**
   ```text
   Call tool_health_post to confirm the Kali server is healthy, then list every connected Kali MCP tool and when to use each one.
   ```
3. **Run an Authorized Web Lab (fill in your active lab URL & title from [`prompts/PROMPT_TEMPLATES.md`](./prompts/PROMPT_TEMPLATES.md)):**
   ```text
   Authorized Web Security Lab (USE CONNECTED KALI MCP TOOLS):
   - Lab URL: <PASTE_LAB_URL>
   - Lab Title: <PASTE_LAB_TITLE>
   - Provided Credentials (if any): <NONE or username:password>
   - Lab Objective: <1-2 sentences describing the lab goal>

   Mandatory MCP Execution Rules:
   - Actively invoke the connected Kali MCP tools (`tool_command_post`, etc.) yourself at every step — do NOT just print commands for me.
   - Step 1: Call `tool_command_post` with `timeout 20 curl -sS -i` (bounded output) to inspect headers, parameters, forms, cookies, and any lab hint string.
   - Do NOT run nmap, nikto, or gobuster on single HTTPS web-app labs.
   - Inspect exact HTTP status codes and response bodies before each next step, check final lab completion status, and finish with:
     (1) Commands Executed, (2) Verbatim Raw Evidence, (3) Root Cause & CWE/OWASP Mapping, (4) Defensive Server-Side Fix.
   ```

---

<a id="quickstart"></a>
## 🚀 Quick Start (Verified Working End-to-End)

### Step 1 — Launch `Qwen3.8-27B-Cyber-v1` on Free Kaggle (`GPU T4 x2`)
1. Open a new Kaggle Notebook → **Accelerator: `GPU T4 x2`** | **Internet: `ON`**.
2. Paste [`cloud-gpu/kaggle_server.py`](./cloud-gpu/kaggle_server.py) into 1 cell and click **Run** (~90 sec cold start).
3. Wait for **`100% END-TO-END VERIFIED LIVE!`** and copy the printed `Base URL` (`https://....trycloudflare.com/v1`) and `API Key` (`cyber-...`).

### Step 2 — Start Kali Tools Server & MCPO Bridge (Local Kali Linux)

```bash
# Terminal 1 — Start Kali Tools REST API Server (port 5000)
cd kali-server
python3 -m venv venv && source venv/bin/activate
pip install -r ../requirements.kali.txt
sudo ./venv/bin/python kali_server.py --port 5000
```

```bash
# Terminal 2 — Start MCPO OpenAPI Proxy (port 8000 -> always points to 127.0.0.1:5000!)
cd mcp-server
python3 -m venv venv && source venv/bin/activate
pip install -r ../requirements.mcp.txt mcpo
mcpo --port 8000 -- \
  $(pwd)/venv/bin/python $(pwd)/mcp_server.py \
  --server http://127.0.0.1:5000/
```
Verify in browser: `http://<YOUR_KALI_IP>:8000/docs` *(check Kali IP with `hostname -I`)*.

### Step 3 — Connect Inside Open WebUI
1. **Add Kaggle Model (`Admin Panel → Settings → Connections → OpenAI API → +`):**
   - **URL:** `https://<your-kaggle-tunnel>.trycloudflare.com/v1`
   - **API Key:** `cyber-<your-key>` → **Save**.
2. **Add Kali Tools (`Admin Panel → Settings → External Tools → +`):**
   - **Type:** **`OpenAPI`** *(NOT MCP Streamable HTTP!)*
   - **URL:** `http://<YOUR_KALI_IP>:8000`
   - **Auth:** **`None`** → **Save**.
3. **Create Preset (`Workspace → Models → + New Model`):**
   - **Base Model:** `tgtg343/Qwen3.8-27B-Cyber-v1`
   - **System Prompt:** Paste [`prompts/SYSTEM_PROMPT_MASTER.md`](./prompts/SYSTEM_PROMPT_MASTER.md)
   - **Params:** `Temperature = 0.2` · `Top P = 0.9` · `num_ctx = 32768` · `Max Tokens = 4096` · `Function Calling = Native`
   - **Tools:** Check **`kali`** → **Save & Create**.
4. Open a **New Chat**, paste a fill-in-the-blank prompt from [`prompts/PROMPT_TEMPLATES.md`](./prompts/PROMPT_TEMPLATES.md), and run against an authorized lab!

<details>
<summary><strong>Alternative Runtimes: vLLM (80 GB GPU), 5ire GUI, and OpenCode CLI</strong></summary>

```bash
# 1. Full 16-bit BF16 via vLLM (80 GB A100/H100)
vllm serve tgtg343/Qwen3.8-27B-Cyber-v1 \
  --enable-auto-tool-choice \
  --tool-call-parser qwen3_coder \
  --reasoning-parser qwen3

# 2. Local GGUF via Ollama
ollama run hf.co/tgtg343/Qwen3.8-27B-Cyber-v1:Q4_K_M
```
- **OpenCode Headless Terminal MCP:** Drop [`cloud-gpu/opencode.json`](./cloud-gpu/opencode.json) into `~/.config/opencode/opencode.json`.
- **5ire Desktop Client:** Add Kaggle under **Providers → OpenAI** and official `mcp-server --server http://127.0.0.1:5000` under **Tools → + Local**.

</details>

---

<a id="repo-map"></a>
## 📁 Repository Structure

| Directory | Contents |
| :--- | :--- |
| [`kali-server/`](./kali-server/) | Flask REST API (`port 5000`) wrapping real Kali security tools (`api/`, `core/`, `tools/`, `utils/`) |
| [`mcp-server/`](./mcp-server/) | Official MCP `stdio` server (`mcp_server.py`) bridging MCP clients / `mcpo` to `kali-server` |
| [`cloud-gpu/`](./cloud-gpu/) | Free Kaggle `2× T4` CUDA `llama-server` launcher (`kaggle_server.py`), DIY GGUF converter & `opencode.json` |
| [`prompts/`](./prompts/) | Production [`SYSTEM_PROMPT_MASTER.md`](./prompts/SYSTEM_PROMPT_MASTER.md) & MCP-active [`PROMPT_TEMPLATES.md`](./prompts/PROMPT_TEMPLATES.md) |
| [`benchmarks/`](./benchmarks/) | Reproducible 1,000-Q official evaluation script, PNG chart generators & 14-paper [`VERIFIED_COMPARISON_TABLE.md`](./benchmarks/VERIFIED_COMPARISON_TABLE.md) |
| [`hf_space/`](./hf_space/) | Deployable Gradio Web Chat UI for Hugging Face Spaces |
| [`tests/`](./tests/) | Dockerized test environment & `pytest` suite for `kali-server` modules |
| [`docs/`](./docs/) | Kali MCP architecture, usage guide, tool reference, streaming docs, WSL networking & upstream MIT license |
| `requirements*.txt` | Exact Python dependencies (`requirements.kali.txt`, `requirements.mcp.txt`, `requirements.txt`) |
| [`assets/`](./assets/) | 7 visual PNGs (live HF page screenshot + dark/light hardware pipeline, 1,000-Q dashboard & SOTA comparison) |

---

<a id="license"></a>
## ⚠️ Authorized Use & License

> **Responsible Use Notice:** `Qwen3.8-27B-Cyber-v1` is a domain-specialized cybersecurity LLM with reduced false-refusal behavior for dual-use security workflows. This repository and model are intended **strictly for authorized Capture The Flag (CTF) labs, PortSwigger Web Security Academy, OWASP Juice Shop, Hack The Box, TryHackMe, defensive source-code auditing, and explicitly authorized targets**. Never run security tools against any system without explicit written permission.

- **License:** Apache-2.0 ([`LICENSE`](./LICENSE)).
- **Third-Party Attribution:** `kali-server/` and `mcp-server/` build upon `MCP-Kali-Server` (MIT License — preserved in [`docs/MCP_Kali_Server_upstream_LICENSE.txt`](./docs/MCP_Kali_Server_upstream_LICENSE.txt)).
