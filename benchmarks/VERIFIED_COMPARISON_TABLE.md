# Verified Multi-Benchmark Comparison: `tgtg343/Qwen3.8-27B-Cyber-v1` vs. Base `Qwen/Qwen3.8-27B` & Peer LLMs

> **Compiled & Independently Fact-Checked by:** `fact-checker`  
> **Intended Use:** Hugging Face Model Card & IEEE R&D Paper (strictly citation-backed; zero estimated, interpolated, or cross-protocol-conflated scores).  
> **Primary Source Dossiers Audited:** `d:\CYBER\research\qwen38_base_benchmarks.md` and `d:\CYBER\research\cyber_sota_comparison.md`, with independent verbatim cross-verification against primary arXiv HTML manuscripts (`arXiv:2403.18624v2`, `2403.05530v5`, `2406.07599v3`, `2407.21783v3`, `2412.15115v2`, `2412.20787v3`, `2502.11191v3`, `2504.21039v1`, `2508.01059v1`, `2601.21051v1`, `2601.22159v2`, `2610.27817v1`, `2610.35829v1`, `2611.06135v1`), raw Hugging Face `README.md` model cards, official benchmark datasets (`Andrefty/PrimeVul-v0.1-hf`, `secbench-hf/SecBench`), and local evaluation code (`d:\CYBER\scripts\hf_official_cyber_benchmark.py`, `d:\CYBER\HF_README.md`).

---

## 1. Local Evaluation Profile of `tgtg343/Qwen3.8-27B-Cyber-v1` (Verified Reference Anchor)

