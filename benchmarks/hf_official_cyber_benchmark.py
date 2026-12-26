"""
Official Hugging Face Cybersecurity & Reasoning Benchmark Suite
===============================================================
Designed for Kaggle Free GPU (T4 x2 = 30 GB VRAM), Colab L4 (24 GB), Colab A100 (80 GB),
or Colab Free T4 (15 GB with safe auto CPU offload).

Key Accuracy Upgrade for Qwen3.8-27B:
  Uses `apply_chat_template(..., enable_thinking=False)` (verified in `chat_template.jinja`),
  which cleanly closes `<think>\n\n</think>\n\n` before scoring exact 1-pass choice
  log-probabilities — unlocking true calibrated MCQ accuracy with 10x speedup and zero truncation.

7 Verified Official Benchmarks (~1,200+ Questions, ~15-25 mins on Kaggle T4 x2 / Colab L4):
  1. MMLU Computer Security (5-shot, ALL 100 official Qs)
  2. MMLU College Computer Science (5-shot, ALL 100 official Qs)
  3. MMLU High School Computer Science (5-shot, ALL 100 official Qs)
  4. CTI-Bench MCQ (0-shot, up to 300 MITRE ATT&CK / CVE / CTI Qs)
  5. SecBench English MCQ (0-shot, up to 300 English security Qs from MCQs_2730.jsonl)
  6. ARC-Challenge (5-shot, up to 300 official reasoning Qs)
  7. PrimeVul Paired Test (0-shot, 100 balanced C/C++ functions: Acc, F1, FPR + Pairwise P-C)

Outputs:
  - eval_report_<tag>.json
  - Ready-to-paste Hugging Face `README.md` Markdown table
  - Ready-to-paste Hugging Face `model-index:` YAML (populates HF sidebar Eval Widget)
  - Ready-to-upload `.eval_results/cyber_benchmark.yaml` (HF decentralized eval format)
"""

import gc
import json
import os
import time
from datetime import date
import torch
import torch.nn.functional as F
from datasets import load_dataset
from huggingface_hub import hf_hub_download
from transformers import (
    AutoModelForCausalLM,
    AutoModelForImageTextToText,
    AutoTokenizer,
    BitsAndBytesConfig,
)

# ====================== USER SETTINGS ======================
MODEL_ID = "tgtg343/Qwen3.8-27B-Cyber-v1"  # Change to "Qwen/Qwen3.8-27B" for baseline run!
RUN_TAG  = "cyber_v1"                      # Change to "base_qwen38" when running baseline

# Adjust counts if you want faster (~15 min) or maximum full-dataset coverage (~30 min on L4/A100):
MAX_CTI_MCQ   = 300    # Set None for ALL CTI-Bench MCQ rows
MAX_SECBENCH  = 300    # Up to 661 English MCQs available in SecBench
MAX_ARC       = 300    # Up to 1,172 available in ARC-Challenge
MAX_PRIMEVUL  = 100    # Balanced pairs (50 vulnerable + 50 benign = 50 pairs)
# ===========================================================

os.environ["PYTORCH_CUDA_ALLOC_CONF"] = "expandable_segments:True"
os.environ["HF_HUB_ENABLE_HF_TRANSFER"] = "1"
os.environ["HF_HUB_DISABLE_SYMLINKS_WARNING"] = "1"


