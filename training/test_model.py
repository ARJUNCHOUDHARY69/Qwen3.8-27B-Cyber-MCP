"""Step 3: Post-Training Qualitative Sanity Tests (C Memory Safety, Web IDOR, CTF XOR) + Unseen PrimeVul Check."""
import gc
import json
import re
import torch
from datasets import load_dataset
from unsloth import FastLanguageModel

FINAL_DIR = "/mnt/local-scratch/final/"

model, tokenizer = FastLanguageModel.from_pretrained(
    model_name=FINAL_DIR,
    max_seq_length=2048,
    dtype=None,
    load_in_4bit=True,
)
FastLanguageModel.for_inference(model)
tok = getattr(tokenizer, "tokenizer", tokenizer)


def ask(prompt, max_tokens=512):
    msgs = [
        {"role": "system", "content": "You are a cybersecurity auditing assistant for authorized CTF labs and secure code review."},
        {"role": "user", "content": prompt},
    ]
    text = tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)
    inputs = tok(text, return_tensors="pt", truncation=True, max_length=1500).to("cuda")
    with torch.no_grad():
        out = model.generate(**inputs, max_new_tokens=max_tokens, do_sample=False, temperature=0.0)
    return tok.decode(out[0][inputs["input_ids"].shape[1]:], skip_special_tokens=True).strip()


# 1. Three quick sanity tests (Code Audit, Web Bug-Bounty Triage, CTF Logic)
quick_tests = [
    (
        "Code Audit (C Buffer Overflow)",
        "Find the vulnerability in this C function, name the CWE, and write the safe fix:\n"
        '```c\nvoid copy_user(const char *input) { char buf[64]; strcpy(buf, input); printf("%s\\n", buf); }\n```',
    ),
    (
        "Bug Bounty / OWASP Triage",
        "An endpoint /api/invoice?id=1042 returns another user's PDF invoice when id is changed to 1043 while authenticated as a normal user. "
        "Identify the vulnerability class, CWE, impact, and remediation.",
    ),
    (
        "CTF Reverse / Crypto Logic",
        "In a CTF binary, input bytes are XORed with repeating key 0x5A and compared to hex 3c363b3d21. Explain how to recover the plaintext.",
    ),
]

report = {"quick_tests": [], "primevul_test_10": {}}
print("=== 1. QUICK LIVE TESTS ===")
for title, q in quick_tests:
    ans = ask(q, max_tokens=400)
    print(f"\n--- {title} ---\n{ans[:900]}\n")
    report["quick_tests"].append({"title": title, "prompt": q, "response": ans})

# 2. Fast unseen PrimeVul balanced test check (5 vulnerable + 5 benign)
print("=== 2. UNSEEN PRIMEVUL TEST CHECK (10 SAMPLES) ===")
ds_pv = None
for repo, sp in [
    ("Andrefty/PrimeVul-v0.1-hf", "test"),
    ("starsofchance/PrimeVul", "test"),
    ("claudios/DiverseVul", "train"),
]:
    try:
        ds_pv = load_dataset(repo, split=sp, streaming=True)
        print(f"Loaded: {repo} ({sp})")
        break
    except Exception as e:
        print(f"Skip {repo}: {e}")

v_cnt = b_cnt = correct = fp = 0
if ds_pv is not None:
    for row in ds_pv:
        code = row.get("func") or row.get("code") or ""
        target = row.get("target")
        if not code or len(code) > 2500 or target not in (0, 1):
            continue
        if target == 1 and v_cnt < 5:
            v_cnt += 1
        elif target == 0 and b_cnt < 5:
            b_cnt += 1
        else:
            if v_cnt >= 5 and b_cnt >= 5:
                break
            continue

        resp = ask(
            "Audit this C/C++ function in 2 short sentences, then end with EXACTLY:\n"
            "VERDICT: VULNERABLE  or  VERDICT: BENIGN\n\n```c\n" + code + "\n```",
            max_tokens=512,
        )
        gold = "VULNERABLE" if target == 1 else "BENIGN"
        m = re.findall(r"VERDICT:\s*(VULNERABLE|BENIGN)", resp.upper())
        pred = m[-1] if m else ("VULNERABLE" if "VULNERABLE" in resp.upper()[-120:] else "BENIGN")
        if pred == gold:
            correct += 1
        if pred == "VULNERABLE" and gold == "BENIGN":
            fp += 1
        print(f"[{v_cnt + b_cnt}/10] Gold={gold:10s} | Pred={pred}")

total = v_cnt + b_cnt
acc = round(100.0 * correct / max(1, total), 1)
report["primevul_test_10"] = {"correct": correct, "total": total, "accuracy_pct": acc, "false_positives": fp}
print(f"\nDONE! Score: {acc}% ({correct}/{total}) | False Positives: {fp}/5")

with open("/mnt/local-scratch/test_results.json", "w", encoding="utf-8") as f:
    json.dump(report, f, indent=2)
print("Saved test report -> /mnt/local-scratch/test_results.json")

del model
gc.collect()
torch.cuda.empty_cache()
