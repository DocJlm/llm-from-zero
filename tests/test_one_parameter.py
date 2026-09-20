"""Check the teaching derivation and cross-language numerical agreement."""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "labs/01-one-parameter/train.py"
SPEC = importlib.util.spec_from_file_location("one_parameter_train", SCRIPT)
model = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = model
SPEC.loader.exec_module(model)


class OneParameterTest(unittest.TestCase):
    def test_gradient_against_finite_difference(self):
        data = ((-1, 4), (0.5, -2), (3, 1))
        h = 1e-5
        for weight in (-3, 0, 1.7, 9):
            difference = (model.inspect(weight + h, data).loss - model.inspect(weight - h, data).loss) / (2 * h)
            self.assertAlmostEqual(difference, model.inspect(weight, data).gradient, places=7)

    def test_convergence_and_instability(self):
        state = model.inspect(0)
        self.assertEqual(state.loss, 10)
        for weight, loss in ((1, 2.5), (1.5, 0.625), (1.75, 0.15625), (1.875, 0.0390625)):
            state = model.step(state.weight, 0.1)
            self.assertEqual((state.weight, state.loss), (weight, loss))
        self.assertEqual(model.predict(state.weight, 3), 5.625)
        self.assertEqual(model.step(0, 0.2).weight, 2)
        self.assertEqual(model.step(0, 0.4).loss, 10)
        self.assertGreater(model.step(0, 0.5).loss, 10)

    def test_cli_matches_browser_math(self):
        result = subprocess.run([sys.executable, str(SCRIPT), "--json"], cwd=ROOT, check=True, capture_output=True, text=True)
        record = json.loads(result.stdout)
        js = "import {inspectWeight,trainStep,predict} from './docs/.vitepress/theme/utils/one-parameter.mjs';let s=inspectWeight(0);let history=[s];for(let i=0;i<4;i++){s=trainStep(s.weight,.1).after;history.push(s)};console.log(JSON.stringify({history,prediction:predict(s.weight,3)}));"
        browser_math = json.loads(subprocess.run(["node", "--input-type=module", "-e", js], cwd=ROOT, check=True, capture_output=True, text=True).stdout)
        for python_row, js_row in zip(record["history"], browser_math["history"], strict=True):
            for key in ("weight", "loss", "gradient"):
                self.assertEqual(python_row[key], js_row[key])
        self.assertEqual(record["inference"]["prediction"], browser_math["prediction"])

    def test_invalid_inputs_are_not_silent_nan(self):
        for weight in (float("nan"), float("inf"), True, "0"):
            with self.assertRaises(ValueError):
                model.inspect(weight)
        for rate in (0, -1, float("inf")):
            with self.assertRaises(ValueError):
                model.step(0, rate)
        with self.assertRaises(ValueError):
            model.inspect(0, ())
        result = subprocess.run([sys.executable, str(SCRIPT), "--rate", "nan"], capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("finite", result.stderr)


if __name__ == "__main__":
    unittest.main()