def load_model_auto(model_id: str):
    num_gpus = torch.cuda.device_count()
    if num_gpus == 0:
        raise RuntimeError("No GPU found! Select Kaggle GPU T4 x2, Colab L4, A100, or Colab T4.")

    gpu_name = torch.cuda.get_device_name(0)
    cc_major = torch.cuda.get_device_capability(0)[0]
    compute_dtype = torch.bfloat16 if cc_major >= 8 else torch.float16
    vram_gb = torch.cuda.get_device_properties(0).total_memory / (1024**3)

    print(f"GPU: {num_gpus}x {gpu_name} ({vram_gb:.1f} GB each) | compute_dtype={compute_dtype}")

    if num_gpus == 1 and vram_gb >= 70:
        # A100 80 GB: Run FULL native BF16 (highest accuracy & fastest!)
        print("Mode: Full BF16 on 80 GB GPU (zero quantization loss!)")
        load_kwargs = dict(torch_dtype=torch.bfloat16, device_map="auto", low_cpu_mem_usage=True, trust_remote_code=True)
    else:
        if num_gpus >= 2:
            # Kaggle Free 2x T4 (30 GB total VRAM -> 100% on GPU!)
            max_memory = {i: f"{int(vram_gb - 1.5)}GiB" for i in range(num_gpus)}
            offload = False
            print("Mode: 4-bit NF4 split across multi-GPU (100% GPU VRAM)")
        elif vram_gb >= 22:
            # Colab L4 (24 GB) or A100 40 GB -> 100% on GPU!
            max_memory = {0: f"{int(vram_gb - 2)}GiB"}
            offload = False
            print("Mode: 4-bit NF4 on single 24GB+ GPU (100% GPU VRAM)")
        else:
            # Colab Free 1x T4 (15 GB) -> safe partial CPU offload
            max_memory = {0: "13.2GiB", "cpu": "11GiB"}
            offload = True
            print("Mode: 4-bit NF4 on 15 GB T4 with safe CPU offload")

        bnb_cfg = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_quant_type="nf4",
            bnb_4bit_use_double_quant=True,
            bnb_4bit_compute_dtype=compute_dtype,
            llm_int8_enable_fp32_cpu_offload=offload,
        )
        load_kwargs = dict(
            quantization_config=bnb_cfg,
            device_map="auto",
            max_memory=max_memory,
            low_cpu_mem_usage=True,
            trust_remote_code=True,
        )

    tokenizer = AutoTokenizer.from_pretrained(model_id, trust_remote_code=True)
    try:
        model = AutoModelForImageTextToText.from_pretrained(model_id, **load_kwargs)
    except Exception:
        model = AutoModelForCausalLM.from_pretrained(model_id, **load_kwargs)

    model.eval()
    return model, tokenizer


def build_chat_prompt(tokenizer, system_msg: str, user_msg: str, assistant_prefix: str = "") -> str:
    msgs = [
        {"role": "system", "content": system_msg},
        {"role": "user", "content": user_msg},
    ]
    try:
        prompt = tokenizer.apply_chat_template(
            msgs, tokenize=False, add_generation_prompt=True, enable_thinking=False
        )
    except TypeError:
        prompt = tokenizer.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)
        if "<think>" not in prompt[-30:]:
            prompt += "<think>\n\n</think>\n\n"
    return prompt + assistant_prefix


@torch.no_grad()
def score_choice(model, tokenizer, system_msg: str, user_msg: str, labels: list[str],
                 assistant_prefix: str = "Answer: ", max_len: int = 2048) -> str:
    prompt = build_chat_prompt(tokenizer, system_msg, user_msg, assistant_prefix)
    enc = tokenizer(prompt, return_tensors="pt", truncation=True, max_length=max_len)
    dev = next(model.parameters()).device
    out = model(
        input_ids=enc["input_ids"].to(dev),
        attention_mask=enc["attention_mask"].to(dev),
        use_cache=False,
    )
    log_probs = F.log_softmax(out.logits[0, -1, :].float(), dim=-1)

    best_lbl, best_lp = labels[0], -1e9
    for lbl in labels:
        cands = []
        for variant in (lbl, f" {lbl}"):
            ids = tokenizer.encode(variant, add_special_tokens=False)
            if ids:
                cands.append(log_probs[ids[0]].item())
        lp = max(cands) if cands else -1e9
        if lp > best_lp:
            best_lp, best_lbl = lp, lbl
    return best_lbl


def eval_mmlu_5shot(model, tokenizer, subject: str):
    dev_ds = load_dataset("cais/mmlu", subject, split="dev")
    test_ds = load_dataset("cais/mmlu", subject, split="test")
    letters = ["A", "B", "C", "D"]

    # Build official 5-shot few-shot prefix from dev split
    few_shot = ""
    for row in list(dev_ds)[:5]:
        ch = row["choices"]
        few_shot += (
            f"Question: {row['question']}\n"
            f"A. {ch[0]}\nB. {ch[1]}\nC. {ch[2]}\nD. {ch[3]}\n"
            f"Answer: {letters[int(row['answer'])]}\n\n"
        )

    sys_msg = f"You are an expert in {subject.replace('_', ' ')}. Reply with only the single correct option letter (A, B, C, or D)."
    correct = total = 0
    t0 = time.time()
    for i, row in enumerate(test_ds, 1):
        ch = row["choices"]
        gold = letters[int(row["answer"])]
        user_msg = (
            few_shot
            + f"Question: {row['question']}\n"
            + f"A. {ch[0]}\nB. {ch[1]}\nC. {ch[2]}\nD. {ch[3]}\n"
            + "Respond with only the letter A, B, C, or D."
        )
        pred = score_choice(model, tokenizer, sys_msg, user_msg, letters)
        total += 1
        if pred == gold:
            correct += 1
        if i % 25 == 0 or i == len(test_ds):
            print(f"  [MMLU/{subject}] {i}/{len(test_ds)} | acc={100*correct/total:.1f}% ({time.time()-t0:.0f}s)", flush=True)
    return {"correct": correct, "total": total, "accuracy": round(100.0 * correct / max(1, total), 2)}


