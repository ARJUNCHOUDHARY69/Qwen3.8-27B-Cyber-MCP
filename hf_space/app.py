import os
import traceback
from threading import Thread

os.environ["HF_HUB_ENABLE_HF_TRANSFER"] = "1"
os.environ["PYTORCH_CUDA_ALLOC_CONF"] = "expandable_segments:True"

import gradio as gr
import torch
from huggingface_hub import snapshot_download
from transformers import (
    AutoModelForCausalLM,
    AutoModelForImageTextToText,
    AutoTokenizer,
    BitsAndBytesConfig,
    TextIteratorStreamer,
)

# Support BOTH Hugging Face ZeroGPU and Dedicated GPU Spaces cleanly
try:
    import spaces
    gpu_decorator = spaces.GPU(duration=120)
except Exception:
    def gpu_decorator(fn):
        return fn

MODEL_ID = "tgtg343/Qwen3.8-27B-Cyber-v1"
GRADIO_MAJOR = int(gr.__version__.split(".")[0])

MODES = {
    "🛡️ Source Code Audit": (
        "You are a senior application security engineer performing authorized source-code review. "
        "Identify all vulnerabilities with exact CWE IDs, explain the root cause, and provide clean patched code."
    ),
    "🚩 CTF Solver": (
        "You are a Capture The Flag (CTF) specialist solving authorized lab puzzles (crypto, reversing, web, binary). "
        "Show exact step-by-step math or commands and recover the flag clearly."
    ),
    "🔍 Bug Bounty Triage": (
        "You are a bug-bounty researcher writing a triage report for an authorized scope. "
        "Identify the vulnerability class, CWE ID, severity/impact, and defense-in-depth remediation."
    ),
    "⚔️ Authorized Lab Recon": (
        "You are a penetration tester inside an isolated local CTF/Docker lab. "
        "Provide a prioritized enumeration plan with exact CLI commands for each step."
    ),
}

# CPU-only startup: download weights to Space disk & load tokenizer (ZERO CUDA calls at top level!)
print(f"Pre-caching model weights for {MODEL_ID} on CPU...")
LOCAL_MODEL_DIR = snapshot_download(repo_id=MODEL_ID)
tokenizer = AutoTokenizer.from_pretrained(LOCAL_MODEL_DIR, trust_remote_code=True)
model = None


def ensure_model_loaded():
    """Lazy-loads the 27B model in 4-bit inside the GPU context (ZeroGPU + Dedicated L4/A10G safe)."""
    global model
    if model is None:
        bnb_cfg = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_quant_type="nf4",
            bnb_4bit_use_double_quant=True,
            bnb_4bit_compute_dtype=torch.bfloat16,
        )
        load_kwargs = dict(
            quantization_config=bnb_cfg,
            device_map={"": 0},
            low_cpu_mem_usage=True,
            trust_remote_code=True,
        )
        try:
            model = AutoModelForImageTextToText.from_pretrained(LOCAL_MODEL_DIR, **load_kwargs)
        except Exception:
            model = AutoModelForCausalLM.from_pretrained(LOCAL_MODEL_DIR, **load_kwargs)
        model.eval()
    return model


def to_text(val):
    if isinstance(val, str):
        return val
    if isinstance(val, list):
        return " ".join(p.get("text", str(p)) if isinstance(p, dict) else str(p) for p in val)
    return str(val)


def format_thinking(raw: str) -> str:
    text = raw.replace("<think>", "").strip()
    if "</think>" in text:
        think, ans = text.split("</think>", 1)
        think_md = "\n".join(f"> {line}" for line in think.strip().splitlines())
        return f"**🧠 Reasoning:**\n{think_md}\n\n---\n\n**✅ Answer:**\n{ans.strip()}"
    think_md = "\n".join(f"> {line}" for line in text.splitlines())
    return f"**🧠 Thinking...**\n{think_md}"


