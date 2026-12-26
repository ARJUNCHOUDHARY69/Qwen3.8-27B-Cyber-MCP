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
        MCPO["MCPO Bridge (:8000)\nOpenAPI <-> MCP Proxy"]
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
    GPU-->>UI: reasoning_content (<think>) + tool_calls JSON
    UI->>MCPO: POST http://<KALI_IP>:8000/command (tool args)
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