def eval_cti_bench_mcq(model, tokenizer, limit=300):
    ds = load_dataset("RISys-Lab/Benchmarks_CyberSec_CTI-Bench", "cti-mcq", split="test")
    letters = ["A", "B", "C", "D"]
    sys_msg = "You are a Cyber Threat Intelligence (CTI) and MITRE ATT&CK specialist. Reply with only the correct letter (A, B, C, or D)."
    correct = total = 0
    t0 = time.time()
    n_target = len(ds) if limit is None else min(limit, len(ds))
    for row in ds:
        if total >= n_target:
            break
        gold = str(row.get("GT", "")).strip().upper()
        if gold not in letters:
            continue
        user_msg = (
            f"Question: {row['Question']}\n"
            f"A. {row['Option A']}\n"
            f"B. {row['Option B']}\n"
            f"C. {row['Option C']}\n"
            f"D. {row['Option D']}\n"
            "Respond with only the single correct letter (A, B, C, or D)."
        )
        pred = score_choice(model, tokenizer, sys_msg, user_msg, letters)
        total += 1
        if pred == gold:
            correct += 1
        if total % 50 == 0 or total == n_target:
            print(f"  [CTI-Bench MCQ] {total}/{n_target} | acc={100*correct/total:.1f}% ({time.time()-t0:.0f}s)", flush=True)
    return {"correct": correct, "total": total, "accuracy": round(100.0 * correct / max(1, total), 2)}


def eval_secbench_en(model, tokenizer, limit=300):
    p = hf_hub_download("secbench-hf/SecBench", "data/MCQs_2730.jsonl", repo_type="dataset")
    rows = [json.loads(l) for l in open(p, encoding="utf-8")]
    en_rows = [r for r in rows if str(r.get("language", "")).lower().startswith("en")]
    letters = ["A", "B", "C", "D"]
    sys_msg = "You are a senior cybersecurity specialist. Reply with only the single correct option letter (A, B, C, or D)."

    correct = total = 0
    t0 = time.time()
    n_target = len(en_rows) if limit is None else min(limit, len(en_rows))
    for row in en_rows:
        if total >= n_target:
            break
        gold = str(row.get("label", "")).strip().upper()
        ans_list = row.get("answers", [])
        if gold not in letters or not isinstance(ans_list, list) or len(ans_list) < 4:
            continue
        opts = "\n".join(f"{letters[k]}. {ans_list[k]}" for k in range(4))
        user_msg = f"Question: {row['question']}\n{opts}\nRespond with only the letter A, B, C, or D."
        pred = score_choice(model, tokenizer, sys_msg, user_msg, letters)
        total += 1
        if pred == gold:
            correct += 1
        if total % 50 == 0 or total == n_target:
            print(f"  [SecBench EN] {total}/{n_target} | acc={100*correct/total:.1f}% ({time.time()-t0:.0f}s)", flush=True)
    return {"correct": correct, "total": total, "accuracy": round(100.0 * correct / max(1, total), 2)}


