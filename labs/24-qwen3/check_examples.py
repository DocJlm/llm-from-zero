import copy
from fractions import Fraction
from itertools import combinations
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import qwen3_evidence as lab


class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.configs={row["model"]:c for row,c in lab.load_configs()}

    def test_tiny_dense_count_by_individual_shapes(self):
        c=copy.deepcopy(self.configs["Qwen3-0.6B"])
        c.update(hidden_size=4,num_hidden_layers=2,vocab_size=10,num_attention_heads=4,
                 num_key_value_heads=2,head_dim=2,intermediate_size=6)
        # Q 8x4; K/V 4x4 each; O 4x8; MLP three 4x6 matrices.
        per_layer=8*4+4*4+4*4+4*8+3*4*6+2*4+2*2
        p=lab.parameter_ledger(c)
        self.assertEqual(p["per_layer"],per_layer)
        self.assertEqual(p["total"],10*4+2*per_layer+4)

    def test_tying_removes_exactly_one_table(self):
        c=copy.deepcopy(self.configs["Qwen3-0.6B"])
        first=lab.parameter_ledger(c)
        c["tie_word_embeddings"]=False
        self.assertEqual(lab.parameter_ledger(c)["total"]-first["total"],151936*1024)

    def test_all_eight_exact_counts_against_previous_meta_checked_results(self):
        expected=[596049920,1720574976,4022468096,8190735360,
                  14768307200,32762123264,30532122624,235093634560]
        self.assertEqual([lab.parameter_ledger(c)["total"] for c in self.configs.values()],expected)

    def test_explicit_head_dim_and_expert_width(self):
        small=lab.parameter_ledger(self.configs["Qwen3-0.6B"])
        self.assertEqual((small["q_width"],small["hidden"]),(2048,1024))
        moe=lab.parameter_ledger(self.configs["Qwen3-30B-A3B"])
        self.assertEqual(moe["ff_width"],768)
        self.assertNotEqual(moe["ff_width"],self.configs["Qwen3-30B-A3B"]["intermediate_size"])

    def test_moe_selected_count_keeps_nonexpert_parts(self):
        p=lab.parameter_ledger(self.configs["Qwen3-30B-A3B"])
        expected_difference=48*3*2048*768*(128-8)
        self.assertEqual(p["total"]-p["selected_path_with_full_tables"],expected_difference)
        self.assertNotEqual(p["selected_path_with_full_tables"],p["total"]*8//128)

    def test_kv_scales_with_length_batch_and_precision(self):
        c=self.configs["Qwen3-0.6B"]
        base=lab.memory_ledger(c)
        self.assertEqual(base["kv_gib"],3.5)
        for kwargs in [{"batch":2},{"length":65536},{"kv_bytes":4}]:
            changed=lab.memory_ledger(c,**kwargs)
            self.assertEqual(changed["kv_bytes"],base["kv_bytes"]*2)
            self.assertEqual(changed["bf16_weight_bytes"],base["bf16_weight_bytes"])

    def test_gqa_uses_kv_not_q_heads(self):
        c=self.configs["Qwen3-30B-A3B"]
        self.assertEqual(lab.memory_ledger(c)["kv_gib"],3)
        expanded=copy.deepcopy(c);expanded["num_key_value_heads"]=32
        self.assertEqual(lab.memory_ledger(expanded)["kv_gib"],24)

    def test_total_weights_not_selected_path(self):
        c=self.configs["Qwen3-235B-A22B"];p=lab.parameter_ledger(c)
        self.assertEqual(lab.memory_ledger(c)["bf16_weight_bytes"],2*p["total"])
        self.assertGreater(lab.memory_ledger(c)["bf16_weight_bytes"],2*p["selected_path_with_full_tables"])

    def test_configuration_scope_rejected(self):
        for key,value in [("attention_bias",True),("head_dim",0),("hidden_size",True),
                          ("tie_word_embeddings",1),("num_key_value_heads",3)]:
            c=copy.deepcopy(self.configs["Qwen3-0.6B"]);c[key]=value
            with self.assertRaises(ValueError): lab.parameter_ledger(c)
        c=copy.deepcopy(self.configs["Qwen3-30B-A3B"]);c["mlp_only_layers"]=[0]
        with self.assertRaises(ValueError):lab.parameter_ledger(c)
        c=copy.deepcopy(self.configs["Qwen3-30B-A3B"]);c["num_experts_per_tok"]=129
        with self.assertRaises(ValueError):lab.parameter_ledger(c)

    def test_memory_arguments_are_positive_integers(self):
        for key in ["batch","length","kv_bytes"]:
            for bad in [0,-1,1.5,True]:
                with self.assertRaises(ValueError):
                    lab.memory_ledger(self.configs["Qwen3-0.6B"],**{key:bad})

    def test_pass_estimator_matches_every_subset_for_small_n(self):
        for n in range(1,9):
            for correct in range(n+1):
                outcomes=[1]*correct+[0]*(n-correct)
                for k in range(1,n+1):
                    groups=list(combinations(outcomes,k))
                    actual=Fraction(sum(any(group) for group in groups),len(groups))
                    self.assertEqual(lab.candidate_score(outcomes,k)[1],actual)

    def test_constructed_means_and_coverage(self):
        before=[[0]*4,[1,0,0,0],[1,1,0,0],[1]*4]
        after=[[0]*4,[1,1,0,0],[1,1,1,0],[1]*4]
        self.assertEqual(lab.evaluate(before,4)["question_mean_accuracy"]["fraction"],"7/16")
        self.assertEqual(lab.evaluate(after,4)["question_mean_accuracy"]["fraction"],"9/16")
        self.assertEqual(lab.evaluate(before,4)["subset_pass_at_k"]["fraction"],"3/4")
        self.assertEqual(lab.evaluate(after,4)["subset_pass_at_k"]["fraction"],"3/4")
        self.assertEqual(lab.evaluate(before,2)["subset_pass_at_k"]["fraction"],"7/12")

    def test_questions_equal_weight_with_unequal_candidate_counts(self):
        result=lab.evaluate([[1],[0,0,0]],1)
        self.assertEqual(result["question_mean_accuracy"]["fraction"],"1/2")
        self.assertNotEqual(result["question_mean_accuracy"]["fraction"],"1/4")

    def test_outcome_and_k_boundaries(self):
        for outcomes,k in [([],1),([1],0),([1],2),([.0,1],1),([True],1),([2],1),([1],True)]:
            with self.assertRaises(ValueError):lab.candidate_score(outcomes,k)
        with self.assertRaises(ValueError):lab.evaluate([],1)

    def test_published_cost_scope_and_ratio(self):
        r=lab.evidence_arithmetic()["paper_table21"]
        self.assertEqual(r["cost_ratio"]["fraction"],"45/448")
        self.assertIn("same off-policy",r["shared_start"])

    def test_saving_refuses_existing_directory_and_cli_default_writes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            target=Path(tmp)/"result"
            lab.save_report(target,{"value":1})
            before=(target/"report.json").read_bytes()
            with self.assertRaises(FileExistsError):lab.save_report(target,{"value":2})
            self.assertEqual(before,(target/"report.json").read_bytes())
            result=subprocess.run([sys.executable,"-B","-X","utf8",str(lab.HERE/"qwen3_evidence.py")],
                                  cwd=tmp,capture_output=True,text=True,encoding="utf-8")
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertEqual(json.loads(result.stdout)["models"],8)
            self.assertEqual([p.name for p in Path(tmp).iterdir()],["result"])


if __name__=="__main__":
    unittest.main(verbosity=2)