@gpu_decorator
def generate_reply(user_msg, history, sessions, active_chat, mode, max_tokens, temp):
    user_msg = to_text(user_msg).strip()
    if not user_msg:
        yield "", history, sessions, active_chat, gr.update()
        return

    clean_hist = []
    for m in (history or []):
        if isinstance(m, dict) and "role" in m:
            clean_hist.append({"role": m["role"], "content": to_text(m.get("content", ""))})

    sessions = dict(sessions or {"New Chat 1": []})

    if active_chat.startswith("New Chat") and len(clean_hist) == 0:
        new_title = (user_msg[:28] + "…") if len(user_msg) > 28 else user_msg
        if new_title in sessions:
            new_title = f"{new_title} ({len(sessions) + 1})"
        sessions.pop(active_chat, None)
        active_chat = new_title

    msgs = [{"role": "system", "content": MODES[mode]}]
    for m in clean_hist[-8:]:
        msgs.append({"role": m["role"], "content": m["content"]})
    msgs.append({"role": "user", "content": user_msg})

    clean_hist.append({"role": "user", "content": user_msg})
    clean_hist.append({"role": "assistant", "content": "⏳ *Loading GPU & Thinking...*"})
    sessions[active_chat] = clean_hist
    yield "", clean_hist, sessions, active_chat, gr.update(choices=list(sessions.keys()), value=active_chat)

    try:
        m_gpu = ensure_model_loaded()
        prompt = tokenizer.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)
        inputs = tokenizer(prompt, return_tensors="pt", truncation=True, max_length=2048).to("cuda")
        streamer = TextIteratorStreamer(tokenizer, skip_prompt=True, skip_special_tokens=True)
        err = []

        gen_kwargs = dict(**inputs, streamer=streamer, max_new_tokens=int(max_tokens), do_sample=(temp > 0))
        if temp > 0:
            gen_kwargs["temperature"] = float(temp)
            gen_kwargs["top_p"] = 0.9

        def worker():
            try:
                with torch.no_grad():
                    m_gpu.generate(**gen_kwargs)
            except Exception:
                err.append(traceback.format_exc())
                streamer.end()

        Thread(target=worker, daemon=True).start()

        raw = ""
        for chunk in streamer:
            raw += chunk
            clean_hist[-1] = {"role": "assistant", "content": format_thinking(raw)}
            sessions[active_chat] = clean_hist
            yield "", clean_hist, sessions, active_chat, gr.update()

        if err:
            clean_hist[-1] = {"role": "assistant", "content": f"⚠️ Generation Error:\n```\n{err[0]}\n```"}
            sessions[active_chat] = clean_hist
            yield "", clean_hist, sessions, active_chat, gr.update()
    except Exception:
        clean_hist[-1] = {"role": "assistant", "content": f"⚠️ Error:\n```\n{traceback.format_exc()}\n```"}
        sessions[active_chat] = clean_hist
        yield "", clean_hist, sessions, active_chat, gr.update()


def create_new_chat(sessions):
    sessions = dict(sessions or {})
    name = f"New Chat {len(sessions) + 1}"
    sessions[name] = []
    return [], sessions, name, gr.update(choices=list(sessions.keys()), value=name)


def switch_chat(selected, sessions):
    return list((sessions or {}).get(selected, [])), selected


CHATGPT_CSS = """
body, .gradio-container { background: #212121 !important; color: #ececec !important; }
.chat-header { text-align: center; padding: 6px 0 10px 0; border-bottom: 1px solid #2f2f2f; }
.pill-row textarea { background: #2f2f2f !important; border: 1px solid #444 !important; border-radius: 16px !important; color: #fff !important; }
"""

theme_obj = gr.themes.Base(primary_hue="emerald", neutral_hue="zinc").set(
    body_background_fill="#212121",
    body_background_fill_dark="#212121",
    block_background_fill="#262626",
    block_background_fill_dark="#262626",
    body_text_color="#ececec",
    body_text_color_dark="#ececec",
)

blocks_kwargs = {} if GRADIO_MAJOR >= 6 else {"theme": theme_obj, "css": CHATGPT_CSS}

