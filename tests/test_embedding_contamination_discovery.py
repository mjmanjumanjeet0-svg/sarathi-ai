"""Tests for externally supplied embedding contamination screening."""
from __future__ import annotations

import importlib.util
import unittest
from pathlib import Path

MODULE = Path(__file__).resolve().parents[1] / "docs" / "sarathi-from-scratch" / "discover_embedding_contamination_candidates.py"
SPEC = importlib.util.spec_from_file_location("sarathi_embedding_discovery", MODULE)
assert SPEC and SPEC.loader
DISCOVERY = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(DISCOVERY)


def fixtures():
    inventory = {
        "schema_version": 1,
        "record_type": "sarathi_test_contamination_candidate_inventory",
        "status": "complete",
        "test_set_revision": "test-rev",
        "source_set_revision": "source-rev",
        "discovery_method": "lexical scan",
        "discovery_run_reference": "private-run-log",
        "inventory_completeness": "partial_methods_only",
        "candidate_pairs": [],
        "discovery_scope": {},
        "limitations": [],
    }
    embeddings = {
        "schema_version": 1,
        "test_set_revision": "test-rev",
        "source_set_revision": "source-rev",
        "embedding_model": {
            "name": "example-multilingual-encoder",
            "version": "1.0",
            "provenance_reference": "private-model-card-review",
        },
        "embedding_dimension": 3,
        "records": [
            {"dataset_id": "hi-test", "split": "test", "language_id": "hi", "line": 2,
             "vector": [1.0, 0.0, 0.0]},
            {"dataset_id": "en-train", "split": "train", "language_id": "en", "line": 5,
             "vector": [0.99, 0.01, 0.0]},
            {"dataset_id": "hi-validation", "split": "validation", "language_id": "hi", "line": 3,
             "vector": [0.0, 1.0, 0.0]},
        ],
    }
    return inventory, embeddings


class EmbeddingCandidateTests(unittest.TestCase):
    def test_adds_cross_language_translation_candidate_only_as_review_suggestion(self):
        inventory, embeddings = fixtures()
        report = DISCOVERY.augment(inventory, embeddings, 0.9)
        added = report["candidate_pairs"]
        self.assertEqual(len(added), 1)
        self.assertEqual(added[0]["review_type"], "translation")
        self.assertEqual(added[0]["match_method"], "external_embedding_cosine")
        self.assertEqual(report["inventory_completeness"], "partial_methods_only")
        self.assertFalse(report["discovery_scope"]["external_embedding_screen"]["vectors_independently_verified"])

    def test_rejects_stale_test_revision(self):
        inventory, embeddings = fixtures()
        embeddings["test_set_revision"] = "stale"
        with self.assertRaisesRegex(ValueError, "test_set_revision"):
            DISCOVERY.augment(inventory, embeddings)

    def test_rejects_dimension_mismatch_and_nonfinite_vectors(self):
        inventory, embeddings = fixtures()
        embeddings["records"][0]["vector"] = [1.0, 0.0]
        with self.assertRaisesRegex(ValueError, "dimension"):
            DISCOVERY.augment(inventory, embeddings)
        inventory, embeddings = fixtures()
        embeddings["records"][0]["vector"] = [float("nan"), 0.0, 0.0]
        with self.assertRaisesRegex(ValueError, "non-finite"):
            DISCOVERY.augment(inventory, embeddings)

    def test_rejects_numeric_overflow_in_cosine_calculation(self):
        inventory, embeddings = fixtures()
        embeddings["records"][0]["vector"] = [1e308, 1e308, 0.0]
        with self.assertRaisesRegex(ValueError, "numeric range"):
            DISCOVERY.augment(inventory, embeddings, 0.9)

    def test_rejects_duplicate_records_and_zero_vectors(self):
        inventory, embeddings = fixtures()
        embeddings["records"].append(dict(embeddings["records"][0]))
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            DISCOVERY.augment(inventory, embeddings)
        inventory, embeddings = fixtures()
        embeddings["records"][0]["vector"] = [0.0, 0.0, 0.0]
        with self.assertRaisesRegex(ValueError, "zero"):
            DISCOVERY.augment(inventory, embeddings)

    def test_comparison_limit_fails_closed(self):
        inventory, embeddings = fixtures()
        with self.assertRaisesRegex(ValueError, "exceeding the limit"):
            DISCOVERY.augment(inventory, embeddings, 0.9, max_comparisons=1)

    def test_same_language_candidate_is_marked_semantic(self):
        inventory, embeddings = fixtures()
        embeddings["records"][1]["language_id"] = "hi"
        report = DISCOVERY.augment(inventory, embeddings, 0.9)
        self.assertEqual(len(report["candidate_pairs"]), 1)
        self.assertEqual(report["candidate_pairs"][0]["review_type"], "semantic")

    def test_existing_lexical_pair_is_not_duplicated(self):
        inventory, embeddings = fixtures()
        inventory["candidate_pairs"].append({
            "review_id": "lex-existing",
            "test_case_ref": "hi-test:line:2",
            "candidate_source_ref": "en-train:line:5",
        })
        report = DISCOVERY.augment(inventory, embeddings, 0.9)
        self.assertEqual(len(report["candidate_pairs"]), 1)
        self.assertEqual(report["candidate_pairs"][0]["review_id"], "lex-existing")

    def test_rejects_unsupported_embedding_schema(self):
        inventory, embeddings = fixtures()
        embeddings["schema_version"] = 99
        with self.assertRaisesRegex(ValueError, "schema_version"):
            DISCOVERY.augment(inventory, embeddings)

    def test_threshold_and_model_provenance_are_required(self):
        inventory, embeddings = fixtures()
        with self.assertRaisesRegex(ValueError, "threshold"):
            DISCOVERY.augment(inventory, embeddings, 0.2)
        inventory, embeddings = fixtures()
        embeddings["embedding_model"]["provenance_reference"] = ""
        with self.assertRaisesRegex(ValueError, "provenance_reference"):
            DISCOVERY.augment(inventory, embeddings)


if __name__ == "__main__":
    unittest.main(verbosity=2)
