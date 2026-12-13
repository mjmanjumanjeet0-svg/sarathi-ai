"""End-to-end CPU smoke test for one-step training and checkpoint resume.

All text here is synthetic test-fixture content, not a Sarathi training corpus.
"""
from __future__ import annotations
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
import torch

ROOT = Path(__file__).resolve().parents[1]
TRAIN_SCRIPT = ROOT / "docs" / "sarathi-from-scratch" / "train.py"

class TrainingExecutionSmokeTests(unittest.TestCase):
    def test_one_step_training_and_resume_create_compatible_checkpoint(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            train_path = base / "train.txt"
            validation_path = base / "validation.txt"
            train_text = ("हिंदी सारथी भाषा मॉडल सीखता है । " * 16)
            validation_text = ("सारथी भाषा मॉडल हिंदी सीखता है । " * 16)
            train_path.write_text(train_text, encoding="utf-8")
            validation_path.write_text(validation_text, encoding="utf-8")

            entries = []
            for dataset_id, path in (("fixture-train", train_path),
                                     ("fixture-validation", validation_path)):
                entries.append({
                    "dataset_id": dataset_id,
                    "language_id": "hi",
                    "language_name": "Hindi",
                    "source_title": "Synthetic CI fixture; not a real corpus",
                    "publisher": "Sarathi test suite",
                    "source_url": "https://example.org/sarathi-ci-fixture",
                    "license_id": "CC-BY-4.0",
                    "license_url": "https://creativecommons.org/licenses/by/4.0/",
                    "rights_basis": "open_license",
                    "collected_on": "2026-12-01",
                    "file": path.name,
                    "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                    "approval": {
                        "status": "approved", "reviewer": "automated-fixture",
                        "reviewed_on": "2026-12-02", "evidence_reference": "synthetic-ci-fixture",
                        "scope": "model_training",
                    },
                    "language_review": {
                        "status": "approved", "reviewer": "automated-fixture",
                        "reviewed_on": "2026-12-02", "evidence_reference": "synthetic-ci-fixture",
                        "scope": "model_training",
                    },
                })
            review_register = base / "contamination-review.json"
            review_register.write_text(json.dumps({
                "schema_version": 1,
                "record_type": "sarathi_test_contamination_review",
                "status": "completed",
                "reviews": [{
                    "review_id": "synthetic-fixture-review",
                    "test_case_ref": "synthetic-test-case",
                    "test_language_id": "hi",
                    "candidate_source_ref": "synthetic-train-fixture",
                    "source_language_id": "hi",
                    "source_split": "train",
                    "review_type": "semantic",
                    "decision": "not_duplicate",
                    "reviewed_on": "2026-12-02",
                    "rationale": "Synthetic CI-only fixture; records gate contract, not a real review.",
                    "evidence_reference": "synthetic-ci-evidence",
                    "reviewers": [
                        {"reviewer_reference": "synthetic-reviewer-1", "fluent_in_test_language": True, "fluent_in_source_language": True},
                        {"reviewer_reference": "synthetic-reviewer-2", "fluent_in_test_language": True, "fluent_in_source_language": True}
                    ],
                    "adjudication_reference": "synthetic-ci-adjudication"
                }]
            }, ensure_ascii=False), encoding="utf-8")
            candidate_inventory = base / "candidate-inventory.json"
            candidate_inventory.write_text(json.dumps({
                "schema_version": 1,
                "record_type": "sarathi_test_contamination_candidate_inventory",
                "status": "complete",
                "inventory_completeness": "partial_methods_only",
                "discovery_limitations": ["Synthetic fixture only; declared methods are not exhaustive."],
                "test_set_revision": "synthetic-test-v1",
                "source_set_revision": "synthetic-train-validation-v1",
                "discovery_method": "synthetic CI fixture only",
                "discovery_run_reference": "synthetic-ci-discovery",
                "candidate_pairs": [{
                    "review_id": "synthetic-fixture-review",
                    "test_case_ref": "synthetic-test-case",
                    "test_language_id": "hi",
                    "candidate_source_ref": "synthetic-train-fixture",
                    "source_language_id": "hi",
                    "source_split": "train",
                    "review_type": "semantic"
                }]
            }, ensure_ascii=False), encoding="utf-8")
            manifest = base / "provenance.json"
            manifest.write_text(json.dumps({"schema_version": 1, "datasets": entries},
                                            ensure_ascii=False), encoding="utf-8")
            # Simulate a file changing after the provenance audit but before
            # the training loader reads it. The loaded-byte hash must block training.
            race_checkpoint = base / "sarathi-race-smoke.pt"
            race_runner = """
import sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
import train
dataset_path = Path(sys.argv[2])
cli_args = sys.argv[3:]
original_verify = train.verify_training_inputs
def verify_then_mutate(*args, **kwargs):
    result = original_verify(*args, **kwargs)
    dataset_path.write_text("tampered after provenance audit", encoding="utf-8")
    return result
train.verify_training_inputs = verify_then_mutate
sys.argv = ["train.py", *cli_args]
train.main()
"""
            race_args = [
                "--train", str(train_path), "--validation", str(validation_path),
                "--provenance-manifest", str(manifest),
                "--contamination-review-register", str(review_register),
                "--contamination-candidate-inventory", str(candidate_inventory),
                "--train-dataset-id", "fixture-train",
                "--validation-dataset-id", "fixture-validation",
                "--seq-len", "4", "--batch-size", "2", "--eval-batches", "1",
                "--eval-interval", "1", "--log-interval", "1",
                "--n-embd", "8", "--n-head", "2", "--n-layer", "1",
                "--dropout", "0", "--device", "cpu", "--max-steps", "1",
                "--output", str(race_checkpoint),
            ]
            # The training entry point must reject a rights-approved dataset
            # when its separate fluent language review is missing.
            no_review_manifest = base / "provenance-no-language-review.json"
            no_review_entries = [
                {key: value for key, value in entry.items() if key != "language_review"}
                for entry in entries
            ]
            no_review_manifest.write_text(
                json.dumps({"schema_version": 1, "datasets": no_review_entries},
                           ensure_ascii=False),
                encoding="utf-8",
            )
            no_review_checkpoint = base / "sarathi-no-language-review.pt"
            no_review_args = list(race_args)
            no_review_args[no_review_args.index("--provenance-manifest") + 1] = str(
                no_review_manifest
            )
            no_review_args[no_review_args.index("--output") + 1] = str(
                no_review_checkpoint
            )
            no_review_run = subprocess.run(
                [sys.executable, str(TRAIN_SCRIPT), *no_review_args],
                capture_output=True, text=True, timeout=120,
            )
            self.assertNotEqual(no_review_run.returncode, 0)
            self.assertIn("human_language_review_not_approved", no_review_run.stderr)
            self.assertFalse(no_review_checkpoint.exists())

            race = subprocess.run(
                [sys.executable, "-c", race_runner, str(TRAIN_SCRIPT.parent),
                 str(train_path), *race_args],
                capture_output=True, text=True, timeout=120,
            )
            self.assertNotEqual(race.returncode, 0)
            self.assertIn("Dataset file changed after provenance validation", race.stderr)
            self.assertFalse(race_checkpoint.exists())
            train_path.write_text(train_text, encoding="utf-8")

            checkpoint = base / "sarathi-smoke.pt"
            common = [
                sys.executable, str(TRAIN_SCRIPT),
                "--train", str(train_path), "--validation", str(validation_path),
                "--provenance-manifest", str(manifest),
                "--contamination-review-register", str(review_register),
                "--contamination-candidate-inventory", str(candidate_inventory),
                "--train-dataset-id", "fixture-train",
                "--validation-dataset-id", "fixture-validation",
                "--seq-len", "4", "--batch-size", "2", "--eval-batches", "1",
                "--eval-interval", "1", "--log-interval", "1",
                "--n-embd", "8", "--n-head", "2", "--n-layer", "1",
                "--dropout", "0", "--device", "cpu", "--output", str(checkpoint),
            ]
            first = subprocess.run(common + ["--max-steps", "1"], capture_output=True,
                                   text=True, timeout=120)
            self.assertEqual(first.returncode, 0, msg=first.stdout + first.stderr)
            self.assertTrue(checkpoint.is_file())
            first_checkpoint = torch.load(checkpoint, map_location="cpu", weights_only=False)
            self.assertEqual(first_checkpoint["step"], 1)
            self.assertEqual(first_checkpoint["training"]["train_tokens"] > 4, True)
            environment = first_checkpoint["training"]["runtime_environment"]
            self.assertTrue(environment["python_version"])
            self.assertTrue(environment["torch_version"])
            self.assertEqual(environment["device"], "cpu")
            self.assertIn("cuda_version", environment)
            self.assertIn("device_name", environment)
            self.assertIn("resume_settings", first_checkpoint["training"])

            resumed = subprocess.run(common + ["--resume", str(checkpoint), "--max-steps", "2"],
                                      capture_output=True, text=True, timeout=120)
            self.assertEqual(resumed.returncode, 0, msg=resumed.stdout + resumed.stderr)
            final_checkpoint = torch.load(checkpoint, map_location="cpu", weights_only=False)
            self.assertEqual(final_checkpoint["step"], 2)
            self.assertEqual(final_checkpoint["config"]["max_seq_len"], 4)
            self.assertEqual(final_checkpoint["training"]["data_hashes"],
                             first_checkpoint["training"]["data_hashes"])
            self.assertTrue(final_checkpoint["history"])

            # Resume must not silently change optimizer or data-order settings.
            changed_settings = subprocess.run(
                common + ["--resume", str(checkpoint), "--max-steps", "3",
                          "--learning-rate", "0.001"],
                capture_output=True, text=True, timeout=120,
            )
            self.assertNotEqual(changed_settings.returncode, 0)
            self.assertIn("training settings do not match", changed_settings.stderr)
            changed_eval_settings = subprocess.run(
                common + ["--resume", str(checkpoint), "--max-steps", "3",
                          "--eval-batches", "2"],
                capture_output=True, text=True, timeout=120,
            )
            self.assertNotEqual(changed_eval_settings.returncode, 0)
            self.assertIn("training settings do not match", changed_eval_settings.stderr)


            # Exercise the exact checkpoint through the user-facing local
            # generation path, not just through torch.load.
            sys.path.insert(0, str(ROOT / "docs" / "sarathi-from-scratch"))
            from inference_chat import generate, load_assets
            checkpoint_data, model, tokenizer, stoi, vocab = load_assets(
                checkpoint, torch.device("cpu")
            )
            prompt_ids = tokenizer.encode("सारथी") if tokenizer else __import__(
                "tokenizer"
            ).encode("सारथी", stoi)
            torch.manual_seed(11)
            generated = generate(
                model, prompt_ids, checkpoint_data["config"],
                max_new_tokens=3, temperature=1.0, top_k=5,
                device=torch.device("cpu"),
            )
            self.assertEqual(len(generated), 3)
            self.assertTrue(all(0 <= token_id < len(vocab) for token_id in generated))

            # Exercise the separate Unicode BPE training/checkpoint/inference path.
            bpe_checkpoint = base / "sarathi-bpe-smoke.pt"
            bpe_command = common[:-2] + [
                "--tokenizer", "bpe", "--bpe-merges", "8",
                "--max-steps", "1", "--output", str(bpe_checkpoint),
            ]
            bpe_run = subprocess.run(
                bpe_command, capture_output=True, text=True, timeout=120
            )
            self.assertEqual(bpe_run.returncode, 0, msg=bpe_run.stdout + bpe_run.stderr)
            self.assertTrue(bpe_checkpoint.is_file())
            bpe_data, bpe_model, bpe_tokenizer, bpe_stoi, bpe_vocab = load_assets(
                bpe_checkpoint, torch.device("cpu")
            )
            self.assertIsNotNone(bpe_tokenizer)
            bpe_prompt = bpe_tokenizer.encode("सारथी")
            torch.manual_seed(13)
            bpe_generated = generate(
                bpe_model, bpe_prompt, bpe_data["config"],
                max_new_tokens=3, temperature=1.0, top_k=5,
                device=torch.device("cpu"),
            )
            self.assertEqual(len(bpe_generated), 3)
            self.assertTrue(all(0 <= token_id < len(bpe_vocab) for token_id in bpe_generated))
            self.assertIsInstance(bpe_tokenizer.decode(bpe_generated), str)

            # Resume must preserve the exact BPE merges and vocabulary too.
            bpe_resume = subprocess.run(
                bpe_command[:-4] + [
                    "--resume", str(bpe_checkpoint), "--max-steps", "2",
                    "--output", str(bpe_checkpoint),
                ],
                capture_output=True, text=True, timeout=120,
            )
            self.assertEqual(
                bpe_resume.returncode, 0,
                msg=bpe_resume.stdout + bpe_resume.stderr,
            )
            resumed_bpe = torch.load(
                bpe_checkpoint, map_location="cpu", weights_only=False
            )
            self.assertEqual(resumed_bpe["step"], 2)
            self.assertEqual(resumed_bpe["tokenizer_type"], "bpe")
            self.assertEqual(resumed_bpe["vocab"], bpe_vocab)
            self.assertEqual(
                resumed_bpe["tokenizer_data"]["merges"],
                bpe_data["tokenizer_data"]["merges"],
            )

            # A valid provenance hash must not bypass train/validation leakage checks.
            validation_path.write_text(train_text, encoding="utf-8")
            manifest_payload = json.loads(manifest.read_text(encoding="utf-8"))
            validation_entry = next(
                item for item in manifest_payload["datasets"]
                if item["dataset_id"] == "fixture-validation"
            )
            validation_entry["sha256"] = hashlib.sha256(
                validation_path.read_bytes()
            ).hexdigest()
            manifest.write_text(
                json.dumps(manifest_payload, ensure_ascii=False), encoding="utf-8"
            )
            leakage_run = subprocess.run(
                common + ["--max-steps", "1"], capture_output=True,
                text=True, timeout=120,
            )
            self.assertNotEqual(leakage_run.returncode, 0)
            self.assertIn("split leakage detected", leakage_run.stderr)

            # A checkpoint destination must never replace either dataset or its
            # provenance manifest, even when the requested training run is valid.
            for protected_path in (train_path, validation_path, manifest, review_register, candidate_inventory):
                before = protected_path.read_bytes()
                blocked = subprocess.run(
                    common + ["--max-steps", "1", "--output", str(protected_path)],
                    capture_output=True, text=True, timeout=120,
                )
                self.assertNotEqual(blocked.returncode, 0)
                self.assertIn("Checkpoint output must not overwrite", blocked.stderr)
                self.assertEqual(protected_path.read_bytes(), before)

if __name__ == "__main__":
    unittest.main(verbosity=2)
