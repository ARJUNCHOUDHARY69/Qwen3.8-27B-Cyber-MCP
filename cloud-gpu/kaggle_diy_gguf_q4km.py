"""DIY Kaggle-only BF16 -> Q4_K_M GGUF converter & direct uploader to tgtg343/Qwen3.8-27B-Cyber-v1.

Settings on Kaggle:
  - Accelerator : None (CPU, 30 GB RAM — uses 0 GPU quota!)
  - Internet    : ON
"""
import getpass
import os
import shutil
import subprocess
import sys
import time

REPO_ID = "tgtg343/Qwen3.8-27B-Cyber-v1"
QUANT_TYPE = "Q4_K_M"
FINAL_GGUF_NAME = f"Qwen3.8-27B-Cyber-v1-{QUANT_TYPE}.gguf"

LLAMA_DIR = "/kaggle/working/llama.cpp"
OUT_GGUF = f"/kaggle/working/{FINAL_GGUF_NAME}"
TMP_INTERMEDIATE = "/tmp/cyber_intermediate.gguf"


def run(cmd, cwd=None, env=None):
    print(f"\n$ {' '.join(cmd)}", flush=True)
    subprocess.run(cmd, cwd=cwd, env=env, check=True)


def disk_free_gib(path):
    return shutil.disk_usage(path).free / (1024 ** 3)


def main():
    hf_token = getpass.getpass("Paste Hugging Face WRITE token (hf_...): ").strip()
    if not hf_token.startswith("hf_"):
        raise ValueError("Invalid token: must start with 'hf_'")

    env = os.environ.copy()
    env["HF_TOKEN"] = hf_token
    env["HUGGING_FACE_HUB_TOKEN"] = hf_token
    env["HF_HUB_ENABLE_HF_TRANSFER"] = "0"

    # ------------------------------------------------------------------
    # [1/4] Clone latest llama.cpp & build ONLY llama-quantize (~30s)
    # ------------------------------------------------------------------
    print("\n=== [1/4] BUILDING LATEST llama.cpp (llama-quantize ONLY) ===", flush=True)
    if not os.path.exists(LLAMA_DIR):
        run(["git", "clone", "--depth", "1", "https://github.com/ggml-org/llama.cpp.git", LLAMA_DIR])

    quant_bin = os.path.join(LLAMA_DIR, "build", "bin", "llama-quantize")
    if not os.path.exists(quant_bin):
        run(
            [
                "cmake", "-B", "build",
                "-DGGML_CUDA=OFF",
                "-DLLAMA_OPENSSL=OFF",
                "-DLLAMA_CURL=OFF",
                "-DLLAMA_BUILD_TESTS=OFF",
                "-DLLAMA_BUILD_EXAMPLES=OFF",
                "-DLLAMA_BUILD_SERVER=OFF",
            ],
            cwd=LLAMA_DIR,
        )
        run(
            ["cmake", "--build", "build", "--config", "Release", "--target", "llama-quantize", f"-j{os.cpu_count() or 4}"],
            cwd=LLAMA_DIR,
        )

    # Install matching gguf-py from the exact cloned llama.cpp repo + required deps
    run([sys.executable, "-m", "pip", "install", "-q", "-U", "huggingface_hub", "transformers", "sentencepiece", "protobuf", "safetensors", "requests"])
    run([sys.executable, "-m", "pip", "install", "-q", "-e", os.path.join(LLAMA_DIR, "gguf-py")])

    # ------------------------------------------------------------------
    # [2/4] Stream tensors directly from HF (--remote = 0 GB safetensors on disk!)
    # ------------------------------------------------------------------
    free_tmp = disk_free_gib("/tmp")
    free_work = disk_free_gib("/kaggle/working")
    print(f"\nDisk check -> /tmp free: {free_tmp:.1f} GiB | /kaggle/working free: {free_work:.1f} GiB", flush=True)
    if free_work < 17.5:
        raise RuntimeError(f"/kaggle/working only has {free_work:.1f} GiB free (need >= 17.5 GiB for {QUANT_TYPE}). Clear /kaggle/working and re-run.")

    # Prefer pristine BF16 (~50.1 GiB); auto-fallback to Q8_0 (~27 GiB) only if /tmp is unexpectedly small
    if free_tmp >= 52.5:
        outtype = "bf16"
        allow_requant = False
        print("Mode: PRISTINE BF16 -> Q4_K_M (zero double-quantization loss!)", flush=True)
    else:
        outtype = "q8_0"
        allow_requant = True
        print(f"WARNING: /tmp has {free_tmp:.1f} GiB (<52.5 GiB). Falling back to Q8_0 -> Q4_K_M.", flush=True)

    if os.path.exists(TMP_INTERMEDIATE):
        os.remove(TMP_INTERMEDIATE)

    print(f"\n=== [2/4] STREAM-CONVERTING {REPO_ID} -> {outtype.upper()} GGUF (0 GB safetensors cached) ===", flush=True)
    t0 = time.time()
    run(
        [
            sys.executable,
            os.path.join(LLAMA_DIR, "convert_hf_to_gguf.py"),
            REPO_ID,
            "--remote",
            "--outtype", outtype,
            "--outfile", TMP_INTERMEDIATE,
        ],
        env=env,
    )
    inter_gb = os.path.getsize(TMP_INTERMEDIATE) / (1024 ** 3)
    print(f"Intermediate {outtype.upper()} GGUF ready: {inter_gb:.2f} GiB in {(time.time() - t0)/60:.1f} min", flush=True)

    # ------------------------------------------------------------------
    # [3/4] Quantize to Q4_K_M into /kaggle/working & free /tmp immediately
    # ------------------------------------------------------------------
    print(f"\n=== [3/4] QUANTIZING -> {OUT_GGUF} ({QUANT_TYPE}) ===", flush=True)
    if os.path.exists(OUT_GGUF):
        os.remove(OUT_GGUF)
    q_cmd = [quant_bin]
    if allow_requant:
        q_cmd.append("--allow-requantize")
    q_cmd += [TMP_INTERMEDIATE, OUT_GGUF, QUANT_TYPE, str(os.cpu_count() or 4)]

    t1 = time.time()
    run(q_cmd)

    # Free /tmp right away
    os.remove(TMP_INTERMEDIATE)
    final_gb = os.path.getsize(OUT_GGUF) / (1024 ** 3)
    print(f"Quantized {FINAL_GGUF_NAME}: {final_gb:.2f} GiB in {(time.time() - t1)/60:.1f} min (deleted /tmp intermediate)", flush=True)

    # ------------------------------------------------------------------
    # [4/4] Upload Q4_K_M.gguf directly into the SAME repo (no new repo!)
    # ------------------------------------------------------------------
    print(f"\n=== [4/4] UPLOADING {FINAL_GGUF_NAME} -> https://huggingface.co/{REPO_ID} ===", flush=True)
    from huggingface_hub import HfApi

    api = HfApi(token=hf_token)
    t2 = time.time()
    api.upload_file(
        path_or_fileobj=OUT_GGUF,
        path_in_repo=FINAL_GGUF_NAME,
        repo_id=REPO_ID,
        repo_type="model",
        commit_message=f"Add {QUANT_TYPE} GGUF quantized weights ({final_gb:.2f} GiB, built on Kaggle)",
    )
    print(f"\nDONE in {(time.time() - t2)/60:.1f} min!", flush=True)
    print(f"Live in SAME repo: https://huggingface.co/{REPO_ID}/tree/main")
    print(f"Run anywhere with Ollama: ollama run hf.co/{REPO_ID}:{QUANT_TYPE}")


if __name__ == "__main__":
    main()
