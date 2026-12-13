"""Static contract tests for the final test evaluator; no PyTorch import required."""
from __future__ import annotations
import ast
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
EVALUATOR = ROOT / "docs" / "sarathi-from-scratch" / "evaluate_test.py"
class EvaluationEngineContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = EVALUATOR.read_text(encoding="utf-8")
        cls.tree = ast.parse(cls.source)
    def test_evaluator_requires_split_and_provenance_manifests(self):
        self.assertIn('parser.add_argument("--manifest", required=True', self.source)
        self.assertIn('parser.add_argument("--splits-manifest", required=True', self.source)
        self.assertIn('parser.add_argument("--test-dataset-id", required=True', self.source)
    def test_integrated_bundle_gate_runs_before_checkpoint_load(self):
        self.assertIn("readiness = validate_bundle(split_manifest_path, manifest_path)", self.source)
        self.assertIn('if not language_row["evaluation_ready"]:', self.source)
        self.assertLess(self.source.index("readiness = validate_bundle"), self.source.index("torch.load("))
    def test_test_dataset_id_must_match_language_test_split_and_exact_file(self):
        self.assertIn('split_entry.get("test_dataset_id") != args.test_dataset_id', self.source)
        self.assertIn('split_entry["test_file"]', self.source)
        self.assertIn("declared != test_path", self.source)
    def test_report_records_checkpoint_and_manifest_sha256(self):
        self.assertIn("checkpoint_sha256", self.source)
        self.assertIn("provenance_manifest_sha256", self.source)
        self.assertIn("splits_manifest_sha256", self.source)
        self.assertIn("checkpoint_raw = checkpoint_path.read_bytes()", self.source)
        self.assertIn("missing_fields", self.source)
    def test_checkpoint_architecture_and_vocabulary_are_cross_checked(self):
        self.assertIn("required_config = {", self.source)
        self.assertIn('config["vocab_size"] != len(vocab)', self.source)
        self.assertIn("embedding size must be divisible by attention heads", self.source)
        self.assertIn("model.load_state_dict(checkpoint[\"model_state\"])", self.source)
    def test_report_output_cannot_overwrite_checkpoint_test_or_manifests(self):
        self.assertIn("def validate_report_output_path(", self.source)
        self.assertIn("Evaluation report output must not overwrite", self.source)
        self.assertIn("validate_report_output_path(args.output", self.source)
        self.assertIn("output_path.parent.mkdir", self.source)
        self.assertIn("output_path.write_text", self.source)


    def test_checkpoint_deserialization_uses_safe_weights_only_mode(self):
        self.assertIn('torch.load(checkpoint_path, map_location="cpu", weights_only=True)', self.source)
        self.assertNotIn("weights_only=False", self.source)

    def test_report_output_guard_rejects_hardlink_aliases(self):
        self.assertIn("destination.samefile(source)", self.source)
        self.assertIn("for source in protected:", self.source)
\n    def test_metrics_are_inference_only(self):
        self.assertIn('"optimizer_updates": 0', self.source)
        self.assertIn('"test_data_used_for_training": False', self.source)
if __name__ == "__main__":
    unittest.main(verbosity=2)
