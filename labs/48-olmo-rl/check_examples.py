"""Behavioral checks for scalar objective, gradients, queue state and saving."""
import copy
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import torch
from mechanisms import FixedQueue, advantages, fixture, surrogate
from oracle import scalar, queue_oracle
from run import BASE, observe, report, save
from verify_saved import verify


class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        torch.set_num_threads(1)
        cls.config = json.loads((BASE/"config.json").read_text(encoding="utf8"))
        cls.result = observe(cls.config)

    def assertClose(self, a,b, tol=3e-14):
        torch.testing.assert_close(torch.as_tensor(a,dtype=torch.float64),torch.as_tensor(b,dtype=torch.float64),rtol=0,atol=tol)

    def test_01_hand_values(self):
        r=self.result["comparisons"]["correct"]
        self.assertClose(r["loss"],-.06795)
        self.assertClose(r["row_gradient_sums"],[0,0,.039375,-.14])
        self.assertEqual(r["details"]["valid_targets"],10)

    def test_02_scalar_oracle_all_modes(self):
        for mode,r in self.result["comparisons"].items():
            o=scalar(self.config,mode)
            self.assertClose(r["loss"],o["loss"])
            self.assertClose(r["row_gradient_sums"],o["row_gradient_sums"])

    def test_03_finite_differences(self):
        for mode,r in self.result["comparisons"].items():
            numerical=[]
            for i in range(4):
                hi=scalar(self.config,mode,{i:1e-6})["loss"]
                lo=scalar(self.config,mode,{i:-1e-6})["loss"]
                if mode == "collapsed_ratio" and i == 1:
                    # Fixed input .4/.5=.8 lies exactly at the wrong formula's kink.
                    # Do not silently change its input or call a central slope unique.
                    base=scalar(self.config,mode)["loss"]
                    self.assertAlmostEqual((base-lo)/1e-6,0,places=8)
                    self.assertAlmostEqual((hi-base)/1e-6,r["row_gradient_sums"][i],places=7)
                    numerical.append(r["row_gradient_sums"][i])
                else:
                    numerical.append((hi-lo)/2e-6)
            self.assertClose(r["row_gradient_sums"],numerical,2e-10)

    def test_04_clipping_signs(self):
        grad=self.result["comparisons"]["correct"]["row_gradient_sums"]
        self.assertEqual(grad[:2],[0.,0.])
        self.assertGreater(grad[2],0)
        self.assertLess(grad[3],0)

    def test_05_masked_gradients(self):
        grad=self.result["comparisons"]["correct"]["gradient"]
        for row,n in zip(grad,self.config["lengths"]):
            self.assertEqual(row[n:],[0.]*(4-n))

    def test_06_frozen_observations(self):
        x,old,q,a,m=fixture(self.config)
        old.requires_grad_();q.requires_grad_();a.requires_grad_()
        loss,_=surrogate(x,old,q,a,m)
        grads=torch.autograd.grad(loss,(x,old,q,a),allow_unused=True)
        self.assertTrue(torch.isfinite(grads[0]).all())
        self.assertEqual(grads[1:],(None,None,None))

    def test_07_microbatch_target_weighting(self):
        ref=self.result["comparisons"]["correct"]
        actual=self.result["microbatches"]["target_weighted"]
        self.assertClose(ref["loss"],actual["loss"])
        self.assertClose(ref["gradient"],actual["gradient"])
        self.assertNotAlmostEqual(ref["loss"],self.result["microbatches"]["wrong_equal_means"]["loss"])

    def test_08_response_average_differs(self):
        self.assertNotAlmostEqual(self.result["response_average"]["loss"],self.result["comparisons"]["correct"]["loss"])

    def test_09_zero_group_denominator(self):
        zero=self.result["zero_signal_groups"]
        self.assertClose(zero["loss_with_two_zero_groups"],self.result["comparisons"]["correct"]["loss"]/3)
        self.assertEqual(zero["all_gradient"][4:],[[0.]*4]*8)

    def test_10_ratio_collapsing_not_equal(self):
        r=self.result["comparisons"]
        self.assertNotAlmostEqual(r["correct"]["loss"],r["collapsed_ratio"]["loss"])
        self.assertNotAlmostEqual(r["correct"]["loss"],r["uncapped_old_ratio"]["loss"])
        self.assertEqual(r["correct"]["details"]["old_engine_correction"][3],[2.]*4)

    def test_11_clip_boundary_one_sided(self):
        p=.2*1.272; z=math.log(p/(1-p))
        def value(offset):
            x=torch.tensor([[z+offset]],dtype=torch.float64,requires_grad=True)
            const=lambda v:torch.tensor([[v]],dtype=torch.float64)
            loss,_=surrogate(x,const(.2),const(.2),const(.5),torch.tensor([[True]]))
            return loss.item()
        f=value(0);eps=1e-6
        self.assertLess((f-value(-eps))/eps,0)
        self.assertAlmostEqual((value(eps)-f)/eps,0,places=8)

    def test_12_extreme_logits_finite(self):
        x,old,q,a,m=fixture(self.config)
        with torch.no_grad():x[:2]=1000;x[2:]=-1000
        loss,_=surrogate(x,old,q,a,m)
        grad=torch.autograd.grad(loss,x)[0]
        self.assertTrue(torch.isfinite(loss) and torch.isfinite(grad).all())

    def test_13_reject_invalid_tensors(self):
        for index in (0,1,2,3):
            args=list(fixture(self.config));args[index]=args[index].detach().clone();args[index][0,0]=float('nan')
            with self.assertRaises(ValueError):surrogate(*args)
        args=list(fixture(self.config));args[4]=torch.zeros_like(args[4])
        with self.assertRaises(ValueError):surrogate(*args)
        args=list(fixture(self.config));args[1]=args[1][:1]
        with self.assertRaises(ValueError):surrogate(*args)
        args=list(fixture(self.config));args[4]=args[4].long()
        with self.assertRaises(ValueError):surrogate(*args)
        args=list(fixture(self.config));args[0]=args[0].float()
        with self.assertRaises(ValueError):surrogate(*args)

    def test_14_probability_and_hyperparameter_bounds(self):
        for v in (0.,1.,-1.,float('inf')):
            args=list(fixture(self.config));args[1][0,0]=v
            with self.assertRaises(ValueError):surrogate(*args)
        for key,val in (("cap",0),("cap",float('nan')),("lower",1),("higher",True),("mode","unknown")):
            with self.assertRaises(ValueError):surrogate(*fixture(self.config),**{key:val})

    def test_15_advantage_center_not_standardize(self):
        r=torch.tensor([1.,0.,0.,1.],dtype=torch.float64)
        self.assertClose(advantages(r),[.5,-.5,-.5,.5])
        self.assertClose(advantages(2*r),[1,-1,-1,1])
        self.assertClose(advantages(r+7),advantages(r))

    def test_16_all_wrong_and_all_correct(self):
        for reward in (0.,1.):
            r=torch.full((4,),reward,dtype=torch.float64)
            self.assertClose(advantages(r),[0]*4)
            x,old,q,a,m=fixture(self.config)
            loss,_=surrogate(x,old,q,torch.zeros_like(a),m)
            self.assertClose(loss.item(),0.)
            self.assertClose(torch.autograd.grad(loss,x)[0],[[0]*4]*4)

    def test_17_queue_full_vs_resume(self):
        q=self.result["queue"]
        self.assertEqual(q["events"],q["restored_events"])
        self.assertEqual(q["checkpoint"]["cursor"],2)
        self.assertEqual(q["checkpoint"]["pending"],[1])
        self.assertEqual([e["emitted_batch"] for e in q["events"] if e["emitted_batch"]],
                         [["mixed-1","mixed-2"],["mixed-3","mixed-4"]])

    def test_18_queue_pending_and_exhaustion(self):
        q=FixedQueue(self.config["queue"][:2],2)
        self.assertIsNone(q.advance()["emitted_batch"] or None)
        with self.assertRaises(ValueError):q.finish()
        q.advance()
        self.assertEqual(q.finish(),{"pending_ids":["mixed-1"],"action":"skip_incomplete"})
        self.assertIsNone(q.advance())
        none=FixedQueue([{"id":"zero","rewards":[0,0]}],2)
        self.assertEqual(none.advance()["emitted_batch"],[])
        self.assertEqual(none.finish()["pending_ids"],[])

    def test_19_queue_bad_state(self):
        original=self.result["queue"]["checkpoint"]
        for key,val in (("identity","bad"),("cursor",True),("cursor",99),("pending",[True]),("pending",[])):
            s=copy.deepcopy(original);s[key]=val
            with self.assertRaises(ValueError):FixedQueue(self.config["queue"],2,s)
        with self.assertRaises(ValueError):FixedQueue(self.config["queue"],3,original)

    def test_20_queue_bad_groups(self):
        for groups in ([{"id":"a","rewards":[0,1]},{"id":"a","rewards":[0,1]}],
                       [{"id":"a","rewards":[0]}],[{"id":"a","rewards":[0,float('nan')]}]):
            with self.assertRaises(ValueError):FixedQueue(groups)

    def test_21_save_and_disk_checkpoint(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"new"
            save(report(),path)
            self.assertTrue(verify(path/"report.json")["passed"])
            before=(path/"report.json").read_bytes()
            with self.assertRaises(FileExistsError):save(report(),path)
            self.assertEqual(before,(path/"report.json").read_bytes())
            state=json.loads((path/"queue-checkpoint.json").read_text(encoding="utf8"))
            q=FixedQueue(self.config["queue"],2,state)
            events=[]
            while (event:=q.advance()) is not None:events.append(event)
            self.assertEqual(events,self.result["queue"]["events"][2:])

    def test_22_cli_other_cwd_and_refuse(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"output"
            cmd=[sys.executable,"-X","utf8",str(BASE/"run.py"),"--output",str(path)]
            one=subprocess.run(cmd,cwd=tmp,capture_output=True,text=True,encoding="utf8")
            self.assertEqual(one.returncode,0,one.stderr)
            value=json.loads((path/"report.json").read_text(encoding="utf8"))
            self.assertEqual(value["results"],self.result)
            two=subprocess.run(cmd,cwd=tmp,capture_output=True,text=True,encoding="utf8")
            self.assertEqual(two.returncode,2)
            self.assertTrue(verify(path/"report.json")["passed"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
