#!/usr/bin/env python3
"""Stdlib unittest smoke suite for AI Model Engineering Studio."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VALIDATE_SCRIPT = ROOT / "scripts" / "validate_pack.py"
NEW_PROJECT_SCRIPT = ROOT / "scripts" / "new_project.py"
SKILL_SCRIPTS = ROOT / ".claude" / "skills" / "ai-model-engineering-studio" / "scripts"
CHECK_ENV_SCRIPT = SKILL_SCRIPTS / "check_env.py"
ESTIMATE_VRAM_SCRIPT = SKILL_SCRIPTS / "estimate_vram.py"


def _run_py(script: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(script), *args],
        capture_output=True,
        text=True,
        check=False,
    )


class TestSmokeSuite(unittest.TestCase):
    def test_validate_pack_passes(self) -> None:
        proc = _run_py(VALIDATE_SCRIPT)
        self.assertEqual(proc.returncode, 0, msg=f"STDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}")
        self.assertIn("VALIDATION PASSED", proc.stdout)

    def test_new_project_scaffold_and_safety(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            proc = _run_py(NEW_PROJECT_SCRIPT, "demo-ml", "--output", tmp)
            self.assertEqual(proc.returncode, 0, msg=proc.stderr)
            proj = Path(tmp) / "demo-ml"
            for sub in ("docs", "src", "tests", "artifacts"):
                self.assertTrue((proj / sub).is_dir(), msg=f"Missing {sub}/")
            self.assertTrue((proj / "README.md").is_file(), msg="Missing README.md")

            # Reject path traversal
            bad_rel = _run_py(NEW_PROJECT_SCRIPT, "../escape", "--output", tmp)
            self.assertNotEqual(bad_rel.returncode, 0)

            # Reject absolute path
            abs_target = str((Path(tmp) / "abs-escape").resolve())
            bad_abs = _run_py(NEW_PROJECT_SCRIPT, abs_target, "--output", tmp)
            self.assertNotEqual(bad_abs.returncode, 0)

    def test_check_env_json_schema(self) -> None:
        proc = _run_py(CHECK_ENV_SCRIPT, "--json")
        self.assertEqual(proc.returncode, 0, msg=proc.stderr)
        data = json.loads(proc.stdout)
        for key in ("os", "python", "cpu", "disk", "accelerators", "packages"):
            self.assertIn(key, data)
        self.assertIsInstance(data["packages"], dict)
        self.assertIn("torch", data["packages"])
        self.assertIn("free_gib", data["disk"])

    def test_estimate_vram_json_monotonic_and_validation(self) -> None:
        proc_qlora = _run_py(
            ESTIMATE_VRAM_SCRIPT,
            "--params-b",
            "7",
            "--mode",
            "qlora",
            "--precision",
            "int4",
            "--json",
        )
        self.assertEqual(proc_qlora.returncode, 0, msg=proc_qlora.stderr)
        qlora = json.loads(proc_qlora.stdout)
        self.assertEqual(qlora["estimate_type"], "heuristic")
        self.assertIn("breakdown_gb", qlora)
        self.assertIn("total_gb", qlora["breakdown_gb"])
        self.assertIn("recommended_min_gpu_vram_tier", qlora)

        # Monotonic scaling check for same params-b and precision bf16
        totals: dict[str, float] = {}
        for mode in ("inference", "lora", "full-ft"):
            p = _run_py(
                ESTIMATE_VRAM_SCRIPT,
                "--params-b",
                "7",
                "--mode",
                mode,
                "--precision",
                "bf16",
                "--json",
            )
            self.assertEqual(p.returncode, 0, msg=p.stderr)
            totals[mode] = json.loads(p.stdout)["breakdown_gb"]["total_gb"]

        self.assertGreater(totals["full-ft"], totals["lora"])
        self.assertGreater(totals["lora"], totals["inference"])

        # Invalid inputs must exit non-zero
        for bad_val in ("-1", "0", "nan"):
            bad = _run_py(ESTIMATE_VRAM_SCRIPT, "--params-b", bad_val)
            self.assertNotEqual(bad.returncode, 0, msg=f"Expected failure for --params-b {bad_val}")


if __name__ == "__main__":
    unittest.main()
