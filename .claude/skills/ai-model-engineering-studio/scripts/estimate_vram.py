#!/usr/bin/env python3
"""Zero-dependency heuristic VRAM estimator for AI Model Engineering Studio."""
from __future__ import annotations

import argparse
import json
import math
import sys
from typing import Any

BYTES_PER_PARAM: dict[str, float] = {
    "fp32": 4.0,
    "fp16": 2.0,
    "bf16": 2.0,
    "int8": 1.0,
    "int4": 0.5,
}

VRAM_TIERS_GB: list[int] = [4, 6, 8, 12, 16, 24, 32, 40, 48, 80, 128, 160, 240, 320, 640]
HEADROOM_MULTIPLIER = 1.15  # Recommend tier with ~15% safety headroom
TRAINABLE_ADAPTER_FRACTION = 0.015  # ~1.5% trainable LoRA/QLoRA params heuristic


def recommend_tier(total_gb: float) -> str:
    required_with_headroom = total_gb * HEADROOM_MULTIPLIER
    for tier in VRAM_TIERS_GB:
        if required_with_headroom <= tier:
            if tier > 80:
                cards_80 = math.ceil(tier / 80)
                return f">= {tier} GB (multi-GPU, e.g., {cards_80}x80GB)"
            return f">= {tier} GB"
    cards_80 = math.ceil(required_with_headroom / 80)
    return f">= {int(math.ceil(required_with_headroom))} GB (multi-GPU, e.g., {cards_80}x80GB)"


def estimate_vram(
    params_b: float,
    precision: str,
    mode: str,
    batch_size: int,
    seq_len: int,
) -> dict[str, Any]:
    bpp = BYTES_PER_PARAM[precision]
    seq_factor = seq_len / 2048.0
    notes: list[str] = [
        "Heuristic estimate in decimal GB (1B params x 2 bytes = 2.0 GB; ~0.931 GiB/GB).",
        "Actual usage varies with model architecture (GQA vs MHA, hidden dim, MoE), FlashAttention, optimizer choice, and allocator fragmentation.",
    ]

    quant_meta_gb = (0.08 if precision == "int4" else 0.05 if precision == "int8" else 0.0) * params_b
    trainable_b = params_b * TRAINABLE_ADAPTER_FRACTION

    if mode == "inference":
        weights_gb = params_b * bpp
        optimizer_and_grads_gb = 0.0
        # KV cache heuristic: ~0.52 MB/token for 7B MHA in fp16/bf16 (~7.5e-5 GB/token/B).
        # GQA models (e.g., Llama-3 8B) use roughly 4x less KV cache.
        kv_precision_scale = 2.0 if precision == "fp32" else 1.0
        kv_cache_gb = params_b * 7.5e-5 * batch_size * seq_len * kv_precision_scale
        activation_buffer_gb = 0.04 * params_b * batch_size * seq_factor
        activations_and_kv_gb = kv_cache_gb + activation_buffer_gb
        framework_overhead_gb = 1.0 + quant_meta_gb
        notes.append("Inference KV cache assumes standard MHA in fp16/bf16 (or fp32 when --precision fp32); GQA/MQA models use less.")

    elif mode == "lora":
        adapter_weight_bytes = 4.0 if precision == "fp32" else 2.0
        weights_gb = params_b * bpp + trainable_b * adapter_weight_bytes
        # AdamW fp32 master/m/v + grad (~14 bytes/trainable param)
        optimizer_and_grads_gb = trainable_b * 14.0
        # Assumes gradient checkpointing enabled
        activations_and_kv_gb = 0.22 * params_b * batch_size * seq_factor
        framework_overhead_gb = 1.25 + quant_meta_gb
        notes.append(
            f"LoRA assumes ~{TRAINABLE_ADAPTER_FRACTION * 100:.1f}% trainable params, AdamW optimizer states, and gradient checkpointing enabled."
        )

    elif mode == "qlora":
        if precision != "int4":
            notes.append(
                f"QLoRA uses 4-bit quantized base weights (0.5 bytes/param) with bf16/fp16 adapters; overriding --precision {precision} for base weight sizing."
            )
        weights_gb = params_b * 0.5 + trainable_b * 2.0
        # Paged 8-bit AdamW + grads + headroom (~10 bytes/trainable param)
        optimizer_and_grads_gb = trainable_b * 10.0
        # Assumes gradient checkpointing enabled
        activations_and_kv_gb = 0.24 * params_b * batch_size * seq_factor
        framework_overhead_gb = 1.3 + 0.08 * params_b  # Includes NF4 double-quant metadata & dequant buffers
        notes.append(
            f"QLoRA assumes 4-bit NF4 base weights, ~{TRAINABLE_ADAPTER_FRACTION * 100:.1f}% bf16/fp16 trainable adapters, paged 8-bit optimizer, and gradient checkpointing."
        )

    elif mode == "full-ft":
        weights_gb = params_b * bpp
        if precision == "fp32":
            # fp32 weights already counted; AdamW m (4) + v (4) + grads (4) = 12 bytes/param
            optimizer_and_grads_gb = params_b * 12.0
        elif precision in {"fp16", "bf16"}:
            # Mixed-precision AdamW: fp32 master (4) + m (4) + v (4) + grad (2) = 14 bytes/param
            optimizer_and_grads_gb = params_b * 14.0
        else:
            optimizer_and_grads_gb = params_b * 12.0
            notes.append(
                f"Full fine-tuning normally uses bf16/fp16/fp32 rather than {precision}; optimizer/grad term reflects a conservative 12 bytes/param floor."
            )
        # Assumes gradient checkpointing enabled
        activations_and_kv_gb = 0.35 * params_b * batch_size * seq_factor
        framework_overhead_gb = 1.5 + quant_meta_gb
        notes.append("Full fine-tuning assumes standard AdamW states and gradient checkpointing enabled; uncheckpointed runs require significantly more VRAM.")

    else:
        raise ValueError(f"Unsupported mode: {mode}")

    total_gb = weights_gb + optimizer_and_grads_gb + activations_and_kv_gb + framework_overhead_gb
    tier = recommend_tier(total_gb)

    return {
        "estimate_type": "heuristic",
        "inputs": {
            "params_b": params_b,
            "precision": precision,
            "mode": mode,
            "batch_size": batch_size,
            "seq_len": seq_len,
        },
        "breakdown_gb": {
            "model_weights_gb": round(weights_gb, 2),
            "optimizer_and_gradients_gb": round(optimizer_and_grads_gb, 2),
            "activations_and_kv_cache_gb": round(activations_and_kv_gb, 2),
            "framework_overhead_gb": round(framework_overhead_gb, 2),
            "total_gb": round(total_gb, 2),
        },
        "recommended_min_gpu_vram_tier": tier,
        "headroom_factor": HEADROOM_MULTIPLIER,
        "notes": notes,
    }