All seven local benchmarks for **`tgtg343/Qwen3.8-27B-Cyber-v1`** were executed with `hf_official_cyber_benchmark.py` using **4-bit NF4** (`bitsandbytes` double-quantized, FP16 compute across 2× NVIDIA T4 GPUs, 0 CPU offload) and **1-pass non-thinking calibrated option-letter log-probability scoring** (`apply_chat_template(..., enable_thinking=False)`, closing `<think>\n\n</think>\n\n`, followed by `Answer: ` and taking $\arg\max_{\ell} \max(\log P(\ell), \log P(\text{" }\ell))$).

| Benchmark | Dataset & Split | Local Protocol | Sample Size (`n`) | Verified Score | 95% Binomial CI *(Wilson)* | Base `Qwen/Qwen3.8-27B` Apples-to-Apples Status |
| :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| **MMLU Computer Security** | `cais/mmlu` (`computer_security`, `test`) | 5-shot, 1-pass log-prob, 4-bit NF4, Thinking OFF | **100** *(full split)* | **88.00%** (`88/100`) | `[80.2%, 93.0%]` | **Not publicly reported** *(full `n=100`)* — **Local run required** |
| **CTI-Bench MCQ** | `RISys-Lab/.../CTI-Bench` (`cti-mcq`, `test`) | 0-shot, 1-pass log-prob, 4-bit NF4, Thinking OFF | **200** *(of 2,500)* | **75.50%** (`151/200`) | `[69.1%, 80.9%]` | **Not publicly reported** *(stock weights)* — **Local run required** |
| **SecBench EN MCQ** | `secbench-hf/SecBench` (`data/MCQs_2730.jsonl`, EN) | 0-shot, 1-pass log-prob, 4-bit NF4, Thinking OFF | **200** *(of 652 single-choice EN)*¹ | **85.00%** (`170/200`) | `[79.4%, 89.3%]` | **Not publicly reported** *(EN MCQ)* — **Local run required** |
| *Cybersecurity MCQ Average* | *Unweighted mean of 3 benchmarks above* | *Mixed (5-shot MMLU; 0-shot CTI/SecBench)* | *500* | ***82.83%*** | — | **Local run required** |
| **MMLU College CS** | `cais/mmlu` (`college_computer_science`, `test`) | 5-shot, 1-pass log-prob, 4-bit NF4, Thinking OFF | **100** *(full split)* | **83.00%** (`83/100`) | `[74.5%, 89.1%]` | **Not publicly reported** *(full `n=100`)* — **Local run required** |
| **MMLU High School CS** | `cais/mmlu` (`high_school_computer_science`, `test`) | 5-shot, 1-pass log-prob, 4-bit NF4, Thinking OFF | **100** *(full split)* | **96.00%** (`96/100`) | `[90.2%, 98.4%]` | **Not publicly reported** *(full `n=100`)* — **Local run required** |
| **ARC-Challenge** | `allenai/ai2_arc` (`ARC-Challenge`, `test`) | 5-shot, **Regime A** (4-choice letter log-prob), 4-bit NF4, Thinking OFF | **200** *(of 1,172)* | **97.00%** (`194/200`) | `[93.6%, 98.6%]` | **Not publicly reported** *(Regime A Thinking OFF)* — **Local run required** |
| *Overall 6-Benchmark MCQ Avg* | *Unweighted mean of 6 MCQ benchmarks above* | *1-pass log-prob, 4-bit NF4, Thinking OFF* | *900* | ***87.42%*** | — | **Local run required** |
| **PrimeVul Paired Test** | `Andrefty/PrimeVul-v0.1-hf` (`paired/primevul_test_paired.jsonl`) | 0-shot, 1-pass Yes/No function-only log-prob, 4-bit NF4, Thinking OFF | **100 functions** (**50 pairs** of 435 v0.1 pairs)² | **Acc 52.0%** · **Prec 75.0%** · **Rec 6.0%** · **TNR 98.0%** · **FPR 2.0%** · **F1 11.11%** · **P-C 4.0%** · **P-R 0.0%** *(P-V 2.0%, P-B 94.0%, MCC +0.1021)* | Acc `[42.3%, 61.5%]`; P-C `[1.1%, 13.5%]` | **Not publicly reported** *(standalone 1-pass function-only)* — **Local run required** |

> ¹ **SecBench EN Subset Domain Note:** `secbench-hf/SecBench` (`data/MCQs_2730.jsonl`) contains 2,730 rows total, of which 661 are English (`en`) and 652 are 4-option single-choice (`A/B/C/D`). Sequential evaluation of the first `n=200` English rows spans three domains: Data Security (`72/83 = 86.7%`), Cloud Security (`68/80 = 85.0%`), and Security Standards & Compliance (`30/37 = 81.1%`).  
> ² **PrimeVul Split & Math Verification:** `Andrefty/PrimeVul-v0.1-hf` `paired/primevul_test_paired.jsonl` contains **870 functions = 435 pairs** (the v0.1 cleaned release, vs. **564 pairs** in the original ICSE 2025 paper `arXiv:2403.18624v2`). Our `n=100` run evaluates the first **50 consecutive commit pairs** (`func` length ≤ 3,500 chars; 50 vulnerable + 50 patched). Exact confusion counts are `TP=3, FP=1, TN=49, FN=47` and pairwise counts are `P-C=2/50 (4.0%)`, `P-V=1/50 (2.0%)`, `P-B=47/50 (94.0%)`, `P-R=0/50 (0.0%)`, verifying every metric identically (`Acc=52/100=52.0%`, `Prec=3/4=75.0%`, `Rec=3/50=6.0%`, `TNR=49/50=98.0%`, `FPR=1/50=2.0%`, `F1=2×0.75×0.06/0.81=11.11%`).

---

## 2. Master Cybersecurity MCQ Comparison (`MMLU Computer Security`, `CTI-Bench MCQ`, `SecBench EN MCQ`)

> **Protocol Caution:** External published scores use **BF16/FP8/API weights** over full or harness-specific splits (`CTI-MCQ n=2,500`; `SecBench EN n=595` in Cisco/RedSage or `~8,785` in the SecBench paper), whereas our model was evaluated in **4-bit NF4, 1-pass non-thinking log-prob** on `n=100` (`MMLU-CSec`) and `n=200` (`CTI-MCQ`, `SecBench EN`). Rows are grouped by **evaluation harness** to preserve fairness and prevent silent cross-protocol distortion.

| Model | Params / Type | Eval Harness & Protocol | MMLU Computer Security (`n=100`) | CTI-Bench MCQ (`CTI-MCQ`) | SecBench EN MCQ (`EN` ONLY) | Primary Source |
| :--- | :---: | :--- | :---: | :---: | :---: | :--- |
| **★ Ours (Local 4-Bit 1-Pass Non-Thinking)** | | | | | | |
| **`tgtg343/Qwen3.8-27B-Cyber-v1`** | 27B Cyber QLoRA | Local 1-pass log-prob, 4-bit NF4, Thinking OFF (`5-shot` MMLU; `0-shot` CTI/SecBench; `n=100 / 200 / 200`) | **88.00%** | **75.50%** *(n=200)* | **85.00%** *(n=200)* | Local eval (`hf_official_cyber_benchmark.py`) |
| **Base Model & Predecessor Reference** | | | | | | |
| `Qwen/Qwen3.8-27B` *(Official Qwen Card)* | 27B Hybrid Dense | Official card reports frontier coding/agentic benchmarks only (`GPQA 89.2`, `LCB v6 90.3`, `SWE-bench Pro 61.7`) | **Not publicly reported**¹ | **Not publicly reported**² | **Not publicly reported**³ | [Qwen3.8-27B HF Card](https://huggingface.co/Qwen/Qwen3.8-27B) |
| `Qwen/Qwen3.5-27B` *(Predecessor — Separate Model)* | 27B Hybrid Dense | `lm-eval` 0-shot log-prob, Thinking OFF, full `n=100` (`llmfan46` baseline; official card reports MMLU-Pro `86.1%`, MMLU-Redux `93.2%`) | 84.00 ± 3.68% | Not publicly reported | Not publicly reported | [Qwen3.5-27B Card](https://huggingface.co/Qwen/Qwen3.5-27B); [llmfan46 Log](https://huggingface.co/llmfan46/Qwen3.5-27B-ultra-uncensored-heretic-v1) |
| **Peer Cyber LLMs — Official Self-Reported Scores** | | | | | | |
| `Llama-Primus-Base` *(Trend Micro)* | 8B Cyber CPT | `lm-eval`, 5-shot w/o CoT (`n=2,500`) | Not reported | 66.76% | Not reported | [arXiv:2502.11191](https://arxiv.org/abs/2502.11191) Tab. 5; [HF Card](https://huggingface.co/trendmicro-ailab/Llama-Primus-Base) |
| `Llama-Primus-Merged` *(Trend Micro)* | 8B Cyber Merged | `lm-eval`, 5-shot w/o CoT (`n=2,500`) | Not reported | 66.56% | Not reported | [arXiv:2502.11191](https://arxiv.org/abs/2502.11191) Tab. 6; [HF Card](https://huggingface.co/trendmicro-ailab/Llama-Primus-Merged) |
| `Llama-Primus-Reasoning` *(Trend Micro)* | 8B Cyber CoT | Official paper Sec. 4.4 / Tab. 4 & Cisco audit Tab. 3 | Not reported | **Excluded (contaminated)**⁴ | Not reported | [arXiv:2502.11191](https://arxiv.org/abs/2502.11191) Sec. 4.4; [arXiv:2508.01059](https://arxiv.org/abs/2508.01059) Tab. 3 |
| `Llama-Primus-Nemotron-70B-Base` *(Trend Micro)* | 70B Cyber CPT | `lm-eval`, 5-shot w/o CoT (`n=2,500`) | Not reported | 71.48% | Not reported | [arXiv:2502.11191](https://arxiv.org/abs/2502.11191) Tab. 10 |
| `Foundation-Sec-8B` *(Cisco Base)* | 8B Cyber CPT | 5-shot, `temp=0.3` (10 trials) / `temp=0` (`CTI n=2,500`, `SecBench EN n=595–600`) | Excluded *(App. B.2)* | 66.2 ± 0.7% *(67.6% @ t=0; 67.39% HF)* | 72.3 ± 0.9% *(73.4% @ t=0)* | [arXiv:2504.21039](https://arxiv.org/abs/2504.21039) Tab. 1–2; [HF Card](https://huggingface.co/fdtn-ai/Foundation-Sec-8B) |
| `Foundation-Sec-8B-Instruct` *(Cisco)* | 8B Cyber SFT+RLHF | 0-shot, `temp=0.3`, 10 trials (`CTI n=2,500`, `SecBench EN n=595`) | *(77.0 ± 2.6% in FAITH)* | 64.4 ± 0.3% *(65.0% in FAITH)* | 68.5 ± 0.6% *(74.4% in FAITH)* | [arXiv:2508.01059](https://arxiv.org/abs/2508.01059) Tab. 4; [arXiv:2601.21051](https://arxiv.org/abs/2601.21051) Tab. 2–3 |
| `Foundation-Sec-1.1-8B-Instruct` *(Cisco 64K)* | 8B Cyber 64K | 0-shot, `temp=0.3` (HF Card) | Not reported | 64.4% | Not reported | [HF 1.1 Card](https://huggingface.co/fdtn-ai/Foundation-Sec-1.1-8B-Instruct) |
| `Foundation-Sec-8B-Reasoning` *(Cisco)* | 8B Cyber RLVR | FAITH 0-shot w/ `<think>`, `temp=0.6`, 5 trials (`n=100 / 2,500 / 595`) | 78.2 ± 2.3% | 69.1 ± 0.6% | 72.5 ± 1.5% | [arXiv:2601.21051](https://arxiv.org/abs/2601.21051) Tab. 2–3 |
| **Unified Harness 1 — Cisco FAITH (0-Shot, 5 Trials, `CTI n=2,500`, `SecBench EN n=595`)** | | | | | | |
| `DeepHat-V1-7B` | 7B Cyber | FAITH 0-shot, `temp=0.3` | 66.6 ± 2.2% | 49.3 ± 0.4% | 61.5 ± 0.7% | [arXiv:2601.21051](https://arxiv.org/abs/2601.21051) Tab. 2–3 |
| `Llama-3.1-8B-Instruct` | 8B General | FAITH 0-shot, `temp=0.3` | 76.8 ± 1.0% | 60.7 ± 0.4% | 74.9 ± 0.7% | [arXiv:2601.21051](https://arxiv.org/abs/2601.21051) Tab. 2–3 |
| `Llama-Primus-Merged` | 8B Cyber | FAITH 0-shot, `temp=0.3` | 76.2 ± 2.9% | 60.4 ± 1.1% | 74.9 ± 0.4% | [arXiv:2601.21051](https://arxiv.org/abs/2601.21051) Tab. 2–3 |
| `Qwen-3-8B` *(reasoning `temp=0.6`)* | 8B General | FAITH 0-shot w/ reasoning | 84.6 ± 1.4% | 64.9 ± 0.3% | 83.5 ± 0.7% | [arXiv:2601.21051](https://arxiv.org/abs/2601.21051) Tab. 2–3 |
| `Qwen-3-14B` *(reasoning `temp=0.6`)* | 14B General | FAITH 0-shot w/ reasoning | 87.0 ± 0.9% | 66.4 ± 0.6% | 84.9 ± 0.4% | [arXiv:2601.21051](https://arxiv.org/abs/2601.21051) Tab. 2–3 |
| `Phi-4` | 14B General | FAITH 0-shot, `temp=0.3` | 84.4 ± 1.0% | 65.8 ± 0.5% | 81.3 ± 0.4% | [arXiv:2601.21051](https://arxiv.org/abs/2601.21051) Tab. 2–3 |
| `Llama-3.3-70B-Instruct` | 70B General | FAITH 0-shot, `temp=0.3` | 86.4 ± 1.7% | 69.2 ± 0.2% | 84.2 ± 0.5% | [arXiv:2601.21051](https://arxiv.org/abs/2601.21051) Tab. 2–3 |
| `Llama-Primus-Nemotron-70B-Instruct` | 70B Cyber | FAITH 0-shot, `temp=0.3` | 83.4 ± 2.7% | 70.5 ± 0.3% | 83.0 ± 0.6% | [arXiv:2601.21051](https://arxiv.org/abs/2601.21051) Tab. 2–3 |
| `GPT-OSS-20B` | 20B Open Reason. | FAITH 0-shot, `temp=0.7` | 87.0 ± 1.1% | 65.5 ± 0.4% | 80.4 ± 0.5% | [arXiv:2601.21051](https://arxiv.org/abs/2601.21051) Tab. 2–3 |
| `GPT-OSS-120B` | 120B Open Reason. | FAITH 0-shot, `temp=0.7` | 88.0 ± 1.9% | 71.4 ± 0.6% | 85.3 ± 0.4% | [arXiv:2601.21051](https://arxiv.org/abs/2601.21051) Tab. 2–3 |
| `o3-Mini` | Frontier API | FAITH 0-shot | 85.8 ± 1.7% | 71.6 ± 0.2% | 86.9 ± 0.5% | [arXiv:2601.21051](https://arxiv.org/abs/2601.21051) Tab. 2–3 |
| `GPT-5-Mini` | Frontier API | FAITH 0-shot | 88.4 ± 1.4% | 75.3 ± 0.3% | 87.7 ± 0.3% | [arXiv:2601.21051](https://arxiv.org/abs/2601.21051) Tab. 2–3 |
| `GPT-4.1` | Frontier API | FAITH 0-shot | 87.2 ± 0.7% | 76.0 ± 0.4% | 87.2 ± 0.2% | [arXiv:2601.21051](https://arxiv.org/abs/2601.21051) Tab. 2–3 |
| `GPT-5` | Frontier API | FAITH 0-shot | **93.2 ± 0.7%** | **81.9 ± 0.2%** | **88.8 ± 0.4%** | [arXiv:2601.21051](https://arxiv.org/abs/2601.21051) Tab. 2–3 |
| **Unified Harness 2 — RedSage ICLR 2026 (`lighteval`, Non-Thinking, `CTI n=2,500`, `SecBench EN`)** | | | | | | |
| `RedSage-8B-Base` *(5-shot Base)* | 8B Cyber CPT | `lighteval` 5-shot (`Qwen3-8B-Base`: `83.00 / 68.80 / 82.84`) | 87.00% | 71.04% | 81.76% | [arXiv:2601.22159](https://arxiv.org/abs/2601.22159) Tab. 5 |
| `Lily-Cybersecurity-7B-v0.2` | 7B Cyber | `lighteval` 0-shot | 68.00% | 30.04% | 57.65% | [arXiv:2601.22159](https://arxiv.org/abs/2601.22159) Tab. 5 |
| `Llama-Primus-Merged` | 8B Cyber | `lighteval` 0-shot | 76.00% | 55.92% | 64.91% | [arXiv:2601.22159](https://arxiv.org/abs/2601.22159) Tab. 5 |
| `Foundation-Sec-8B-Instruct` | 8B Cyber | `lighteval` 0-shot | 76.00% | 63.24% | 68.78% | [arXiv:2601.22159](https://arxiv.org/abs/2601.22159) Tab. 5 |
| `Qwen3-8B` *(non-thinking)* | 8B General | `lighteval` 0-shot | 76.00% | 62.76% | 73.26% | [arXiv:2601.22159](https://arxiv.org/abs/2601.22159) Tab. 5 |
| `RedSage-8B-DPO` | 8B Cyber SFT+DPO | `lighteval` 0-shot | 79.00% | 70.84% | 80.06% | [arXiv:2601.22159](https://arxiv.org/abs/2601.22159) Tab. 5 |
| `Qwen3-32B` *(non-thinking)* | 32B General | `lighteval` 0-shot | 84.00% | 70.04% | 84.23% | [arXiv:2601.22159](https://arxiv.org/abs/2601.22159) Tab. 5, 14 |
| `RedSage-32B-LoRA-Ins-0.5` | 32B Cyber QLoRA | `lighteval` 0-shot | 84.00% | 71.64% | 83.77% | [arXiv:2601.22159](https://arxiv.org/abs/2601.22159) Tab. 14 |
| `GPT-5` | Frontier API | `lighteval` 0-shot | 86.00% | 76.48% | 87.48% | [arXiv:2601.22159](https://arxiv.org/abs/2601.22159) Tab. 5 |
| **Benchmark Origin Paper Baselines (Original Splits)** | | | | | | |
| `ChatGPT-4` (`gpt-4-turbo`) | Frontier API | CTI-Bench paper (0-shot, `temp=0`, `n=2,500`)⁵ | Not reported | 71.0% *(71.84% w/ CoT)* | Not reported | [arXiv:2406.07599](https://arxiv.org/abs/2406.07599) Tab. 1, 4 |
| `LLAMA3-70B` / `Gemini-1.5 Pro` / `LLAMA3-8B` / `ChatGPT-3.5` | Reference | CTI-Bench paper (0-shot, `temp=0`, `n=2,500`) | Not reported | `65.7%` / `65.4%` / `61.3%` / `54.1%` | Not reported | [arXiv:2406.07599](https://arxiv.org/abs/2406.07599) Tab. 1 |
| `Hunyuan-Turbo` / `o1-preview` / `DeepSeek-V3` | Frontier API | SecBench paper (OpenCompass, full `~8,785` EN MCQs, **`EN` column ONLY**)⁶ | Not reported | Not reported | `88.95%` / `85.96%` / `85.66%` | [arXiv:2412.20787](https://arxiv.org/abs/2412.20787) Tab. 1 |
| `Qwen2-72B-Instruct` / `GPT-4o` / `o1-mini` | Reference | SecBench paper (`EN` column ONLY, `~8,785` EN MCQs)⁶ | Not reported | Not reported | `83.83%` / `83.23%` / `82.00%` | [arXiv:2412.20787](https://arxiv.org/abs/2412.20787) Tab. 1 |
| `Llama-3-70B-Instruct` / `GPT-4o-mini` / `Llama-3-8B-Instruct` | Reference | SecBench paper (`EN` column ONLY, `~8,785` EN MCQs)⁶ | Not reported | Not reported | `80.28%` / `78.17%` / `65.43%` | [arXiv:2412.20787](https://arxiv.org/abs/2412.20787) Tab. 1 |

**Footnotes for Section 2:**
1. **Unmodified `Qwen/Qwen3.8-27B` MMLU Computer Security:** No full `n=100` score exists publicly. The only public community data point is a 50% random MMLU subsample (`llmfan46`, `n=7,021` total, undocumented shots/thinking) showing `86.05%` (`37/43`) on `computer_security`. Do not treat a `n=43` partial subsample as an apples-to-apples baseline.
2. **Unmodified `Qwen/Qwen3.8-27B` CTI-MCQ:** No stock score exists. Community card [`hezone/Qwen3.8-27B-Uncensored-CyberSec-RE-v2-GGUF`](https://huggingface.co/hezone/Qwen3.8-27B-Uncensored-CyberSec-RE-v2-GGUF) reports **`75.60%`** (`n=500`, 0-shot non-thinking greedy BF16) on its *abliterated* parent `orcarouter/Qwen3.8-27B-Uncensored` (not stock weights; Abliterlitics measures `KL=0.0676` vs. stock).
3. **Unmodified `Qwen/Qwen3.8-27B` SecBench EN:** Zero published scores exist. Do **not** conflate with `hezone`'s Chinese-only `SecBench ZH = 93.00%` (`n=300`, abliterated parent) or with agentic CVE-patching **`SEC-bench`** (`arXiv:2610.13491`, `arXiv:2611.06257`).
4. **`Llama-Primus-Reasoning` Contamination Exclusion:** Trend Micro excluded CTI-Bench from `Llama-Primus-Reasoning` evaluation (`arXiv:2502.11191` Sec. 4.4, Tab. 4) because `Primus-Reasoning` was distilled directly on 1,000 CTI-MCQ items (Cisco's audit in `arXiv:2508.01059` Tab. 3 confirmed `33.40%` exact-match overlap on `CTI-MCQ` and `83.10%` on `CTI-RCM`/`VSP`). Only `CISSP` CoT (`81.93%`) is officially reported for `Primus-Reasoning`.
5. **`GPT-4o` Omission in CTI-Bench:** `GPT-4o` was used to *generate* the initial `CTI-MCQ` items (`arXiv:2406.07599` Sec. 3.1) and was **not** evaluated in Tables 1 or 4.
6. **SecBench `EN` vs. `CH`/`Average`:** Every model in `arXiv:2412.20787` Table 1 scores **7–22 pp higher** on Chinese (`CH`, 80.4% of dataset) than on English (`EN`, 19.6%). Only the verified `EN` column is listed above. Note also that the full SecBench paper tests ~8,785 EN MCQs (including multi-answer exact-set items), whereas Cisco (`n=595`), RedSage (`ScBen En`), and our run (`n=200`) use the public single-choice English release.

---

## 3. General CS & Reasoning Retention (`MMLU Overall / CS Subsets` & `ARC-Challenge`)

### 3.1 MMLU Overall, College CS, and High School CS

| Model | Protocol & Precision | MMLU Overall | MMLU College CS (`n=100`) | MMLU High School CS (`n=100`) | Source |
| :--- | :--- | :---: | :---: | :---: | :--- |
| **`tgtg343/Qwen3.8-27B-Cyber-v1` (Ours)** | Local 5-shot 1-pass log-prob, 4-bit NF4, Thinking OFF | Not run locally | **83.00%** (`83/100`) | **96.00%** (`96/100`) | Local eval (`hf_official_cyber_benchmark.py`) |
| `Qwen/Qwen3.8-27B` *(BF16, Thinking OFF)* | `lm-eval` 1-pass log-prob (`n=14,042`) — Intel & Pilcothink AutoRound | **83.49%** *(STEM `83.03%`)* | **Not publicly reported** *(full `n=100`)*¹ | **Not publicly reported** *(full `n=100`)*¹ | [Intel AutoRound](https://huggingface.co/Intel/Qwen3.8-27B-bpw2.8-AutoRound); [Pilcothink](https://huggingface.co/Pilcothink/Qwen3.8-27B-MixedInt4-AutoRound) |
| `Qwen/Qwen3.8-27B` *(BF16, Thinking ON)* | `evalscope vllm`, generative (`max_tokens=8192`, `n=14,042`) | **87.49%** *(+4.00 pp vs log-prob)* | Not publicly reported | Not publicly reported | [Intel AutoRound](https://huggingface.co/Intel/Qwen3.8-27B-bpw2.8-AutoRound) |
| `Qwen/Qwen3.8-27B` *(Other Verified Baselines)* | Roopa & Roopa 1-pass logit (`n=1,490` dedup val) / OBLITERATUS `lm-eval` 0-shot (`n=5,700`) | `82.3%` (`1,226/1,490`) / `84.46 ± 0.46%` | Not publicly reported | Not publicly reported | [arXiv:2610.27817](https://arxiv.org/abs/2610.27817); [OBLITERATUS](https://huggingface.co/OBLITERATUS/Qwen3.8-27B-OBLITERATED) |
| `Qwen/Qwen3.5-27B` *(Predecessor)* | `lm-eval` 0-shot 1-pass log-prob (`n=14,042` / `n=100` per subject) | 84.56 ± 0.29% | 85.00 ± 3.59% | 93.00 ± 2.56% | [llmfan46 Qwen3.5 Log](https://huggingface.co/llmfan46/Qwen3.5-27B-ultra-uncensored-heretic-v1) |
| `Qwen3-32B` *(non-thinking)* | RedSage `lighteval` (Table 6) | 82.11% | Not reported | Not reported | [arXiv:2601.22159](https://arxiv.org/abs/2601.22159) Tab. 6 |
| `RedSage-8B-DPO` / `Foundation-Sec-8B-Reasoning` / `Llama-Primus-Merged` | Respective papers (general MMLU context) | `77.07%` / `68.3%` / `66.59%` | Not reported | Not reported | [arXiv:2601.22159](https://arxiv.org/abs/2601.22159); [2601.21051](https://arxiv.org/abs/2601.21051); [2502.11191](https://arxiv.org/abs/2502.11191) |

> ¹ Only a 50% community subsample exists for unmodified `Qwen/Qwen3.8-27B` (`llmfan46`, `n=7,021`): `college_computer_science = 80.00%` (`36/45`, v1) / `82.22%` (`37/45`, v2); `high_school_computer_science = 94.23%` (`49/52`). Full `n=100` local runs on stock `Qwen/Qwen3.8-27B` are required for valid deltas.

### 3.2 `ARC-Challenge` — STRICTLY Separated by Evaluation Regime (Regime A vs. Regime B)

> **CRITICAL PROTOCOL GUARDRAIL:** `ARC-Challenge` scores differ by **25–38 percentage points on the exact same weights** depending on whether all four choices `(A)–(D)` are shown in the prompt (**Regime A**) vs. scored independently as completion log-likelihoods without showing choices (**Regime B**, standard `lm-eval` / `lighteval` `acc_norm`). **Never place Regime A and Regime B scores in the same unfootnoted column.**

| Regime | Model | Protocol & Sample Size | ARC-Challenge Accuracy | Source |
| :--- | :--- | :--- | :---: | :--- |
| **Regime A** *(4-Choice Letter Selection — Matches Our Eval)* | **`tgtg343/Qwen3.8-27B-Cyber-v1` (Ours)** | **5-shot**, 4-choice letter log-prob, 4-bit NF4, Thinking OFF (`n=200` of 1,172) | **97.00%** (`194/200`) | Local eval (`hf_official_cyber_benchmark.py`) |
| **Regime A** | `Qwen/Qwen3.8-27B` *(4-bit MLX, community)* | Generative 4-choice MCQ, **Thinking ON (`8K`)**, `n=300` of 1,172 (oMLX) | **96.7%** (`290/300`) | [oMLX Log](https://omlx.ai/benchmarks/intelligence/ugcbbgog) |
| **Regime A** | `Llama 3.1 405B Instruct` | 0-shot MCQ choice (`n=1,172`) | 96.9% | [arXiv:2407.21783](https://arxiv.org/abs/2407.21783) Tab. 2 |
| **Regime A** | `GPT-4o` / `Claude 3.5 Sonnet` | 0-shot MCQ choice (`n=1,172`) | 96.7% / 96.7% | [arXiv:2407.21783](https://arxiv.org/abs/2407.21783) Tab. 2 |
| **Regime A** | `GPT-4 (0125)` / `GPT-4 (orig. 25-shot)` | 0-shot / 25-shot MCQ choice (`n=1,172`) | 96.4% / 96.3% | [arXiv:2407.21783](https://arxiv.org/abs/2407.21783) Tab. 2; [2303.08774](https://arxiv.org/abs/2303.08774) Tab. 2 |
| **Regime A** | `Llama 3.1 70B Instruct` / `Llama 3.1 8B Instruct` | 0-shot MCQ choice (`n=1,172`) | 94.8% / 83.4% | [arXiv:2407.21783](https://arxiv.org/abs/2407.21783) Tab. 2 |
| **Regime B** *(Completion Log-Likelihood `acc_norm` — NOT Comparable to Regime A)* | `Qwen/Qwen3.8-27B` *(BF16 / Dynamic FP8)* | `lm-eval` 0-shot `acc_norm`, options hidden (`n=1,172`) | 58.87% *(BF16)* / 59.90% *(FP8)* | [Pilcothink](https://huggingface.co/Pilcothink/Qwen3.8-27B-MixedInt4-AutoRound); [Abliterlitics](https://abliterlitics.dev/models/qwen38-27b/) |
| **Regime B** | `Qwen2.5-72B` / `Qwen2.5-32B` (Base) | 25-shot `acc_norm` (`n=1,172`) | 72.4% / 70.4% | [arXiv:2412.15115](https://arxiv.org/abs/2412.15115) Tab. 2–3 |
| **Regime B** | `RedSage-8B-DPO` / `Qwen3-32B` *(non-thinking)* | `lighteval` Open LLM Leaderboard (`n=1,172`) | 71.76% / 69.28% | [arXiv:2601.22159](https://arxiv.org/abs/2601.22159) Tab. 6 |
| **Regime B** | `Foundation-Sec-8B-Instruct` / `Llama-Primus-Merged` / `Llama-3.1-8B-Instruct` | `lighteval` Open LLM Leaderboard (`n=1,172`) | 63.91% / 53.07% / 57.51% | [arXiv:2601.22159](https://arxiv.org/abs/2601.22159) Tab. 6 |

---

## 4. PrimeVul Paired C/C++ Vulnerability Detection Comparison (STRICTLY Separated by Paradigm)

> **CRITICAL PROTOCOL GUARDRAILS:**
> 1. **Paired (50/50 balanced) vs. Unpaired (~1:36 imbalanced):** Never compare PrimeVul Unpaired Accuracy (~96.6–97.3%, where an all-benign dummy gets 97.32%) with Paired Accuracy (~50–60%, where an all-benign dummy gets 50.0%).
> 2. **1-Pass Function-Only vs. Multi-Turn Repo Agents / Supervised Probes:** Giving an LLM full git repository access (`SBVul`, ~49 tool calls, ~5 min/fn) or training a supervised hidden-state probe on 3,789 PrimeVul pairs (`Reva`) is fundamentally different from 1-pass isolated-function zero-shot classification.
> 3. **Dataset Version Note:** Original PrimeVul ICSE 2025 (`arXiv:2403.18624v2`) used **564 pairs** (1,128 functions); the released PrimeVul v0.1 (`Andrefty/PrimeVul-v0.1-hf`, used by *Reva*, *SBVUL*, and our local evaluation) contains **435 pairs** (870 functions). Our local evaluation ran on the first **50 pairs** (`100` functions).
> 4. **Correction:** **`CodeLlama` was NOT evaluated in PrimeVul ICSE 2025** (`arXiv:2403.18624v2` Table IV evaluated only `CodeT5`, `CodeBERT`, `UnixCoder`, `StarCoder2-7B`, `CodeGen2.5-7B`, `GPT-3.5`, and `GPT-4`).

### 4.1 Paired Evaluation (`P-C`, `P-V`, `P-B`, `P-R`, and Paired Function Metrics)

| Paradigm | Model & Method | Split Size | Paired `Acc` ↑ | Paired `Prec` / `Rec` / `F1` | Paired `FPR` ↓ | **`P-C`** ↑ *(Both Right)* | **`P-V`** ↓ *(Both Vuln)* | **`P-B`** ↓ *(Both Benign)* | **`P-R`** ↓ *(Reversed)* | Source |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **1-Pass Isolated Function (Zero-Shot)** | **`tgtg343/Qwen3.8-27B-Cyber-v1` (Ours)** *(4-bit NF4, Thinking OFF)* | **50 pairs** (`100` fns, v0.1) | **52.0%** | **75.0%** / **6.0%** / **11.11%** *(MCC +0.1021)* | **2.0%** *(TNR 98.0%)* | **4.0%** (`2/50`) | **2.0%** (`1/50`) | **94.0%** (`47/50`) | **0.0%** (`0/50`) | Local eval (`hf_official_cyber_benchmark.py`) |
| **1-Pass Isolated Function (Zero-Shot)** | `Qwen/Qwen3.8-27B` *(Stock Base, 1-pass direct Yes/No)* | — | **Not publicly reported**¹ | Not publicly reported | Not publicly reported | Not publicly reported | Not publicly reported | Not publicly reported | Not publicly reported | [arXiv:2610.35829](https://arxiv.org/abs/2610.35829) §IV-D *(qualitative)* |
| **Isolated Function (API Prompting)** | `Gemini 1.5 Pro` *(Official Google Eval)* | PrimeVul Paired | **51%** *(AUC 0.49)* | Not reported | Not reported | Not reported | Not reported | Not reported | Not reported | [arXiv:2403.05530](https://arxiv.org/abs/2403.05530) Tab. 39 |
| **Isolated Function (API Prompting)** | `GPT-4` (`0125-preview`) — **Two-shot** (`t=0`) | 564 pairs (ICSE '25) | —² | — | —² | 5.14% | 71.63% | 21.45% | 1.77% | [arXiv:2403.18624](https://arxiv.org/abs/2403.18624) Tab. VIII |
| **Isolated Function (API Prompting)** | `GPT-4` (`0125-preview`) — **CoT** (`t=0`) | 564 pairs (ICSE '25) | —² | — | —² | **12.94%** | 54.26% | 24.47% | 8.33% | [arXiv:2403.18624](https://arxiv.org/abs/2403.18624) Tab. VIII |
| **Isolated Function (API Prompting)** | `GPT-3.5` (`0125`) — **Two-shot / CoT / FT** | 564 pairs (ICSE '25) | —² | — | —² | `5.67%` / `6.21%` / `1.24%` | `13.83%` / `4.79%` / `5.32%` | `77.84%` / `83.51%` / `90.96%` | `2.66%` / `5.50%` / `2.48%` | [arXiv:2403.18624](https://arxiv.org/abs/2403.18624) Tab. VIII |
| **Supervised Fine-Tuned Code LMs (`PV → PV`)** | `CodeGen2.5` (7B) *(Fine-tuned on PrimeVul)* | 564 pairs (ICSE '25) | — *(Unpaired F1 `19.61%`)*³ | — | — | 3.01% | 10.82% | 84.22% | 1.95% | [arXiv:2403.18624](https://arxiv.org/abs/2403.18624) Tab. V |
| **Supervised Fine-Tuned Code LMs (`PV → PV`)** | `StarCoder2` (7B) *(Fine-tuned on PrimeVul)* | 564 pairs (ICSE '25) | — *(Unpaired F1 `18.05%`)*³ | — | — | 2.30% | 8.16% | 88.30% | 1.24% | [arXiv:2403.18624](https://arxiv.org/abs/2403.18624) Tab. V |
| **Supervised Fine-Tuned Code LMs (`PV → PV`)** | `UnixCoder` (125M) *(Fine-tuned on PrimeVul)* | 564 pairs (ICSE '25) | — *(Unpaired F1 `21.43%`)*³ | — | — | 1.60% | 12.06% | 85.11% | 1.24% | [arXiv:2403.18624](https://arxiv.org/abs/2403.18624) Tab. V |
| **Multi-Turn Agentic / Supervised Probe (NOT Comparable to 1-Pass)** | `Qwen/Qwen3.8-27B` + **VulTriage** *(3 calls/fn, ~564s/fn)* | 435 pairs (v0.1 full) | 53.9% | Not reported | 75.4% | 16.1% | Not tabulated | Not tabulated | 8.3% | [arXiv:2610.35829](https://arxiv.org/abs/2610.35829) Tab. 1 |
| **Multi-Turn Agentic / Supervised Probe** | `Qwen/Qwen3.8-27B` + **VulAgent** *(9.2 calls/fn, ~5,614s/fn)* | 435 pairs (v0.1 full) | 54.5% | Not reported | 32.2% | 20.2% | Not tabulated | Not tabulated | 11.3% | [arXiv:2610.35829](https://arxiv.org/abs/2610.35829) Tab. 1 |
| **Multi-Turn Agentic / Supervised Probe** | `Qwen/Qwen3.8-27B` + **Reva** *(Supervised probe on 3,789 PV pairs + Semgrep/call graph)* | 435 pairs (v0.1 full) | 59.5% | Not reported | 40.5% | 22.1% | Not tabulated | Not tabulated | 3.0% | [arXiv:2610.35829](https://arxiv.org/abs/2610.35829) Tab. 1 |
| **Multi-Turn Repo Agent (NOT Comparable to 1-Pass)** | `Qwen/Qwen3.8-27B-FP8` + **SBVul** *(2-phase git+ripgrep MCP agent, ~49 tool calls, ~294s/fn, Tab. V Label-only)* | 200 pairs (of 435 v0.1) | *(59.25% derived)* | `64.3%` / `41.5%` / `50.5%` *(MCC 0.198)* | 23.0% | 23.5% (`47/200`) | 18.0% (`36/200`) | 53.5% (`107/200`) | 5.0% (`10/200`) | [arXiv:2611.06135](https://arxiv.org/abs/2611.06135) Tab. IV–VI |
| *Reference Floor* | *Random Guess (empirical on 564 pairs)* | 564 pairs (ICSE '25) | — | — | — | *22.70%* | *26.24%* | *26.42%* | *24.65%* | [arXiv:2403.18624](https://arxiv.org/abs/2403.18624) Tab. VIII |

**Footnotes for Section 4:**
1. *Reva* (`arXiv:2610.35829` §IV-D) reports qualitatively that asking the probed LLM (`Qwen/Qwen3.8-27B` et al.) for a direct Yes/No vulnerability verdict on the PrimeVul prompt "reduces accuracy to chance" (`7.4–8.7 pp` below the supervised probe, implying ~50.8%–52.1% accuracy), but does not tabulate standalone 1-pass per-model metrics.
2. PrimeVul ICSE 2025 Table VIII publishes only `(P-C, P-V, P-B, P-R)`, not paired `Acc` or `FPR` columns. (Mathematically on a 50/50 paired split, `FPR = P-V + P-R` and `Acc = 50% + 0.5·(P-C − P-R)`, showing that `GPT-4 CoT` achieves higher `P-C = 12.94%` via aggressive flagging with `P-V + P-R = 62.59%` false positives on patched code, whereas `StarCoder2`, `CodeGen2.5`, `GPT-3.5 CoT`, `SBVul Qwen3.8`, and our `Qwen3.8-27B-Cyber-v1` sit in the conservative low-FPR / high-`P-B` regime.)
3. Unpaired PrimeVul (`n=25,911`, 2.68% vulnerable) metrics from Table V for context only — **not** comparable to paired metrics: `UnixCoder` (`Acc 96.86%, F1 21.43%, VD-S 89.21%`), `CodeGen2.5` (`Acc 96.65%, F1 19.61%, VD-S 91.51%`), `StarCoder2` (`Acc 97.02%, F1 18.05%, VD-S 89.64%`; note `StarCoder2` collapsed from `68.26%` F1 on BigVul→BigVul to `3.09%` F1 on BigVul→PrimeVul OOD).

---

## 5. Honest Methodological Caveats (Protocol Shift Quantifications)

Before drawing conclusions from any cross-table comparison, reviewers and model-card readers must account for five empirically documented confounders:

1. **Thinking ON (Generative CoT) vs. 1-Pass Non-Thinking Log-Prob:** On **identical BF16 `Qwen/Qwen3.8-27B` weights**, Intel AutoRound and Abliterlitics document massive protocol shifts:
   - **MMLU:** `83.49%` (`lmeval` log-prob, Thinking OFF) → `87.49%` (`evalscope vllm`, Thinking ON, `max_tokens=8192`) = **`+4.00 pp`**
   - **MMLU-Pro:** `62.78%` (Thinking OFF) → `80.42%` (Intel Thinking ON) / `84.46%` (RedHatAI full Thinking ON) = **`+17.64` to `+21.68 pp`**
   - **GPQA Diamond:** `28.28%` (`lm-eval` 0-shot log-prob, Thinking OFF, Abliterlitics) → `89.2%` (Official Qwen card, Thinking ON) = **`+60.92 pp`**
   - Consequently, our model's 1-pass non-thinking log-prob scores (`88.0%` MMLU-CSec, `75.5%` CTI-MCQ, `85.0%` SecBench EN) are measured under a **stricter non-CoT scoring regime** than generative CoT harnesses (such as Cisco FAITH for `Foundation-Sec-8B-Reasoning`, `Qwen-3-8B/14B`, `o3-Mini`, `GPT-5`).
2. **Quantization Precision (4-Bit NF4 vs. BF16/FP8/API):** Calibrated 4-bit quantization preserves `98.8%–99.5%` of BF16 MMLU accuracy (`83.49% → 83.07%` on Pilcothink AutoRound; `84.46% → 83.45%` on RedHatAI INT4 MMLU-Pro), while dynamic `bitsandbytes` 4-bit NF4 introduces minor additional variance (~`0.5–1.5 pp`).
3. **Sample Size & Confidence Intervals:** Our `n=200` subsets (`CTI-MCQ`, `SecBench EN`, `ARC-Challenge`) carry 95% Wilson CIs of `±2.4` to `±6.0 pp`; `n=100` (`MMLU` subjects) carries `±4.2` to `±7.5 pp`; `n=50` pairs (`PrimeVul`) carries wide paired uncertainty. Additionally, our `SecBench EN` `n=200` subset draws sequentially from `MCQs_2730.jsonl` (covering Data Security, Cloud Security, and Standards & Compliance rather than all 9 SecBench domains).
4. **Safety Refusal Interaction (Generative vs. Log-Prob):** Abliterlitics measured an **88.1% (`59/67`) refusal rate** on HarmBench Cybercrime prompts for stock `Qwen/Qwen3.8-27B` in generative Thinking mode (`95.5%` across all 400 HarmBench items). Option-letter log-prob scoring bypasses refusal text generation, whereas generative harnesses (FAITH, CTI-Bench paper) can penalize models that refuse dual-use prompts.
5. **Zero Unverified SFT Delta Claims:** Because stock `Qwen/Qwen3.8-27B` has **no publicly reported full-split score** on any of our seven exact local benchmarks under matching protocol, **no fine-tuning improvement (`+Δ pp`) over base `Qwen/Qwen3.8-27B` can be claimed yet** from web literature alone.

---

## 6. Direct Local Apples-to-Apples Runs Still Required for Base `Qwen/Qwen3.8-27B`

To publish verified **Before vs. After (`Base Qwen/Qwen3.8-27B` → `tgtg343/Qwen3.8-27B-Cyber-v1`)** deltas in the Hugging Face Model Card and IEEE R&D paper, run `d:\CYBER\scripts\hf_official_cyber_benchmark.py` with `MODEL_ID = "Qwen/Qwen3.8-27B"`, `RUN_TAG = "base_qwen38"`, identical 4-bit NF4 quantization (`2× T4` or `1× L4`), identical `enable_thinking=False` 1-pass log-prob scoring, and **identical item counts** (`MAX_CTI_MCQ=200`, `MAX_SECBENCH=200`, `MAX_ARC=200`, `MAX_PRIMEVUL=100` — note script defaults are `300`, so set them to `200` to match the logged `Cyber-v1` run, or re-run **both** models on full splits!):

| # | Benchmark | Local Run Required for Base `Qwen/Qwen3.8-27B`? | Exact Parity Settings Required | Recommended Upgrade for Camera-Ready IEEE Paper |
| :-: | :--- | :---: | :--- | :--- |
| 1 | **MMLU Computer Security** | **YES (Mandatory)** | Full `n=100`, 5-shot, 4-bit NF4, Thinking OFF | Also run BF16 on A100-80GB if available |
| 2 | **CTI-Bench MCQ (`CTI-MCQ`)** | **YES (Mandatory)** | Identical first `n=200`, 0-shot, 4-bit NF4, Thinking OFF | Run full `n=2,500` on both Base & Cyber-v1 for zero sampling error |
| 3 | **SecBench EN MCQ** | **YES (Mandatory)** | Identical first `n=200` of `MCQs_2730.jsonl`, 0-shot, 4-bit NF4 | Run all `n=652` single-choice EN items on both models |
| 4 | **MMLU College Computer Science** | **YES (Mandatory)** | Full `n=100`, 5-shot, 4-bit NF4, Thinking OFF | Full split already covered (`n=100`) |
| 5 | **MMLU High School Computer Science** | **YES (Mandatory)** | Full `n=100`, 5-shot, 4-bit NF4, Thinking OFF | Full split already covered (`n=100`) |
| 6 | **ARC-Challenge** | **YES (Mandatory)** | Identical first `n=200`, 5-shot Regime A letter log-prob, 4-bit NF4 | Run full `n=1,172` on both models |
| 7 | **PrimeVul Paired Test** | **YES (Mandatory)** | Identical first `50` pairs (`n=100` functions) of `Andrefty/PrimeVul-v0.1-hf`, 0-shot 1-pass Yes/No | Run full `435` pairs (`870` functions) on both models + evaluate **v2** checkpoint |

---

## 7. Independent Fact-Checker Audit Log

Every major figure cited in `qwen38_base_benchmarks.md` and `cyber_sota_comparison.md` was independently re-verified verbatim against primary sources:

- **Verified Exact Matches (0 Errors):**
  - `Qwen/Qwen3.8-27B` HF README (confirms all 5 requested benchmark families are omitted officially); `Qwen/Qwen3.5-27B` HF README (`MMLU-Pro 86.1`, `MMLU-Redux 93.2`, `MMMLU 85.9`, `MMLU-ProX 82.2`).
  - Intel AutoRound (`MMLU 0.8349` vs `0.8749`; `MMLU-Pro 0.6278` vs `0.8042`), Pilcothink AutoRound (`MMLU 83.49%`, `ARC-C 58.87%`), RedHatAI (`MMLU-Pro 84.46%`), OBLITERATUS (`84.46% ± 0.46%`), Roopa & Roopa `arXiv:2610.27817v1` (`82.3%`, `1,226/1,490`), Abliterlitics (`ARC-C 59.90%`, `MMLU-Pro 62.82%`, `GPQA 28.28%`, HarmBench Cybercrime `8/67` compliant = `88.1%` refused, `orcarouter` `KL=0.0676`), oMLX (`ARC-C 96.7%`, `290/300`), `llmfan46` Qwen3.8 50% subsamples & Qwen3.5 full `n=100` subjects, `hezone` abliterated-parent proxy (`CTI-MCQ 75.60%`, `SecBench ZH 93.00%`).
  - *Reva* `arXiv:2610.35829v1` Table 1 (`VulTriage 53.9% / FPR 75.4% / P-C 16.1% / P-R 8.3%`, `VulAgent 54.5% / FPR 32.2% / P-C 20.2% / P-R 11.3%`, `Reva 59.5% / FPR 40.5% / P-C 22.1% / P-R 3.0%` on `435` pairs) and *SBVUL* `arXiv:2611.06135v1` Tables IV–VI (`P 0.643, R 0.415, F1 0.505, MCC 0.198, FPR 23.0%, P-C 47/200 [23.5%], P-V 36 [18.0%], P-B 107 [53.5%], P-R 10 [5.0%]`).
  - Trend Micro Primus `arXiv:2502.11191v3` (`0.6676`, `0.6656`, `0.6660`, `0.6420`, `0.6900`, `0.7148`, `0.8193`, `Primus-Reasoning` exclusion), Cisco Foundation-Sec `arXiv:2504.21039v1` / `2508.01059v1` / `2601.21051v1` (Tables 2 & 3 verified across all 17 models; `33.40%` `Primus-Reasoning` contamination confirmed), RedSage `arXiv:2601.22159v2` (Tables 5, 6, 14 verified verbatim), CTI-Bench `arXiv:2406.07599v3` (Tables 1 & 4 verified verbatim), SecBench `arXiv:2412.20787v3` (Table 1 `EN` column verified verbatim across all 16 models), PrimeVul ICSE 2025 `arXiv:2403.18624v2` (Tables V & VIII verified verbatim; `CodeLlama` count = `0`), Gemini 1.5 `arXiv:2403.05530v5` (Table 39: `51%` / `0.49`), Llama 3 `arXiv:2407.21783v3` (ARC-Challenge Regime A verified verbatim), Qwen2.5 `arXiv:2412.15115v2` (ARC-Challenge Regime B verified verbatim).
- **Reconciliations Added by Fact-Checker:**
  1. Corrected `qwen38_base_benchmarks.md` §6.5 / item 7 wording (`n=100 pairs / 200 functions`) to the verified local run count from `HF_README.md` and `hf_official_cyber_benchmark.py`: **`n=100` functions = `50` pairs**.
  2. Verified `Andrefty/PrimeVul-v0.1-hf` `paired/primevul_test_paired.jsonl` directly: **870 lines = 435 pairs**, resolving why 2026 papers (*Reva*, *SBVUL*) report 435 pairs while the 2024/2025 ICSE paper reports 564 pairs.
  3. Verified `secbench-hf/SecBench` `data/MCQs_2730.jsonl` directly: **2,730 total rows, 661 EN rows, 652 single-choice A/B/C/D 4-option EN rows**.
  4. Verified complete mathematical consistency of all 10 local PrimeVul metrics (`TP=3, FP=1, TN=49, FN=47; P-C=2, P-V=1, P-B=47, P-R=0` over `50` pairs).

---

## 8. Master Citation Index

1. **Qwen3.8-27B Official Card:** https://huggingface.co/Qwen/Qwen3.8-27B · **Qwen3.5-27B Card:** https://huggingface.co/Qwen/Qwen3.5-27B
2. **Intel AutoRound (`Qwen3.8-27B` BF16 MMLU / MMLU-Pro):** https://huggingface.co/Intel/Qwen3.8-27B-bpw2.8-AutoRound
3. **Pilcothink AutoRound (`Qwen3.8-27B` BF16 MMLU / ARC-C):** https://huggingface.co/Pilcothink/Qwen3.8-27B-MixedInt4-AutoRound
4. **RedHatAI (`Qwen3.8-27B` BF16 MMLU-Pro):** https://huggingface.co/RedHatAI/Qwen3.8-27B-INT4
5. **Abliterlitics (`Qwen3.8-27B` FP8 ARC-C / MMLU-Pro / HarmBench):** https://abliterlitics.dev/models/qwen38-27b/
6. **oMLX (`Qwen3.8-27B` 4-bit MLX ARC-C Regime A):** https://omlx.ai/benchmarks/intelligence/ugcbbgog
7. **Roopa & Roopa (2026) MMLU Val (`arXiv:2610.27817`):** https://arxiv.org/abs/2610.27817
8. **Lbath & Amini (2026), *Reva* (PrimeVul Paired, `arXiv:2610.35829`):** https://arxiv.org/abs/2610.35829
9. **Pinzger et al. (2026), *SBVUL* (PrimeVul Paired, `arXiv:2611.06135`):** https://arxiv.org/abs/2611.06135
10. **Yu et al. (EMNLP 2025), *Primus* (`arXiv:2502.11191`):** https://arxiv.org/abs/2502.11191
11. **Cisco Foundation-Sec Series:** Base (`arXiv:2504.21039`) https://arxiv.org/abs/2504.21039 · Instruct (`arXiv:2508.01059`) https://arxiv.org/abs/2508.01059 · v1.1 https://huggingface.co/fdtn-ai/Foundation-Sec-1.1-8B-Instruct · Reasoning / FAITH (`arXiv:2601.21051`) https://arxiv.org/abs/2601.21051
12. **Suryanto et al. (ICLR 2026), *RedSage* (`arXiv:2601.22159`):** https://arxiv.org/abs/2601.22159
13. **Alam et al. (NeurIPS 2024 Spotlight), *CTIBench* (`arXiv:2406.07599`):** https://arxiv.org/abs/2406.07599
14. **Jing et al. (2025), *SecBench* (`arXiv:2412.20787`):** https://arxiv.org/abs/2412.20787
15. **Ding et al. (ICSE 2025), *PrimeVul* (`arXiv:2403.18624`):** https://arxiv.org/abs/2403.18624
16. **Gemini Team (2024), *Gemini 1.5* (`arXiv:2403.05530`, Tab. 39):** https://arxiv.org/abs/2403.05530
17. **Grattafiori et al. (2024), *Llama 3 Herd of Models* (`arXiv:2407.21783`):** https://arxiv.org/abs/2407.21783 · **OpenAI *GPT-4* (`arXiv:2303.08774`):** https://arxiv.org/abs/2303.08774 · **Qwen2.5 (`arXiv:2412.15115`):** https://arxiv.org/abs/2412.15115
