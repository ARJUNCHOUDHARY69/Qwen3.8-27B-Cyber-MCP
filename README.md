<div align="center">

# 🛡️ Qwen3.8-27B-Cyber-MCP

### Uncensored Domain-Specialized 27B Hybrid-Attention Cybersecurity LLM + Kali Linux MCP Orchestration

[![Hugging Face Model](https://img.shields.io/badge/%F0%9F%A4%97%20Hugging%20Face-tgtg343%2FQwen3.8--27B--Cyber--v1-ffd21e?style=flat-square)](https://huggingface.co/tgtg343/Qwen3.8-27B-Cyber-v1)
[![Alignment](https://img.shields.io/badge/Alignment-Uncensored%20(Lab%20Use)-ef4444?style=flat-square)](#license)
[![GGUF Q4_K_M](https://img.shields.io/badge/GGUF-Q4__K__M%20(15.59%20GiB)-0ea5e9?style=flat-square)](https://huggingface.co/tgtg343/Qwen3.8-27B-Cyber-v1/blob/main/Qwen3.8-27B-Cyber-v1-Q4_K_M.gguf)
[![MMLU Security](https://img.shields.io/badge/MMLU--CompSec-88.0%25-10b981?style=flat-square)](#benchmarks)
[![Cyber Avg](https://img.shields.io/badge/Cyber%20Avg-82.83%25-6366f1?style=flat-square)](#benchmarks)
[![ARC-Challenge](https://img.shields.io/badge/ARC--Challenge-97.0%25-8b5cf6?style=flat-square)](#benchmarks)
[![License](https://img.shields.io/badge/License-Apache--2.0%20%2F%20MIT-22c55e?style=flat-square)](#license)

<p>
  <a href="https://huggingface.co/tgtg343/Qwen3.8-27B-Cyber-v1">Hugging Face</a> •
  <a href="#architecture">Architecture</a> •
  <a href="#training">Training</a> •
  <a href="#hardware">Hardware</a> •
  <a href="#benchmarks">Benchmarks</a> •
  <a href="#how-to-use">How to Use</a> •
  <a href="#repo-map">Repo Map</a>
</p>

</div>

---

## 🤗 Live Model Weights (Hugging Face)

<a href="https://huggingface.co/tgtg343/Qwen3.8-27B-Cyber-v1">
  <img alt="Live Hugging Face Model Page — tgtg343/Qwen3.8-27B-Cyber-v1" src="./assets/hf_model_page.png" width="100%">
</a>

| Format | Size & Precision | Link | Runtime |
| :--- | :---: | :--- | :--- |
| **Full Merged Safetensors** | 16-bit BF16 (`12 shards`, `50.97 GB`) | [`tgtg343/Qwen3.8-27B-Cyber-v1`](https://huggingface.co/tgtg343/Qwen3.8-27B-Cyber-v1) | `vLLM` / `transformers` (80 GB GPU) |
| **Quantized GGUF** | `Q4_K_M` (`1 file`, `15.59 GiB`) | [`Qwen3.8-27B-Cyber-v1-Q4_K_M.gguf`](https://huggingface.co/tgtg343/Qwen3.8-27B-Cyber-v1/blob/main/Qwen3.8-27B-Cyber-v1-Q4_K_M.gguf) | Free Kaggle `2× T4` (`llama-server`), Ollama, LM Studio |

```bash
ollama run hf.co/tgtg343/Qwen3.8-27B-Cyber-v1:Q4_K_M
```

---

<a id="architecture"></a>
## 🏗️ Architecture

```mermaid
flowchart LR
    UI["Open WebUI\n(Native Tool Calling)"] <-->|"HTTPS /v1"| GPU["Kaggle 2x T4\nllama-server (32K)"]
    UI <-->|"OpenAPI :8000"| MCPO["MCPO Proxy\n(:8000)"]
    MCPO <-->|"stdio"| MCP["mcp_server.py\n(MCP Bridge)"]
    MCP <-->|"127.0.0.1:5000"| KALI["kali_server.py\n(Flask API)"]
    KALI <-->|"nmap / curl / nikto"| LAB["Authorized Lab"]
```

- **Hybrid 3:1 Backbone (`Qwen/Qwen3.8-27B`):** 64 layers = **48 Gated DeltaNet** linear-attention (`O(1)` state) + **16 Full-Attention GQA** (`4` KV heads, `256` dim) → only **`64 KB/token`** FP16 KV cache (**4× smaller KV** → 32K context fits in just `2.0 GiB` total across `2× T4`).
- **QLoRA Fine-Tune:** Vision encoder frozen; all 64 LLM layers adapted (`r=16, α=32`, assistant-only loss masking) on **8,000 audited cyber rows** (`Trendyol` 78.4%, `Pentesting` 12.5%, `HackerOne` 8.8%, `OWASP` 0.3%) and merged back to full BF16 (`50.97 GB`) + `Q4_K_M` GGUF (`15.59 GiB`).
- **Kali MCP Execution Chain:** `Open WebUI` sends OpenAPI requests to `mcpo (:8000)` → `mcp_server.py` (`stdio` JSON-RPC) → `kali_server.py (:5000)` → executes bounded Kali tools (`nmap`, `curl`, `python3`, `nikto`, `gobuster`, `sqlmap`) and returns raw `{stdout, stderr, return_code}` back to `Qwen3.8` for CWE analysis & remediation.
- **Alignment Note:** `Qwen3.8-27B-Cyber-v1` is **uncensored / reduced-refusal** on authorized dual-use cybersecurity & CTF workflows (evaluated via refusal-rate vs. KL-divergence tradeoff before SFT; strictly intended for authorized labs).

---

<a id="training"></a>
## 🏋️ How We Trained (Short Reproducible Pipeline)

```bash
# 1. Verify A100-80GB GPU & create clean Python environment
nvidia-smi
python3 -m venv venv && source venv/bin/activate
pip install torch torchvision unsloth trl bitsandbytes datasets

# 2. Build the 8,000-row deduplicated Cyber + Distillation corpus (cyber_distill_8k.jsonl)
python3 training/build_dataset_8k.py

# 3. Run 4-bit QLoRA (r=16, a=32, 500 steps, ~51 min on A100-80GB) & merge to 16-bit BF16
python3 training/train_qlora_a100.py

# 4. Run post-training sanity tests (CWE-120, CWE-639, CTF XOR) + unseen PrimeVul check
python3 training/test_model.py
```

- **All-in-One Walkthrough Notebook:** [`notebooks/Qwen3.8_27B_Cyber_v1_Full_Pipeline.ipynb`](./notebooks/Qwen3.8_27B_Cyber_v1_Full_Pipeline.ipynb) *(all 7 stages combined in 1 `.ipynb` for easy review & demos!)*
- **Training Scripts:** [`training/build_dataset_8k.py`](./training/build_dataset_8k.py) · [`training/train_qlora_a100.py`](./training/train_qlora_a100.py) · [`training/test_model.py`](./training/test_model.py)
- **GGUF Quantization (`Q4_K_M`, `15.59 GiB`):** Built from the merged BF16 checkpoint via [`cloud-gpu/kaggle_diy_gguf_q4km.py`](./cloud-gpu/kaggle_diy_gguf_q4km.py).

---

<a id="hardware"></a>
## 🖥️ Hardware Used

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/hardware_pipeline_dark.png">
  <source media="(prefers-color-scheme: light)" srcset="./assets/hardware_pipeline_light.png">
  <img alt="Hardware & Compute Pipeline" src="./assets/hardware_pipeline_dark.png" width="100%">
</picture>

| Stage | Hardware | Specs | Key Result |
| :--- | :--- | :--- | :--- |
| **1. QLoRA Training** | **NVIDIA A100-SXM4-80GB** | 80 GB VRAM · 167 GB RAM | `116.7M / 27.47B` (`0.42%`) trained · 500 steps (~51 min) → `50.97 GB` BF16 |
| **2. 4-Bit Prototyping** | **NVIDIA L4** | 24 GB VRAM (1 GPU) | Single-GPU 4-bit inference & Gradio testing (`0` CPU offload) |
| **3. 1,000-Q Eval** | **Free Kaggle `2× T4`** | 30 GB VRAM · 30 GB RAM | 2-disk split, Peak `[8.27, 9.37] GB`, 64.75 min (**$0**) |
| **4. GGUF Build** | **Free Kaggle CPU** | 4 vCPU · 30 GB RAM | `llama.cpp --remote` (`0 GB` cached) → `15.59 GiB Q4_K_M` |
| **5. Live Cloud MCP** | **Free Kaggle `2× T4`** | 30 GB VRAM · `llama-server` | ~90s boot · **~16–25 tok/s** · **32K ctx** (`~9.8 GB/T4`, **$0/hr**) |

<table>
  <tr>
    <td width="50%" align="center">
      <img src="./assets/training_qlora_a100.png" alt="A100-80GB QLoRA Training Run Log" width="100%"/>
      <br/><sub><b>A100-80GB QLoRA Run:</b> 116.7M / 27.47B (0.42%) · 500 steps (~51 min) · Loss 1.42 → 0.87+</sub>
    </td>
    <td width="50%" align="center">
      <img src="./assets/kl_refusal_tradeoff.png" alt="Refusal vs KL-Divergence Pareto Evaluation Log" width="100%"/>
      <br/><sub><b>Alignment Diagnostics:</b> Refusal-rate vs. KL-divergence Pareto tradeoff log</sub>
    </td>
  </tr>
</table>

---

<a id="benchmarks"></a>
## 📊 Verified 1,000-Question Benchmarks & SOTA Comparison

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/cyber_v1_overview_dark.png">
  <source media="(prefers-color-scheme: light)" srcset="./assets/cyber_v1_overview_light.png">
  <img alt="1,000-Question Verified Benchmark Dashboard" src="./assets/cyber_v1_overview_dark.png" width="100%">
</picture>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/cyber_v1_sota_comparison_dark.png">
  <source media="(prefers-color-scheme: light)" srcset="./assets/cyber_v1_sota_comparison_light.png">
  <img alt="Verified SOTA Comparison Table" src="./assets/cyber_v1_sota_comparison_dark.png" width="100%">
</picture>

> **Key Numbers (Kaggle `2× T4`, 4-bit NF4, Thinking OFF):** **88.00%** MMLU Computer Security (`n=100`) · **85.00%** SecBench EN (`n=200`) · **75.50%** CTI-Bench MCQ (`n=200`) → **82.83% Cyber Avg** · **97.00%** ARC-Challenge (`n=200`) · **PrimeVul Paired (`50` pairs):** `Acc 52.0%`, `Prec 75.0%`, `FPR 2.0%`, `P-C 4.0%`, `P-R 0.0%`.  
> Full 14-paper primary-source audit, CIs & protocol caveats: [`benchmarks/VERIFIED_COMPARISON_TABLE.md`](./benchmarks/VERIFIED_COMPARISON_TABLE.md) · Script: [`benchmarks/hf_official_cyber_benchmark.py`](./benchmarks/hf_official_cyber_benchmark.py).

---

<a id="how-to-use"></a>
## 📖 How to Use (Kaggle GPU + Kali MCP + Open WebUI)

### 1. Start Free Kaggle `2× T4` Cloud Server
1. Open [kaggle.com/code](https://www.kaggle.com/code) → **New Notebook** → **Accelerator: `GPU T4 x2`** | **Internet: `ON`**.
2. Paste [`cloud-gpu/kaggle_server.py`](./cloud-gpu/kaggle_server.py) into Cell 1 and run (~90s boot).
3. Wait for **`100% END-TO-END VERIFIED LIVE!`** and copy the printed **`Base URL`** (`https://....trycloudflare.com/v1`) and **`API Key`** (`cyber-...`).

### 2. Set Up Kali Linux IP, Routing & MCP Bridge
Check your Kali IP (`hostname -I`, e.g., `192.168.1.13`), unzip [`MCP-Kali-Server.zip`](./MCP-Kali-Server.zip), and start both terminals:

```bash
# Terminal 1 — Kali Tools REST API (port 5000)
unzip MCP-Kali-Server.zip && cd MCP-Kali-Server/kali-server
python3 -m venv venv && source venv/bin/activate
pip install -r ../requirements.kali.txt
sudo ./venv/bin/python kali_server.py --port 5000
```

```bash
# Terminal 2 — MCPO OpenAPI Bridge (port 8000 -> ALWAYS point to 127.0.0.1:5000!)
cd MCP-Kali-Server/mcp-server
python3 -m venv venv && source venv/bin/activate
pip install -r ../requirements.mcp.txt mcpo
mcpo --port 8000 -- $(pwd)/venv/bin/python $(pwd)/mcp_server.py --server http://127.0.0.1:5000/
```

- **Routing Rule:** Always pass `--server http://127.0.0.1:5000/` to `mcpo` (so Wi-Fi DHCP IP changes never cause `No route to host`). Point Open WebUI to `http://<KALI_IP>:8000` *(or `http://127.0.0.1:8000` on same PC; allow `sudo ufw allow 8000/tcp` if firewall is active)*.
- **Quick Check:** `curl http://127.0.0.1:5000/health` (on Kali) and `http://<KALI_IP>:8000/docs` (in browser) must both return `200 OK`.

### 3. Configure Open WebUI & Load System Prompt
1. **Model (`Admin Panel → Settings → Connections → OpenAI API → +`):** paste Kaggle **`Base URL`** + **`API Key`** → **Save**.
2. **Kali Tools (`Admin Panel → Settings → External Tools → +`):** set **Type = `OpenAPI`** *(NOT Streamable HTTP)*, **URL = `http://<KALI_IP>:8000`**, **Auth = `None`** → **Save**.
3. **Model Preset (`Workspace → Models → + New Model`):**
   - **Base Model:** `tgtg343/Qwen3.8-27B-Cyber-v1`
   - **System Prompt:** Copy from [`prompts/SYSTEM_PROMPT_MASTER.md`](./prompts/SYSTEM_PROMPT_MASTER.md)
   - **Params:** `Temperature = 0.2` · `Top P = 0.9` · `num_ctx = 32768` · `Max Tokens = 4096` · `Function Calling = Native`
   - **Tools:** Check **`kali`** → **Save & Create**.
   - *(Optional Web Search: **Admin Panel → Settings → Web Search** → `ddgs` or free `tavily`, Result Count = `3`.)*

### 4. Test with Postman & Authorized PortSwigger Labs
- **Postman Verification & API Labs:**
  1. `GET http://<KALI_IP>:5000/health` → confirm `"status": "healthy"`.
  2. **Import → Link** `http://<KALI_IP>:8000/openapi.json` into Postman to inspect/run every Kali MCP endpoint (`POST /command`, `/nmap`, `/nikto`).
  3. `POST https://<KAGGLE_TUNNEL>.trycloudflare.com/v1/chat/completions` (`Authorization: Bearer cyber-...`) → verify live inference & latency.
  4. Replay authorized REST/OWASP API lab requests in Postman and feed responses to `Qwen3.8-27B-Cyber-v1` for CWE + patch auditing.
- **PortSwigger / Web Labs (Open WebUI):** Start a New Chat with your preset, check health (`Call tool_health_post and list tools`), then use [`prompts/PROMPT_TEMPLATES.md`](./prompts/PROMPT_TEMPLATES.md) to run active step-by-step MCP verification (`curl`/`python3` with `timeout 20`, no `nmap`) → CWE root cause + server-side fix.

### Quick Troubleshooting
| Issue | Fix |
| :--- | :--- |
| `No route to host` on `:5000` | Restart `mcpo` with `--server http://127.0.0.1:5000/` |
| Open WebUI won't connect `:8000` | Switch External Tool **Type → `OpenAPI`** & check `/docs` |
| Model skips tools / acts unfocused | Set `Temperature = 0.2`, `Function Calling = Native`, `Max Tokens = 4096` |
| Cloudflare Error 1033 / CUDA OOM | Click **Run → Restart Session** on Kaggle & run [`cloud-gpu/kaggle_server.py`](./cloud-gpu/kaggle_server.py) |

---

<a id="repo-map"></a>
## 📁 Repository Structure

| Path | Description |
| :--- | :--- |
| [`MCP-Kali-Server.zip`](./MCP-Kali-Server.zip) | Complete Kali MCP Server bundle (`kali-server/`, `mcp-server/`, `requirements*.txt`, `tests/`, `docs/`) |
| [`notebooks/`](./notebooks/) | All-in-one [`Qwen3.8_27B_Cyber_v1_Full_Pipeline.ipynb`](./notebooks/Qwen3.8_27B_Cyber_v1_Full_Pipeline.ipynb) combining training, eval, GGUF & Kaggle MCP server |
| [`training/`](./training/) | End-to-end 8k dataset builder, A100-80GB QLoRA trainer & post-training test scripts |
| [`cloud-gpu/`](./cloud-gpu/) | Free Kaggle `2× T4` `llama-server` script ([`kaggle_server.py`](./cloud-gpu/kaggle_server.py)), GGUF builder & `opencode.json` |
| [`prompts/`](./prompts/) | [`SYSTEM_PROMPT_MASTER.md`](./prompts/SYSTEM_PROMPT_MASTER.md) & [`PROMPT_TEMPLATES.md`](./prompts/PROMPT_TEMPLATES.md) |
| [`benchmarks/`](./benchmarks/) | 1,000-Q eval script, PNG chart generators & [`VERIFIED_COMPARISON_TABLE.md`](./benchmarks/VERIFIED_COMPARISON_TABLE.md) |
| [`hf_space/`](./hf_space/) | Deployable Gradio Web UI for Hugging Face Spaces |
| [`assets/`](./assets/) | 9 PNGs (HF screenshot, A100 training & KL diagnostic logs + dark/light hardware, benchmark & SOTA dashboards) |

---

<a id="license"></a>
## ⚠️ Authorized Use & License

> **Notice:** `Qwen3.8-27B-Cyber-v1` is intended strictly for **authorized CTF labs, PortSwigger Web Security Academy, OWASP Juice Shop, Hack The Box, TryHackMe, defensive code auditing, and explicitly authorized targets**.

Apache-2.0 ([`LICENSE`](./LICENSE)). [`MCP-Kali-Server.zip`](./MCP-Kali-Server.zip) builds upon `MCP-Kali-Server` (MIT License inside archive).
