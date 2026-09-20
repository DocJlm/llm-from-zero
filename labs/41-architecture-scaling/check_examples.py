"""Targeted arithmetic, shape, boundary and CLI checks; CPU only."""
from dataclasses import replace
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import torch
import budgets as b


class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        torch.set_num_threads(1)
        torch.manual_seed(20260920)
        cls.c=b.Architecture()
        cls.s=b.Surface()

    def test_01_hand_count(self):
        p=b.parameters(self.c)
        self.assertEqual(p["attention_per_block"],{"q":48,"k":24,"v":18,"o":36})
        self.assertEqual(p["unique_total"],684)
        self.assertEqual(p["matrix_weights_used_per_token"],606)

    def test_02_module_shape_oracles(self):
        for c in (self.c,replace(self.c,tied=False),replace(self.c,gated=True),replace(self.c,kv_heads=2),replace(self.c,value_dim=5)):
            with self.subTest(c=c):
                m=b.TinyModel(c)
                self.assertEqual(sum(p.numel() for p in m.parameters()),b.parameters(c)["unique_total"])
                y=m(torch.tensor([[0,1,2]],dtype=torch.long))
                self.assertEqual(tuple(y.shape),(1,3,11))
                self.assertTrue(torch.isfinite(y).all())

    def test_03_tie_references_and_computation(self):
        m=b.TinyModel(self.c)
        self.assertIs(m.embedding.weight,m.head.weight)
        untied=replace(self.c,tied=False)
        self.assertEqual(b.parameters(untied)["unique_total"]-b.parameters(self.c)["unique_total"],66)
        self.assertEqual(b.compute(untied,2,8,100)["forward_main_matmul_flops"],b.compute(self.c,2,8,100)["forward_main_matmul_flops"])

    def test_04_head_dim_not_model_width(self):
        self.assertNotEqual(self.c.width,self.c.query_heads*self.c.key_dim)
        self.assertEqual(b.parameters(self.c)["attention_per_block"]["q"],48)

    def test_05_gqa_core_versus_projection(self):
        full=replace(self.c,kv_heads=2)
        ca,cb=b.compute(self.c,2,8,1),b.compute(full,2,8,1)
        self.assertEqual(ca["forward_dense_attention_core_flops"],cb["forward_dense_attention_core_flops"])
        self.assertLess(ca["forward_projection_matmul_flops"],cb["forward_projection_matmul_flops"])
        self.assertEqual(2*b.storage(self.c,2,8)["kv_bytes"],b.storage(full,2,8)["kv_bytes"])

    def test_06_tiny_compute_hand(self):
        out=b.compute(self.c,2,8,100)
        self.assertEqual(out["forward_projection_matmul_flops"],19392)
        self.assertEqual(out["forward_dense_attention_core_flops"],7168)
        self.assertEqual(out["training_main_matmul_approx_flops"],7968000)
        self.assertEqual(out["six_unique_N_D_rough_flops"],6566400)

    def test_07_lengths_and_batch(self):
        short,long=b.compute(self.c,1,4,1),b.compute(self.c,1,8,1)
        self.assertEqual(2*short["forward_projection_matmul_flops"],long["forward_projection_matmul_flops"])
        self.assertEqual(4*short["forward_dense_attention_core_flops"],long["forward_dense_attention_core_flops"])
        self.assertEqual(2*long["forward_main_matmul_flops"],b.compute(self.c,2,8,1)["forward_main_matmul_flops"])

    def test_08_storage_not_peak(self):
        out=b.storage(self.c,2,8)
        self.assertEqual(out["weight_bytes"],1368)
        self.assertEqual(out["kv_bytes"],448)
        self.assertEqual(out["fp32_adam_four_arrays_bytes"],10944)
        self.assertEqual(b.storage(self.c,4,8)["weight_bytes"],1368)

    def test_09_scalar_matmul(self):
        out=b.scalar_matmul([[1,2,3],[4,5,6]],[[1,2],[0,1],[2,0]])
        self.assertEqual(out["output"],[[7,4],[16,13]])
        self.assertEqual((out["multiplications"],out["additions"],out["usual_2mkn"]),(12,8,24))

    def test_10_inner_dimension_one(self):
        out=b.scalar_matmul([[2],[3]],[[4,5]])
        self.assertEqual(out["additions"],0)
        self.assertEqual(out["output"],[[8,10],[12,15]])

    def test_11_mask_not_dense_savings(self):
        out=b.compute(self.c,2,8,1)
        self.assertAlmostEqual(out["forward_causal_visible_core_flops_not_kernel_measurement"]/out["forward_dense_attention_core_flops"],36/64)

    def test_12_optimum_hand(self):
        opt=self.s.optimum(6e16)
        self.assertAlmostEqual(opt["N"]/1e6,50)
        self.assertAlmostEqual(opt["D"]/1e6,200)
        self.assertAlmostEqual(opt["loss"],1+2*math.sqrt(.32))

    def test_13_derivative_numeric(self):
        for N in (10e6,50e6,200e6):
            h=N*1e-5
            f=lambda n:self.s.loss(n,6e16/(6*n))
            numerical=(f(N+h)-f(N-h))/(2*h)
            self.assertAlmostEqual(numerical*1e6,self.s.derivative_along_budget(N,6e16)*1e6,places=9)

    def test_14_neighbors_not_better(self):
        opt=self.s.optimum(6e16)
        for factor in (.5,.9,1.1,2):
            self.assertGreater(self.s.loss(opt["N"]*factor,opt["D"]/factor),opt["loss"])

    def test_15_unit_conversion(self):
        raw=b.Surface(A=4000,B=8000,N_unit=1,D_unit=1)
        for N,D in [(50e6,200e6),(1e6,10e9)]:
            self.assertAlmostEqual(self.s.loss(N,D),raw.loss(N,D))
        self.assertAlmostEqual(raw.optimum(6e16)["N"]/1e6,50)

    def test_16_floor_and_log_slope(self):
        self.assertEqual(self.s.optimum(6e16)["N"],replace(self.s,E=2).optimum(6e16)["N"])
        # With nonzero E, total log loss does not retain a constant power slope.
        ratio1=(2+4/math.sqrt(4))/(2+4)
        ratio2=(2+4/math.sqrt(400))/(2+4/math.sqrt(100))
        self.assertNotAlmostEqual(ratio1,ratio2)

    def test_17_budget_scaling_exponents(self):
        s=b.Surface(alpha=.34,beta=.28)
        small,large=s.optimum(6e16),s.optimum(24e16)
        self.assertAlmostEqual(large["N"]/small["N"],4**(.28/.62))
        self.assertAlmostEqual(large["D"]/small["D"],4**(.34/.62))

    def test_18_lifecycle_break_even(self):
        ref=self.s.optimum(6e16)
        row=b.lifecycle(self.s,ref,25)
        self.assertAlmostEqual(row["loss"],ref["loss"])
        q=row["break_even_inference_tokens"]
        self.assertTrue(math.isclose(row["training_flops"]+2*row["N"]*q,ref["compute"]+2*ref["N"]*q,rel_tol=1e-12))
        with self.assertRaises(ValueError): b.lifecycle(self.s,ref,1)

    def test_19_repetition(self):
        row=b.repetition(100,.25,4)
        self.assertEqual(row["presentations"],500)
        self.assertEqual(row["effective_exact_geometric"],305.078125)
        self.assertLess(row["effective_exponential_approx"],row["asymptotic_effective"])
        first=b.repetition(100,.25,0)
        self.assertEqual(first["effective_exact_geometric"],100)
        self.assertEqual(first["effective_exponential_approx"],100)

    def test_20_pinned_lab28(self):
        raw=json.loads((b.HERE/"config.json").read_text(encoding="utf-8"))
        counts=b.old_lab28_oracle(raw["lab28_sha256"])["counts"]
        self.assertEqual([x["actual"] for x in counts],[1936,1880])
        self.assertTrue(all(x["actual"]==x["independent_formula"] for x in counts))

    def test_21_invalid_inputs(self):
        for c in ({"width":0},{"layers":True},{"query_heads":3,"kv_heads":2},{"tied":1}):
            with self.assertRaises(ValueError): b.Architecture(**c)
        for value in (0,-1,math.nan,math.inf,True,"1"):
            with self.assertRaises(ValueError): self.s.optimum(value)
        for args in ((100,1,1),(100,0,1),(100,.2,-1),(100,.2,True)):
            with self.assertRaises(ValueError): b.repetition(*args)
        with self.assertRaises(ValueError): b.compute(self.c,1,9,1)
        with self.assertRaises(ValueError): b.scalar_matmul([[1,2]],[[1,2]])
        with self.assertRaises(ValueError): b.TinyModel(self.c)(torch.tensor([[11]]))

    def test_22_no_write_alternate_cwd_and_refuse_overwrite(self):
        with tempfile.TemporaryDirectory(prefix="lab41-check-") as tmp:
            tmp=Path(tmp)
            cmd=[sys.executable,"-X","utf8",str(b.HERE/"budgets.py")]
            p=subprocess.run(cmd,cwd=tmp,text=True,capture_output=True,encoding="utf-8",check=True)
            self.assertIsNone(json.loads(p.stdout)["saved_to"])
            self.assertEqual(list(tmp.iterdir()),[])
            out=tmp/"fresh"
            subprocess.run(cmd+["--out",str(out)],cwd=tmp,text=True,capture_output=True,encoding="utf-8",check=True)
            before=b.sha(out/"report.json")
            failed=subprocess.run(cmd+["--out",str(out)],cwd=tmp,text=True,capture_output=True,encoding="utf-8")
            self.assertNotEqual(failed.returncode,0)
            self.assertIn("already exists",failed.stderr)
            self.assertEqual(b.sha(out/"report.json"),before)


if __name__=="__main__":
    unittest.main(verbosity=2)
