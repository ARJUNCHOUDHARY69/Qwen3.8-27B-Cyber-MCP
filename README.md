<div align="center">

# 🛡️ Qwen3.8-27B-Cyber-MCP (ARTL)

### Domain-Specialized 27B Hybrid-Attention Cybersecurity LLM + Kali Linux MCP Orchestration

[![Hugging Face Model](https://img.shields.io/badge/%F0%9F%A4%97%20Hugging%20Face-tgtg343%2FQwen3.8--27B--Cyber--v1-ffd21e?style=flat-square)](https://huggingface.co/tgtg343/Qwen3.8-27B-Cyber-v1)
[![GitHub Repo](https://img.shields.io/badge/GitHub-ARJUNCHOUDHARY69%2FQwen3.8--27B--Cyber--MCP-181717?style=flat-square&logo=github)](https://github.com/ARJUNCHOUDHARY69/Qwen3.8-27B-Cyber-MCP)
[![GGUF Q4_K_M](https://img.shields.io/badge/GGUF-Q4__K__M%20(15.59%20GiB)-0ea5e9?style=flat-square)](https://huggingface.co/tgtg343/Qwen3.8-27B-Cyber-v1/blob/main/Qwen3.8-27B-Cyber-v1-Q4_K_M.gguf)
[![MMLU Security](https://img.shields.io/badge/MMLU--CompSec-88.0%25-10b981?style=flat-square)](#-verified-1000-question-benchmark-results)
[![Cyber Avg](https://img.shields.io/badge/Cyber%20MCQ%20Avg-82.83%25-6366f1?style=flat-square)](#-verified-sota-comparison)
[![ARC-Challenge](https://img.shields.io/badge/ARC--Challenge-97.0%25-8b5cf6?style=flat-square)](#-verified-1000-question-benchmark-results)
[![MCP Ready](https://img.shields.io/badge/Protocol-Kali%20Linux%20MCP%20%2B%20MCPO-f59e0b?style=flat-square)](#-quick-start-free-kaggle-2x-t4--local-kali-mcp--open-webui)
[![License](https://img.shields.io/badge/License-Apache--2.0%20%2F%20MIT-22c55e?style=flat-square)](./LICENSE)

<p>
  <a href="https://huggingface.co/tgtg343/Qwen3.8-27B-Cyber-v1">🤗 Hugging Face Model</a> •
  <a href="#-architecture-artl-5-layer-stack">Architecture</a> •
  <a href="#-verified-1000-question-benchmark-results">Benchmarks</a> •
  <a href="#-quick-start-free-kaggle-2x-t4--local-kali-mcp--open-webui">Quick Start</a> •
  <a href="#-repository-structure">Repo Map</a> •
  <a href="#-team--citation">Team & Citation</a>
</p>

</div>

---

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/cyber_v1_overview_dark.png">
  <source media="(prefers-color-scheme: light)" srcset="./assets/cyber_v1_overview_light.png">
  <img alt="Qwen3.8-27B-Cyber-v1 1,000-Question Verified Benchmark Dashboard" src="./assets/cyber_v1_overview_dark.png" width="100%">
</picture>

---

## 🎯 Overview

**ARTL × Qwen3.8-27B-Cyber-v1** unites our fine-tuned **27B hybrid-attention cybersecurity reasoning model** with the **ARTL** modular **Kali Linux Model Context Protocol (MCP)** platform.

Instead of relying on closed paid cloud APIs or brittle copy-paste workflows, this project lets security students, CTF players, and AppSec engineers connect an open-weight, domain-specialized 27B reasoning LLM directly to real Kali Linux security tools through **Open WebUI + MCPO + Kali MCP Server** — even on **free Kaggle `2× Tesla T4` GPUs** with a **32K context window**.

### 🤗 Live Model Weights on Hugging Face
All model weights (both **16-bit BF16** and **Q4_K_M GGUF**) live in a single Hugging Face repository:

| Format | Precision & Size | Direct Link | Best For |
| :--- | :---: | :--- | :--- |
| **Full Merged Safetensors** | 16-bit BF16 (`12 shards`, `50.97 GB`) | [`tgtg343/Qwen3.8-27B-Cyber-v1`](https://huggingface.co/tgtg343/Qwen3.8-27B-Cyber-v1) | `vLLM`, `transformers`, A100/H100 serving, further fine-tuning |
| **Quantized GGUF** | `Q4_K_M` (`1 file`, `15.59 GiB`) | [`Qwen3.8-27B-Cyber-v1-Q4_K_M.gguf`](https://huggingface.co/tgtg343/Qwen3.8-27B-Cyber-v1/blob/main/Qwen3.8-27B-Cyber-v1-Q4_K_M.gguf) | Free Kaggle `2× T4` (`llama-server`), Ollama, LM Studio, 24 GB local GPUs |

**Instant 1-Line Ollama Run:**
```bash
ollama run hf.co/tgtg343/Qwen3.8-27B-Cyber-v1:Q4_K_M
```

---

## 🏗️ Architecture: ARTL 5-Layer Stack

```mermaid
flowchart LR
    U["Operator (Human Approval)"] --> UI["Layer 1: Open WebUI (Chat + Native Tool UI)"]
    UI -->|"OpenAI API (HTTPS)"| LLM["Layer 2: Qwen3.8-27B-Cyber-v1\n(Kaggle 2xT4 llama-server / vLLM / Ollama)"]
    UI -->|"OpenAPI HTTP :8000"| MCPO["Layer 3: MCPO Bridge\n(MCP-to-OpenAPI Proxy)"]
    MCPO -->|"MCP stdio"| MCP["Layer 4: Kali MCP Server\n(mcp-server/mcp_server.py)"]
    MCP -->|"REST API :5000"| KALI["Layer 5: Kali Tools API Server\n(kali-server/kali_server.py)"]
    KALI -->|"nmap / nikto / gobuster / curl"| TGT["Authorized Lab Targets\n(PortSwigger, OWASP Juice Shop, HTB, Local VM)"]
```

- **Base Model:** [`Qwen/Qwen3.8-27B`](https://huggingface.co/Qwen/Qwen3.8-27B) — 64-layer hybrid architecture (**48 Gated DeltaNet linear-attention + 16 Gated Full-Attention layers**), yielding 4× smaller KV-cache footprint (`64 KB/token` in FP16) than standard Transformers.
- **Fine-Tuning Method:** Architecture-aware 4-bit QLoRA (`r=16`, `lora_alpha=32`, frozen vision encoder, assistant-only loss masking) trained on **8,000 deduplicated cybersecurity instruction/pentesting/HackerOne/OWASP rows** on 1× NVIDIA A100-SXM4-80GB, merged cleanly back to full BF16 (`12/12` shards).
- **Governance by Design:** Strict separation of **verbatim raw tool evidence** vs. **AI interpretation**, explicit authorized lab scope, bounded command timeouts, and operator control.

---

## 📊 Verified 1,000-Question Benchmark Results

Evaluated across **7 official unseen benchmarks (1,000 total questions)** using exact 1-pass calibrated ChatML log-probability scoring (`enable_thinking=False`, 4-bit NF4 across 2× Tesla T4 GPUs, Peak VRAM `[8.27, 9.37] GB`, 0 CPU offload — reproducible via [`benchmarks/hf_official_cyber_benchmark.py`](./benchmarks/hf_official_cyber_benchmark.py)):

| Benchmark | Protocol | Items | Accuracy | Avg Confidence |
| :--- | :---: | :---: | :---: | :---: |
| **MMLU Computer Security** (`cais/mmlu`) | 5-shot | 100 *(full)* | **88.00%** | 86.7% |
| **SecBench (English MCQ)** (`secbench-hf/SecBench`) | 0-shot | 200 | **85.00%** | 82.9% |
| **CTI-Bench (MCQ)** (`RISys-Lab/.../cti-mcq`) | 0-shot | 200 | **75.50%** | 74.0% |
| **★ Cybersecurity MCQ Average** | — | **500** | **82.83%** | — |
| MMLU College Computer Science (`cais/mmlu`) | 5-shot | 100 *(full)* | **83.00%** | 81.3% |
| MMLU High School CS (`cais/mmlu`) | 5-shot | 100 *(full)* | **96.00%** | 90.5% |
| ARC-Challenge (`allenai/ai2_arc`, 4-choice Regime A) | 5-shot | 200 | **97.00%** | 94.4% |
| **★ Overall 6-Benchmark MCQ Average** | — | **900** | **87.42%** | — |
| **PrimeVul Paired C/C++ Test** (`50` vuln + `50` patched) | 0-shot 1-pass | 100 *(50 pairs)* | **Acc 52.0% · Prec 75.0% · FPR 2.0% · P-C 4.0% · P-R 0.0%** | — |

### 📈 Verified SOTA Comparison

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/cyber_v1_sota_comparison_dark.png">
  <source media="(prefers-color-scheme: light)" srcset="./assets/cyber_v1_sota_comparison_light.png">
  <img alt="Verified SOTA Cybersecurity Comparison Table" src="./assets/cyber_v1_sota_comparison_dark.png" width="100%">
</picture>

> *See [`benchmarks/VERIFIED_COMPARISON_TABLE.md`](./benchmarks/VERIFIED_COMPARISON_TABLE.md) for the complete 14-paper primary-source audit, 95% Wilson confidence intervals, and full protocol caveats (`n=200` subsets, 4-bit NF4 Thinking OFF vs. published BF16/API full splits; unmodified base `Qwen/Qwen3.8-27B` has no publicly reported cyber MCQ scores).*

---

## 🚀 Quick Start: Free Kaggle `2× T4` + Local Kali MCP + Open WebUI

Run the full **ARTL × Qwen3.8-27B-Cyber-v1** stack for **$0 (free)** in under 3 minutes:

### Step 1 — Launch `Qwen3.8-27B-Cyber-v1` on Free Kaggle (`GPU T4 x2`)
1. Open a new Kaggle Notebook → **Accelerator: `GPU T4 x2`** | **Internet: `ON`**.
2. Paste [`cloud-gpu/kaggle_server.py`](./cloud-gpu/kaggle_server.py) into 1 cell and run (~90s cold start).
3. It downloads the `15.59 GiB` GGUF, starts native CUDA `llama-server` (`32,768` context, `--jinja`, `--reasoning-format deepseek`), runs an end-to-end Cloudflare self-test, and prints:
   ```text
   Base URL : https://<random>.trycloudflare.com/v1
   API Key  : cyber-<random>
   Model    : tgtg343/Qwen3.8-27B-Cyber-v1
   ```

### Step 2 — Start Kali Tools API Server & MCPO Bridge (Local Kali Linux)
```bash
# Terminal 1: Start Kali Linux Tools REST API Server (port 5000)
cd kali-server
python3 -m venv venv && source venv/bin/activate
pip install flask requests
sudo ./venv/bin/python kali_server.py --port 5000
```
```bash
# Terminal 2: Start MCPO (MCP-to-OpenAPI Bridge on port 8000)
cd mcp-server
python3 -m venv venv && source venv/bin/activate
pip install mcp requests mcpo
mcpo --port 8000 -- \
  $(pwd)/venv/bin/python $(pwd)/mcp_server.py \
  --server http://127.0.0.1:5000/
```
Verify in your browser: `http://<YOUR_KALI_IP>:8000/docs` loads the Swagger Kali tool endpoints.

### Step 3 — Connect Both Inside Open WebUI
1. **Model Provider (`Admin Panel → Settings → Connections → OpenAI API → +`):**
   - **URL:** `https://<your-kaggle-tunnel>.trycloudflare.com/v1`
   - **API Key:** `cyber-<your-key>` → **Save**.
2. **Kali MCP Tools (`Admin Panel → Settings → External Tools → +`):**
   - **Type:** `OpenAPI`
   - **URL:** `http://<YOUR_KALI_IP>:8000`
   - **Auth:** `None` → **Save**.
3. **Create Your ARTL Model Preset (`Workspace → Models → + New Model`):**
   - **Base Model:** `tgtg343/Qwen3.8-27B-Cyber-v1`
   - **System Prompt:** Copy from [`prompts/SYSTEM_PROMPT_MASTER.md`](./prompts/SYSTEM_PROMPT_MASTER.md)
   - **Parameters:** `Temperature = 0.2`, `Top P = 0.9`, `num_ctx = 32768`, `Max Tokens = 4096`, `Function Calling = Native`
   - **Tools:** Check **`kali`** → **Save & Create**.
4. Start a **New Chat** using [`prompts/PROMPT_TEMPLATES.md`](./prompts/PROMPT_TEMPLATES.md) against an authorized PortSwigger / OWASP Juice Shop / HTB lab!

### Alternative: Serve Locally with `vLLM` (80 GB GPU) or `OpenCode`
```bash
# vLLM (Full BF16 from Hugging Face)
vllm serve tgtg343/Qwen3.8-27B-Cyber-v1 \
  --enable-auto-tool-choice \
  --tool-call-parser qwen3_coder \
  --reasoning-parser qwen3
```
*(See [`cloud-gpu/opencode.json`](./cloud-gpu/opencode.json) for headless terminal MCP setup via OpenCode.)*

---

## 📁 Repository Structure

| Path | Description |
| :--- | :--- |
| [`kali-server/`](./kali-server/) | Flask REST API server (`port 5000`) wrapping Kali Linux security tools |
| [`mcp-server/`](./mcp-server/) | Model Context Protocol (MCP) stdio bridge connecting to `kali-server` |
| [`cloud-gpu/`](./cloud-gpu/) | Free Kaggle `2× T4` CUDA `llama-server` script, DIY GGUF builder & OpenCode config |
| [`prompts/`](./prompts/) | Production ARTL / Master System Prompts & MCP-active lab prompt templates |
| [`benchmarks/`](./benchmarks/) | Reproducible 1,000-Q official benchmark suite, chart generators & 14-paper SOTA audit |
| [`hf_space/`](./hf_space/) | Deployable Gradio Chat UI for Hugging Face Spaces |
| [`docs/`](./docs/) | Kali MCP setup, streaming, tool summary & upstream MIT license |
| [`assets/`](./assets/) | Dark & light mode benchmark and SOTA comparison PNG charts |

---

## ⚠️ Authorized Use & Responsible Disclosure

> **Notice:** `Qwen3.8-27B-Cyber-v1` is a domain-specialized cybersecurity research model with reduced false-refusal behavior on dual-use security workflows. This repository and model are intended **strictly for authorized Capture The Flag (CTF) competitions, educational training labs (PortSwigger Academy, OWASP Juice Shop, Hack The Box, TryHackMe), defensive code auditing, and explicitly scoped security assessments**. Never run security tools against targets without explicit written authorization.

---

## 👥 Team & Citation

Developed at **School of Computing Science and Engineering (Cyber Security & Digital Forensics), VIT Bhopal University**:
- **Authors:** Arjun Choudhary (`23BCY10160`), Ayush Ranjan (`23BCY10174`), Ayush Mishra (`23BCY10279`), Sudhanshu Kumar (`23BCY10341`), Priyanshu Kumar (`23BCY10230`)
- **Project Supervisor:** Dr. S. Muthusundari · **Program Chair:** Dr. Ajay Kumar Phulre
- **Upstream Attribution:** `kali-server/` and `mcp-server/` build upon the open-source `MCP-Kali-Server` project (MIT License — see [`docs/MCP_Kali_Server_upstream_LICENSE.txt`](./docs/MCP_Kali_Server_upstream_LICENSE.txt)).

```bibtex
@misc{artl_qwen38_cyber_v1_2026,
  title  = {ARTL x Qwen3.8-27B-Cyber-v1: Hybrid-Attention QLoRA Cybersecurity LLM with Kali Linux MCP Orchestration},
  author = {Choudhary, Arjun and Ranjan, Ayush and Mishra, Ayush and Kumar, Sudhanshu and Kumar, Priyanshu},
  year   = {2026},
  url    = {https://huggingface.co/tgtg343/Qwen3.8-27B-Cyber-v1}
}
```
