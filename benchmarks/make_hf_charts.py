"""Generate crisp dark-mode and light-mode PNG overview charts with real 1,000-question benchmark stats."""
import os
from PIL import Image, ImageDraw, ImageFont

OUT_DIR = r"d:\CYBER\assets"
os.makedirs(OUT_DIR, exist_ok=True)


def get_font(size: int, bold: bool = False):
    candidates = [
        r"C:\Windows\Fonts\segoeuib.ttf" if bold else r"C:\Windows\Fonts\segoeui.ttf",
        r"C:\Windows\Fonts\arialbd.ttf" if bold else r"C:\Windows\Fonts\arial.ttf",
        r"C:\Windows\Fonts\consolab.ttf" if bold else r"C:\Windows\Fonts\consola.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def render_chart(theme: str, out_path: str):
    W, H = 1440, 660
    if theme == "dark":
        bg = (15, 23, 42)
        card = (30, 41, 59)
        border = (51, 65, 85)
        track = (51, 65, 85)
        fg = (241, 245, 249)
        muted = (148, 163, 184)
        accent = (56, 189, 248)
        pill_bg = (22, 33, 52)
    else:
        bg = (248, 250, 252)
        card = (255, 255, 255)
        border = (203, 213, 225)
        track = (226, 232, 240)
        fg = (15, 23, 42)
        muted = (100, 116, 139)
        accent = (2, 132, 199)
        pill_bg = (241, 245, 249)

    img = Image.new("RGB", (W, H), bg)
    d = ImageDraw.Draw(img)

    f_title = get_font(30, bold=True)
    f_sub = get_font(16, bold=False)
    f_h2 = get_font(21, bold=True)
    f_lbl = get_font(15, bold=True)
    f_val = get_font(15, bold=False)
    f_kpi = get_font(26, bold=True)
    f_foot = get_font(14, bold=False)

    # Header
    d.text((40, 24), "Qwen3.8-27B-Cyber-v1  —  1,000-Question Verified Benchmark Report", fill=fg, font=f_title)
    d.text((40, 64), "27B Hybrid DeltaNet (48 DeltaNet + 16 Full-Attn)  |  4-bit QLoRA on A100-80GB  |  Evaluated on 2x T4 (Peak VRAM: 8.3 / 9.4 GB)", fill=muted, font=f_sub)

    # Top 4 KPI pills
    kpis = [
        ("Cyber MCQ Avg (500 Qs)", "82.83%", (16, 185, 129)),
        ("MMLU Computer Security", "88.00%", (14, 165, 233)),
        ("ARC-Challenge (Retention)", "97.00%", (99, 102, 241)),
        ("Overall 6-Bench Avg (900 Qs)", "87.42%", (245, 158, 11)),
    ]
    px = 40
    pw = 326
    for title_k, val_k, col_k in kpis:
        d.rounded_rectangle((px, 102, px + pw, 174), radius=12, fill=card, outline=border, width=2)
        d.text((px + 16, 112), title_k, fill=muted, font=f_foot)
        d.text((px + 16, 134), val_k, fill=col_k, font=f_kpi)
        px += pw + 18

    # Two lower cards
    left_box = (40, 194, 705, 608)
    right_box = (735, 194, 1400, 608)
    for box in (left_box, right_box):
        d.rounded_rectangle(box, radius=16, fill=card, outline=border, width=2)

    # === LEFT CARD: 6-Benchmark MCQ Accuracy ===
    d.text((68, 214), "Official Security & Reasoning Benchmarks (900 Qs)", fill=fg, font=f_h2)
    d.text((68, 244), "Exact 1-pass ChatML (enable_thinking=False) calibrated log-prob eval", fill=muted, font=f_foot)

    bench_items = [
        ("ARC-Challenge (5-shot, n=200)",         97.00, "97.00%", (99, 102, 241)),
        ("MMLU High School CS (5-shot, n=100)",   96.00, "96.00%", (139, 92, 246)),
        ("MMLU Computer Security (5-shot, n=100)",88.00, "88.00%", (16, 185, 129)),
        ("SecBench EN MCQ (0-shot, n=200)",       85.00, "85.00%", (14, 165, 233)),
        ("MMLU College CS (5-shot, n=100)",       83.00, "83.00%", (59, 130, 246)),
        ("CTI-Bench MCQ (0-shot, n=200)",         75.50, "75.50%", (245, 158, 11)),
    ]

    y = 278
    bx, bw, bh = 68, 608, 18
    for label, pct, val_txt, color in bench_items:
        d.text((bx, y), label, fill=fg, font=f_val)
        d.text((bx + bw - d.textlength(val_txt, font=f_lbl), y), val_txt, fill=color, font=f_lbl)
        by = y + 22
        d.rounded_rectangle((bx, by, bx + bw, by + bh), radius=6, fill=track)
        fill_w = max(8, int(bw * (pct / 100.0)))
        d.rounded_rectangle((bx, by, bx + fill_w, by + bh), radius=6, fill=color)
        y += 50

    d.text((68, 578), "Confidence calibration closely tracks accuracy (e.g., MMLU-Sec: 88.0% acc vs 86.7% avg conf).", fill=muted, font=f_foot)

    # === RIGHT CARD: SecBench Domains + PrimeVul Paired Code Audit ===
    d.text((763, 214), "SecBench Per-Domain & PrimeVul Code Audit", fill=fg, font=f_h2)
    d.text((763, 244), "SecBench EN (n=200)  +  ICSE PrimeVul Paired Test (n=100, 50 commits)", fill=muted, font=f_foot)

    sec_doms = [
        ("SecBench: Data Security (72/83)",             86.7, "86.7%", (16, 185, 129)),
        ("SecBench: Cloud Security (68/80)",            85.0, "85.0%", (14, 165, 233)),
        ("SecBench: Standards & Compliance (30/37)",    81.1, "81.1%", (99, 102, 241)),
    ]
    y = 278
    rx, rw, rh = 763, 608, 16
    for label, pct, val_txt, color in sec_doms:
        d.text((rx, y), label, fill=fg, font=f_val)
        d.text((rx + rw - d.textlength(val_txt, font=f_lbl), y), val_txt, fill=color, font=f_lbl)
        by = y + 21
        d.rounded_rectangle((rx, by, rx + rw, by + rh), radius=6, fill=track)
        d.rounded_rectangle((rx, by, rx + max(8, int(rw * pct / 100.0)), by + rh), radius=6, fill=color)
        y += 47

    # Divider box for PrimeVul Paired Stats
    d.rounded_rectangle((763, 428, 1371, 566), radius=12, fill=pill_bg, outline=border, width=1)
    d.text((781, 440), "PrimeVul Paired C/C++ Test (n=100 | 50 Vuln + 50 Patched)", fill=fg, font=f_lbl)
    pv_lines = [
        ("Accuracy: 52.0%   |   Precision: 75.0%   |   Specificity (TNR): 98.0%", (16, 185, 129)),
        ("False Positive Rate (FPR): 2.0% (only 1/50 FP)   |   MCC: +0.1021",     (14, 165, 233)),
        ("Recall (TPR): 6.0% (3/50)   |   F1: 11.11%   (0 code-diff rows in v1)", (245, 158, 11)),
        ("ICSE Pairwise (50 pairs): P-C=4% | P-V=2% | P-B=94% | P-R=0.0% (0 flips)", muted),
    ]
    py = 468
    for txt, col in pv_lines:
        d.text((781, py), txt, fill=col, font=f_foot)
        py += 23

    d.text((763, 578), "Dataset v1 (8k): 78.4% Trendyol, 12.5% Pentest, 8.8% HackerOne, 0.3% OWASP.", fill=muted, font=f_foot)

    # Footer
    d.text((40, 626), "huggingface.co/tgtg343/Qwen3.8-27B-Cyber-v1   |   Evaluated 2026-12-25   |   Authorized CTF & Defensive Security Research Only", fill=accent, font=f_foot)

    img.save(out_path, optimize=True)
    print("Saved:", out_path, os.path.getsize(out_path), "bytes")


if __name__ == "__main__":
    render_chart("dark", os.path.join(OUT_DIR, "cyber_v1_overview_dark.png"))
    render_chart("light", os.path.join(OUT_DIR, "cyber_v1_overview_light.png"))
