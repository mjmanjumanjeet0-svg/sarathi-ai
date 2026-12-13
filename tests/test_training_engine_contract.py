"""Static contract tests for the optional PyTorch training engine.

These tests do not import PyTorch; the actual training run requires a local
PyTorch installation and user-supplied, permissioned train/validation corpora.
"""
from __future__ import annotations

import ast
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TRAIN_PATH = ROOT / "docs" / "sarathi-from-scratch" / "train.py"


class TrainingEngineContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = TRAIN_PATH.read_text(encoding="utf-8")
        cls.tree = ast.parse(cls.source)

    def test_training_engine_compiles_and_has_required_stages(self):
        names = {
            node.name for node in self.tree.body
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        }
        self.assertTrue({
            "verify_training_inputs", "verify_train_validation_separation", "validate_checkpoint_output_path", "set_seed", "read_text", "make_tokenizer", "encode_text",
            "make_batch", "estimate_loss", "atomic_save", "build_parser",
            "validate_args", "main",
        }.issubset(names))

    def test_training_and_validation_are_loaded_as_separate_files(self):
        self.assertIn('parser.add_argument("--train", required=True', self.source)
        self.assertIn('parser.add_argument("--validation", required=True', self.source)
        self.assertIn("train_path.resolve() == validation_path.resolve()", self.source)
        self.assertIn('("train", train_data), ("validation", validation_data)', self.source)

    def test_vocab_is_fitted_from_training_text_only(self):
        function = next(
            node for node in self.tree.body
            if isinstance(node, ast.FunctionDef) and node.name == "main"
        )
        calls = [
            node for node in ast.walk(function)
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
            and node.func.id == "make_tokenizer"
        ]
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0].args[0].id, "train_text")

    def test_checkpoint_supports_resume_and_benchmark_contract(self):
        for required in (
            '"config": config', '"vocab": vocab', '"model_state": model.state_dict()',
            '"tokenizer_type": args.tokenizer', '"tokenizer_data": tokenizer_metadata',
            '"optimizer_state": optimizer.state_dict()', '"step": step',
            '"torch_rng_state": torch.get_rng_state()',
        ):
            self.assertIn(required, self.source)
        self.assertIn('parser.add_argument("--resume"', self.source)
        self.assertIn("train_loaded_hash = read_text_with_hash(train_path)", self.source)
        self.assertIn("validation_loaded_hash = read_text_with_hash(validation_path)", self.source)
        self.assertIn("previous_hashes != data_hashes", self.source)
        self.assertIn("previous_hashes != data_hashes", self.source)
        self.assertIn('checkpoint.get("training", {}).get("resume_settings") != resume_settings', self.source)
        self.assertIn('"resume_settings": resume_settings', self.source)
        self.assertIn('"eval_interval": args.eval_interval', self.source)
        self.assertIn('"eval_batches": args.eval_batches', self.source)
        self.assertIn('"device": str(device)', self.source)
        self.assertIn('"runtime_environment": runtime_environment', self.source)
        self.assertIn('"torch_version": str(torch.__version__)', self.source)
        self.assertIn('"python_version": platform.python_version()', self.source)
        self.assertIn('--provenance-manifest", required=True', self.source)
        self.assertIn("Provenance gate blocked training", self.source)
        self.assertIn("verify_train_validation_separation(train_text, validation_text)", self.source)
        self.assertIn("unicodedata.normalize(\"NFC\", line)", self.source)
        self.assertIn('audited["eligible_for_training"]', self.source)


    def test_checkpoint_output_is_guarded_from_all_training_inputs(self):
        self.assertIn("validate_checkpoint_output_path(", self.source)
        self.assertIn("train_path, validation_path, provenance_path", self.source)
        self.assertIn("Path(args.contamination_review_register)", self.source)
        self.assertIn("Path(args.contamination_candidate_inventory)", self.source)
        self.assertIn("Checkpoint output must not overwrite", self.source)

    def test_training_hashes_the_exact_bytes_used_for_tokenization(self):
        self.assertIn("def read_text_with_hash(path: Path)", self.source)
        self.assertIn("raw = path.read_bytes()", self.source)
        self.assertIn('hashlib.sha256(raw).hexdigest()', self.source)
        self.assertIn('provenance_summary["expected_sha256"]', self.source)
        self.assertIn("Dataset file changed after provenance validation", self.source)
        self.assertIn('"train_sha256": train_loaded_hash', self.source)
        self.assertIn('"validation_sha256": validation_loaded_hash', self.source)

    def test_training_has_gradient_clipping_and_atomic_checkpoint_write(self):
        self.assertIn("torch.nn.utils.clip_grad_norm_", self.source)
        self.assertIn("os.replace(temporary, destination)", self.source)
        self.assertIn("estimate_loss(", self.source)


if __name__ == "__main__":
    unittest.main(verbosity=2)
