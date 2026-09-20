"""Small exact checks for the public parameter-accounting exercise."""
import json
import subprocess
import sys
import unittest
from pathlib import Path

from count_model import Architecture, count_parameters, describe


class ParameterBudgetTests(unittest.TestCase):
    def test_small_architecture_by_explicit_matrix_shapes(self):
        # V=3, d=2, one block, MLP width=4. Independently list each tensor.
        shapes = [(3, 2), (6, 2), (6,), (2, 2), (2,),
                  (4, 2), (4,), (2, 4), (2,),
                  (2,), (2,), (2,), (2,), (2,), (2,), (3, 2)]
        expected = 0
        for shape in shapes:
            elements = 1
            for dimension in shape:
                elements *= dimension
            expected += elements
        actual = sum(count_parameters(Architecture(3, 2, 1, 1, 4)).values())
        self.assertEqual(expected, 70)
        self.assertEqual(actual, expected)

    def test_published_70m_counts_and_storage_are_different(self):
        result = describe(Architecture())
        self.assertEqual(result["total_parameters"], 70_426_624)
        self.assertEqual(result["non_embedding_parameters"], 18_915_328)
        self.assertEqual(result["parameter_bytes"]["fp16_or_bf16"], 140_853_248)
        # Metadata from the pinned historical safetensors header, not a load.
        stored_elements = 95_592_496
        historical_masks = 6 * 2048 * 2048
        historical_rotary_frequencies = 6 * 8
        self.assertEqual(stored_elements - historical_masks - historical_rotary_frequencies,
                         result["total_parameters"])

    def test_sharing_removes_one_matrix_and_only_one_matrix(self):
        untied = describe(Architecture())
        tied = describe(Architecture(tied_embeddings=True))
        self.assertEqual(untied["total_parameters"] - tied["total_parameters"], 50_304 * 512)
        self.assertEqual(untied["non_embedding_parameters"], tied["non_embedding_parameters"])

    def test_invalid_shapes_and_cli(self):
        for kwargs in ({"width": 513}, {"layers": 0}, {"heads": True}, {"feedforward": 2.5}):
            with self.assertRaises(ValueError):
                Architecture(**kwargs)
        script = Path(__file__).with_name("count_model.py")
        run = subprocess.run([sys.executable, str(script), "--json"], capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(json.loads(run.stdout)["total_parameters"], 70_426_624)
        bad = subprocess.run([sys.executable, str(script), "--heads", "7"], capture_output=True)
        self.assertEqual(bad.returncode, 2)


if __name__ == "__main__":
    unittest.main()
