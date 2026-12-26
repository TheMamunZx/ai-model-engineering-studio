#!/usr/bin/env python3
"""Zero-dependency environment inspection script for AI Model Engineering Studio."""
from __future__ import annotations

import argparse
import importlib.metadata
import importlib.util
import json
import os
import platform
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

# Mapping: import/display name -> candidate pip distribution names
ML_PACKAGES: dict[str, tuple[str, ...]] = {
    "torch": ("torch",),
    "tensorflow": ("tensorflow", "tensorflow-cpu", "tensorflow-macos"),
    "jax": ("jax",),
    "sklearn": ("scikit-learn", "sklearn"),
    "transformers": ("transformers",),
    "peft": ("peft",),
    "accelerate": ("accelerate",),
    "onnxruntime": (
        "onnxruntime",
        "onnxruntime-gpu",
        "onnxruntime-silicon",
        "onnxruntime-directml",
    ),
    "vllm": ("vllm",),
    "mlflow": ("mlflow",),
    "wandb": ("wandb",),
    "cv2": (
        "opencv-python",
        "opencv-python-headless",
        "opencv-contrib-python",
        "opencv-contrib-python-headless",
        "cv2",
    ),
    "ultralytics": ("ultralytics",),
}


def _run_cmd(cmd: list[str], timeout: int = 5) -> str | None:
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        if proc.returncode == 0:
            return proc.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return None
    return None


def detect_gpus() -> dict[str, Any]:
    """Detect NVIDIA, Apple Silicon, or ROCm accelerators using CLI probes."""
    gpus: list[dict[str, Any]] = []
    hints: list[str] = []
    cuda_version: str | None = None

    nvidia_smi = shutil.which("nvidia-smi")
    if nvidia_smi:
        query = _run_cmd(
            [
                nvidia_smi,
                "--query-gpu=name,memory.total,memory.free,driver_version",
                "--format=csv,noheader,nounits",
            ]
        )
        if query:
            for line in query.splitlines():
                parts = [p.strip() for p in line.split(",")]
                if len(parts) >= 4:
                    def _to_int(val: str) -> int | None:
                        try:
                            return int(float(val))
                        except ValueError:
                            return None

                    gpus.append(
                        {
                            "vendor": "nvidia",
                            "name": parts[0],
                            "vram_total_mb": _to_int(parts[1]),
                            "vram_free_mb": _to_int(parts[2]),
                            "driver_version": parts[3],
                        }
                    )
        header = _run_cmd([nvidia_smi])
        if header:
            match = re.search(r"CUDA Version:\s*([0-9.]+)", header)
            if match:
                cuda_version = match.group(1)

    if platform.system() == "Darwin" and platform.machine() == "arm64":
        chip = _run_cmd(["sysctl", "-n", "machdep.cpu.brand_string"]) or "Apple Silicon"
        hints.append(
            f"Apple Silicon detected ({chip}): unified memory/Metal (MPS) available when supported by frameworks."
        )

    rocm_smi = shutil.which("rocm-smi")
    if rocm_smi:
        hints.append(f"ROCm tool detected at {rocm_smi}; run `rocm-smi` for detailed AMD GPU status.")

    if not gpus and not hints:
        hints.append(
            "No NVIDIA/ROCm/Apple Silicon accelerator detected via CLI probes (CPU-only or unprobed GPU)."
        )

    return {
        "nvidia_smi_found": bool(nvidia_smi),
        "rocm_smi_found": bool(rocm_smi),
        "cuda_version_hint": cuda_version,
        "gpus": gpus,
        "hints": hints,
    }


def detect_packages() -> dict[str, dict[str, Any]]:
    """Inspect installed versions of key ML libraries without importing them."""
    results: dict[str, dict[str, Any]] = {}
    for import_name, dist_candidates in ML_PACKAGES.items():
        version: str | None = None
        dist_name: str | None = None
        for candidate in dist_candidates:
            try:
                version = importlib.metadata.version(candidate)
                dist_name = candidate
                break
            except importlib.metadata.PackageNotFoundError:
                continue

        installed = version is not None
        if not installed:
            try:
                installed = importlib.util.find_spec(import_name) is not None
            except (ImportError, ValueError):
                installed = False

        results[import_name] = {
            "installed": installed,
            "version": version,
            "distribution": dist_name,
        }
    return results


def collect_report() -> dict[str, Any]:
    cwd = Path.cwd()
    disk = shutil.disk_usage(cwd)
    return {
        "os": {
            "system": platform.system(),
            "release": platform.release(),
            "machine": platform.machine(),
            "platform": platform.platform(),
        },
        "python": {
            "version": platform.python_version(),
            "implementation": platform.python_implementation(),
            "executable": sys.executable,
        },
        "cpu": {
            "logical_cores": os.cpu_count(),
        },
        "disk": {
            "path": str(cwd),
            "free_gib": round(disk.free / (1024**3), 2),
            "total_gib": round(disk.total / (1024**3), 2),
        },
        "accelerators": detect_gpus(),
        "packages": detect_packages(),
    }


def format_human(report: dict[str, Any]) -> str:
    lines: list[str] = []
    os_info = report["os"]
    py_info = report["python"]
    cpu_info = report["cpu"]
    disk_info = report["disk"]
    accel = report["accelerators"]

    title = "AI Model Engineering Studio — Environment Check"
    lines.append(title)
    lines.append("=" * len(title))
    lines.append(f"OS:       {os_info['platform']} ({os_info['machine']})")
    lines.append(f"Python:   {py_info['version']} ({py_info['executable']})")
    lines.append(f"CPU:      {cpu_info['logical_cores']} logical cores")
    lines.append(
        f"Disk:     {disk_info['free_gib']} GiB free / {disk_info['total_gib']} GiB total ({disk_info['path']})"
    )

    lines.append("")
    lines.append("Accelerators:")
    if accel["gpus"]:
        for idx, gpu in enumerate(accel["gpus"]):
            lines.append(
                f"  GPU {idx}: {gpu['name']} | VRAM: {gpu['vram_free_mb']}/{gpu['vram_total_mb']} MiB free | Driver: {gpu['driver_version']}"
            )
        if accel.get("cuda_version_hint"):
            lines.append(f"  CUDA (nvidia-smi hint): {accel['cuda_version_hint']}")
    for hint in accel["hints"]:
        lines.append(f"  Hint: {hint}")

    lines.append("")
    lines.append("Key ML Libraries:")
    for name, info in report["packages"].items():
        if info["installed"]:
            ver = info["version"] or "version unknown"
            dist = f" ({info['distribution']})" if info["distribution"] and info["distribution"] != name else ""
            lines.append(f"  [OK]      {name:<14} {ver}{dist}")
        else:
            lines.append(f"  [MISSING] {name:<14} not installed")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Inspect OS, Python, CPU, disk, GPU/accelerators, and key ML libraries (stdlib only)."
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output machine-readable JSON instead of human-readable text.",
    )
    args = parser.parse_args()

    report = collect_report()
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(format_human(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
