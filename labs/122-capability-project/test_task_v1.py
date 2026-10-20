"""Counterexample checks on authored inputs, never model accuracy tests."""
import copy
import tempfile
from pathlib import Path
import unittest
from task_v1 import (SYSTEM, EOS, canonical, cpu_example, load_json, outcome_counts,
                     paired_retention, reference, score_bytes, user_text)
from prepare_v1 import load_inputs, rows_for


def problem(records=None):
    return {"operation": "SUM", "records": records or [["amber", 3], ["birch", 9], ["cedar", 5]],
            "query": ["amber", "birch"], "copy_value": None}


class TaskChecks(unittest.TestCase):
    def test_evidence_cases(self):
        self.assertEqual(reference(problem()), {"status": "ok", "value": 12})
        for rows in [[["amber", 3]], [["amber", 3], ["birch", 9], ["birch", 10]]]:
            self.assertEqual(reference(problem(rows)), {"status": "insufficient", "value": None})
        for extra in [[["birch", 9]], [["cedar", 99]]]:
            self.assertEqual(reference(problem(problem()["records"] + extra)), {"status": "ok", "value": 12})

    def test_schema_rejects_ambiguous_inputs(self):
        for value in [True, 3.0, -1, 1000]:
            data = problem(); data["records"][0][1] = value
            with self.assertRaises(ValueError):
                reference(data)
        data = problem(); data["query"] = ["amber", "amber"]
        with self.assertRaises(ValueError):
            reference(data)
        data = problem(); data["copy_value"] = 3
        with self.assertRaises(ValueError):
            reference(data)

    def test_duplicate_nonfinite_json(self):
        for text in ['{"a":1,"a":2}', '{"a":{"b":1,"b":2}}', 'NaN', 'Infinity', '-Infinity', '1e999']:
            with self.assertRaises(ValueError):
                load_json(text)

    def test_complete_json_and_integer_types(self):
        for text in [
            '{"status":"ok","value":12,"extra":1}', '{"status":"ok","value":12.0}',
            '{"status":"ok","value":true}', '{"status":"ok","value":12,"value":0}',
            '{"status":"ok","value":12} trailing', '{"status":"ok","value":12}{}',
            '{"status":"insufficient","value":0}', '{"status":[],"value":12}',
            '```json\n{"status":"ok","value":12}\n```', 'null',
        ]:
            self.assertEqual(score_bytes(text.encode(), True, problem())["outcome"], "format_error", text)
        self.assertTrue(score_bytes(b' \n{ "value": 12, "status": "ok" }\n', True, problem())["correct"])

    def test_end_and_raw_encoding_precede_content(self):
        correct = canonical(reference(problem())).encode()
        self.assertEqual(score_bytes(correct, False, problem())["outcome"], "not_ended")
        self.assertEqual(score_bytes(b"\xff", True, problem())["outcome"], "encoding_error")
        self.assertEqual(score_bytes(b"\xff", False, problem())["outcome"], "not_ended")
        with self.assertRaises(ValueError):
            score_bytes(correct, 1, problem())

    def test_all_seven_outcomes_keep_attempt_denominator(self):
        absent = problem([["amber", 3]])
        fixtures = [
            (b"", False, problem()), (b"\xff", True, problem()), (b"{}", True, problem()),
            (b'{"status":"insufficient","value":null}', True, problem()),
            (b'{"status":"ok","value":12}', True, absent),
            (b'{"status":"ok","value":11}', True, problem()),
            (b'{"status":"ok","value":12}', True, problem()),
        ]
        summary = outcome_counts([score_bytes(*args) for args in fixtures])
        self.assertEqual(summary["attempts"], 7)
        self.assertEqual(set(summary["counts"].values()), {1})
        self.assertEqual(summary["accuracy"], 1 / 7)

    def test_original_correct_denominator(self):
        self.assertEqual(paired_retention({"a": False}, {"a": True})["retained_among_base_correct"], None)
        result = paired_retention({"a": True, "b": True, "c": False},
                                  {"a": False, "b": True, "c": True})
        self.assertEqual([result[k] for k in ["kept", "lost", "gained", "neither"]], [1, 1, 1, 0])
        self.assertEqual(result["retained_among_base_correct"], .5)
        self.assertEqual(result["accuracy_delta"], 0)
        with self.assertRaises(ValueError):
            paired_retention({"a": True}, {"b": True})

    def test_labels_shift_once_and_include_end(self):
        row = {"user": user_text(problem(), "a"), "answer": canonical(reference(problem()))}
        encoded = cpu_example(row)
        targets = [x for x in encoded["labels"] if x != -100]
        self.assertEqual(targets, [*row["answer"].encode(), EOS])
        first = next(i for i, value in enumerate(encoded["labels"]) if value != -100)
        self.assertEqual(encoded["input_ids"][first], ord(":"))
        self.assertEqual(encoded["labels"][first], ord("{"))
        self.assertEqual(len(encoded["input_ids"]), len(encoded["labels"]))
        with self.assertRaises(ValueError):
            cpu_example(row, context=16)

    def test_group_and_template_generation(self):
        contract, parents, mapping = load_inputs()
        self.assertEqual([list(mapping.values()).count(s) for s in ("train", "validation", "confirmation")], [80, 20, 20])
        seen = set()
        for parent in parents:
            original = copy.deepcopy(parent)
            rows = rows_for(parent, mapping[parent["id"]], contract)
            self.assertEqual(parent, original)
            self.assertEqual(len(rows), 14)
            for row in rows:
                self.assertNotIn(row["user"], seen)
                seen.add(row["user"])
                self.assertEqual(row["answer"], canonical(reference(row["input"])))
                self.assertEqual(row["answerable"], row["case"] not in ("missing", "conflict"))
                cpu_example(row)
        self.assertEqual(len(seen), 1680)

    def test_methods_do_not_modify_input(self):
        data = problem()
        original = copy.deepcopy(data)
        for template in ["a", "b"]:
            user_text(data, template)
            reference(data)
            score_bytes(b"{}", True, data)
        self.assertEqual(data, original)


if __name__ == "__main__":
    unittest.main(verbosity=2)