def format_human(result: dict[str, Any]) -> str:
    inp = result["inputs"]
    bd = result["breakdown_gb"]
    lines = [
        "AI Model Engineering Studio — Heuristic VRAM Estimate",
        "=" * 53,
        f"Config: params={inp['params_b']}B | mode={inp['mode']} | precision={inp['precision']} | batch_size={inp['batch_size']} | seq_len={inp['seq_len']}",
        "",
        "Estimated Breakdown (decimal GB, heuristic):",
        f"  Model weights:             {bd['model_weights_gb']:>8.2f} GB",
        f"  Optimizer & gradients:     {bd['optimizer_and_gradients_gb']:>8.2f} GB",
        f"  Activations / KV cache:    {bd['activations_and_kv_cache_gb']:>8.2f} GB",
        f"  Framework overhead:        {bd['framework_overhead_gb']:>8.2f} GB",
        "  -------------------------------------",
        f"  Estimated Total:           {bd['total_gb']:>8.2f} GB",
        "",
        f"Recommended GPU VRAM tier (incl. {round((result['headroom_factor'] - 1) * 100)}% headroom): {result['recommended_min_gpu_vram_tier']}",
        "",
        "Assumptions / Notes:",
    ]
    for note in result["notes"]:
        lines.append(f"  - {note}")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Heuristic VRAM estimator for LLM/neural model inference and fine-tuning (stdlib only)."
    )
    parser.add_argument("--params-b", type=float, required=True, help="Model size in billions of parameters (e.g., 7, 13, 70).")
    parser.add_argument(
        "--precision",
        choices=tuple(BYTES_PER_PARAM.keys()),
        default="bf16",
        help="Weight precision (default: bf16).",
    )
    parser.add_argument(
        "--mode",
        choices=("inference", "lora", "qlora", "full-ft"),
        default="lora",
        help="Workload mode (default: lora).",
    )
    parser.add_argument("--batch-size", type=int, default=1, help="Micro-batch size (default: 1).")
    parser.add_argument("--seq-len", type=int, default=2048, help="Sequence length in tokens (default: 2048).")
    parser.add_argument("--json", action="store_true", help="Output machine-readable JSON.")
    args = parser.parse_args()

    if not math.isfinite(args.params_b) or args.params_b <= 0:
        parser.error("--params-b must be a finite number greater than 0.")
    if args.batch_size < 1:
        parser.error("--batch-size must be an integer >= 1.")
    if args.seq_len < 1:
        parser.error("--seq-len must be an integer >= 1.")

    result = estimate_vram(
        params_b=args.params_b,
        precision=args.precision,
        mode=args.mode,
        batch_size=args.batch_size,
        seq_len=args.seq_len,
    )
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(format_human(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
