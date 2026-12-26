"""BULLETPROOF FAST Kaggle 2x T4 Server for tgtg343/Qwen3.8-27B-Cyber-v1 (llama-server CUDA + 32K Context).

Fixes every Kaggle + 5ire + Cloudflare failure mode:
  1. Strips HF-5.x-only `{% generation %}` tags from chat_template.jinja so llama.cpp minja never crashes.
  2. Safe 32,768-token (32K) context with FP16 KV + `-b 512 -ub 256` (~9.8 / 14.6 GiB per T4 -> zero OOM!).
  3. Uses `--protocol http2 --edge-ip-version 4` for Cloudflare on Kaggle (bypasses UDP/IPv6 drops).
  4. Runs BOTH a local AND a public Cloudflare `POST /v1/chat/completions` self-test BEFORE printing LIVE!

Kaggle Notebook Settings:
  - Accelerator : GPU T4 x2 (30 GB VRAM)
  - Internet    : ON
"""
import collections
import gc
import json
import os
import re
import secrets
import socket
import subprocess
import sys
import tarfile
import threading
import time
import urllib.request

# Free any leftover PyTorch/transformers model still held in this Jupyter kernel's GPU VRAM
for _old in ("model", "tokenizer", "app", "inputs", "input_ids", "out_ids"):
    globals().pop(_old, None)
gc.collect()
try:
    import torch
    if torch.cuda.is_available():
        torch.cuda.empty_cache()
        torch.cuda.ipc_collect()
except Exception:
    pass

print("=== GPU VRAM CHECK ===", flush=True)
subprocess.run(
    ["nvidia-smi", "--query-gpu=index,name,memory.used,memory.free,memory.total", "--format=csv"],
    check=False,
)

# ==============================================================================
# CONFIGURATION (FAST + ROCK-SOLID 32K CONTEXT ON KAGGLE 2x TESLA T4)
# ==============================================================================
REPO_ID = "tgtg343/Qwen3.8-27B-Cyber-v1"
GGUF_FILE = "Qwen3.8-27B-Cyber-v1-Q4_K_M.gguf"
CTX_SIZE = 32768            # 32K context = 2.0 GiB FP16 KV total (~1.0 GiB/GPU -> ~4.7 GiB free/GPU!)


def pick_free_port(preferred: int = 8081) -> int:
    for p in (preferred, 8082, 8083, 0):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(("127.0.0.1", p))
                return s.getsockname()[1]
            except OSError:
                continue
    return 8089


PORT = pick_free_port(8081)  # Auto-picks a free port so old uvicorn on 8000 never collides!
API_KEY = "cyber-" + secrets.token_urlsafe(18)
LLAMA_TAG = "b13710"

LLAMA_DIR = "/tmp/llama_bin"
MODEL_DIR = "/tmp/cyber_gguf"
CLOUDFLARED_BIN = "/tmp/cloudflared"

os.makedirs(LLAMA_DIR, exist_ok=True)
os.makedirs(MODEL_DIR, exist_ok=True)
os.environ["HF_XET_HIGH_PERFORMANCE"] = "1"

subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-U", "huggingface_hub"], check=True)
from huggingface_hub import hf_hub_download


def download_and_extract(url: str, dest_dir: str):
    fname = os.path.join("/tmp", url.rsplit("/", 1)[-1])
    if not os.path.exists(fname):
        print(f"Downloading {url.rsplit('/', 1)[-1]} ...", flush=True)
        subprocess.run(["wget", "-q", "--show-progress", "-O", fname, url], check=True)
    with tarfile.open(fname, "r:gz") as tf:
        tf.extractall(dest_dir)
    os.remove(fname)


def find_llama_server(root: str):
    server_bin = None
    lib_dirs = set()
    for dirpath, _, filenames in os.walk(root):
        for fn in filenames:
            if fn == "llama-server":
                server_bin = os.path.join(dirpath, fn)
            if ".so" in fn:
                lib_dirs.add(dirpath)
    return server_bin, sorted(lib_dirs)


