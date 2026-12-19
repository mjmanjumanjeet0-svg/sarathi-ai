""""Train or resume SarathiTinyGPT from random initialization."""
from __future__ import annotations

import argparse
import hashlib
import platform
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import torch
import torch.nn.functional as F

from model import SarathiTinyGPT, count_parameters
from tokenizer import build_vocabulary, encode
from subword_tokenizer import BPETokenizer


def get_batch(
    data: torch.Tensor, batch_size: int, seq_len: int, device: torch.device
) -> tuple[torch.Tensor, torch.Tensor]:
    if data.numel() <= seq_len:
        raise ValueError("Text split is too short for the selected sequence length.")
    starts = torch.randint(0, data.numel() - seq_len, (batch_size,))
    x = torch.stack([data[start : start + seq_len] for start in starts])
    y = torch.stack([data[start + 1 : start + seq_len + 1] for start in starts])
    return x.to(device), y.to(device)


def validation_loss(
    model: SarathiTinyGPT,
    data: torch.Tensor,
    seq_len: int,
    vocab_size: int,
    device: torch.device,
) -> float:
    if data.numel() <= seq_len:
        raise ValueError("Validation text must contain more than seq_len tokens.")
    losses = []
    model.eval()
    with torch.inference_mode():
        for start in range(0, data.numel() - seq_len, seq_len):
            x = data[start : start + seq_len].unsqueeze(0).to(device)
            y = data[start + 1 : start + seq_len + 1].unsqueeze(0).to(device)
            logits = model(x)
            losses.append(
                F.cross_entropy(
                    logits.reshape(-1, vocab_size), y.reshape(-1), reduction="mean"
                ).item()
            )
    model.train()
    if not losses:
        raise ValueError("Validation text did not produce an evaluation window.")
    return sum(losses) / len(losses)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", default="data.txt")
    parser.add_argument("--validation-data", default=None)
    parser.add_argument("--manifest", default=None, help="Required provenance manifest for normal training")
    parser.add_argument("--validation-manifest", default=None, help="Required provenance manifest for normal validation data")
    parser.add_argument("--source-ledger", default=None, help="Approved source ledger used to assemble training data")
    parser.add_argument("--sources-dir", default=None, help="Directory containing the local approved training source files")
    parser.add_argument("--lineage-manifest", default=None, help="Required source-to-corpus lineage manifest for training data")
    parser.add_argument("--validation-source-ledger", default=None, help="Approved source ledger used to assemble validation data")
    parser.add_argument("--validation-sources-dir", default=None, help="Directory containing local approved validation source files")
    parser.add_argument("--validation-lineage-manifest", default=None, help="Required source-to-corpus lineage manifest for validation data")
    parser.add_argument("--smoke-test-only", action="store_true", help="Allow only the repository sample_data.txt fixture without provenance manifests")
    parser.add_argument("--eval-interval", type=int, default=100)
    parser.add_argument("--steps", type=int, default=1000,
                        help="Total target step count, including steps already completed")
    parser.add_argument("--batch-size", type=int, default=16)
    parser.add_argument("--seq-len", type=int, default=128)
    parser.add_argument("--learning-rate", type=float, default=3e-4)
    parser.add_argument("--checkpoint", default="sarathi_tiny.pt")
    parser.add_argument("--resume", action="store_true",
                        help="Resume model, optimizer, and RNG state from --checkpoint")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--tokenizer", choices=("word", "bpe"), default="word")
    parser.add_argument("--bpe-vocab-size", type=int, default=512)
    args = parser.parse_args()

    if args.steps < 1 or args.batch_size < 1 or args.seq_len < 2:
        parser.error("steps and batch-size must be positive; seq-len must be at least 2")
    if args.eval_interval < 1 or args.learning_rate <= 0:
        parser.error("eval-interval and learning-rate must be positive")

    data_path = Path(args.data).resolve()
    validation_path = Path(args.validation_data).resolve() if args.validation_data else None
    manifest_path = Path(args.manifest).resolve() if args.manifest else None
    validation_manifest_path = Path(args.validation_manifest).resolve() if args.validation_manifest else None
    source_ledger_path = Path(args.source_ledger).resolve() if args.source_ledger else None
    sources_dir_path = Path(args.sources_dir).resolve() if args.sources_dir else None
    lineage_manifest_path = Path(args.lineage_manifest).resolve() if args.lineage_manifest else None
    validation_source_ledger_path = Path(args.validation_source_ledger).resolve() if args.validation_source_ledger else None
    validation_sources_dir_path = Path(args.validation_sources_dir).resolve() if args.validation_sources_dir else None
    validation_lineage_manifest_path = Path(args.validation_lineage_manifest).resolve() if args.validation_lineage_manifest else None
    fixture_path = Path(__file__).resolve().with_name("sample_data.txt")
    verified_corpus_bytes: dict[str, bytes] = {}

    if validation_manifest_path and manifest_path:
        if validation_manifest_path == manifest_path:
            parser.error("validation provenance manifest must be a separate file from training manifest")
        if validation_manifest_path.is_file() and manifest_path.is_file() and sha256_file(validation_manifest_path) == sha256_file(manifest_path):
            parser.error("validation provenance manifest must not be byte-identical to training manifest")

    # Validation must be genuinely held out, not merely a differently named copy.
    if validation_path:
        if data_path == validation_path:
            parser.error("validation data must be a separate file from training data")
        if data_path.is_file() and validation_path.is_file() and sha256_file(data_path) == sha256_file(validation_path):
            parser.error("validation data must not be byte-identical to training data")

    if args.smoke_test_only:
        if data_path != fixture_path:
            parser.error("--smoke-test-only is restricted to this repository's exact sample_data.txt fixture")
        if any((manifest_path, validation_manifest_path, source_ledger_path, sources_dir_path,
                lineage_manifest_path, validation_source_ledger_path, validation_sources_dir_path,
                validation_lineage_manifest_path)):
            parser.error("--smoke-test-only cannot be combined with provenance or lineage manifests")
    else:
        if not manifest_path:
            parser.error("normal training requires --manifest; use --smoke-test-only only for the built-in CI fixture")
        if not all((source_ledger_path, sources_dir_path, lineage_manifest_path)):
            parser.error("normal training requires --source-ledger, --sources-dir, and --lineage-manifest")
        if validation_path and not all((validation_source_ledger_path, validation_sources_dir_path, validation_lineage_manifest_path)):
            parser.error("validation data requires its own --validation-source-ledger, --validation-sources-dir, and --validation-lineage-manifest")
        if not validation_path and any((validation_source_ledger_path, validation_sources_dir_path, validation_lineage_manifest_path)):
            parser.error("validation lineage arguments require --validation-data")
        if not manifest_path.is_file():
            parser.error(f"Training provenance manifest not found: {manifest_path}")
        if validation_path and not validation_manifest_path:
            parser.error("validation data requires its own --validation-manifest")
        if not validation_path and validation_manifest_path:
            parser.error("--validation-manifest requires --validation-data")
        validator = Path(__file__).resolve().with_name("validate_corpus.py")
        checks = [(data_path, manifest_path, "training")]
        if validation_path:
            checks.append((validation_path, validation_manifest_path, "validation"))
        for corpus_path, provenance_path, label in checks:
            if not corpus_path.is_file():
                parser.error(f"{label.capitalize()} corpus not found: {corpus_path}")
            if not provenance_path.is_file():
                parser.error(f"{label.capitalize()} provenance manifest not found: {provenance_path}")
            result = subprocess.run(
                [sys.executable, str(validator), "--data", str(corpus_path), "--manifest", str(provenance_path),
                 "--language-catalog", str(Path(__file__).resolve().with_name("multilingual_catalog.json"))],
                cwd=Path(__file__).resolve().parent, text=True, capture_output=True,
            )
            if result.returncode != 0:
                detail = (result.stdout + "\\n" + result.stderr).strip()
                raise SystemExit(f"{label.capitalize()} corpus provenance validation failed:\\n{detail}")
            print(f"{label.capitalize()} corpus provenance validation passed.")

        from corpus_lineage import verify as verify_lineage
        lineage_checks = [(data_path, source_ledger_path, sources_dir_path, lineage_manifest_path, "training")]
        if validation_path:
            lineage_checks.append((validation_path, validation_source_ledger_path,
                                   validation_sources_dir_path, validation_lineage_manifest_path,
                                   "validation"))
        for corpus_file, ledger_file, source_root, lineage_file, label in lineage_checks:
            try:
                lineage_result = verify_lineage(
                    ledger_file, source_root, label, corpus_file, lineage_file
                )
            except (OSError, UnicodeError, ValueError) as exc:
                raise SystemExit(f"{label.capitalize()} source-to-corpus lineage validation failed: {exc}") from exc
            corpus_bytes = corpus_file.read_bytes()
            actual_corpus_hash = hashlib.sha256(corpus_bytes).hexdigest()
            if actual_corpus_hash != lineage_result["corpus_sha256"]:
                raise SystemExit(
                    f"{label.capitalize()} corpus changed between lineage verification and training input capture."
                )
            verified_corpus_bytes[label] = corpus_bytes
            print(f"{label.capitalize()} source-to-corpus lineage validation passed "
                  f"({lineage_result['source_count']} approved sources).")

    # Fingerprint the exact bytes that will be tokenized/trained, not a later
    # reread of a mutable corpus path. Normal training has already captured
    # these bytes only after provenance and lineage verification.
    training_data_fingerprint = (
        hashlib.sha256(verified_corpus_bytes["training"]).hexdigest()
        if not args.smoke_test_only else sha256_file(data_path)
    )
    validation_data_fingerprint = (
        hashlib.sha256(verified_corpus_bytes["validation"]).hexdigest()
        if validation_path and not args.smoke_test_only else
        (sha256_file(validation_path) if validation_path else None)
    )

    torch.manual_seed(args.seed)
    text = (
        verified_corpus_bytes["training"].decode("utf-8")
        if not args.smoke_test_only else data_path.read_text(encoding="utf-8")
    )
    bpe_tokenizer = None
    if args.tokenizer == "bpe":
        try:
            bpe_tokenizer = BPETokenizer.train(text, vocab_size=args.bpe_vocab_size)
        except ValueError as exc:
            parser.error(f"Cannot train BPE tokenizer: {exc}")
        vocab = bpe_tokenizer.vocab
        tokenizer_data = bpe_tokenizer.to_dict()
        token_ids = bpe_tokenizer.encode(text)
    else:
        vocab, stoi = build_vocabulary(text)
        tokenizer_data = None
        token_ids = encode(text, stoi)
    if len(token_ids) < args.seq_len + 1:
        raise SystemExit(
            f"Training text has too few tokens; need at least {args.seq_len + 1}. "
            "Add more text or reduce --seq-len."
        )

    encoded = torch.tensor(token_ids, dtype=torch.long)
    validation_encoded = None
    if validation_path:
        validation_text = (
            verified_corpus_bytes["validation"].decode("utf-8")
            if not args.smoke_test_only else validation_path.read_text(encoding="utf-8")
        )
        validation_ids = (
            bpe_tokenizer.encode(validation_text) if bpe_tokenizer
            else encode(validation_text, stoi)
        )
        if len(validation_ids) <= args.seq_len:
            raise SystemExit(
                f"Validation text has {len(validation_ids)} tokens; need more than "
                f"{args.seq_len}. Add validation text or reduce --seq-len."
            )
        validation_encoded = torch.tensor(validation_ids, dtype=torch.long)

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    config = {
        "vocab_size": len(vocab), "d_model": 64, "n_heads": 4,
        "n_layers": 2, "max_seq_len": args.seq_len, "dropout": 0.1,
    }
    model = SarathiTinyGPT(**config).to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=args.learning_rate)
    start_step = 0
    checkpoint_path = Path(args.checkpoint)

    if args.resume:
        if not checkpoint_path.is_file():
            raise SystemExit(f"Cannot resume: checkpoint not found: {checkpoint_path}")
        # Only resume checkpoints created locally by this project's train.py.
        saved = torch.load(checkpoint_path, map_location="cpu", weights_only=False)
        saved_metadata = saved.get("experiment_metadata", {})
        if saved_metadata.get("training_data_sha256") != training_data_fingerprint:
            raise SystemExit("Cannot resume: training corpus fingerprint changed.")
        if saved_metadata.get("smoke_test_only", False) != args.smoke_test_only:
            raise SystemExit("Cannot resume: smoke-test and normal-training checkpoints cannot be mixed.")
        if not args.smoke_test_only:
            current_provenance = {
                "training_manifest_sha256": sha256_file(manifest_path),
                "validation_data_sha256": validation_data_fingerprint,
                "validation_manifest_sha256": sha256_file(validation_manifest_path) if validation_manifest_path else None,
                "training_lineage_manifest_sha256": sha256_file(lineage_manifest_path),
                "training_source_ledger_sha256": sha256_file(source_ledger_path),
                "validation_lineage_manifest_sha256": sha256_file(validation_lineage_manifest_path) if validation_lineage_manifest_path else None,
                "validation_source_ledger_sha256": sha256_file(validation_source_ledger_path) if validation_source_ledger_path else None,
            }
            for field, current_fingerprint in current_provenance.items():
                if saved_metadata.get(field) != current_fingerprint:
                    label = field.replace("_sha256", "").replace("_", " ")
                    raise SystemExit(
                        f"Cannot resume: {label} fingerprint changed; "
                        "continue with the exact approved training and validation inputs."
                    )
        if (saved.get("vocab") != vocab or saved.get("config") != config
                or saved.get("tokenizer_type", "word") != args.tokenizer
                or saved.get("tokenizer_data") != tokenizer_data):
            raise SystemExit(
                "Cannot resume: training vocabulary or model configuration changed. "
                "Use the original corpus and matching --seq-len."
            )
        required = {"model_state", "optimizer_state", "step", "rng_state"}
        if not required.issubset(saved):
            raise SystemExit("Cannot resume: checkpoint lacks resumable training state.")
        model.load_state_dict(saved["model_state"])
        optimizer.load_state_dict(saved["optimizer_state"])
        start_step = int(saved["step"])
        if start_step < 0 or start_step >= args.steps:
            raise SystemExit(
                f"Checkpoint is at step {start_step}; --steps must be greater than it."
            )
        torch.set_rng_state(saved["rng_state"])
        if torch.cuda.is_available() and saved.get("cuda_rng_state") is not None:
            torch.cuda.set_rng_state_all(saved["cuda_rng_state"])

    print("Sarathi from-scratch training")
    print("Device:", device)
    print("Vocabulary size:", len(vocab))
    print("Trainable parameters:", count_parameters(model))
    print("Validation enabled:", validation_encoded is not None)
    print("Resuming from step:", start_step)

    model.train()
    if device.type == "cuda":
        torch.cuda.reset_peak_memory_stats(device)
        torch.cuda.synchronize(device)
    training_started = time.perf_counter()
    final_train_loss = None
    final_val_loss = None
    for step in range(start_step + 1, args.steps + 1):
        inputs, targets = get_batch(encoded, args.batch_size, args.seq_len, device)
        logits = model(inputs)
        loss = F.cross_entropy(logits.reshape(-1, len(vocab)), targets.reshape(-1))
        optimizer.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        optimizer.step()
        final_train_loss = float(loss.detach().item())

        if step == start_step + 1 or step % args.eval_interval == 0 or step == args.steps:
            line = f"step {step}/{args.steps} - train_loss: {loss.item():.4f}"
            if validation_encoded is not None:
                val_loss = validation_loss(
                    model, validation_encoded, args.seq_len, len(vocab), device
                )
                line += f" - val_loss: {val_loss:.4f}"
                final_val_loss = val_loss
            print(line)

    if device.type == "cuda":
        torch.cuda.synchronize(device)
    training_seconds = max(time.perf_counter() - training_started, 1e-9)
    completed_steps = args.steps - start_step
    tokens_processed = completed_steps * args.batch_size * args.seq_len
    training_metrics = {
        "training_seconds": training_seconds,
        "completed_steps_this_run": completed_steps,
        "tokens_processed_estimate": tokens_processed,
        "tokens_per_second_estimate": tokens_processed / training_seconds,
        "final_train_loss": final_train_loss,
        "final_train_loss_note": (
            "Loss from the final randomly sampled training mini-batch; not a full-corpus average."
        ),
        "final_validation_loss": final_val_loss,
        "cuda_peak_memory_bytes": (
            torch.cuda.max_memory_allocated(device) if device.type == "cuda" else None
        ),
        "memory_metric_note": (
            "CUDA peak allocated tensor memory; null on CPU, not total device/system RAM."
        ),
        "throughput_note": (
            "Approximation: batch_size × sequence_length × completed optimizer steps "
            "divided by elapsed training-phase time; includes periodic validation, excludes setup."
        ),
    }
    print("Training metrics:", training_metrics)

    checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
    experiment_metadata = {
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "python_version": platform.python_version(),
        "pytorch_version": torch.__version__,
        "device": str(device),
        "parameter_count": count_parameters(model),
        "training_data_sha256": training_data_fingerprint,
        "validation_data_sha256": sha256_file(validation_path) if validation_path else None,
        "training_data_path_label": data_path.name,
        "validation_data_path_label": validation_path.name if validation_path else None,
        "training_manifest_sha256": sha256_file(manifest_path) if manifest_path else None,
        "validation_manifest_sha256": sha256_file(validation_manifest_path) if validation_manifest_path else None,
        "training_lineage_manifest_sha256": sha256_file(lineage_manifest_path) if lineage_manifest_path else None,
        "training_source_ledger_sha256": sha256_file(source_ledger_path) if source_ledger_path else None,
        "validation_lineage_manifest_sha256": sha256_file(validation_lineage_manifest_path) if validation_lineage_manifest_path else None,
        "validation_source_ledger_sha256": sha256_file(validation_source_ledger_path) if validation_source_ledger_path else None,
        "smoke_test_only": args.smoke_test_only,
    }
    torch.save(
        {
            "model_state": model.cpu().state_dict(),
            "optimizer_state": optimizer.state_dict(),
            "vocab": vocab,
            "config": config,
            "tokenizer_type": args.tokenizer,
            "tokenizer_data": tokenizer_data,
            "step": args.steps,
            "rng_state": torch.get_rng_state(),
            "cuda_rng_state": torch.cuda.get_rng_state_all()
                if torch.cuda.is_available() else None,
            "training": {
                "steps": args.steps, "seed": args.seed,
                "corpus_characters": len(text), "corpus_tokens": len(encoded),
                "tokenizer": "sarathi_bpe_v1" if bpe_tokenizer else "unicode_word_v1",
                "tokenizer_vocab_size": len(vocab),
                "validation_data": str(validation_path) if validation_path else None,
                "eval_interval": args.eval_interval,
                "resumed_from_step": start_step,
                "learning_rate": args.learning_rate,
                "batch_size": args.batch_size,
            },
            "experiment_metadata": experiment_metadata,
            "training_metrics": training_metrics,
        },
        checkpoint_path,
    )
    print("Saved resumable checkpoint:", checkpoint_path.resolve())
    print("Experiment metadata:", experiment_metadata)


if __name__ == "__main__":
    main()
