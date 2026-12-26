"""Generate crisp dark-mode and light-mode SOTA cybersecurity benchmark comparison table PNGs."""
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


# Verified primary-source rows (exact numbers from d:\CYBER\research\VERIFIED_COMPARISON_TABLE.md)
# Format: (model, tag, mmlu_sec, cti_mcq, secbench_en, avg, source, highlight)
ROWS = [
    ("GPT-5",                        "Frontier API", 93.2, 81.9, 88.8, 87.97, "FAITH (arXiv:2601.21051)",   False),
    ("GPT-4.1",                      "Frontier API", 87.2, 76.0, 87.2, 83.47, "FAITH (arXiv:2601.21051)",   False),
    ("Qwen3.8-27B-Cyber-v1 (Ours)*", "27B Cyber",    88.0, 75.5, 85.0, 82.83, "Local 4-bit NF4 (No-Think)", True),
    ("GPT-OSS-120B",                 "120B Open",    88.0, 71.4, 85.3, 81.57, "FAITH (arXiv:2601.21051)",   False),
    ("o3-Mini",                      "Frontier API", 85.8, 71.6, 86.9, 81.43, "FAITH (arXiv:2601.21051)",   False),
    ("Llama-3.3-70B-Instruct",       "70B Open",     86.4, 69.2, 84.2, 79.93, "FAITH (arXiv:2601.21051)",   False),
    ("RedSage-32B-LoRA",             "32B Cyber",    84.0, 71.6, 83.8, 79.80, "ICLR '26 (arXiv:2601.22159)",False),
    ("Qwen3-32B (Non-Think)",        "32B Open",     84.0, 70.0, 84.2, 79.42, "ICLR '26 (arXiv:2601.22159)",False),
    ("Llama-Primus-Nemotron-70B",    "70B Cyber",    83.4, 70.5, 83.0, 78.97, "FAITH (arXiv:2601.21051)",   False),
    ("RedSage-8B-DPO",               "8B Cyber",     79.0, 70.8, 80.1, 76.63, "ICLR '26 (arXiv:2601.22159)",False),
    ("Foundation-Sec-8B-Reasoning",  "8B Cyber",     78.2, 69.1, 72.5, 73.27, "Cisco (arXiv:2601.21051)",   False),
    ("Foundation-Sec-8B-Instruct",   "8B Cyber",     77.0, 65.0, 74.4, 72.13, "Cisco (arXiv:2601.21051)",   False),
    ("Llama-Primus-Merged (8B)",     "8B Cyber",     76.2, 60.4, 74.9, 70.50, "FAITH (arXiv:2601.21051)",   False),
]


def draw_mini_bar(d, x, y, w, h, pct, track_col, fill_col):
    d.rounded_rectangle((x, y, x + w, y + h), radius=4, fill=track_col)
    fw = max(6, int(w * (pct / 100.0)))
    d.rounded_rectangle((x, y, x + fw, y + h), radius=4, fill=fill_col)


