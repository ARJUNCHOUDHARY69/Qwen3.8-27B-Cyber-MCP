"""Step 2: Architecture-Aware 4-Bit QLoRA Fine-Tuning of Qwen3.8-27B on 1x NVIDIA A100-80GB."""
import os
import subprocess
import torch
import torch.nn as nn
import bitsandbytes as bnb
from datasets import load_dataset
from unsloth import FastLanguageModel
from unsloth.chat_templates import train_on_responses_only
from trl import SFTConfig, SFTTrainer

os.chdir("/mnt/local-scratch")

MODEL_PATH   = "/mnt/local-scratch/m11/"
LORA_DIR     = "/mnt/local-scratch/final_lora/"     # Safe backup before merging
FINAL_DIR    = "/mnt/local-scratch/final/"          # Merged 16-bit model
FINAL_Q4_DIR = "/mnt/local-scratch/finalq4km/"      # Export directory

# 1. Load 27B model in 4-bit NF4
model, tokenizer = FastLanguageModel.from_pretrained(
    model_name=MODEL_PATH,
    max_seq_length=2048,
    dtype=None,
    load_in_4bit=True,
)
tok = getattr(tokenizer, "tokenizer", tokenizer)

# 2. Freeze vision layers & dynamically target all 64 language layers (DeltaNet + Full Attention + MLP)
for name, p in model.named_parameters():
    if any(k in name.lower() for k in ("visual", "vision", "merger")):
        p.requires_grad = False

target_modules = sorted({
    name.split(".")[-1]
    for name, mod in model.named_modules()
    if isinstance(mod, (nn.Linear, bnb.nn.Linear4bit))
    and not any(s in name.lower() for s in ("visual", "vision", "merger", "lm_head", "embed"))
})
print("Adapting layers:", target_modules)

model = FastLanguageModel.get_peft_model(
    model,
    r=16,
    target_modules=target_modules,
    lora_alpha=32,
    lora_dropout=0,
    bias="none",
    use_gradient_checkpointing="unsloth",
    random_state=42,
)

# 3. Load & format the 8k Cyber + Distillation dataset
ds = load_dataset("json", data_files="/mnt/local-scratch/combined_data/cyber_distill_8k.jsonl", split="train")
ds = ds.map(
    lambda b: {"text": [tok.apply_chat_template(m, tokenize=False, add_generation_prompt=False) for m in b["messages"]]},
    batched=True,
    remove_columns=ds.column_names,
)

# 4. SFT Training (500 steps = ~51 min on A100-SXM4-80GB, 116.7M / 27.47B = 0.42% trainable)
trainer = SFTTrainer(
    model=model,
    processing_class=tok,
    train_dataset=ds,
    args=SFTConfig(
        output_dir="/mnt/local-scratch/checkpoints_8k",
        dataset_text_field="text",
        max_length=2048,
        packing=False,
        group_by_length=True,
        per_device_train_batch_size=4,
        gradient_accumulation_steps=4,
        learning_rate=1e-4,
        lr_scheduler_type="cosine",
        warmup_ratio=0.05,
        num_train_epochs=1,
        bf16=True,
        optim="adamw_8bit",
        logging_steps=10,
        save_strategy="steps",
        save_steps=100,
        save_total_limit=2,
        report_to="none",
        seed=42,
    ),
)

trainer = train_on_responses_only(
    trainer,
    instruction_part="<|im_start|>user\n",
    response_part="<|im_start|>assistant\n",
)

trainer.train()

# 5A. Save LoRA adapter backup (~445 MB)
print("\n[1/3] Saving LoRA backup ->", LORA_DIR)
model.save_pretrained(LORA_DIR)
tok.save_pretrained(LORA_DIR)

# 5B. Merge & save full 16-bit BF16 model (12 shards, 50.97 GB)
print("\n[2/3] Merging & saving full 16-bit model ->", FINAL_DIR)
model.save_pretrained_merged(FINAL_DIR, tokenizer, save_method="merged_16bit")

# 5C. Export Q4_K_M GGUF (or quantize directly via cloud-gpu/kaggle_diy_gguf_q4km.py)
print("\n[3/3] Exporting Q4_K_M GGUF ->", FINAL_Q4_DIR)
model.save_pretrained_gguf(FINAL_Q4_DIR, tokenizer, quantization_method="q4_k_m")

print("\nALL DONE!")
subprocess.run(["ls", "-lh", FINAL_DIR], check=False)
subprocess.run(["ls", "-lh", FINAL_Q4_DIR], check=False)
