"""Step 1: Build the 8,000-row deduplicated Cybersecurity + Reasoning dataset (cyber_distill_8k.jsonl)."""
import hashlib
import json
import os
import random
import re
from datasets import load_dataset

random.seed(42)
OUT_FILE = "/mnt/local-scratch/combined_data/cyber_distill_8k.jsonl"
os.makedirs(os.path.dirname(OUT_FILE), exist_ok=True)

SYSTEM_PROMPT = (
    "You are an expert cybersecurity assistant for authorized CTF challenges, "
    "bug-bounty methodology, source-code vulnerability auditing, and defense. "
    "Reason step by step, verify findings carefully, and provide exact root causes and fixes."
)

SOURCES = [
    # --- 4,000 DISTILLATION (THE BRAIN) ---
    ("trendmicro-ailab/Primus-Reasoning", 1500),
    ("expertdata-factory/cybersecurity-reasoning-cot-v1", 1000),
    ("saidutta69/CyberSec-Reasoning-Premium", 800),
    ("Manusagents/Omni-Frontier-Distillation-SFT-Cyber-security-Coding-dataset-collection-v2", 700),
    # --- 4,000 PRACTICAL CYBER (THE HANDS) ---
    ("WhitzardAgent/CyberAgentTrace", 1000),
    ("theelderemo/pentesting-explanations", 1000),
    ("Hacker0x01/hackerone_disclosed_reports", 700),
    ("starsofchance/CVEfixes_v1.0.8", 700),
    ("AYI-NEDJIMI/bug-bounty-pentest-en", 600),
]

BACKUPS = [
    "Trendyol/Trendyol-Cybersecurity-Instruction-Tuning-Dataset",
    "Adelsamir01/CyberLLMInstruct",
]


def to_messages(repo, row):
    # 1. Multi-turn messages / conversations
    conv = row.get("messages") or row.get("conversations")
    if isinstance(conv, list) and len(conv) >= 2:
        msgs = [{"role": "system", "content": SYSTEM_PROMPT}]
        for t in conv:
            if not isinstance(t, dict):
                continue
            r = str(t.get("role") or t.get("from") or "").lower()
            c = str(t.get("content") or t.get("value") or "").strip()
            if not c:
                continue
            if r in ("user", "human"):
                msgs.append({"role": "user", "content": c})
            elif r in ("assistant", "gpt", "model"):
                msgs.append({"role": "assistant", "content": c})
        if len(msgs) >= 3 and msgs[-1]["role"] == "assistant":
            return msgs

    # 2. CVEfixes vulnerable -> patched code
    if "CVEfixes" in repo:
        v = str(row.get("vulnerable_code") or row.get("code_before") or row.get("func_before") or "")
        fx = str(row.get("fixed_code") or row.get("code_after") or row.get("func_after") or "")
        cwe = row.get("cwe_id") or row.get("cwe") or "Vulnerability"
        desc = str(row.get("description") or row.get("commit_msg") or "")[:600]
        if v and fx and v != fx:
            return [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": f"Audit this code for vulnerabilities ({cwe}) and write the patched version:\n\n```\n{v[:2500]}\n```"},
                {"role": "assistant", "content": f"**Finding:** {cwe}\n**Details:** {desc}\n\n**Patched Code:**\n```\n{fx[:2500]}\n```"},
            ]

    # 3. HackerOne disclosed reports
    if "hackerone" in repo.lower():
        title = str(row.get("title") or "").strip()
        weakness = str(row.get("weakness") or row.get("cwe") or "Security Issue")
        body = str(row.get("vulnerability_information") or row.get("report") or row.get("text") or "").strip()
        if title and len(body) > 100:
            return [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": f"Write a structured triage & root-cause breakdown for this bug class: {title} ({weakness})."},
                {"role": "assistant", "content": body[:4500]},
            ]

    # 4. Instruction / Prompt + optional CoT Reasoning + Answer
    q = str(row.get("instruction") or row.get("prompt") or row.get("question") or row.get("user") or "").strip()
    extra = str(row.get("input") or "").strip()
    if extra and row.get("instruction"):
        q = f"{q}\n\n{extra}"
    thought = str(row.get("reasoning") or row.get("thought") or row.get("thinking") or row.get("cot") or "").strip()
    a = str(row.get("output") or row.get("response") or row.get("answer") or row.get("assistant") or row.get("solution") or "").strip()
    if thought and "<think>" not in a:
        a = f"<think>\n{thought}\n</think>\n\n{a}"
    if len(q) >= 15 and len(a) >= 40:
        return [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": q},
            {"role": "assistant", "content": a},
        ]
    return None


def main():
    rows, seen = [], set()

    def pull(repo, quota):
        added = 0
        try:
            ds = load_dataset(repo, streaming=True)
            split = "train" if "train" in ds else next(iter(ds))
            for item in ds[split]:
                if added >= quota:
                    break
                msgs = to_messages(repo, item)
                if not msgs:
                    continue
                full = "\n".join(m["content"] for m in msgs)
                if not (100 <= len(full) <= 7500):
                    continue
                h = hashlib.sha256(re.sub(r"\s+", " ", msgs[1]["content"].lower())[:250].encode()).hexdigest()
                if h in seen:
                    continue
                seen.add(h)
                rows.append({"messages": msgs, "source": repo})
                added += 1
            print(f"[OK]   {repo}: +{added}")
        except Exception as e:
            print(f"[SKIP] {repo}: {e}")

    for repo, q in SOURCES:
        pull(repo, q)

    for b_repo in BACKUPS:
        if len(rows) >= 8000:
            break
        pull(b_repo, 8000 - len(rows))

    random.shuffle(rows)
    with open(OUT_FILE, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    print(f"\nDONE! Saved {len(rows)} combined Cyber + Distillation rows -> {OUT_FILE}")


if __name__ == "__main__":
    main()