def post_chat_test(url: str, api_key: str, model_id: str, timeout: int = 60):
    payload = json.dumps(
        {
            "model": model_id,
            "messages": [{"role": "user", "content": "Reply with OK only."}],
            "max_tokens": 24,
            "temperature": 0.0,
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        f"{url.rstrip('/')}/v1/chat/completions",
        data=payload,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        msg = data["choices"][0]["message"]
        return (msg.get("content") or msg.get("reasoning_content") or "").strip()


# ==============================================================================
# [1/4] PREBUILT LLAMA.CPP CUDA BINARIES + CLOUDFLARED
# ==============================================================================
print("\n=== [1/4] SETTING UP LLAMA.CPP CUDA + CLOUDFLARED ===", flush=True)
llama_bin, lib_dirs = find_llama_server(LLAMA_DIR)
if not llama_bin:
    base = f"https://github.com/ggml-org/llama.cpp/releases/download/{LLAMA_TAG}"
    download_and_extract(f"{base}/llama-{LLAMA_TAG}-bin-ubuntu-cuda-12.8-x64.tar.gz", LLAMA_DIR)
    download_and_extract(f"{base}/cudart-llama-{LLAMA_TAG}-bin-ubuntu-cuda-12.8-x64.tar.gz", LLAMA_DIR)
    llama_bin, lib_dirs = find_llama_server(LLAMA_DIR)
    assert llama_bin, f"llama-server not found in {LLAMA_DIR}"
    os.chmod(llama_bin, 0o755)

if not os.path.exists(CLOUDFLARED_BIN):
    subprocess.run(
        [
            "wget", "-q", "-O", CLOUDFLARED_BIN,
            "https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64",
        ],
        check=True,
    )
    os.chmod(CLOUDFLARED_BIN, 0o755)

run_env = os.environ.copy()
run_env["LD_LIBRARY_PATH"] = ":".join(lib_dirs + [run_env.get("LD_LIBRARY_PATH", "")]).rstrip(":")
print(f"Ready: {llama_bin}", flush=True)

# ==============================================================================
# [2/4] DOWNLOAD GGUF + SANITIZE CHAT TEMPLATE FOR LLAMA.CPP MINJA
# ==============================================================================
print(f"\n=== [2/4] PREPARING {GGUF_FILE} (15.59 GiB) + CLEAN JINJA TEMPLATE ===", flush=True)
t0 = time.time()
gguf_path = hf_hub_download(repo_id=REPO_ID, filename=GGUF_FILE, local_dir=MODEL_DIR)
raw_tpl_path = hf_hub_download(repo_id=REPO_ID, filename="chat_template.jinja", local_dir=MODEL_DIR)

# Strip Transformers-5.x training-only `{%- generation %}` / `{%- endgeneration %}` tags
raw_tpl = open(raw_tpl_path, "r", encoding="utf-8").read()
clean_tpl = re.sub(r"\{%-?\s*end?generation\s*-?%\}", "", raw_tpl)
clean_tpl_path = os.path.join(MODEL_DIR, "chat_template_clean.jinja")
with open(clean_tpl_path, "w", encoding="utf-8") as f:
    f.write(clean_tpl)
print(f"Model & clean template ready in {time.time() - t0:.1f}s", flush=True)

# ==============================================================================
# [3/4] START LLAMA-SERVER ON 2x T4 + RUN LOCAL INFERENCE SMOKE TEST
# ==============================================================================
subprocess.run(["pkill", "-9", "-f", "llama-server"], check=False)
subprocess.run(["pkill", "-9", "-f", "cloudflared"], check=False)
time.sleep(1)

print(f"\n=== [3/4] LAUNCHING LLAMA-SERVER ON 2x T4 (CTX={CTX_SIZE:,}, FP16 KV) ===", flush=True)
server_cmd = [
    llama_bin,
    "-m", gguf_path,
    "--alias", REPO_ID,
    "--host", "127.0.0.1",
    "--port", str(PORT),
    "--api-key", API_KEY,
    "-ngl", "99",
    "--split-mode", "layer",
    "--tensor-split", "1,1",
    "-c", str(CTX_SIZE),
    "-np", "1",
    "-b", "512",
    "-ub", "256",
    "--flash-attn", "auto",
    "--jinja",
    "--chat-template-file", clean_tpl_path,
    "--reasoning-format", "deepseek",
    "--temp", "0.2",
    "--top-p", "0.9",
]

llama_proc = subprocess.Popen(
    server_cmd,
    env=run_env,
    stdout=subprocess.PIPE,
    stderr=subprocess.STDOUT,
    text=True,
    bufsize=1,
)

recent_logs = collections.deque(maxlen=80)
live_logging = {"on": False}


def _drain_llama_logs():
    for line in llama_proc.stdout:
        s = line.rstrip()
        recent_logs.append(s)
        if live_logging["on"] and any(
            k in s for k in ("tok/s", "POST /v1/", "prompt eval", "eval time", "error", "ERR", "WARN", "slot ")
        ):
            print(f"[llama] {s}", flush=True)


threading.Thread(target=_drain_llama_logs, daemon=True).start()

# Wait for /health == 200
ready = False
for _ in range(180):
    if llama_proc.poll() is not None:
        raise RuntimeError(f"llama-server exited (code {llama_proc.returncode}):\n" + "\n".join(recent_logs))
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{PORT}/health", timeout=2) as r:
            if r.status == 200:
                ready = True
                break
    except Exception:
        time.sleep(1)

if not ready:
    raise RuntimeError("llama-server did not pass /health within 180s:\n" + "\n".join(recent_logs))

# REAL local POST /v1/chat/completions smoke test BEFORE opening Cloudflare!
print("Running local inference smoke test (/v1/chat/completions)...", flush=True)
try:
    t_smoke = time.time()
    reply = post_chat_test(f"http://127.0.0.1:{PORT}", API_KEY, REPO_ID, timeout=90)
    print(f"[PASS] Local inference OK in {time.time() - t_smoke:.1f}s -> {reply[:80]!r}", flush=True)
except Exception as e:
    raise RuntimeError(f"Local inference FAILED: {e}\n--- llama-server logs ---\n" + "\n".join(recent_logs))

# ==============================================================================
# [4/4] OPEN CLOUDFLARE HTTP2/IPv4 TUNNEL + PUBLIC END-TO-END SMOKE TEST
# ==============================================================================
print("\n=== [4/4] OPENING CLOUDFLARE TUNNEL (--protocol http2 --edge-ip-version 4) ===", flush=True)
tunnel_proc = subprocess.Popen(
    [
        CLOUDFLARED_BIN,
        "tunnel",
        "--protocol", "http2",
        "--edge-ip-version", "4",
        "--url", f"http://127.0.0.1:{PORT}",
        "--no-autoupdate",
    ],
    stdout=subprocess.PIPE,
    stderr=subprocess.STDOUT,
    text=True,
    bufsize=1,
)

public_url = None
tunnel_logs = collections.deque(maxlen=60)


def _drain_tunnel_logs():
    global public_url
    for line in tunnel_proc.stdout:
        s = line.rstrip()
        tunnel_logs.append(s)
        if not public_url:
            m = re.search(r"https://[a-zA-Z0-9-]+\.trycloudflare\.com", s)
            if m:
                public_url = m.group(0)
        if any(k in s for k in ("ERR", "Registered tunnel connection", "disconnected", "Unregistered")):
            print(f"[tunnel] {s}", flush=True)


threading.Thread(target=_drain_tunnel_logs, daemon=True).start()

# Wait for public URL + verify a REAL POST /v1/chat/completions succeeds through Cloudflare!
t_wait = time.time()
public_ok = False
last_err = ""
while time.time() - t_wait < 90:
    if tunnel_proc.poll() is not None:
        raise RuntimeError("cloudflared exited:\n" + "\n".join(tunnel_logs))
    if llama_proc.poll() is not None:
        raise RuntimeError("llama-server exited:\n" + "\n".join(recent_logs))
    if public_url:
        try:
            pub_reply = post_chat_test(public_url, API_KEY, REPO_ID, timeout=30)
            print(f"[PASS] Public Cloudflare chat test OK -> {pub_reply[:80]!r}", flush=True)
            public_ok = True
            break
        except Exception as e:
            last_err = str(e)
    time.sleep(3)

if not public_url or not public_ok:
    raise RuntimeError(
        f"Public Cloudflare chat test failed ({public_url}) | last_err={last_err}\n"
        + "\n".join(tunnel_logs)
    )

print("\n" + "=" * 74, flush=True)
print("100% END-TO-END VERIFIED LIVE! READY FOR 5IRE / OPENCODE / KALI MCP", flush=True)
print("=" * 74, flush=True)
print(f"Base URL       : {public_url}/v1", flush=True)
print(f"API Key        : {API_KEY}", flush=True)
print(f"Model Name     : {REPO_ID}", flush=True)
print(f"Context Window : {CTX_SIZE:,} tokens (32K FP16 KV — ~4.7 GiB free per T4)", flush=True)
print(f"Web Chat UI    : {public_url}/", flush=True)
print("=" * 74 + "\n", flush=True)

live_logging["on"] = True
try:
    while True:
        if llama_proc.poll() is not None:
            raise RuntimeError("llama-server crashed:\n" + "\n".join(recent_logs))
        if tunnel_proc.poll() is not None:
            raise RuntimeError("cloudflared stopped:\n" + "\n".join(tunnel_logs))
        time.sleep(2)
except KeyboardInterrupt:
    pass
finally:
    tunnel_proc.terminate()
    llama_proc.terminate()
