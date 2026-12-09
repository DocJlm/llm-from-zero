"""Small exact checks for the public parameter-accounting exercise."""
import json
from tempfile import TemporaryDirectory
from storage import inspect_header, worked_examples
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
        a, b = worked_examples().values()
        self.assertEqual(a, dict(elements=95_592_502, payload=166_019_180, header=10_672, scalars=6))
        self.assertEqual(b, dict(elements=70_426_624, payload=281_706_496, header=8_680, scalars=0))
        self.assertEqual(a["elements"] - 6 * (2048**2 + 8 + 1), result["total_parameters"])
        self.assertEqual(a["payload"] + a["header"], 166_029_852)
        self.assertEqual(b["payload"] + b["header"], 281_715_176)

    def test_scalar_is_one_value_but_a_zero_length_axis_is_empty(self):
        fields = {"scalar": {"dtype":"F16", "shape":[], "data_offsets":[0, 2]},
                  "empty": {"dtype":"F32", "shape":[0], "data_offsets":[2, 2]},
                  "mask": {"dtype":"U8", "shape":[2, 2], "data_offsets":[2, 6]}}
        with TemporaryDirectory() as d:
            path = Path(d) / "example.safetensors"
            header = json.dumps(fields).encode()
            prefix = len(header).to_bytes(8, "little") + header
            path.write_bytes(prefix + bytes(6))
            self.assertEqual(inspect_header(path),
                             dict(elements=5, payload=6, header=len(prefix), scalars=1))
            path.write_bytes(prefix + bytes(5))
            with self.assertRaises(ValueError):
                inspect_header(path)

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
