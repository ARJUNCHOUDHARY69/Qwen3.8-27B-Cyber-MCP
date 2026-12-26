<div align="center">

# 🛡️ Qwen3.8-27B-Cyber-MCP

### Uncensored 27B Hybrid-Attention Cybersecurity LLM + Kali Linux MCP Orchestration

[![Hugging Face](https://img.shields.io/badge/%F0%9F%A4%97%20Hugging%20Face-tgtg343%2FQwen3.8--27B--Cyber--v1-ffd21e?style=flat-square)](https://huggingface.co/tgtg343/Qwen3.8-27B-Cyber-v1)
[![Alignment](https://img.shields.io/badge/Alignment-Uncensored%20(Lab%20Use)-ef4444?style=flat-square)](#license)
[![GGUF Q4_K_M](https://img.shields.io/badge/GGUF-Q4__K__M%20(15.59%20GiB)-0ea5e9?style=flat-square)](https://huggingface.co/tgtg343/Qwen3.8-27B-Cyber-v1/blob/main/Qwen3.8-27B-Cyber-v1-Q4_K_M.gguf)
[![MMLU Security](https://img.shields.io/badge/MMLU--CompSec-88.0%25-10b981?style=flat-square)](#benchmarks)
[![Cyber Avg](https://img.shields.io/badge/Cyber%20Avg-82.83%25-6366f1?style=flat-square)](#benchmarks)
[![ARC-Challenge](https://img.shields.io/badge/ARC--Challenge-97.0%25-8b5cf6?style=flat-square)](#benchmarks)
[![License](https://img.shields.io/badge/License-Apache--2.0%20%2F%20MIT-22c55e?style=flat-square)](#license)

<p>
  <a href="https://huggingface.co/tgtg343/Qwen3.8-27B-Cyber-v1">Model</a> •
  <a href="#architecture">Architecture</a> •
  <a href="#training">Training & Hardware</a> •
  <a href="#benchmarks">Benchmarks</a> •
  <a href="#how-to-use">How to Use</a> •
  <a href="#repo-map">Files</a>
</p>

</div>

---

## 🤗 Model Weights

<a href="https://huggingface.co/tgtg343/Qwen3.8-27B-Cyber-v1">
  <img alt="Hugging Face — tgtg343/Qwen3.8-27B-Cyber-v1" src="./assets/hf_model_page.png" width="100%">
</a>

| Format | Size | Link | Best For |
| :--- | :---: | :--- | :--- |
| **BF16 Safetensors** | `50.97 GB` (`12` shards) | [`tgtg343/Qwen3.8-27B-Cyber-v1`](https://huggingface.co/tgtg343/Qwen3.8-27B-Cyber-v1) | `vLLM` / `transformers` (80 GB GPU) |
| **GGUF `Q4_K_M`** | `15.59 GiB` (`1` file) | [`Qwen3.8-27B-Cyber-v1-Q4_K_M.gguf`](https://huggingface.co/tgtg343/Qwen3.8-27B-Cyber-v1/blob/main/Qwen3.8-27B-Cyber-v1-Q4_K_M.gguf) | Free Kaggle `2× T4`, Ollama, LM Studio |

```bash
ollama run hf.co/tgtg343/Qwen3.8-27B-Cyber-v1:Q4_K_M
```

---

<a id="architecture"></a>
## 🏗️ Architecture

```mermaid
flowchart LR
    UI["Open WebUI\n(Native FC)"] <-->|"HTTPS /v1"| GPU["Kaggle 2x T4\nllama-server (32K)"]
    UI <-->|"OpenAPI :8000"| MCPO["MCPO Proxy\n(:8000)"]
    MCPO <-->|"stdio"| MCP["mcp_server.py"]
    MCP <-->|"127.0.0.1:5000"| KALI["kali_server.py"]
    KALI <-->|"CLI Tools"| LAB["Authorized Lab"]
```

- **Backbone (`Qwen/Qwen3.8-27B`):** 64 layers = **48 Gated DeltaNet** + **16 Full-Attention GQA** (`4` KV heads, `256` dim) → **`64 KB/tok` KV cache** (`4×` smaller KV → 32K context fits in `2.0 GiB` across `2× T4`).
- **Fine-Tune & Alignment:** Vision frozen; 4-bit QLoRA (`r=16, α=32`, `0.42%` trainable) on **8,000 deduplicated cyber rows**, merged to BF16 + `Q4_K_M` GGUF. **Uncensored / reduced-refusal** for authorized lab & CTF workflows.
- **Kali MCP Loop:** `Open WebUI → mcpo (:8000) → mcp_server.py → kali_server.py (:5000)` runs Kali CLI tools and returns `{stdout, stderr, return_code}` for CWE triage & patching.

---

<a id="training"></a>
<a id="hardware"></a>
## 🏋️ Training & Hardware

**All-in-One Walkthrough Notebook:** [`notebooks/Qwen3.8_27B_Cyber_v1_Full_Pipeline.ipynb`](./notebooks/Qwen3.8_27B_Cyber_v1_Full_Pipeline.ipynb) *(all 7 stages in one `.ipynb`)*

```bash
nvidia-smi && python3 -m venv venv && source venv/bin/activate
pip install torch torchvision unsloth trl bitsandbytes datasets
python3 training/build_dataset_8k.py    # 8,000-row Cyber + Reasoning corpus
python3 training/train_qlora_a100.py    # QLoRA (r=16, 500 steps, ~51 min A100-80GB) + BF16 merge
python3 training/test_model.py          # Sanity tests + unseen PrimeVul check
```

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/hardware_pipeline_dark.png">
  <source media="(prefers-color-scheme: light)" srcset="./assets/hardware_pipeline_light.png">
  <img alt="Hardware Pipeline: A100-80GB, L4, Kaggle 2x T4, CPU GGUF" src="./assets/hardware_pipeline_dark.png" width="100%">
</picture>

<table>
  <tr>
    <td width="50%" align="center">
      <img src="./assets/training_qlora_a100.png" alt="A100-80GB QLoRA Log" width="100%"/>
      <br/><sub><b>A100-80GB QLoRA:</b> 116.7M/27.47B (0.42%) · 500 steps (~51m) · Loss 1.42 → 0.87+</sub>
    </td>
    <td width="50%" align="center">
      <img src="./assets/kl_refusal_tradeoff.png" alt="Refusal vs KL-Divergence Log" width="100%"/>
      <br/><sub><b>Alignment Diagnostics:</b> Refusal-rate vs. KL-divergence Pareto log</sub>
    </td>
  </tr>
</table>

---

<a id="benchmarks"></a>
## 📊 Verified 1,000-Q Benchmarks & SOTA

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/cyber_v1_overview_dark.png">
  <source media="(prefers-color-scheme: light)" srcset="./assets/cyber_v1_overview_light.png">
  <img alt="1,000-Question Benchmark Dashboard" src="./assets/cyber_v1_overview_dark.png" width="100%">
</picture>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/cyber_v1_sota_comparison_dark.png">
  <source media="(prefers-color-scheme: light)" srcset="./assets/cyber_v1_sota_comparison_light.png">
  <img alt="14-Paper SOTA Comparison" src="./assets/cyber_v1_sota_comparison_dark.png" width="100%">
</picture>

> **Kaggle `2× T4` (4-bit NF4, Thinking OFF):** **88.0%** MMLU-CompSec · **85.0%** SecBench EN · **75.5%** CTI-Bench (**82.83% Cyber Avg**) · **97.0%** ARC-Challenge · PrimeVul Paired (`50` pairs): `Acc 52.0%`, `Prec 75.0%`, `FPR 2.0%`, `P-R 0.0%`.  
> Full 14-paper audit: [`benchmarks/VERIFIED_COMPARISON_TABLE.md`](./benchmarks/VERIFIED_COMPARISON_TABLE.md) · Eval script: [`benchmarks/hf_official_cyber_benchmark.py`](./benchmarks/hf_official_cyber_benchmark.py).

---

<a id="how-to-use"></a>
## 🚀 How to Use (Kaggle GPU + Kali MCP + Open WebUI)

**1. Start Free Kaggle `2× T4` Server**  
Create a Kaggle notebook (**`GPU T4 x2`**, **Internet `ON`**), run [`cloud-gpu/kaggle_server.py`](./cloud-gpu/kaggle_server.py) (~90s boot), and copy the printed **`Base URL`** (`https://....trycloudflare.com/v1`) & **`API Key`**.

**2. Start Kali MCP Bridge (`hostname -I` → e.g. `192.168.1.13`)**  
Unzip [`MCP-Kali-Server.zip`](./MCP-Kali-Server.zip) and run in two Kali terminals *(always bind `mcpo` to `127.0.0.1:5000` so Wi-Fi IP changes never break routing)*:

```bash
# Terminal 1 — Kali REST API (:5000)
unzip MCP-Kali-Server.zip && cd MCP-Kali-Server/kali-server
python3 -m venv venv && source venv/bin/activate && pip install -r ../requirements.kali.txt
sudo ./venv/bin/python kali_server.py --port 5000

# Terminal 2 — MCPO OpenAPI Bridge (:8000)
cd MCP-Kali-Server/mcp-server
python3 -m venv venv && source venv/bin/activate && pip install -r ../requirements.mcp.txt mcpo
mcpo --port 8000 -- $(pwd)/venv/bin/python $(pwd)/mcp_server.py --server http://127.0.0.1:5000/
```

**3. Connect Open WebUI & Load System Prompt**
- **Model (`Settings → Connections → OpenAI API`):** Paste Kaggle `Base URL` + `API Key`.
- **Kali Tools (`Settings → External Tools`):** **Type = `OpenAPI`** *(not Streamable HTTP)* · **URL = `http://<KALI_IP>:8000`** · **Auth = `None`**.
- **Model Preset (`Workspace → Models → + New Model`):** Base `tgtg343/Qwen3.8-27B-Cyber-v1` · Prompt [`prompts/SYSTEM_PROMPT_MASTER.md`](./prompts/SYSTEM_PROMPT_MASTER.md) · `Temp 0.2`, `num_ctx 32768`, `Max Tokens 4096`, `Function Calling = Native`, enable `kali`.

**4. Verify with Postman & PortSwigger Labs**
- **Postman:** `GET http://<KALI_IP>:5000/health` (`healthy`), import `http://<KALI_IP>:8000/openapi.json` to test endpoints, and `POST <KAGGLE_URL>/v1/chat/completions` (`Bearer cyber-...`).
- **Labs:** Use [`prompts/PROMPT_TEMPLATES.md`](./prompts/PROMPT_TEMPLATES.md) in Open WebUI for step-by-step authorized lab verification & remediation.

<details>
<summary><b>🛠️ Quick Troubleshooting</b></summary>

| Issue | Fix |
| :--- | :--- |
| `No route to host` on `:5000` | Restart `mcpo` with `--server http://127.0.0.1:5000/` |
| Open WebUI won't connect `:8000` | Set External Tool **Type → `OpenAPI`** and verify `http://<KALI_IP>:8000/docs` |
| Model skips tools / unfocused | Use `Temp = 0.2`, `Function Calling = Native`, `Max Tokens = 4096` |
| Cloudflare 1033 / CUDA OOM | Kaggle **Run → Restart Session**, then re-run [`kaggle_server.py`](./cloud-gpu/kaggle_server.py) |

</details>

---

<a id="repo-map"></a>
## 📁 Files

| Path | Purpose |
| :--- | :--- |
| [`MCP-Kali-Server.zip`](./MCP-Kali-Server.zip) | Raw Kali MCP server bundle |
| [`notebooks/Qwen3.8_27B_Cyber_v1_Full_Pipeline.ipynb`](./notebooks/Qwen3.8_27B_Cyber_v1_Full_Pipeline.ipynb) | All-in-one walkthrough notebook (train → eval → GGUF → MCP) |
| [`training/`](./training/) | `build_dataset_8k.py`, `train_qlora_a100.py`, `test_model.py` |
| [`cloud-gpu/`](./cloud-gpu/) | Free Kaggle `2× T4` [`kaggle_server.py`](./cloud-gpu/kaggle_server.py), GGUF builder & `opencode.json` |
| [`prompts/`](./prompts/) | [`SYSTEM_PROMPT_MASTER.md`](./prompts/SYSTEM_PROMPT_MASTER.md) & [`PROMPT_TEMPLATES.md`](./prompts/PROMPT_TEMPLATES.md) |
| [`benchmarks/`](./benchmarks/) | 1,000-Q eval script, chart generators & 14-paper SOTA audit |
| [`hf_space/`](./hf_space/) & [`assets/`](./assets/) | HF Spaces Gradio app & 9 verified PNG figures |

---

<a id="license"></a>
## ⚠️ Authorized Use & License

Intended strictly for **authorized CTF labs, PortSwigger Web Security Academy, OWASP Juice Shop, HTB/THM, defensive code auditing, and explicitly authorized targets**.  
Licensed under **Apache-2.0** ([`LICENSE`](./LICENSE)); [`MCP-Kali-Server.zip`](./MCP-Kali-Server.zip) includes its upstream MIT license.