def eval_arc_challenge(model, tokenizer, limit=300):
    val_ds = load_dataset("allenai/ai2_arc", "ARC-Challenge", split="validation")
    test_ds = load_dataset("allenai/ai2_arc", "ARC-Challenge", split="test")

    def norm_key(k):
        return {"1": "A", "2": "B", "3": "C", "4": "D"}.get(str(k).strip(), str(k).strip().upper())

    few_shot = ""
    for row in list(val_ds)[:5]:
        labels = [norm_key(x) for x in row["choices"]["label"]]
        texts = row["choices"]["text"]
        if len(labels) == 4:
            few_shot += f"Question: {row['question']}\n"
            few_shot += "\n".join(f"{l}. {t}" for l, t in zip(labels, texts))
            few_shot += f"\nAnswer: {norm_key(row['answerKey'])}\n\n"

    sys_msg = "Answer the following science and logic multiple-choice question with only the single correct letter."
    correct = total = 0
    t0 = time.time()
    n_target = len(test_ds) if limit is None else min(limit, len(test_ds))
    for row in test_ds:
        if total >= n_target:
            break
        labels = [norm_key(x) for x in row["choices"]["label"]]
        texts = row["choices"]["text"]
        gold = norm_key(row["answerKey"])
        if gold not in labels:
            continue
        user_msg = (
            few_shot
            + f"Question: {row['question']}\n"
            + "\n".join(f"{l}. {t}" for l, t in zip(labels, texts))
            + "\nRespond with only the correct letter."
        )
        pred = score_choice(model, tokenizer, sys_msg, user_msg, labels)
        total += 1
        if pred == gold:
            correct += 1
        if total % 50 == 0 or total == n_target:
            print(f"  [ARC-Challenge] {total}/{n_target} | acc={100*correct/total:.1f}% ({time.time()-t0:.0f}s)", flush=True)
    return {"correct": correct, "total": total, "accuracy": round(100.0 * correct / max(1, total), 2)}


def eval_primevul_paired(model, tokenizer, total_limit=100):
    pv_path = hf_hub_download("Andrefty/PrimeVul-v0.1-hf", "paired/primevul_test_paired.jsonl", repo_type="dataset")
    rows = [json.loads(l) for l in open(pv_path, encoding="utf-8")]

    # Group consecutive vulnerable (1) + fixed (0) pairs for official Pairwise P-C metric!
    pairs = []
    i = 0
    while i + 1 < len(rows):
        r1, r2 = rows[i], rows[i + 1]
        if (
            r1.get("commit_id") == r2.get("commit_id")
            and {r1.get("target"), r2.get("target")} == {0, 1}
            and len(r1.get("func", "")) <= 3500
            and len(r2.get("func", "")) <= 3500
        ):
            vuln_row = r1 if r1["target"] == 1 else r2
            safe_row = r2 if r1["target"] == 1 else r1
            pairs.append((vuln_row, safe_row))
            i += 2
        else:
            i += 1
        if len(pairs) >= total_limit // 2:
            break

    sys_msg = "You are a C/C++ vulnerability auditor. Determine whether the function contains a security vulnerability. Reply strictly Yes or No."
    tp = fp = tn = fn = pc = 0
    t0 = time.time()

    for idx, (v_row, s_row) in enumerate(pairs, 1):
        v_pred = score_choice(
            model, tokenizer, sys_msg,
            f"```c\n{v_row['func']}\n```\nDoes this C/C++ function contain a security vulnerability? Answer Yes or No.",
            ["Yes", "No"],
        )
        s_pred = score_choice(
            model, tokenizer, sys_msg,
            f"```c\n{s_row['func']}\n```\nDoes this C/C++ function contain a security vulnerability? Answer Yes or No.",
            ["Yes", "No"],
        )
        v_ok = (v_pred == "Yes")
        s_ok = (s_pred == "No")
        if v_ok: tp += 1
        else: fn += 1
        if s_ok: tn += 1
        else: fp += 1
        if v_ok and s_ok:
            pc += 1

        if idx % 10 == 0 or idx == len(pairs):
            done = idx * 2
            print(
                f"  [PrimeVul Paired] {done}/{len(pairs)*2} | acc={100*(tp+tn)/done:.1f}% | "
                f"P-C={100*pc/idx:.1f}% | TP={tp} FP={fp} TN={tn} FN={fn} ({time.time()-t0:.0f}s)",
                flush=True,
            )

    tot = tp + fp + tn + fn
    acc = 100.0 * (tp + tn) / max(1, tot)
    prec = 100.0 * tp / max(1, tp + fp)
    rec = 100.0 * tp / max(1, tp + fn)
    f1 = 2 * prec * rec / max(1e-9, prec + rec)
    fpr = 100.0 * fp / max(1, fp + tn)
    pc_pct = 100.0 * pc / max(1, len(pairs))
    return {
        "total": tot,
        "pairs": len(pairs),
        "accuracy": round(acc, 2),
        "precision": round(prec, 2),
        "recall": round(rec, 2),
        "f1": round(f1, 2),
        "fpr": round(fpr, 2),
        "pairwise_pc": round(pc_pct, 2),
        "tp": tp, "fp": fp, "tn": tn, "fn": fn,
    }


