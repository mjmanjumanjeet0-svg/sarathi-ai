"""Small end-to-end smoke test for the from-scratch prototype."""
from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parent


def main() -> None:
    with tempfile.TemporaryDirectory(prefix="sarathi-model-test-") as temp:
        checkpoint = Path(temp) / "sarathi_test.pt"
        train = subprocess.run(
            [
                sys.executable,
                str(ROOT / "train.py"),
                "--data",
                str(ROOT / "sample_data.txt"),
                "--steps",
                "3",
                "--batch-size",
                "2",
                "--seq-len",
                "32",
                "--checkpoint",
                str(checkpoint),
            ],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=True,
        )
        if not checkpoint.is_file():
            raise AssertionError("Training did not create a checkpoint.")
        if "Training completed" in train.stdout:
            raise AssertionError("Unexpected legacy output marker.")

        generated = subprocess.run(
            [
                sys.executable,
                str(ROOT / "generate.py"),
                "--checkpoint",
                str(checkpoint),
                "--prompt",
                "नमस्ते",
                "--tokens",
                "5",
            ],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=True,
        )
        if not generated.stdout.strip():
            raise AssertionError("Generation returned empty output.")

    print("Sarathi from-scratch smoke test passed.")


if __name__ == "__main__":
    main()