def render_comparison(theme: str, out_path: str):
    W, H = 1480, 960
    if theme == "dark":
        bg = (15, 23, 42)
        card = (23, 33, 52)
        header_bg = (30, 41, 59)
        row_alt = (20, 29, 46)
        row_hi = (16, 48, 66)
        hi_border = (16, 185, 129)
        border = (51, 65, 85)
        track = (51, 65, 85)
        fg = (241, 245, 249)
        muted = (148, 163, 184)
        accent = (56, 189, 248)
        badge_colors = {
            "27B Cyber":    ((16, 185, 129), (255, 255, 255)),
            "32B Cyber":    ((14, 165, 233), (255, 255, 255)),
            "70B Cyber":    ((14, 165, 233), (255, 255, 255)),
            "8B Cyber":     ((2, 132, 199),  (255, 255, 255)),
            "Frontier API": ((124, 58, 237), (255, 255, 255)),
            "120B Open":    ((71, 85, 105),  (241, 245, 249)),
            "70B Open":     ((71, 85, 105),  (241, 245, 249)),
            "32B Open":     ((71, 85, 105),  (241, 245, 249)),
        }
    else:
        bg = (248, 250, 252)
        card = (255, 255, 255)
        header_bg = (241, 245, 249)
        row_alt = (248, 250, 252)
        row_hi = (236, 253, 245)
        hi_border = (16, 185, 129)
        border = (203, 213, 225)
        track = (226, 232, 240)
        fg = (15, 23, 42)
        muted = (100, 116, 139)
        accent = (2, 132, 199)
        badge_colors = {
            "27B Cyber":    ((5, 150, 105),  (255, 255, 255)),
            "32B Cyber":    ((2, 132, 199),  (255, 255, 255)),
            "70B Cyber":    ((2, 132, 199),  (255, 255, 255)),
            "8B Cyber":     ((14, 116, 144), (255, 255, 255)),
            "Frontier API": ((109, 40, 217), (255, 255, 255)),
            "120B Open":    ((100, 116, 139),(255, 255, 255)),
            "70B Open":     ((100, 116, 139),(255, 255, 255)),
            "32B Open":     ((100, 116, 139),(255, 255, 255)),
        }

    img = Image.new("RGB", (W, H), bg)
    d = ImageDraw.Draw(img)

    f_title = get_font(29, bold=True)
    f_sub   = get_font(15, bold=False)
    f_th    = get_font(14, bold=True)
    f_row   = get_font(15, bold=False)
    f_row_b = get_font(15, bold=True)
    f_tag   = get_font(12, bold=True)
    f_src   = get_font(13, bold=False)
    f_h2    = get_font(17, bold=True)
    f_foot  = get_font(13, bold=False)

    # Header
    d.text((38, 22), "Qwen3.8-27B-Cyber-v1  —  Verified SOTA Cybersecurity Comparison Table", fill=fg, font=f_title)
    d.text(
        (38, 60),
        "Primary-source arXiv benchmarks (Cisco FAITH & RedSage ICLR '26) vs. tgtg343/Qwen3.8-27B-Cyber-v1  |  Sorted by 3-Benchmark Cyber Avg",
        fill=muted,
        font=f_sub,
    )

    # Main Table Container
    tx1, ty1, tx2, ty2 = 38, 96, W - 38, 704
    d.rounded_rectangle((tx1, ty1, tx2, ty2), radius=14, fill=card, outline=border, width=2)

    # Column X coordinates
    c_model = 58
    c_tag   = 358
    c_mmlu  = 488
    c_cti   = 688
    c_sec   = 888
    c_avg   = 1088
    c_src   = 1236

    # Table Header Bar
    d.rounded_rectangle((tx1 + 2, ty1 + 2, tx2 - 2, ty1 + 44), radius=12, fill=header_bg)
    d.rectangle((tx1 + 2, ty1 + 30, tx2 - 2, ty1 + 44), fill=header_bg)
    d.line((tx1 + 2, ty1 + 44, tx2 - 2, ty1 + 44), fill=border, width=1)

    headers = [
        (c_model, "Model"),
        (c_tag,   "Category"),
        (c_mmlu,  "MMLU Comp. Sec."),
        (c_cti,   "CTI-Bench MCQ"),
        (c_sec,   "SecBench EN"),
        (c_avg,   "Cyber Avg"),
        (c_src,   "Primary Source / Protocol"),
    ]
    for hx, htxt in headers:
        d.text((hx, ty1 + 13), htxt, fill=fg, font=f_th)

    # Table Rows
    row_h = 43
    y = ty1 + 46
    for idx, (model, tag, mmlu, cti, sec, avg, src, is_ours) in enumerate(ROWS):
        ry2 = y + row_h
        if is_ours:
            d.rectangle((tx1 + 2, y, tx2 - 2, ry2), fill=row_hi)
            d.rectangle((tx1 + 2, y, tx1 + 7, ry2), fill=hi_border)
            d.line((tx1 + 2, y, tx2 - 2, y), fill=hi_border, width=2)
            d.line((tx1 + 2, ry2, tx2 - 2, ry2), fill=hi_border, width=2)
        elif idx % 2 == 1:
            d.rectangle((tx1 + 2, y, tx2 - 2, ry2), fill=row_alt)

        if not is_ours and idx < len(ROWS) - 1:
            d.line((tx1 + 14, ry2, tx2 - 14, ry2), fill=border, width=1)

        name_font = f_row_b if is_ours else f_row
        name_col = (16, 185, 129) if (is_ours and theme == "dark") else ((4, 120, 87) if is_ours else fg)
        d.text((c_model, y + 11), model, fill=name_col, font=name_font)

        # Category Pill
        bg_b, fg_b = badge_colors[tag]
        tw = int(d.textlength(tag, font=f_tag))
        pw = tw + 18
        d.rounded_rectangle((c_tag, y + 10, c_tag + pw, y + 32), radius=6, fill=bg_b)
        d.text((c_tag + 9, y + 13), tag, fill=fg_b, font=f_tag)

        # Metric Cells with inline progress bars
        bar_w = 104
        bar_h = 8
        col_mmlu = (16, 185, 129) if is_ours else (56, 189, 248)
        col_cti  = (16, 185, 129) if is_ours else (245, 158, 11)
        col_sec  = (16, 185, 129) if is_ours else (139, 92, 246)
        col_avg  = (16, 185, 129) if is_ours else (99, 102, 241)

        for cx, val, col in (
            (c_mmlu, mmlu, col_mmlu),
            (c_cti,  cti,  col_cti),
            (c_sec,  sec,  col_sec),
        ):
            vtxt = f"{val:5.1f}%"
            d.text((cx, y + 11), vtxt, fill=(fg if is_ours else fg), font=(f_row_b if is_ours else f_row))
            draw_mini_bar(d, cx + 62, y + 18, bar_w, bar_h, val, track, col)

        # Cyber Avg pill/bold value
        avg_txt = f"{avg:5.2f}%"
        d.text((c_avg, y + 11), avg_txt, fill=(col_avg if is_ours else fg), font=f_row_b)

        # Source
        d.text((c_src, y + 13), src, fill=(fg if is_ours else muted), font=f_src)
        y += row_h

    # === BOTTOM TWO COMPARISON CARDS (ARC-Challenge + PrimeVul Paired) ===
    by1, by2 = 722, 892
    l_card = (38, by1, 725, by2)
    r_card = (755, by1, W - 38, by2)
    for box in (l_card, r_card):
        d.rounded_rectangle(box, radius=14, fill=card, outline=border, width=2)

    # Bottom-Left: ARC-Challenge Regime A (4-choice MCQ)
    d.text((58, by1 + 14), "General Reasoning Retention: ARC-Challenge (4-Choice Regime A)", fill=fg, font=f_h2)
    arc_items = [
        ("Qwen3.8-27B-Cyber-v1 (Ours, 5-shot, n=200)", 97.0, True),
        ("Llama 3.1 405B Instruct (0-shot, n=1,172)",  96.9, False),
        ("GPT-4o  /  Base Qwen3.8-27B MLX (Think ON)", 96.7, False),
        ("GPT-4 (0125)  /  Llama 3.1 70B Instruct",    94.8, False),
    ]
    ay = by1 + 46
    for lbl, sc, ours in arc_items:
        col = (16, 185, 129) if ours else (99, 102, 241)
        val_s = "96.4% / 94.8%" if "70B" in lbl else f"{sc:.1f}%"
        d.text((58, ay), lbl, fill=(col if ours else fg), font=(f_row_b if ours else f_src))
        tw_v = d.textlength(val_s, font=f_row_b)
        d.text((705 - tw_v, ay), val_s, fill=(col if ours else fg), font=f_row_b)
        draw_mini_bar(d, 448, ay + 6, 142, 8, sc, track, col)
        ay += 29

    # Bottom-Right: PrimeVul Paired C/C++ Vulnerability Detection
    d.text((775, by1 + 14), "Code Auditing: PrimeVul Paired C/C++ (ICSE 2025 Metrics)", fill=fg, font=f_h2)
    pv_items = [
        ("Qwen3.8-27B-Cyber-v1 (Ours, 1-pass, 50 pairs)", "Acc 52.0% | P-C 4.0% | FPR 2.0% | P-R 0%", True),
        ("CodeGen2.5-7B (PrimeVul FT, 564 pairs)",        "P-C 3.0% | P-B 84.2% | P-R 2.0%",          False),
        ("StarCoder2-7B (PrimeVul FT, 564 pairs)",        "P-C 2.3% | P-B 88.3% | P-R 1.2%",          False),
        ("GPT-4 CoT (API)  |  Gemini 1.5 Pro (1-pass)",   "GPT-4 P-C 12.9% (62.6% FPR) | Gem 51%",    False),
    ]
    py = by1 + 46
    for lbl, stat, ours in pv_items:
        col = (16, 185, 129) if ours else fg
        d.text((775, py), lbl, fill=col, font=(f_src if not ours else get_font(13, bold=True)))
        tw_s = d.textlength(stat, font=get_font(13, bold=ours))
        d.text((W - 58 - tw_s, py), stat, fill=(col if ours else muted), font=get_font(13, bold=ours))
        py += 29

    # Honest Protocol Footnote Footer
    d.text(
        (38, 906),
        "*Protocol note: Ours evaluated in 4-bit NF4, 1-pass non-thinking log-prob (MMLU n=100; CTI-MCQ & SecBench EN n=200, 95% Wilson CI +/-5-6%). Peer rows use published",
        fill=muted,
        font=f_foot,
    )
    d.text(
        (38, 926),
        "BF16/API full splits (CTI n=2,500; SecBench EN n=595). Base Qwen/Qwen3.8-27B has no publicly reported cyber MCQ scores; Primus-Reasoning excluded on CTI (contaminated).",
        fill=accent,
        font=f_foot,
    )

    img.save(out_path, optimize=True)
    print("Saved:", out_path, os.path.getsize(out_path), "bytes")


if __name__ == "__main__":
    render_comparison("dark",  os.path.join(OUT_DIR, "cyber_v1_sota_comparison_dark.png"))
    render_comparison("light", os.path.join(OUT_DIR, "cyber_v1_sota_comparison_light.png"))
