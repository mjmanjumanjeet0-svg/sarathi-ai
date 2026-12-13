"""Evaluate a trusted Sarathi checkpoint on a separately approved, untouched test corpus."""
from __future__ import annotations
import argparse
import hashlib
import json
import math
from pathlib import Path
import torch
import torch.nn.functional as F
from model import SarathiTinyGPT
from tokenizer import encode
from subword_tokenizer import BPETokenizer
from audit_dataset_provenance import audit_manifest, load_manifest
from validate_dataset_bundle import validate_bundle

def validate_report_output_path(output_path: str | Path, protected_paths: list[str | Path]) -> Path:
    destination = Path(output_path).resolve()
    protected = [Path(item).resolve() for item in protected_paths]
    for source in protected:
        same_file = destination == source
        if not same_file and destination.exists() and source.exists():
            try:
                same_file = destination.samefile(source)
            except OSError:
                same_file = False
        if same_file:
            raise ValueError("Evaluation report output must not overwrite checkpoint, test data, or input manifests.")
    return destination


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint", required=True)
    parser.add_argument("--manifest", required=True, help="Dataset provenance manifest")
    parser.add_argument("--splits-manifest", required=True, help="Train/validation/test split manifest")
    parser.add_argument("--test-dataset-id", required=True)
    parser.add_argument("--test", required=True)
    parser.add_argument("--device", choices=("auto", "cpu", "cuda"), default="auto")
    parser.add_argument("--output")
    args = parser.parse_args()
    checkpoint_path = Path(args.checkpoint).resolve()
    manifest_path = Path(args.manifest).resolve()
    test_path = Path(args.test).resolve()
    try:
        output_path = validate_report_output_path(args.output, [checkpoint_path, manifest_path, Path(args.splits_manifest).resolve(), test_path]) if args.output else None
        entries = load_manifest(manifest_path)
        by_id = {item["dataset_id"]: item for item in entries}
        entry = by_id.get(args.test_dataset_id)
        if entry is None:
            raise ValueError("Test dataset ID is absent from the provenance manifest.")
        split_manifest_path = Path(args.splits_manifest).resolve()
        readiness = validate_bundle(split_manifest_path, manifest_path)
        language_rows = [row for row in readiness["languages"] if row["language_id"] == entry["language_id"]]
        if len(language_rows) != 1:
            raise ValueError("Test dataset language must appear exactly once in the split manifest.")
        language_row = language_rows[0]
        if not language_row["evaluation_ready"]:
            raise ValueError("Dataset bundle is not evaluation-ready: check test approval, file hashes, text quality, and split leakage.")
        split_payload = json.loads(split_manifest_path.read_text(encoding="utf-8"))
        split_entry = next(row for row in split_payload if row["language_id"] == entry["language_id"])
        if split_entry.get("test_dataset_id") != args.test_dataset_id:
            raise ValueError("Requested test dataset ID is not the test split assigned to this language.")
        declared = (split_manifest_path.parent / split_entry["test_file"]).resolve()
        if declared != test_path:
            raise ValueError("Test dataset ID does not point to the supplied test split file.")
        audit = audit_manifest(manifest_path)
        item = next(row for row in audit["datasets"] if row["dataset_id"] == args.test_dataset_id)
        if not item["eligible_for_evaluation"]:
            raise ValueError("Test data must have approved model_evaluation scope and a matching SHA-256.")
        raw = test_path.read_bytes()
        text = raw.decode("utf-8")
        if not text.strip():
            raise ValueError("Test file is empty.")
        checkpoint_raw = checkpoint_path.read_bytes()
        checkpoint_sha256 = hashlib.sha256(checkpoint_raw).hexdigest()
        if not checkpoint_raw:
            raise ValueError("Checkpoint file is empty.")
        checkpoint = torch.load(checkpoint_path, map_location="cpu", weights_only=True)
        if not isinstance(checkpoint, dict) or not isinstance(checkpoint.get("config"), dict):
            raise ValueError("Invalid checkpoint structure.")
        required_checkpoint_fields = ("model_state", "vocab", "step", "tokenizer_type")
        missing_fields = [field for field in required_checkpoint_fields if field not in checkpoint]
        if missing_fields:
            raise ValueError("Checkpoint is missing required fields: " + ", ".join(missing_fields))
        if not isinstance(checkpoint["model_state"], dict):
            raise ValueError("Checkpoint model_state must be a state-dictionary.")
        if not isinstance(checkpoint["step"], int) or checkpoint["step"] < 0:
            raise ValueError("Checkpoint step must be a non-negative integer.")
        vocab = checkpoint.get("vocab")
        if not isinstance(vocab, list) or not vocab or vocab[0] != "<unk>":
            raise ValueError("Checkpoint vocabulary is missing or invalid.")
        kind = checkpoint.get("tokenizer_type", "word")
        if kind == "bpe":
            metadata = checkpoint.get("tokenizer_data")
            if not isinstance(metadata, dict):
                raise ValueError("Checkpoint BPE metadata is missing.")
            tokenizer = BPETokenizer(metadata["merges"], metadata["vocab"])
            if tokenizer.vocab != vocab:
                raise ValueError("BPE vocabulary mismatch.")
            ids = tokenizer.encode(text)
        elif kind == "word":
            ids = encode(text, {token: index for index, token in enumerate(vocab)})
        else:
            raise ValueError("Unsupported tokenizer type.")
        config = checkpoint["config"]
        required_config = {"vocab_size", "max_seq_len", "n_embd", "n_head", "n_layer", "dropout"}
        if set(config) != required_config:
            raise ValueError("Checkpoint model config has missing or unexpected fields.")
        if config["vocab_size"] != len(vocab):
            raise ValueError("Checkpoint config vocabulary size does not match tokenizer vocabulary.")
        integer_fields = ("vocab_size", "max_seq_len", "n_embd", "n_head", "n_layer")
        if any(type(config[field]) is not int or config[field] < 1 for field in integer_fields):
            raise ValueError("Checkpoint model dimensions must be positive integers.")
        if config["max_seq_len"] < 2 or config["vocab_size"] < 2:
            raise ValueError("Checkpoint context window or vocabulary size is too small.")
        if config["n_embd"] % config["n_head"] != 0:
            raise ValueError("Checkpoint embedding size must be divisible by attention heads.")
        if not isinstance(config["dropout"], (int, float)) or not 0 <= config["dropout"] < 1:
            raise ValueError("Checkpoint dropout must be in [0, 1).")
        seq_len = config["max_seq_len"]
        if len(ids) < seq_len + 1:
            raise ValueError("Test file must contain at least max_seq_len + 1 encoded tokens.")
        if args.device == "cuda" and not torch.cuda.is_available():
            raise ValueError("CUDA was requested but is unavailable.")
        device = torch.device("cuda" if args.device == "cuda" or (args.device == "auto" and torch.cuda.is_available()) else "cpu")
        model = SarathiTinyGPT(**config).to(device)
        model.load_state_dict(checkpoint["model_state"])
        model.eval()
        loss_sum = 0.0
        scored_tokens = 0
        windows = 0
        with torch.inference_mode():
            for start in range(0, len(ids) - seq_len, seq_len):
                chunk = torch.tensor(ids[start:start + seq_len + 1], dtype=torch.long, device=device)
                x, y = chunk[:-1].unsqueeze(0), chunk[1:].unsqueeze(0)
                logits = model(x)
                loss = F.cross_entropy(logits.reshape(-1, logits.size(-1)), y.reshape(-1), reduction="sum")
                loss_sum += float(loss.item())
                scored_tokens += y.numel()
                windows += 1
        mean_loss = loss_sum / scored_tokens
        unknown = sum(token_id == 0 for token_id in ids)
        result = {
            "dataset_id": args.test_dataset_id,
            "language_id": entry["language_id"],
            "language_name": entry["language_name"],
            "test_file": test_path.name,
            "test_sha256": hashlib.sha256(raw).hexdigest(),
            "checkpoint": checkpoint_path.name,
            "checkpoint_sha256": checkpoint_sha256,
            "training_step": checkpoint.get("step"),
            "provenance_manifest_sha256": hashlib.sha256(manifest_path.read_bytes()).hexdigest(),
            "splits_manifest_sha256": hashlib.sha256(split_manifest_path.read_bytes()).hexdigest(),
            "tokenizer": kind,
            "encoded_tokens": len(ids),
            "scored_next_tokens": scored_tokens,
            "unknown_token_count": unknown,
            "unknown_token_rate": unknown / len(ids),
            "evaluation_windows": windows,
            "mean_next_token_loss": mean_loss,
            "perplexity": math.exp(min(mean_loss, 80.0)),
            "device": str(device),
            "optimizer_updates": 0,
            "test_data_used_for_training": False
        }
        output = {
            "schema_version": 1,
            "report_type": "sarathi_untouched_test_evaluation",
            "result": result,
            "limitations": [
                "Loss and perplexity depend on tokenizer and corpus.",
                "These metrics do not establish factuality, reasoning, instruction following, or safety.",
                "Keep the test set untouched until final evaluation.",
                "Load only checkpoints created by you or another trusted source."
            ]
        }
    except (ValueError, OSError, UnicodeError, KeyError, RuntimeError) as exc:
        parser.error(str(exc))
    rendered = json.dumps(output, ensure_ascii=False, indent=2)
    print(rendered)
    if output_path:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(rendered + "\n", encoding="utf-8")

if __name__ == "__main__":
    main()
