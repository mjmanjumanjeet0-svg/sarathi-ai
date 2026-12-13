"""Tests for deterministic lexical contamination candidate discovery."""
from __future__ import annotations

import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODULE = ROOT / "docs" / "sarathi-from-scratch" / "discover_contamination_candidates.py"
SPEC = importlib.util.spec_from_file_location("sarathi_candidate_discovery", MODULE)
assert SPEC and SPEC.loader
DISCOVERY = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(DISCOVERY)


class CandidateDiscoveryTests(unittest.TestCase):
    def _run(self, hi_test, hi_train, en_train=""):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "hi-test.txt").write_text(hi_test, encoding="utf-8")
            (root / "hi-train.txt").write_text(hi_train, encoding="utf-8")
            (root / "hi-val.txt").write_text("अलग validation उदाहरण\n", encoding="utf-8")
            (root / "en-test.txt").write_text("different test text\n", encoding="utf-8")
            (root / "en-train.txt").write_text(en_train or "different source text\n", encoding="utf-8")
            (root / "en-val.txt").write_text("another validation text\n", encoding="utf-8")
            manifest = [
                {"language_id": "hi", "language_name": "Hindi", "train_file": "hi-train.txt",
                 "validation_file": "hi-val.txt", "test_file": "hi-test.txt"},
                {"language_id": "en", "language_name": "English", "train_file": "en-train.txt",
                 "validation_file": "en-val.txt", "test_file": "en-test.txt"},
            ]
            path = root / "manifest.json"
            path.write_text(json.dumps(manifest), encoding="utf-8")
            return DISCOVERY.discover(path)

    def test_exact_and_normalized_matches_are_reported_without_text(self):
        report = self._run("यह एक उदाहरण है\nसमान   पाठ\n",
                           "यह एक उदाहरण है\nसमान पाठ\n")
        methods = {item["match_method"] for item in report["candidate_pairs"]}
        self.assertEqual(methods, {"exact", "normalized"})
        self.assertNotIn("यह एक उदाहरण है", json.dumps(report, ensure_ascii=False))

    def test_same_language_lexical_near_duplicate_is_candidate(self):
        report = self._run("भारत की राजधानी नई दिल्ली है\n",
                           "भारत की राजधानी नई दिल्ली है भारत\n")
        self.assertIn("lexical_near_duplicate", {x["match_method"] for x in report["candidate_pairs"]})

    def test_cross_language_translation_is_explicitly_not_claimed(self):
        report = self._run("भारत की राजधानी नई दिल्ली है\n",
                           "एक अलग वाक्य है\n",
                           "The capital of India is New Delhi\n")
        self.assertEqual(report["discovery_scope"]["cross_language_translation_discovery"], "not_implemented")
        self.assertNotIn("translation", {x["review_type"] for x in report["candidate_pairs"]})

    def test_manifest_path_escape_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            manifest = root / "manifest.json"
            manifest.write_text(json.dumps([{
                "language_id": "hi", "language_name": "Hindi", "train_file": "../outside",
                "validation_file": "v.txt", "test_file": "t.txt"
            }]), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "escapes"):
                DISCOVERY.discover(manifest)

    def test_test_and_source_revisions_are_distinct_content_hashes(self):
        report = self._run("held out example\n", "training source example\n")
        self.assertRegex(report["test_set_revision"], r"^[0-9a-f]{64}$")
        self.assertRegex(report["source_set_revision"], r"^[0-9a-f]{64}$")
        self.assertNotEqual(report["test_set_revision"], report["source_set_revision"])

    def test_inventory_marks_lexical_scope_as_partial(self):
        report = self._run("held out example\\n", "training source example\\n")
        self.assertEqual(report["status"], "complete")
        self.assertEqual(report["inventory_completeness"], "partial_methods_only")
        self.assertIn("not_semantic_or_cross_language_exhaustive", report["discovery_scope"]["completeness_scope"])

    def test_invalid_utf8_dataset_bytes_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "UTF-8"):
            DISCOVERY._decode_lines(b"\xff", Path("invalid.txt"))

    def test_revision_hashes_change_only_with_their_split_contents(self):
        baseline = self._run("held out alpha\n", "training source alpha\n")
        changed_test = self._run("held out beta\n", "training source alpha\n")
        changed_source = self._run("held out alpha\n", "training source beta\n")
        self.assertNotEqual(baseline["test_set_revision"], changed_test["test_set_revision"])
        self.assertEqual(baseline["source_set_revision"], changed_test["source_set_revision"])
        self.assertEqual(baseline["test_set_revision"], changed_source["test_set_revision"])
        self.assertNotEqual(baseline["source_set_revision"], changed_source["source_set_revision"])

    def test_threshold_out_of_range_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "manifest.json"
            with self.assertRaisesRegex(ValueError, "threshold"):
                DISCOVERY.discover(path, 1.2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
