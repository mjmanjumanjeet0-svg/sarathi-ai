"""Small end-to-end smoke test for the from-scratch prototype."""
from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parent


def main() -> None:
    source_recorder_check = subprocess.run(
        [sys.executable, str(ROOT / "test_record_source.py")],
        cwd=ROOT, text=True, capture_output=True, check=True,
    )
    if "Sarathi source recorder tests passed." not in source_recorder_check.stdout:
        raise AssertionError("Source recorder tests did not pass.")

    ledger_check = subprocess.run(
        [sys.executable, str(ROOT / "test_source_ledger.py")],
        cwd=ROOT, text=True, capture_output=True, check=True,
    )
    if "Sarathi source ledger tests passed." not in ledger_check.stdout:
        raise AssertionError("Source ledger tests did not pass.")

    lineage_check = subprocess.run(
        [sys.executable, str(ROOT / "test_corpus_lineage.py")],
        cwd=ROOT, text=True, capture_output=True, check=True,
    )
    if "Sarathi corpus-lineage tests passed." not in lineage_check.stdout:
        raise AssertionError("Corpus-lineage tests did not pass.")

    split_audit_check = subprocess.run(
        [sys.executable, str(ROOT / "test_audit_dataset_splits.py")],
        cwd=ROOT, text=True, capture_output=True, check=True,
    )
    if "Sarathi dataset split audit tests passed." not in split_audit_check.stdout:
        raise AssertionError("Dataset split audit tests did not pass.")

    human_rating_check = subprocess.run(
        [sys.executable, str(ROOT / "test_human_ratings.py")],
        cwd=ROOT, text=True, capture_output=True, check=True,
    )
    if "Sarathi human-rating tests passed." not in human_rating_check.stdout:
        raise AssertionError("Human-rating provenance tests did not pass.")

    paired_model_evaluation_check = subprocess.run(
        [sys.executable, str(ROOT / "test_compare_model_evaluations.py")],
        cwd=ROOT, text=True, capture_output=True, check=True,
    )
    if "Sarathi paired model-evaluation tests passed." not in paired_model_evaluation_check.stdout:
        raise AssertionError("Paired model-evaluation comparison tests did not pass.")
    language_readiness_check = subprocess.run(
        [sys.executable, str(ROOT / "test_language_readiness.py")],
        cwd=ROOT, text=True, capture_output=True, check=True,
    )
    if "Sarathi language-readiness tests passed." not in language_readiness_check.stdout:
        raise AssertionError("Language-readiness coverage tests did not pass.")

    invariant_check = subprocess.run(
        [sys.executable, str(ROOT / "test_model_invariants.py")],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=True,
    )
    if "Sarathi model invariants passed" not in invariant_check.stdout:
        raise AssertionError("Model architecture invariant tests did not pass.")
    tokenizer_unit_check = subprocess.run(
        [sys.executable, str(ROOT / "test_tokenizer.py")],
        cwd=ROOT, text=True, capture_output=True, check=True,
    )
    if "Sarathi tokenizer tests passed." not in tokenizer_unit_check.stdout:
        raise AssertionError("Tokenizer unit tests did not pass.")
    bpe_check = subprocess.run(
        [sys.executable, str(ROOT / "test_subword_tokenizer.py")],
        cwd=ROOT, text=True, capture_output=True, check=False,
    )
    if bpe_check.returncode != 0:
        raise AssertionError(
            "BPE tokenizer test failed. stdout:\\n"
            + bpe_check.stdout + "\\nstderr:\\n" + bpe_check.stderr
        )
    if "Sarathi BPE tokenizer tests passed." not in bpe_check.stdout:
        raise AssertionError("BPE tokenizer tests did not pass.")
    tokenizer_check = subprocess.run(
        [
            sys.executable,
            "-c",
            "from tokenizer import tokenize; assert tokenize('किताबें पढ़ना') == ['किताबें', ' ', 'पढ़ना']; print('Hindi tokenizer check passed.')",
        ],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=True,
    )
    if "Hindi tokenizer check passed." not in tokenizer_check.stdout:
        raise AssertionError("Hindi tokenizer check did not pass.")

    multilingual_check = subprocess.run(
        [
            sys.executable,
            "-c",
            "from tokenizer import tokenize; samples=['नमस्ते', 'বাংলা', 'தமிழ்', 'ਪੰਜਾਬੀ', 'اردو', 'English']; tokens=tokenize(' '.join(samples)); assert all(sample in tokens for sample in samples); print('Multiscript tokenizer check passed.')",
        ],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=True,
    )
    if "Multiscript tokenizer check passed." not in multilingual_check.stdout:
        raise AssertionError("Multiscript tokenizer check did not pass.")

    import json
    language_catalog = json.loads(
        (ROOT / "multilingual_catalog.json").read_text(encoding="utf-8")
    )
    language_ids = {item["id"] for item in language_catalog["languages"]}
    if not {"hi", "en", "ur", "bn", "pa", "ta"}.issubset(language_ids):
        raise AssertionError("Multilingual catalog is missing smoke-test languages.")

    with tempfile.TemporaryDirectory(prefix="sarathi-model-test-") as temp:
        checkpoint = Path(temp) / "sarathi_test.pt"
        heldout = Path(temp) / "heldout.txt"
        heldout.write_text("नमस्ते सारथी। यह अलग मूल्यांकन पाठ है। " * 8, encoding="utf-8")

        # Synthetic source ledger and lineage manifests exercise the normal-training gate.
        import csv
        import hashlib
        from validate_source_ledger import REQUIRED
        from corpus_lineage import assemble
        sources_dir = Path(temp) / "approved_sources"
        sources_dir.mkdir()
        train_source = sources_dir / "train_source.txt"
        validation_source = sources_dir / "validation_source.txt"
        train_bytes = (ROOT / "sample_data.txt").read_bytes()
        validation_bytes = heldout.read_bytes()
        train_source.write_bytes(train_bytes)
        validation_source.write_bytes(validation_bytes)
        ledger_path = Path(temp) / "approved_sources.csv"
        common = {
            "source_name": "Synthetic CI source fixture",
            "license_or_permission": "Original synthetic project test data",
            "review_status": "approved",
            "reviewer": "Synthetic CI fixture reviewer",
            "language_id": "hi",
            "language_name": "Hindi",
            "script": "Devanagari",
            "topic_id": "language",
            "accessed_on": "2026-12-19",
            "permission_reference": "Synthetic CI fixture; no external content",
            "notes": "Synthetic test-only data; not a real approved corpus.",
        }
        ledger_rows = [
            {**common, "source_id": "ci-train", "source_url_or_location": "train_source.txt",
             "split": "training", "content_sha256": hashlib.sha256(train_bytes).hexdigest()},
            {**common, "source_id": "ci-validation", "source_url_or_location": "validation_source.txt",
             "split": "validation", "content_sha256": hashlib.sha256(validation_bytes).hexdigest()},
        ]
        with ledger_path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=REQUIRED)
            writer.writeheader()
            writer.writerows(ledger_rows)
        training_lineage = Path(temp) / "training.lineage.json"
        validation_lineage = Path(temp) / "validation.lineage.json"
        training_corpus = Path(temp) / "training_corpus.txt"
        assemble(ledger_path, sources_dir, "training", training_corpus, training_lineage)
        assemble(ledger_path, sources_dir, "validation", heldout, validation_lineage)
        training_lineage_args = [
            "--source-ledger", str(ledger_path), "--sources-dir", str(sources_dir),
            "--lineage-manifest", str(training_lineage),
        ]
        validation_lineage_args = [
            "--validation-source-ledger", str(ledger_path),
            "--validation-sources-dir", str(sources_dir),
            "--validation-lineage-manifest", str(validation_lineage),
        ]

        # Normal training must fail closed unless a valid provenance manifest is supplied.
        import json
        import hashlib
        valid_manifest = {
            "source_name": "Project-authored smoke fixture",
            "source_url_or_location": "local test fixture",
            "license_or_permission": "Original project-authored test data",
            "language": "Hindi",
            "language_id": "hi",
            "review_status": "approved",
            "reviewer": "CI synthetic fixture only; not a human review",
            "permission_reference": "Project-authored fixture; no third-party source",
            "content_sha256": hashlib.sha256(training_corpus.read_bytes()).hexdigest(),
        }
        pending_manifest = Path(temp) / "pending_manifest.json"
        pending_manifest.write_text(json.dumps({**valid_manifest, "review_status": "pending"}), encoding="utf-8")
        malformed_manifest = Path(temp) / "malformed_manifest.json"
        malformed_manifest.write_text("{not-json", encoding="utf-8")
        missing_permission_manifest = Path(temp) / "missing_permission_manifest.json"
        missing_permission_manifest.write_text(json.dumps({**valid_manifest, "permission_reference": "TBD"}), encoding="utf-8")

        rejection_cases = [
            ("missing manifest", []),
            ("pending manifest", ["--manifest", str(pending_manifest)]),
            ("malformed manifest", ["--manifest", str(malformed_manifest)]),
            ("missing permission reference", ["--manifest", str(missing_permission_manifest)]),
        ]
        for case_name, manifest_args in rejection_cases:
            rejected = subprocess.run(
                [
                    sys.executable, str(ROOT / "train.py"),
                    "--data", str(training_corpus),
                    *manifest_args,
                    *training_lineage_args,
                    "--steps", "1", "--batch-size", "1", "--seq-len", "8",
                    "--checkpoint", str(Path(temp) / ("must_not_train_" + str(len(case_name)) + ".pt")),
                ],
                cwd=ROOT, text=True, capture_output=True,
            )
            if rejected.returncode == 0:
                raise AssertionError("Training gate accepted " + case_name)
            if "manifest" not in (rejected.stdout + rejected.stderr).lower() and "provenance" not in (rejected.stdout + rejected.stderr).lower():
                raise AssertionError("Training gate failure was not clear for " + case_name)

        missing_validation_manifest = subprocess.run(
            [
                sys.executable, str(ROOT / "train.py"),
                "--data", str(training_corpus),
                "--manifest", str(pending_manifest),
                *training_lineage_args, *validation_lineage_args,
                "--validation-data", str(heldout),
                "--steps", "1", "--batch-size", "1", "--seq-len", "8",
                "--checkpoint", str(Path(temp) / "missing_validation_manifest.pt"),
            ],
            cwd=ROOT, text=True, capture_output=True,
        )
        if missing_validation_manifest.returncode == 0 or "validation-manifest" not in (missing_validation_manifest.stdout + missing_validation_manifest.stderr):
            raise AssertionError("Training did not require a separate validation manifest.")

        missing_lineage = subprocess.run(
            [sys.executable, str(ROOT / "train.py"),
             "--data", str(training_corpus), "--manifest", str(pending_manifest),
             "--steps", "1", "--batch-size", "1", "--seq-len", "8",
             "--checkpoint", str(Path(temp) / "missing_lineage.pt")],
            cwd=ROOT, text=True, capture_output=True,
        )
        if missing_lineage.returncode == 0 or "--source-ledger" not in (missing_lineage.stdout + missing_lineage.stderr):
            raise AssertionError("Normal training did not require source-to-corpus lineage inputs.")

        approved_manifest = Path(temp) / "approved_manifest.json"
        approved_manifest.write_text(json.dumps(valid_manifest), encoding="utf-8")
        validation_manifest = Path(temp) / "validation_manifest.json"
        validation_manifest.write_text(json.dumps({
            **valid_manifest,
            "source_name": "Distinct project-authored validation fixture",
            "source_url_or_location": "separate local validation test fixture",
            "content_sha256": hashlib.sha256(heldout.read_bytes()).hexdigest(),
        }), encoding="utf-8")

        # Training and validation provenance manifests must also be distinct.
        same_manifest_path = subprocess.run(
            [sys.executable, str(ROOT / "train.py"), "--data", str(training_corpus),
             "--manifest", str(approved_manifest), "--validation-data", str(heldout),
             "--validation-manifest", str(approved_manifest),
             *training_lineage_args, *validation_lineage_args,
             "--steps", "1",
             "--checkpoint", str(Path(temp) / "same_manifest_path.pt")],
            cwd=ROOT, text=True, capture_output=True,
        )
        if same_manifest_path.returncode == 0 or "separate file" not in (same_manifest_path.stdout + same_manifest_path.stderr):
            raise AssertionError("Training accepted the same manifest path for training and validation.")

        identical_manifest = Path(temp) / "identical_validation_manifest.json"
        identical_manifest.write_bytes(approved_manifest.read_bytes())
        identical_manifest_result = subprocess.run(
            [sys.executable, str(ROOT / "train.py"), "--data", str(training_corpus),
             "--manifest", str(approved_manifest), "--validation-data", str(heldout),
             "--validation-manifest", str(identical_manifest),
             *training_lineage_args, *validation_lineage_args,
             "--steps", "1",
             "--checkpoint", str(Path(temp) / "identical_manifest.pt")],
            cwd=ROOT, text=True, capture_output=True,
        )
        if identical_manifest_result.returncode == 0 or "byte-identical" not in (identical_manifest_result.stdout + identical_manifest_result.stderr):
            raise AssertionError("Training accepted byte-identical training and validation manifests.")

        # Validation must be a distinct path and contain distinct bytes.
        same_path_validation = subprocess.run(
            [sys.executable, str(ROOT / "train.py"), "--data", str(training_corpus),
             "--manifest", str(approved_manifest), "--validation-data", str(training_corpus),
             "--validation-manifest", str(validation_manifest),
             *training_lineage_args, *validation_lineage_args,
             "--steps", "1",
             "--checkpoint", str(Path(temp) / "same_path_validation.pt")],
            cwd=ROOT, text=True, capture_output=True,
        )
        if same_path_validation.returncode == 0 or "separate file" not in (same_path_validation.stdout + same_path_validation.stderr):
            raise AssertionError("Training accepted the same path for training and validation data.")

        identical_validation = Path(temp) / "identical_validation.txt"
        identical_validation.write_bytes((ROOT / "sample_data.txt").read_bytes())
        identical_validation_result = subprocess.run(
            [sys.executable, str(ROOT / "train.py"), "--data", str(training_corpus),
             "--manifest", str(approved_manifest), "--validation-data", str(identical_validation),
             "--validation-manifest", str(validation_manifest),
             *training_lineage_args, *validation_lineage_args,
             "--steps", "1",
             "--checkpoint", str(Path(temp) / "identical_validation.pt")],
            cwd=ROOT, text=True, capture_output=True,
        )
        if identical_validation_result.returncode == 0 or "byte-identical" not in (identical_validation_result.stdout + identical_validation_result.stderr):
            raise AssertionError("Training accepted byte-identical validation data.")
        normal_checkpoint = Path(temp) / "normal_training.pt"
        normal_training = subprocess.run(
            [
                sys.executable, str(ROOT / "train.py"),
                "--data", str(training_corpus),
                "--manifest", str(approved_manifest),
                "--validation-data", str(heldout),
                "--validation-manifest", str(validation_manifest),
                *training_lineage_args, *validation_lineage_args,
                "--steps", "1", "--batch-size", "2", "--seq-len", "32",
                "--checkpoint", str(normal_checkpoint),
            ],
            cwd=ROOT, text=True, capture_output=True,
        )
        if normal_training.returncode != 0:
            raise AssertionError("Approved provenance manifest did not permit training: " + normal_training.stdout + normal_training.stderr)
        if not normal_checkpoint.is_file():
            raise AssertionError("Approved normal training did not create a checkpoint.")
        import torch
        normal_saved = torch.load(normal_checkpoint, map_location="cpu", weights_only=False)
        normal_metadata = normal_saved.get("experiment_metadata", {})
        if normal_metadata.get("smoke_test_only") is not False:
            raise AssertionError("Normal training checkpoint was incorrectly marked smoke-only.")
        if not normal_metadata.get("training_manifest_sha256") or not normal_metadata.get("validation_manifest_sha256"):
            raise AssertionError("Normal training checkpoint omitted provenance manifest fingerprints.")
        if not normal_metadata.get("training_lineage_manifest_sha256") or not normal_metadata.get("training_source_ledger_sha256"):
            raise AssertionError("Normal training checkpoint omitted training lineage fingerprints.")
        if not normal_metadata.get("validation_lineage_manifest_sha256") or not normal_metadata.get("validation_source_ledger_sha256"):
            raise AssertionError("Normal training checkpoint omitted validation lineage fingerprints.")

        # A resumed normal run must keep the exact reviewed manifests and validation corpus.
        changed_training_manifest = Path(temp) / "changed_training_manifest.json"
        changed_training_manifest.write_text(
            json.dumps({**valid_manifest, "source_name": "Changed source declaration"}),
            encoding="utf-8",
        )
        changed_validation_manifest = Path(temp) / "changed_validation_manifest.json"
        changed_validation_manifest.write_text(
            json.dumps({
                **json.loads(validation_manifest.read_text(encoding="utf-8")),
                "source_name": "Changed validation source declaration",
            }),
            encoding="utf-8",
        )
        changed_validation = Path(temp) / "changed_validation.txt"
        changed_validation.write_text("यह बदला हुआ अलग validation पाठ है। " * 12, encoding="utf-8")
        resume_rejections = [
            (
                "changed training manifest",
                ["--manifest", str(changed_training_manifest),
                 "--validation-data", str(heldout), "--validation-manifest", str(validation_manifest)],
                "training manifest fingerprint changed",
            ),
            (
                "changed validation corpus",
                ["--manifest", str(approved_manifest),
                 "--validation-data", str(changed_validation), "--validation-manifest", str(validation_manifest)],
                "Corpus SHA-256 does not match the reviewed manifest content_sha256.",
            ),
            (
                "changed validation manifest",
                ["--manifest", str(approved_manifest),
                 "--validation-data", str(heldout), "--validation-manifest", str(changed_validation_manifest)],
                "validation manifest fingerprint changed",
            ),
        ]
        for case_name, provenance_args, expected_error in resume_rejections:
            rejected_resume = subprocess.run(
                [
                    sys.executable, str(ROOT / "train.py"),
                    "--data", str(training_corpus),
                    *provenance_args,
                    *training_lineage_args, *validation_lineage_args,
                    "--steps", "2", "--batch-size", "2", "--seq-len", "32",
                    "--checkpoint", str(normal_checkpoint), "--resume",
                ],
                cwd=ROOT, text=True, capture_output=True,
            )
            if rejected_resume.returncode == 0 or expected_error not in (rejected_resume.stdout + rejected_resume.stderr):
                raise AssertionError("Resume did not reject " + case_name + ": " + rejected_resume.stdout + rejected_resume.stderr)

        wrong_fixture = subprocess.run(
            [
                sys.executable, str(ROOT / "train.py"),
                "--data", str(heldout), "--smoke-test-only",
                "--steps", "1", "--batch-size", "1", "--seq-len", "8",
                "--checkpoint", str(Path(temp) / "wrong_fixture.pt"),
            ],
            cwd=ROOT, text=True, capture_output=True,
        )
        if wrong_fixture.returncode == 0 or "restricted" not in (wrong_fixture.stdout + wrong_fixture.stderr):
            raise AssertionError("Smoke-only mode accepted a non-fixture corpus.")
        train = subprocess.run(
            [
                sys.executable,
                str(ROOT / "train.py"),
                "--data",
                str(ROOT / "sample_data.txt"),
                "--smoke-test-only",
                "--validation-data",
                str(heldout),
                "--eval-interval",
                "2",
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
        if "val_loss:" not in train.stdout:
            raise AssertionError("Training did not report held-out validation loss.")
        if "Training completed" in train.stdout:
            raise AssertionError("Unexpected legacy output marker.")

        resumed = subprocess.run(
            [
                sys.executable, str(ROOT / "train.py"),
                "--data", str(ROOT / "sample_data.txt"),
                "--smoke-test-only",
                "--validation-data", str(heldout),
                "--eval-interval", "2", "--steps", "5",
                "--batch-size", "2", "--seq-len", "32",
                "--checkpoint", str(checkpoint), "--resume",
            ],
            cwd=ROOT, text=True, capture_output=True, check=True,
        )
        if "Resuming from step: 3" not in resumed.stdout:
            raise AssertionError("Training did not resume from the saved step.")
        if "step 5/5" not in resumed.stdout:
            raise AssertionError("Resumed training did not reach the target step.")

        import hashlib
        import torch

        saved_checkpoint = torch.load(checkpoint, map_location="cpu", weights_only=False)
        metadata = saved_checkpoint.get("experiment_metadata", {})
        expected_train_hash = hashlib.sha256(
            (ROOT / "sample_data.txt").read_bytes()
        ).hexdigest()
        expected_validation_hash = hashlib.sha256(heldout.read_bytes()).hexdigest()
        if metadata.get("training_data_sha256") != expected_train_hash:
            raise AssertionError("Checkpoint training-data fingerprint is missing or incorrect.")
        if metadata.get("validation_data_sha256") != expected_validation_hash:
            raise AssertionError("Checkpoint validation-data fingerprint is missing or incorrect.")
        if metadata.get("parameter_count", 0) <= 0:
            raise AssertionError("Checkpoint parameter count is missing.")
        if not metadata.get("python_version") or not metadata.get("pytorch_version"):
            raise AssertionError("Checkpoint runtime versions are missing.")
        if not metadata.get("created_at_utc"):
            raise AssertionError("Checkpoint creation timestamp is missing.")
        metrics = saved_checkpoint.get("training_metrics", {})
        if metrics.get("training_seconds", 0) <= 0:
            raise AssertionError("Training duration metric is missing or invalid.")
        if metrics.get("completed_steps_this_run") != 2:
            raise AssertionError("Resumed-run step count metric is incorrect.")
        if metrics.get("tokens_processed_estimate") != 2 * 2 * 32:
            raise AssertionError("Estimated processed-token count is incorrect.")
        if metrics.get("tokens_per_second_estimate", 0) <= 0:
            raise AssertionError("Estimated token throughput is missing or invalid.")
        if metrics.get("final_train_loss") is None or metrics.get("final_validation_loss") is None:
            raise AssertionError("Final train/validation loss metrics are missing.")
        if "randomly sampled training mini-batch" not in metrics.get("final_train_loss_note", ""):
            raise AssertionError("Training-loss scope is not documented.")
        if metadata.get("device") == "cpu" and metrics.get("cuda_peak_memory_bytes") is not None:
            raise AssertionError("CPU run must not claim CUDA memory usage.")
        if not metrics.get("throughput_note") or not metrics.get("memory_metric_note"):
            raise AssertionError("Training metric limitations are not documented.")

        experiment_record_path = Path(temp) / "experiment_record.json"
        export_record = subprocess.run(
            [
                sys.executable, str(ROOT / "export_experiment_record.py"),
                "--checkpoint", str(checkpoint),
                "--output", str(experiment_record_path),
            ],
            cwd=ROOT, text=True, capture_output=True, check=True,
        )
        experiment_record = json.loads(experiment_record_path.read_text(encoding="utf-8"))
        if experiment_record.get("schema_version") != 1:
            raise AssertionError("Experiment record schema version is missing.")
        if experiment_record.get("checkpoint_sha256") != hashlib.sha256(checkpoint.read_bytes()).hexdigest():
            raise AssertionError("Experiment record checkpoint fingerprint is incorrect.")
        if experiment_record.get("training_data_sha256") is not None:
            raise AssertionError("Unexpected flattened training-data hash field.")
        if experiment_record["experiment_metadata"].get("training_data_sha256") != expected_train_hash:
            raise AssertionError("Experiment record lost training-data provenance.")
        if experiment_record["training_metrics"].get("completed_steps_this_run") != 2:
            raise AssertionError("Experiment record lost resumed-run metrics.")
        if not experiment_record.get("limitations"):
            raise AssertionError("Experiment record must document interpretation limits.")
        if not export_record.stdout.strip():
            raise AssertionError("Experiment record exporter returned empty output.")

        benchmark_report_path = Path(temp) / "benchmark_report.json"
        benchmark_run = subprocess.run(
            [
                sys.executable, str(ROOT / "benchmark_checkpoints.py"),
                "--checkpoint-a", str(checkpoint),
                "--checkpoint-b", str(checkpoint),
                "--data", str(ROOT / "sample_data.txt"),
                "--repeats", "1",
                "--output", str(benchmark_report_path),
            ],
            cwd=ROOT, text=True, capture_output=True, check=True,
        )
        benchmark_report = json.loads(benchmark_report_path.read_text(encoding="utf-8"))
        if len(benchmark_report.get("models", [])) != 2:
            raise AssertionError("Checkpoint benchmark did not report both models.")
        for model_result in benchmark_report["models"]:
            if model_result.get("parameter_count", 0) <= 0:
                raise AssertionError("Benchmark omitted a valid parameter count.")
            if model_result.get("mean_next_token_loss") is None:
                raise AssertionError("Benchmark omitted next-token loss.")
        if not benchmark_report.get("limitations") or not benchmark_run.stdout.strip():
            raise AssertionError("Benchmark report omitted limitations or console output.")

        for case_name, mutate, expected_error in (
            (
                "bad_training_hash",
                lambda payload: payload["experiment_metadata"].update({"training_data_sha256": "not-a-hash"}),
                "training_data_sha256 must be a 64-character SHA-256 hex digest",
            ),
            (
                "boolean_step",
                lambda payload: payload.update({"step": True}),
                "step must be a positive integer",
            ),
        ):
            invalid_checkpoint = Path(temp) / (case_name + ".pt")
            invalid_payload = dict(saved_checkpoint)
            invalid_payload["experiment_metadata"] = dict(saved_checkpoint["experiment_metadata"])
            mutate(invalid_payload)
            torch.save(invalid_payload, invalid_checkpoint)
            invalid_export = subprocess.run(
                [
                    sys.executable, str(ROOT / "export_experiment_record.py"),
                    "--checkpoint", str(invalid_checkpoint),
                    "--output", str(Path(temp) / (case_name + ".json")),
                ],
                cwd=ROOT, text=True, capture_output=True,
            )
            if invalid_export.returncode == 0 or expected_error not in invalid_export.stderr:
                raise AssertionError("Experiment exporter did not reject malformed metadata: " + case_name)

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

        bpe_checkpoint = Path(temp) / "sarathi_bpe_test.pt"
        bpe_train = subprocess.run(
            [
                sys.executable, str(ROOT / "train.py"),
                "--data", str(ROOT / "sample_data.txt"),
                "--smoke-test-only",
                "--steps", "2", "--batch-size", "2", "--seq-len", "16",
                "--tokenizer", "bpe", "--bpe-vocab-size", "256",
                "--checkpoint", str(bpe_checkpoint),
            ],
            cwd=ROOT, text=True, capture_output=True, check=True,
        )
        if not bpe_checkpoint.is_file():
            raise AssertionError("BPE training did not create a checkpoint.")
        bpe_saved = torch.load(bpe_checkpoint, map_location="cpu", weights_only=False)
        if bpe_saved.get("tokenizer_type") != "bpe" or not bpe_saved.get("tokenizer_data"):
            raise AssertionError("BPE tokenizer metadata was not saved in the checkpoint.")
        if bpe_saved["tokenizer_data"].get("format") != "sarathi-bpe-v1":
            raise AssertionError("Unexpected BPE tokenizer checkpoint format.")
        bpe_generated = subprocess.run(
            [
                sys.executable, str(ROOT / "generate.py"),
                "--checkpoint", str(bpe_checkpoint),
                "--prompt", "नमस्ते", "--tokens", "3",
            ],
            cwd=ROOT, text=True, capture_output=True, check=True,
        )
        if not bpe_generated.stdout.strip():
            raise AssertionError("BPE checkpoint generation returned empty output.")
        bpe_evaluated = subprocess.run(
            [
                sys.executable, str(ROOT / "evaluate.py"),
                "--checkpoint", str(bpe_checkpoint), "--data", str(heldout),
            ],
            cwd=ROOT, text=True, capture_output=True, check=True,
        )
        if "Mean next-token loss:" not in bpe_evaluated.stdout:
            raise AssertionError("BPE checkpoint evaluation did not report loss.")

        bpe_resumed = subprocess.run(
            [
                sys.executable, str(ROOT / "train.py"),
                "--data", str(ROOT / "sample_data.txt"),
                "--smoke-test-only",
                "--steps", "3", "--batch-size", "2", "--seq-len", "16",
                "--tokenizer", "bpe", "--bpe-vocab-size", "256",
                "--checkpoint", str(bpe_checkpoint), "--resume",
            ],
            cwd=ROOT, text=True, capture_output=True, check=True,
        )
        if "Resuming from step: 2" not in bpe_resumed.stdout:
            raise AssertionError("BPE checkpoint did not resume with its tokenizer.")
        mismatched_resume = subprocess.run(
            [
                sys.executable, str(ROOT / "train.py"),
                "--data", str(ROOT / "sample_data.txt"), "--smoke-test-only",
                "--steps", "4", "--batch-size", "2", "--seq-len", "16",
                "--tokenizer", "word", "--checkpoint", str(bpe_checkpoint), "--resume",
            ],
            cwd=ROOT, text=True, capture_output=True,
        )
        if mismatched_resume.returncode == 0 or "vocabulary or model configuration changed" not in mismatched_resume.stderr:
            raise AssertionError("Resume did not reject a mismatched tokenizer.")

        manifest = Path(temp) / "manifest.json"
        manifest.write_text(
            json.dumps({
                "source_name": "Sarathi educational sample",
                "source_url_or_location": "repository sample_data.txt",
                "license_or_permission": "Original project-authored sample",
                "permission_reference": "Project-authored smoke-test fixture",
                "review_status": "approved",
                "reviewer": "Project smoke-test fixture",
                "language": "Hindi",
                "language_id": "hi",
                "content_sha256": hashlib.sha256((ROOT / "sample_data.txt").read_bytes()).hexdigest(),
            }),
            encoding="utf-8",
        )
        corpus_check = subprocess.run(
            [
                sys.executable,
                str(ROOT / "validate_corpus.py"),
                "--data",
                str(ROOT / "sample_data.txt"),
                "--manifest",
                str(manifest),
                "--language-catalog",
                str(ROOT / "multilingual_catalog.json"),
                "--min-chars",
                "100",
            ],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=True,
        )
        if "Corpus validation passed." not in corpus_check.stdout:
            raise AssertionError("Corpus validation did not pass.")
        if "Unique tokens:" not in corpus_check.stdout:
            raise AssertionError("Corpus validation did not report token diversity.")
 
        # A corpus changed after approval must not pass with its old manifest.
        changed_corpus = Path(temp) / "changed_after_review.txt"
        changed_corpus.write_text(
            (ROOT / "sample_data.txt").read_text(encoding="utf-8") + "\\nUnreviewed addition.",
            encoding="utf-8",
        )
        changed_corpus_check = subprocess.run(
            [sys.executable, str(ROOT / "validate_corpus.py"),
             "--data", str(changed_corpus), "--manifest", str(manifest),
             "--language-catalog", str(ROOT / "multilingual_catalog.json")],
            cwd=ROOT, text=True, capture_output=True,
        )
        if changed_corpus_check.returncode == 0 or "does not match" not in changed_corpus_check.stderr:
            raise AssertionError("Corpus validator accepted changed data with a stale approval manifest.")

        evaluated = subprocess.run(
            [
                sys.executable,
                str(ROOT / "evaluate.py"),
                "--checkpoint",
                str(checkpoint),
                "--data",
                str(heldout),
            ],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=True,
        )
        if "Mean next-token loss:" not in evaluated.stdout:
            raise AssertionError("Evaluation did not report a loss.")

        qa_data = Path(temp) / "qa_eval.jsonl"
        qa_records = [
            {
                "id": "hindi-basics-001",
                "topic": "language",
                "language": "Hindi",
                "difficulty": "easy",
                "question": "भाषा मॉडल क्या करता है?",
                "reference_answer": "यह संदर्भ के आधार पर अगले टोकन का अनुमान लगाता है।",
                "source_name": "Sarathi project-authored test fixture",
                "source_url_or_location": "temporary smoke-test fixture",
                "license_or_permission": "Original project-authored test fixture",
                "language_id": "hi",
                "review_status": "reviewed",
                "author": "Smoke-test fixture author",
                "reviewer": "Smoke-test independent reviewer",
                "review_notes": "Synthetic smoke-test record; fields exercise validator only.",
                "review_evidence": "Synthetic fixture; no real-world factual approval is implied.",
            },
            {
                "id": "bengali-basics-001",
                "topic": "language",
                "language": "Bengali",
                "difficulty": "medium",
                "question": "বাংলা ভাষার একটি নমুনা প্রশ্ন কী?",
                "reference_answer": "এটি বাংলা ভাষায় লেখা একটি পরীক্ষামূলক উত্তর।",
                "source_name": "Sarathi project-authored test fixture",
                "source_url_or_location": "temporary smoke-test fixture",
                "license_or_permission": "Original project-authored test fixture",
                "language_id": "bn",
                "review_status": "reviewed",
                "author": "Smoke-test fixture author",
                "reviewer": "Smoke-test independent reviewer",
                "review_notes": "Synthetic smoke-test record; fields exercise validator only.",
                "review_evidence": "Synthetic fixture; no real-world factual approval is implied.",
            },
        ]
        qa_data.write_text(
            "".join(json.dumps(record, ensure_ascii=False) + "\n" for record in qa_records),
            encoding="utf-8",
        )
        qa_check = subprocess.run(
            [
                sys.executable,
                str(ROOT / "validate_qa_dataset.py"),
                "--data",
                str(qa_data),
                "--training-data",
                str(ROOT / "sample_data.txt"),
                "--topic-catalog",
                str(ROOT / "topic_catalog.json"),
                "--language-catalog",
                str(ROOT / "multilingual_catalog.json"),
            ],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=True,
        )
        if "Evaluation dataset structure passed." not in qa_check.stdout:
            raise AssertionError("QA evaluation dataset validation did not pass.")
        if "language / easy: 1" not in qa_check.stdout or "language / medium: 1" not in qa_check.stdout:
            raise AssertionError("QA evaluation topic/difficulty counts were not reported.")

        # Catch long copied phrases even when the full question is not verbatim.
        leakage_training = Path(temp) / "qa_leakage_training.txt"
        leakage_training.write_text(
            "The quick brown fox jumps over the quiet river bank before sunset.",
            encoding="utf-8",
        )
        leaked_record = dict(qa_records[0])
        leaked_record["question"] = (
            "Please explain this sentence: The quick brown fox jumps over the "
            "quiet river bank before sunset?"
        )
        leaked_qa = Path(temp) / "qa_near_verbatim_leak.jsonl"
        leaked_qa.write_text(json.dumps(leaked_record, ensure_ascii=False) + "\n", encoding="utf-8")
        leaked_check = subprocess.run(
            [sys.executable, str(ROOT / "validate_qa_dataset.py"),
             "--data", str(leaked_qa), "--training-data", str(leakage_training)],
            cwd=ROOT, text=True, capture_output=True,
        )
        if leaked_check.returncode == 0 or "8-token sequence" not in leaked_check.stdout:
            raise AssertionError("QA validator did not detect a near-verbatim training phrase.")

        # Unicode combining marks (including Devanagari matras) must stay in tokens.
        hindi_training = Path(temp) / "qa_hindi_leakage_training.txt"
        hindi_training.write_text(
            "सारथी एक भाषा मॉडल है जो अगले शब्द का अनुमान लगाता है।",
            encoding="utf-8",
        )
        hindi_leaked_record = dict(qa_records[0])
        hindi_leaked_record["question"] = (
            "कृपया समझाइए: सारथी एक भाषा मॉडल है जो अगले शब्द का अनुमान लगाता है?"
        )
        hindi_leaked_qa = Path(temp) / "qa_hindi_near_verbatim_leak.jsonl"
        hindi_leaked_qa.write_text(
            json.dumps(hindi_leaked_record, ensure_ascii=False) + "\n", encoding="utf-8"
        )
        hindi_leaked_check = subprocess.run(
            [sys.executable, str(ROOT / "validate_qa_dataset.py"),
             "--data", str(hindi_leaked_qa), "--training-data", str(hindi_training)],
            cwd=ROOT, text=True, capture_output=True,
        )
        if hindi_leaked_check.returncode == 0 or "8-token sequence" not in hindi_leaked_check.stdout:
            raise AssertionError("QA validator did not detect a Devanagari training phrase.")

        # The reference answer is checked independently from the question.
        answer_leaked_record = dict(qa_records[0])
        answer_leaked_record["reference_answer"] = (
            "A quick brown fox jumps over the quiet river bank before sunset, "
            "which is the copied training passage."
        )
        answer_leaked_qa = Path(temp) / "qa_answer_near_verbatim_leak.jsonl"
        answer_leaked_qa.write_text(
            json.dumps(answer_leaked_record, ensure_ascii=False) + "\n", encoding="utf-8"
        )
        answer_leaked_check = subprocess.run(
            [sys.executable, str(ROOT / "validate_qa_dataset.py"),
             "--data", str(answer_leaked_qa), "--training-data", str(leakage_training)],
            cwd=ROOT, text=True, capture_output=True,
        )
        if answer_leaked_check.returncode == 0 or "8-token sequence" not in answer_leaked_check.stdout:
            raise AssertionError("QA validator did not detect a leaked reference answer.")

        # Common words alone must not trigger the conservative phrase-overlap check.
        clean_record = dict(qa_records[0])
        clean_record["question"] = "Why does the moon appear bright in the night sky?"
        clean_qa = Path(temp) / "qa_no_false_positive.jsonl"
        clean_qa.write_text(json.dumps(clean_record, ensure_ascii=False) + "\n", encoding="utf-8")
        clean_check = subprocess.run(
            [sys.executable, str(ROOT / "validate_qa_dataset.py"),
             "--data", str(clean_qa), "--training-data", str(leakage_training)],
            cwd=ROOT, text=True, capture_output=True,
        )
        if clean_check.returncode != 0:
            raise AssertionError("QA validator falsely flagged unrelated text.")

        # Short shared phrases below the configured eight-token threshold are ignored.
        short_record = dict(qa_records[0])
        short_record["question"] = "Why does the quick brown fox jump over the river?"
        short_qa = Path(temp) / "qa_short_shared_phrase.jsonl"
        short_qa.write_text(json.dumps(short_record, ensure_ascii=False) + "\n", encoding="utf-8")
        short_check = subprocess.run(
            [sys.executable, str(ROOT / "validate_qa_dataset.py"),
             "--data", str(short_qa), "--training-data", str(leakage_training)],
            cwd=ROOT, text=True, capture_output=True,
        )
        if short_check.returncode != 0:
            raise AssertionError("QA validator flagged a shared phrase shorter than eight tokens.")
        for empty_topic in ("mathematics", "science", "history", "geography", "civics", "general_knowledge"):
            if f"{empty_topic} / easy: 0" not in qa_check.stdout:
                raise AssertionError("QA report did not show zero-count catalog topics.")

        invalid_qa = Path(temp) / "qa_invalid_difficulty.jsonl"
        invalid_record = dict(qa_records[0])
        invalid_record["difficulty"] = "expert"
        invalid_qa.write_text(json.dumps(invalid_record, ensure_ascii=False) + "\n", encoding="utf-8")
        invalid_check = subprocess.run(
            [sys.executable, str(ROOT / "validate_qa_dataset.py"), "--data", str(invalid_qa)],
            cwd=ROOT, text=True, capture_output=True,
        )
        if invalid_check.returncode == 0 or "difficulty must be easy, medium, or hard" not in invalid_check.stdout:
            raise AssertionError("QA validator did not reject an unsupported difficulty.")
        duplicate_qa = Path(temp) / "qa_duplicate_question.jsonl"
        duplicate_record = dict(qa_records[0])
        duplicate_record["id"] = "hindi-basics-duplicate"
        duplicate_qa.write_text(
            "".join(json.dumps(record, ensure_ascii=False) + "\n" for record in (qa_records[0], duplicate_record)),
            encoding="utf-8",
        )
        duplicate_check = subprocess.run(
            [sys.executable, str(ROOT / "validate_qa_dataset.py"), "--data", str(duplicate_qa)],
            cwd=ROOT, text=True, capture_output=True,
        )
        if duplicate_check.returncode == 0 or "duplicate normalized questions" not in duplicate_check.stdout:
            raise AssertionError("QA validator did not reject a duplicate normalized question.")

        unknown_topic = Path(temp) / "qa_unknown_topic.jsonl"
        unknown_topic_record = dict(qa_records[0])
        unknown_topic_record["topic"] = "invented_subject"
        unknown_topic.write_text(json.dumps(unknown_topic_record, ensure_ascii=False) + "\n", encoding="utf-8")
        topic_check = subprocess.run(
            [sys.executable, str(ROOT / "validate_qa_dataset.py"), "--data", str(unknown_topic), "--topic-catalog", str(ROOT / "topic_catalog.json")],
            cwd=ROOT, text=True, capture_output=True,
        )
        if topic_check.returncode == 0 or "is not in the topic catalog" not in topic_check.stdout:
            raise AssertionError("QA validator did not reject an unknown topic.")

        for case_name, changes, expected_error in (
            ("pending", {"review_status": "pending"}, "only reviewed records may enter evaluation"),
            ("same_author", {"reviewer": qa_records[0]["author"]}, "reviewer must be different from the question author"),
            ("missing_evidence", {"review_evidence": "TBD"}, "review_evidence must contain a concrete review record"),
            ("non_string_reviewer", {"reviewer": None}, "reviewer must identify the human reviewer"),
            ("non_string_review_status", {"review_status": ["reviewed"]}, "review_status must be reviewed, pending, or rejected"),
        ):
            invalid_review = Path(temp) / ("qa_invalid_review_" + case_name + ".jsonl")
            invalid_review_record = dict(qa_records[0])
            invalid_review_record.update(changes)
            invalid_review.write_text(json.dumps(invalid_review_record, ensure_ascii=False) + "\n", encoding="utf-8")
            review_check = subprocess.run(
                [sys.executable, str(ROOT / "validate_qa_dataset.py"), "--data", str(invalid_review)],
                cwd=ROOT, text=True, capture_output=True,
            )
            if review_check.returncode == 0 or expected_error not in review_check.stdout:
                raise AssertionError("QA validator did not reject invalid review case: " + case_name)

        ratings = Path(temp) / "answer_ratings.jsonl"
        rating_rows = [
            {
                "id": "hi-rating-001", "answer_id": "hi-answer-001", "topic": "language", "language": "Hindi",
                "language_id": "hi", "question": "भाषा मॉडल क्या करता है?", "reference_answer": "यह अगले टोकन का अनुमान लगाता है।", "generated_answer": "एक परीक्षण उत्तर।", "source_name": "Project-authored smoke fixture", "source_url_or_location": "local smoke fixture", "license_or_permission": "Original project-authored test data",
                "review_status": "reviewed", "reviewer": "Smoke-test reviewer",
                "correctness_score": 2, "language_quality_score": 1, "clarity_score": 2,
            },
            {
                "id": "bn-rating-001", "answer_id": "bn-answer-001", "topic": "language", "language": "Bengali",
                "language_id": "bn", "question": "ভাষা মডেল কী করে?", "reference_answer": "এটি পরবর্তী টোকেনের অনুমান করে।", "generated_answer": "একটি পরীক্ষামূলক উত্তর।", "source_name": "Project-authored smoke fixture", "source_url_or_location": "local smoke fixture", "license_or_permission": "Original project-authored test data",
                "review_status": "reviewed", "reviewer": "Smoke-test reviewer",
                "correctness_score": 1, "language_quality_score": 2, "clarity_score": 2,
            },
        ]
        ratings.write_text(
            "".join(json.dumps(record, ensure_ascii=False) + "\n" for record in rating_rows),
            encoding="utf-8",
        )
        report_path = Path(temp) / "answer_quality_report.json"
        report_check = subprocess.run(
            [
                sys.executable,
                str(ROOT / "evaluate_human_ratings.py"),
                "--data",
                str(ratings),
                "--output",
                str(report_path),
            ],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=True,
        )
        report = json.loads(report_path.read_text(encoding="utf-8"))
        if report["overall"]["rating_count"] != 2 or report["overall"]["answers_reviewed"] != 2 or len(report["groups"]) != 2:
            raise AssertionError("Human-rating report did not separate languages.")
        if "limitations" not in report or "overall" not in report:
            raise AssertionError("Human-rating report is missing required context.")

        # Per-language tokenizer report uses separate train and held-out files.
        multilingual_dir = Path(temp) / "multilingual"
        multilingual_dir.mkdir()
        (multilingual_dir / "hi_train.txt").write_text("नमस्ते दुनिया। हिंदी भाषा का नमूना। ई " * 8, encoding="utf-8")
        (multilingual_dir / "hi_test.txt").write_text("नमस्ते नई हिंदी दुनिया।", encoding="utf-8")
        (multilingual_dir / "en_train.txt").write_text("hello world. this is an english sample. " * 8, encoding="utf-8")
        (multilingual_dir / "en_test.txt").write_text("hello new world.", encoding="utf-8")
        multilingual_manifest = multilingual_dir / "manifest.json"
        multilingual_manifest.write_text(
            json.dumps([
                {"language_id": "hi", "language_name": "Hindi", "train_file": "hi_train.txt", "test_file": "hi_test.txt", "bpe_vocab_size": 128},
                {"language_id": "en", "language_name": "English", "train_file": "en_train.txt", "test_file": "en_test.txt", "bpe_vocab_size": 128},
            ], ensure_ascii=False),
            encoding="utf-8",
        )
        multilingual_report_path = multilingual_dir / "report.json"
        multilingual_run = subprocess.run(
            [
                sys.executable, str(ROOT / "multilingual_tokenizer_report.py"),
                "--manifest", str(multilingual_manifest),
                "--output", str(multilingual_report_path),
            ],
            cwd=ROOT, text=True, capture_output=True, check=True,
        )
        multilingual_report = json.loads(multilingual_report_path.read_text(encoding="utf-8"))
        if len(multilingual_report.get("languages", [])) != 2:
            raise AssertionError("Multilingual tokenizer report did not include both languages.")
        for language_result in multilingual_report["languages"]:
            if not language_result["bpe_tokenizer"]["round_trip_exact"]:
                raise AssertionError("BPE tokenizer did not exactly reconstruct held-out text.")
            if "unknown_rate" not in language_result["word_tokenizer"]:
                raise AssertionError("Word tokenizer report omitted unknown-token rate.")
        if not any(phrase in " ".join(multilingual_report.get("limitations", [])).lower() for phrase in ("not a measure", "does not measure", "does not evaluate")):
            raise AssertionError("Multilingual report limitations are missing.")
        if not multilingual_run.stdout.strip():
            raise AssertionError("Multilingual tokenizer report returned empty output.")

    multilingual_split_test = subprocess.run(
        [sys.executable, str(ROOT / "test_audit_multilingual_splits.py")],
        cwd=ROOT, text=True, capture_output=True, check=True,
    )
    if "Multilingual split audit tests passed." not in multilingual_split_test.stdout:
        raise AssertionError("Multilingual split audit tests did not pass.")

    registry_test = subprocess.run([sys.executable, str(ROOT / "test_model_registry.py")], cwd=ROOT, text=True, capture_output=True, check=True)
    if "Model registry tests passed." not in registry_test.stdout:
        raise AssertionError("Model registry tests did not pass.")
    experiment_history_test = subprocess.run(
        [sys.executable, str(ROOT / "test_experiment_history.py")],
        cwd=ROOT, text=True, capture_output=True, check=True,
    )
    if "Sarathi experiment-history tests passed." not in experiment_history_test.stdout:
        raise AssertionError("Experiment-history tests did not pass.")

    print("Sarathi from-scratch smoke test passed.")


if __name__ == "__main__":
    main()
