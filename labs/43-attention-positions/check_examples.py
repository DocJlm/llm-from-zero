"""Behaviour checks, exact small counterexamples, and independent scalar oracle."""
from dataclasses import replace
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import torch
import attention_positions as ap
from scalar_oracle import calculate, maximum_error


class Examples(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        torch.set_num_threads(1)
        cls.config=json.loads((ap.HERE/'config.json').read_text(encoding='utf-8'))
        cls.x,cls.weights,cls.s=ap.make_inputs(cls.config)
        cls.report=ap.experiment(cls.config)

    def test_01_map(self):
        self.assertEqual(ap.head_map(self.s).tolist(),[0,0,1,1])
        self.assertEqual(ap.head_map(replace(self.s,kv_heads=1)).tolist(),[0,0,0,0])
        self.assertEqual(ap.head_map(replace(self.s,kv_heads=4)).tolist(),[0,1,2,3])

    def test_02_bad_dimensions(self):
        for changes in ({'kv_heads':3},{'key_width':3},{'width':0},{'query_heads':True},{'value_width':1.5}):
            with self.assertRaises(ValueError): replace(self.s,**changes)

    def test_03_bad_rope_settings(self):
        for changes in ({'rope_scale':0},{'rope_base':1},{'rope_base':float('inf')},{'rope_scale':float('nan')}):
            with self.assertRaises(ValueError): replace(self.s,**changes)

    def test_04_parameter_elements(self):
        self.assertEqual(sum(w.numel() for w in self.weights.values()),252)
        self.assertEqual(ap.budget(self.s,2,7)['parameters'],252)

    def test_05_budget(self):
        rows=self.report['budget']
        self.assertEqual([r['cache_bytes'] for r in rows],[196,392,784])
        self.assertEqual([r['projection_forward_flops'] for r in rows],[5880,7056,9408])
        self.assertEqual([r['full_square_attention_core_flops'] for r in rows],[5488]*3)
        self.assertEqual([r['ideal_causal_attention_core_flops'] for r in rows],[3136]*3)

    def test_06_scalar_oracle(self):
        output,probs=calculate(self.report['inputs'],self.report['weights'],self.config)
        self.assertLess(maximum_error(output,self.report['output']),2e-14)
        self.assertLess(maximum_error(probs,self.report['probabilities']),2e-14)

    def test_07_probabilities_causal(self):
        p=torch.tensor(self.report['probabilities'])
        torch.testing.assert_close(p.sum(-1),torch.ones((2,4,7)))
        self.assertEqual(torch.triu(p,diagonal=1).abs().max().item(),0)

    def test_08_copied_mha(self):
        self.assertLess(self.report['comparisons']['copied_mha_error'],2e-14)

    def test_09_averaging_not_equal(self):
        example=self.report['averaging_counterexample']
        self.assertAlmostEqual(example['original_outputs'][0],1/(1+math.exp(-2)))
        self.assertAlmostEqual(example['original_outputs'][1],1/(1+math.exp(2)))
        self.assertEqual(example['averaged_outputs'],[.5,.5])

    def test_10_rotation_norm(self):
        q=ap.project(self.x,self.weights,self.s)[0]
        r=ap.rope(q,tuple(range(7)))
        torch.testing.assert_close(q.square().sum(-1),r.square().sum(-1),rtol=1e-14,atol=1e-14)

    def test_11_two_dimensional_hand_rotation(self):
        x=torch.tensor([1.,0.],dtype=torch.float64)
        angle=math.pi/2
        r=torch.tensor([[math.cos(angle),-math.sin(angle)],[math.sin(angle),math.cos(angle)]],dtype=torch.float64)
        torch.testing.assert_close(r@x,torch.tensor([0.,1.],dtype=torch.float64),atol=1e-14,rtol=0)

    def test_12_relative_angle(self):
        q=torch.tensor([.3,-.7,1.1,.2],dtype=torch.float64).reshape(1,1,1,4)
        k=torch.tensor([-.4,.1,.8,-.3],dtype=torch.float64).reshape(1,1,1,4)
        left=(ap.rope(q,(3,))*ap.rope(k,(8,))).sum()
        right=(q*ap.rope(k,(5,))).sum()
        torch.testing.assert_close(left,right,atol=1e-14,rtol=0)

    def test_13_layout_permutation(self):
        q=ap.project(self.x,self.weights,self.s)[0]
        # Adjacent [a0,b0,a1,b1] -> split-half [a0,a1,b0,b1].
        permutation=torch.tensor([0,2,1,3])
        split=q.index_select(-1,permutation)
        freq=10000**(-torch.arange(0,4,2,dtype=torch.float64)/4)
        angle=torch.arange(7,dtype=torch.float64)[:,None]*freq
        a,b=split[...,:2],split[...,2:]
        rot=torch.cat((a*angle.cos()-b*angle.sin(),a*angle.sin()+b*angle.cos()),-1)
        adjacent=ap.rope(q,tuple(range(7)))
        torch.testing.assert_close(rot.index_select(-1,permutation),adjacent)
        # Applying adjacent pairing directly to split layout does not preserve the function.
        wrong=ap.rope(split,tuple(range(7))).index_select(-1,permutation)
        self.assertGreater(ap.error(wrong,adjacent),.01)

    def test_14_no_monotone_distance_theorem(self):
        self.assertLess(math.cos(math.pi),math.cos(2*math.pi))

    def test_15_common_shift(self):
        self.assertLess(self.report['comparisons']['common_position_shift_error'],2e-14)

    def test_16_prefill_decode(self):
        self.assertLess(self.report['comparisons']['chunked_error'],2e-14)
        self.assertLess(self.report['comparisons']['one_token_error'],2e-14)

    def test_17_future_inside_chunk_mask(self):
        y=ap.forward(self.x,self.weights,self.s)[0]
        changed=self.x.clone()
        changed[:,4:]+=10
        z=ap.forward(changed,self.weights,self.s)[0]
        torch.testing.assert_close(y[:,:4],z[:,:4],atol=1e-14,rtol=0)

    def test_18_reset_position_fault(self):
        self.assertGreater(self.report['comparisons']['reset_position_error'],.01)

    def test_19_double_rotation_fault(self):
        self.assertGreater(self.report['comparisons']['double_rotation_error'],.01)

    def test_20_pi_and_cache(self):
        self.assertLess(self.report['comparisons']['pi_chunked_error'],2e-14)
        self.assertGreater(self.report['comparisons']['pi_changes_output'],.01)
        self.assertEqual(self.report['pi_positions']['positions'],[0,.5,1,1.5,2,2.5,3,3.5])

    def test_21_cache_configuration_change(self):
        _,cache,_=ap.forward(self.x[:,:3],self.weights,self.s)
        for s in (replace(self.s,rope_base=1000),replace(self.s,rope_scale=2)):
            with self.assertRaisesRegex(ValueError,'configuration changed'):
                ap.forward(self.x[:,3:4],self.weights,s,3,cache)

    def test_22_cache_cursor(self):
        _,cache,_=ap.forward(self.x[:,:3],self.weights,self.s)
        with self.assertRaisesRegex(ValueError,'continue absolute'):
            ap.forward(self.x[:,3:4],self.weights,self.s,0,cache)

    def test_23_cache_contents_and_immutability(self):
        _,old,_=ap.forward(self.x[:,:3],self.weights,self.s)
        old_key=old.key.clone()
        _,new,_=ap.forward(self.x[:,3:],self.weights,self.s,3,old)
        q,k,v=ap.project(self.x,self.weights,self.s)
        torch.testing.assert_close(new.key,ap.rope(k,tuple(range(7))))
        torch.testing.assert_close(new.value,v)
        torch.testing.assert_close(old.key,old_key,atol=0,rtol=0)
        self.assertEqual(old.positions,(0,1,2))
        self.assertEqual(new.positions,tuple(range(7)))

    def test_24_gradients_without_detach(self):
        self.assertLess(self.report['comparisons']['gradient_chunked_error'],2e-13)
        self.assertEqual(self.report['comparisons']['future_input_gradient_max'],0)

    def test_25_finite_difference(self):
        row=self.report['numerical_gradient']
        self.assertAlmostEqual(row['analytic'],row['central_difference'],places=9)

    def test_26_invalid_input_weights(self):
        for x in (self.x.float(),self.x[:,:0],self.x[:,:,0],self.x*float('nan')):
            with self.assertRaises(ValueError):ap.forward(x,self.weights,self.s)
        bad=dict(self.weights,q=self.weights['q'][:1])
        with self.assertRaises(ValueError):ap.forward(self.x,bad,self.s)

    def test_27_invalid_chunks(self):
        for chunks in ([],[0,7],[3,3],[True,6],[-1,8]):
            with self.assertRaises(ValueError):ap.chunked(self.x,self.weights,self.s,chunks)

    def test_28_exact_repeat_and_rng_isolation(self):
        before=torch.random.get_rng_state().clone()
        x,w,s=ap.make_inputs(self.config)
        torch.testing.assert_close(x,self.x,rtol=0,atol=0)
        for k in w:torch.testing.assert_close(w[k],self.weights[k],rtol=0,atol=0)
        self.assertTrue(torch.equal(before,torch.random.get_rng_state()))

    def test_29_refuse_overwrite(self):
        with tempfile.TemporaryDirectory() as t:
            target=Path(t)/'fresh'
            ap.save_new({'actual':1},target)
            before=(target/'report.json').read_bytes()
            with self.assertRaises(FileExistsError):ap.save_new({'actual':2},target)
            self.assertEqual((target/'report.json').read_bytes(),before)

    def test_30_alternate_cwd_default_no_files(self):
        with tempfile.TemporaryDirectory() as t:
            p=subprocess.run([sys.executable,'-X','utf8',str(ap.HERE/'attention_positions.py')],cwd=t,capture_output=True,text=True,encoding='utf-8')
            self.assertEqual(p.returncode,0,p.stderr)
            self.assertEqual(list(Path(t).iterdir()),[])

    def test_31_shared_key_gradient_is_sum(self):
        shared={k:v.clone().requires_grad_(True) for k,v in self.weights.items()}
        ap.forward(self.x,shared,self.s)[0].square().sum().backward()
        copied,shape=ap.expanded_mha(self.weights,self.s)
        separate={k:v.detach().requires_grad_(True) for k,v in copied.items()}
        ap.forward(self.x,separate,shape)[0].square().sum().backward()
        grouped=separate['k'].grad.reshape(2,2,4,6).sum(dim=1).reshape(8,6)
        torch.testing.assert_close(shared['k'].grad,grouped,rtol=1e-12,atol=1e-12)


if __name__=='__main__': unittest.main(verbosity=2)