with gr.Blocks(**blocks_kwargs) as demo:
    sessions_state = gr.State({"New Chat 1": []})
    active_state = gr.State("New Chat 1")

    with gr.Sidebar(open=True):
        gr.Markdown("### 🛡️ Cyber-Qwen 3.8\n`27B · 4-bit · HF Space`")
        new_btn = gr.Button("＋ New Chat", variant="primary")
        chat_list = gr.Radio(["New Chat 1"], value="New Chat 1", label="💬 Chat History")
        mode_picker = gr.Dropdown(list(MODES.keys()), value="🛡️ Source Code Audit", label="🎯 Security Mode")
        max_tok_slider = gr.Slider(256, 2048, value=1280, step=128, label="Max Output Tokens")
        temp_slider = gr.Slider(0.0, 1.0, value=0.4, step=0.1, label="Temperature")

    with gr.Column():
        gr.Markdown(
            "<div class='chat-header'><h3 style='margin:0;'>Qwen3.8-27B-Cyber-v1</h3>"
            "<span style='color:#9a9a9a;font-size:13px;'>Authorized CTF · Source Code Auditing · Bug Bounty Triage</span></div>"
        )

        cb_kwargs = {"height": 520, "show_label": False}
        if GRADIO_MAJOR < 6:
            cb_kwargs["type"] = "messages"
        chatbot = gr.Chatbot(**cb_kwargs)

        with gr.Row():
            q1 = gr.Button("🛡️ Audit C strcpy Overflow")
            q2 = gr.Button("🚩 Solve Blind XOR CTF")
            q3 = gr.Button("🔍 Triage SSRF Bug Bounty")
            q4 = gr.Button("⚔️ Plan Nmap Lab Recon")

        with gr.Row(elem_classes=["pill-row"]):
            msg_box = gr.Textbox(placeholder="Message Qwen3.8-27B-Cyber-v1...", show_label=False, scale=8, lines=1, max_lines=5)
            send_btn = gr.Button("Send ➤", variant="primary", scale=1)
            stop_btn = gr.Button("■ Stop", variant="stop", scale=1)

    ins = [msg_box, chatbot, sessions_state, active_state, mode_picker, max_tok_slider, temp_slider]
    outs = [msg_box, chatbot, sessions_state, active_state, chat_list]

    ev1 = msg_box.submit(generate_reply, ins, outs)
    ev2 = send_btn.click(generate_reply, ins, outs)

    ev3 = q1.click(lambda: ("Audit this C function for ALL vulnerabilities, give exact CWE IDs and safe code:\n\nvoid copy_user(const char *input) { char buf[64]; strcpy(buf, input); printf(\"%s\\n\", buf); }", "🛡️ Source Code Audit"), None, [msg_box, mode_picker]).then(generate_reply, ins, outs)
    ev4 = q2.click(lambda: ("Hex ciphertext: 242e2325393335272c3f\nEncrypted with a single-byte XOR key; plaintext starts with 'flag{'. Find the key and recover the full flag step by step.", "🚩 CTF Solver"), None, [msg_box, mode_picker]).then(generate_reply, ins, outs)
    ev5 = q3.click(lambda: ("In an authorized bug-bounty scope, /api/preview?url=... fetches any URL passed by the user and returns the body. Give the vulnerability class, CWE, bypasses against naive checks, and defense-in-depth fix.", "🔍 Bug Bounty Triage"), None, [msg_box, mode_picker]).then(generate_reply, ins, outs)
    ev6 = q4.click(lambda: ("Local CTF box 10.10.10.42 shows ports: 22/ssh OpenSSH 8.2p1, 80/http Apache 2.4.41 (/robots.txt lists /backup/ and /api/v1/debug), 3306/mysql. Give a prioritized recon plan with exact CLI commands.", "⚔️ Authorized Lab Recon"), None, [msg_box, mode_picker]).then(generate_reply, ins, outs)

    stop_btn.click(None, None, None, cancels=[ev1, ev2, ev3, ev4, ev5, ev6])
    new_btn.click(create_new_chat, [sessions_state], [chatbot, sessions_state, active_state, chat_list])
    chat_list.input(switch_chat, [chat_list, sessions_state], [chatbot, active_state])

if __name__ == "__main__":
    launch_kwargs = {}
    if GRADIO_MAJOR >= 6:
        launch_kwargs["theme"] = theme_obj
        launch_kwargs["css"] = CHATGPT_CSS
    demo.launch(**launch_kwargs)
