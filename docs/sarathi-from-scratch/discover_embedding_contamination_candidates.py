"""Augment a lexical inventory with candidates from precomputed embeddings.

Embeddings must be generated externally by a documented, permitted model. This
script does not fetch a model, create embeddings, or establish their quality.
Every result is a review candidate, never an automatic contamination decision.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
from typing import Any


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def _load(path: Path, label: str) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_unique_object)
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"Cannot read {label}: {exc}") from exc
    if not isinstance(value, dict):
        raise ValueError(f"{label} must be a JSON object.")
    return value


def _cosine(left: list[float], right: list[float]) -> float:
    dot = sum(a * b for a, b in zip(left, right))
    left_norm = math.sqrt(sum(a * a for a in left))
    right_norm = math.sqrt(sum(b * b for b in right))
    if left_norm == 0.0 or right_norm == 0.0:
        raise ValueError("Embedding vectors must not be zero vectors.")
    denominator = left_norm * right_norm
    if not math.isfinite(denominator) or denominator == 0.0 or not math.isfinite(dot):
        raise ValueError("Embedding vector magnitude is outside the supported numeric range.")
    score = dot / denominator
    if not math.isfinite(score):
        raise ValueError("Embedding cosine score is not finite.")
    return max(-1.0, min(1.0, score))


def augment(inventory: dict[str, Any], embedding_data: dict[str, Any], threshold: float = 0.82,
            max_comparisons: int = 2_000_000) -> dict[str, Any]:
    if not 0.5 <= threshold <= 1.0:
        raise ValueError("threshold must be between 0.5 and 1.0")
    if not isinstance(max_comparisons, int) or isinstance(max_comparisons, bool) or max_comparisons < 1:
        raise ValueError("max_comparisons must be a positive integer")
    if inventory.get("schema_version") != 1 or inventory.get("record_type") != "sarathi_test_contamination_candidate_inventory":
        raise ValueError("Unsupported lexical candidate inventory.")
    if embedding_data.get("schema_version") != 1:
        raise ValueError("Unsupported embedding data schema_version.")
    if inventory.get("status") != "complete":
        raise ValueError("Lexical inventory status must be complete.")
    for field in ("test_set_revision", "source_set_revision"):
        if not isinstance(inventory.get(field), str) or not inventory[field]:
            raise ValueError(f"Lexical inventory requires {field}.")
        if embedding_data.get(field) != inventory[field]:
            raise ValueError(f"Embedding data {field} does not match the lexical inventory.")

    model = embedding_data.get("embedding_model")
    if not isinstance(model, dict) or any(not isinstance(model.get(k), str) or not model[k].strip()
                                          for k in ("name", "version", "provenance_reference")):
        raise ValueError("embedding_model requires name, version, and provenance_reference.")
    dimension = embedding_data.get("embedding_dimension")
    if not isinstance(dimension, int) or isinstance(dimension, bool) or dimension < 1:
        raise ValueError("embedding_dimension must be a positive integer.")
    records = embedding_data.get("records")
    if not isinstance(records, list) or not records:
        raise ValueError("Embedding data requires a non-empty records array.")

    tests: list[dict[str, Any]] = []
    sources: list[dict[str, Any]] = []
    seen: set[tuple[str, str, int]] = set()
    for index, record in enumerate(records):
        if not isinstance(record, dict):
            raise ValueError(f"Embedding record {index} must be an object.")
        dataset_id, split, language, line, vector = (
            record.get("dataset_id"), record.get("split"), record.get("language_id"),
            record.get("line"), record.get("vector"))
        if not isinstance(dataset_id, str) or not dataset_id.strip() or not isinstance(language, str) or not language.strip():
            raise ValueError(f"Embedding record {index} requires dataset_id and language_id.")
        if split not in {"train", "validation", "test"}:
            raise ValueError(f"Embedding record {index} has invalid split.")
        if not isinstance(line, int) or isinstance(line, bool) or line < 1:
            raise ValueError(f"Embedding record {index} line must be a positive integer.")
        key = (dataset_id, split, line)
        if key in seen:
            raise ValueError(f"Duplicate embedding record: {key}")
        seen.add(key)
        if not isinstance(vector, list) or len(vector) != dimension:
            raise ValueError(f"Embedding record {index} vector dimension mismatch.")
        if any(not isinstance(v, (int, float)) or isinstance(v, bool) or not math.isfinite(v) for v in vector):
            raise ValueError(f"Embedding record {index} contains a non-finite or non-numeric value.")
        row = {"dataset_id": dataset_id, "split": split, "language_id": language,
               "line": line, "ref": f"{dataset_id}:line:{line}", "vector": [float(v) for v in vector]}
        if split == "test":
            tests.append(row)
        else:
            sources.append(row)
    if not tests or not sources:
        raise ValueError("Embedding data must include test rows and train/validation rows.")

    raw_pairs = inventory.get("candidate_pairs", [])
    if not isinstance(raw_pairs, list) or any(not isinstance(p, dict) for p in raw_pairs):
        raise ValueError("lexical inventory candidate_pairs must be an array of objects.")
    pairs = list(raw_pairs)
    existing = {(p.get("test_case_ref"), p.get("candidate_source_ref")) for p in pairs}
    comparison_count = len(tests) * len(sources)
    if comparison_count > max_comparisons:
        raise ValueError(
            f"Embedding screen requires {comparison_count} comparisons, exceeding the limit {max_comparisons}. "
            "Use a documented batching/indexing workflow or explicitly raise the limit."
        )
    added = []
    for test in tests:
        for source in sources:
            score = _cosine(test["vector"], source["vector"])
            if score < threshold:
                continue
            pair_key = (test["ref"], source["ref"])
            if pair_key in existing:
                continue
            review_type = "translation" if test["language_id"] != source["language_id"] else "semantic"
            identity = "|".join((test["ref"], test["language_id"], source["ref"],
                                 source["language_id"], source["split"], review_type,
                                 model["name"], model["version"]))
            review_id = "emb-" + hashlib.sha256(identity.encode("utf-8")).hexdigest()[:20]
            added.append({
                "review_id": review_id,
                "test_case_ref": test["ref"],
                "test_language_id": test["language_id"],
                "candidate_source_ref": source["ref"],
                "source_language_id": source["language_id"],
                "source_split": source["split"],
                "review_type": review_type,
                "match_method": "external_embedding_cosine",
                "embedding_model": f"{model['name']}@{model['version']}",
                "similarity_score": round(score, 6),
            })
            existing.add(pair_key)

    result = dict(inventory)
    result["candidate_pairs"] = sorted(pairs + added, key=lambda item: item["review_id"])
    result["inventory_completeness"] = "partial_methods_only"
    result["discovery_method"] = (
        str(inventory.get("discovery_method", "")) +
        f"; external precomputed embedding cosine screen, threshold={threshold}, "
        f"model={model['name']}@{model['version']}")
    scope = dict(inventory.get("discovery_scope", {}))
    scope["external_embedding_screen"] = {
        "status": "completed",
        "model_name": model["name"],
        "model_version": model["version"],
        "provenance_reference": model["provenance_reference"],
        "embedding_dimension": dimension,
        "threshold": threshold,
        "max_comparisons": max_comparisons,
        "comparisons_performed": comparison_count,
        "candidate_count_added": len(added),
        "vectors_independently_verified": False,
        "model_quality_independently_verified": False,
    }
    scope["completeness_scope"] = "lexical_and_supplied_embedding_methods_only; not_exhaustive"
    result["discovery_scope"] = scope
    result["limitations"] = list(inventory.get("limitations", [])) + [
        "Embedding candidates depend on externally generated vectors and their documented model/provenance.",
        "This tool does not verify embedding model quality, vector-to-text correspondence, or candidate completeness.",
        "Cosine similarity is a screening score, not proof of translation or semantic equivalence.",
        "All added candidates require the existing independent human-review process.",
    ]
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lexical-inventory", required=True)
    parser.add_argument("--embeddings", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--cosine-threshold", type=float, default=0.82)
    parser.add_argument("--max-comparisons", type=int, default=2_000_000,
                        help="maximum test-to-source cosine comparisons (default: 2000000)")
    args = parser.parse_args()
    inventory = _load(Path(args.lexical_inventory), "lexical inventory")
    embedding_data = _load(Path(args.embeddings), "embedding data")
    report = augment(inventory, embedding_data, args.cosine_threshold, args.max_comparisons)
    Path(args.output).write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"candidate_count": len(report["candidate_pairs"]),
                      "inventory_completeness": report["inventory_completeness"],
                      "embedding_screen": report["discovery_scope"]["external_embedding_screen"]},
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