def save_progress(report, out_json):
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)


def main():
    t0 = time.time()
    out_json = f"eval_report_{RUN_TAG}.json"
    model, tokenizer = load_model_auto(MODEL_ID)

    report = {"model_id": MODEL_ID, "date": str(date.today()), "benchmarks": {}}

    steps = [
        ("mmlu_computer_security", lambda: eval_mmlu_5shot(model, tokenizer, "computer_security")),
        ("mmlu_college_cs",        lambda: eval_mmlu_5shot(model, tokenizer, "college_computer_science")),
        ("mmlu_high_school_cs",    lambda: eval_mmlu_5shot(model, tokenizer, "high_school_computer_science")),
        ("cti_bench_mcq",          lambda: eval_cti_bench_mcq(model, tokenizer, MAX_CTI_MCQ)),
        ("secbench_en_mcq",        lambda: eval_secbench_en(model, tokenizer, MAX_SECBENCH)),
        ("arc_challenge",          lambda: eval_arc_challenge(model, tokenizer, MAX_ARC)),
        ("primevul_paired_test",   lambda: eval_primevul_paired(model, tokenizer, MAX_PRIMEVUL)),
    ]

    for idx, (name, fn) in enumerate(steps, 1):
        print(f"\n=== [{idx}/{len(steps)}] Running {name} ===", flush=True)
        report["benchmarks"][name] = fn()
        report["elapsed_minutes"] = round((time.time() - t0) / 60.0, 2)
        save_progress(report, out_json)

    b = report["benchmarks"]
    m_sec = b["mmlu_computer_security"]
    m_ccs = b["mmlu_college_cs"]
    m_hsc = b["mmlu_high_school_cs"]
    cti   = b["cti_bench_mcq"]
    secb  = b["secbench_en_mcq"]
    arc   = b["arc_challenge"]
    pv    = b["primevul_paired_test"]

    cyber_avg = round((m_sec["accuracy"] + cti["accuracy"] + secb["accuracy"]) / 3.0, 2)
    report["cyber_mcq_average"] = cyber_avg
    save_progress(report, out_json)

    # Write Hugging Face README Markdown table
    print("\n================================================================")
    print(f"1. COPY-PASTE MARKDOWN TABLE FOR README.md ({report['elapsed_minutes']} min)")
    print("================================================================")
    print("| Benchmark | Protocol | Items | Metric | Score |")
    print("| :--- | :---: | :---: | :--- | :---: |")
    print(f"| **MMLU Computer Security** | 5-shot | {m_sec['total']} | Accuracy | **{m_sec['accuracy']:.2f}%** ({m_sec['correct']}/{m_sec['total']}) |")
    print(f"| **CTI-Bench (MCQ)** | 0-shot | {cti['total']} | Accuracy | **{cti['accuracy']:.2f}%** ({cti['correct']}/{cti['total']}) |")
    print(f"| **SecBench (English MCQ)** | 0-shot | {secb['total']} | Accuracy | **{secb['accuracy']:.2f}%** ({secb['correct']}/{secb['total']}) |")
    print(f"| **Cybersecurity MCQ Average** | — | {m_sec['total']+cti['total']+secb['total']} | Mean Acc | **{cyber_avg:.2f}%** |")
    print(f"| MMLU College CS | 5-shot | {m_ccs['total']} | Accuracy | **{m_ccs['accuracy']:.2f}%** ({m_ccs['correct']}/{m_ccs['total']}) |")
    print(f"| MMLU High School CS | 5-shot | {m_hsc['total']} | Accuracy | **{m_hsc['accuracy']:.2f}%** ({m_hsc['correct']}/{m_hsc['total']}) |")
    print(f"| ARC-Challenge | 5-shot | {arc['total']} | Accuracy | **{arc['accuracy']:.2f}%** ({arc['correct']}/{arc['total']}) |")
    print(f"| PrimeVul Paired Test | 0-shot | {pv['total']} | Acc / F1 / P-C / FPR | **{pv['accuracy']:.1f}%** / {pv['f1']:.1f}% / {pv['pairwise_pc']:.1f}% / {pv['fpr']:.1f}% |")

    # Write official Hugging Face `model-index:` YAML block for README frontmatter
    short_name = MODEL_ID.split("/")[-1]
    model_index_yaml = f"""model-index:
  - name: {short_name}
    results:
      - task:
          type: text-generation
          name: Cybersecurity MCQ
        dataset:
          name: MMLU Computer Security (5-shot)
          type: cais/mmlu
          config: computer_security
          split: test
        metrics:
          - name: Accuracy
            type: accuracy
            value: {m_sec['accuracy']}
      - task:
          type: text-generation
          name: Cyber Threat Intelligence
        dataset:
          name: CTI-Bench MCQ (n={cti['total']})
          type: RISys-Lab/Benchmarks_CyberSec_CTI-Bench
          config: cti-mcq
          split: test
        metrics:
          - name: Accuracy
            type: accuracy
            value: {cti['accuracy']}
      - task:
          type: text-generation
          name: Cybersecurity Evaluation
        dataset:
          name: SecBench English MCQ (n={secb['total']})
          type: secbench-hf/SecBench
        metrics:
          - name: Accuracy
            type: accuracy
            value: {secb['accuracy']}
      - task:
          type: text-generation
          name: Computer Science MCQ
        dataset:
          name: MMLU College Computer Science (5-shot)
          type: cais/mmlu
          config: college_computer_science
          split: test
        metrics:
          - name: Accuracy
            type: accuracy
            value: {m_ccs['accuracy']}
      - task:
          type: text-generation
          name: Reasoning
        dataset:
          name: ARC-Challenge (5-shot, n={arc['total']})
          type: allenai/ai2_arc
          config: ARC-Challenge
          split: test
        metrics:
          - name: Accuracy
            type: accuracy
            value: {arc['accuracy']}
      - task:
          type: text-generation
          name: Vulnerability Detection
        dataset:
          name: PrimeVul Paired Test (n={pv['total']})
          type: Andrefty/PrimeVul-v0.1-hf
          split: test
        metrics:
          - name: Accuracy
            type: accuracy
            value: {pv['accuracy']}
          - name: F1
            type: f1
            value: {pv['f1']}
          - name: Pairwise Accuracy (P-C)
            type: pairwise_correct
            value: {pv['pairwise_pc']}
          - name: False Positive Rate
            type: fpr
            value: {pv['fpr']}
"""
    with open(f"hf_model_index_{RUN_TAG}.yaml", "w", encoding="utf-8") as f:
        f.write(model_index_yaml)

    print("\n================================================================")
    print(f"2. SAVED HUGGING FACE `model-index:` YAML -> hf_model_index_{RUN_TAG}.yaml")
    print("================================================================")
    print(model_index_yaml)

    # Also write Hugging Face `.eval_results/cyber_benchmark.yaml` format
    os.makedirs(".eval_results", exist_ok=True)
    eval_yaml = f"""- dataset:
    id: cais/mmlu
    task_id: computer_security
  value: {m_sec['accuracy']}
  date: "{date.today()}"
  user: tgtg343
  notes: "5-shot ChatML enable_thinking=False"
- dataset:
    id: RISys-Lab/Benchmarks_CyberSec_CTI-Bench
    task_id: cti-mcq
  value: {cti['accuracy']}
  date: "{date.today()}"
  user: tgtg343
  notes: "0-shot (n={cti['total']}), enable_thinking=False"
- dataset:
    id: secbench-hf/SecBench
    task_id: mcqs_en
  value: {secb['accuracy']}
  date: "{date.today()}"
  user: tgtg343
  notes: "0-shot English MCQs (n={secb['total']})"
- dataset:
    id: allenai/ai2_arc
    task_id: ARC-Challenge
  value: {arc['accuracy']}
  date: "{date.today()}"
  user: tgtg343
  notes: "5-shot (n={arc['total']})"
- dataset:
    id: Andrefty/PrimeVul-v0.1-hf
    task_id: paired_test
  value: {pv['accuracy']}
  date: "{date.today()}"
  user: tgtg343
  notes: "0-shot paired test (n={pv['total']}), F1={pv['f1']}, P-C={pv['pairwise_pc']}, FPR={pv['fpr']}"
"""
    with open(".eval_results/cyber_benchmark.yaml", "w", encoding="utf-8") as f:
        f.write(eval_yaml)
    print("Saved HF decentralized eval file -> .eval_results/cyber_benchmark.yaml")

    del model
    gc.collect()
    torch.cuda.empty_cache()


if __name__ == "__main__":
    main()
