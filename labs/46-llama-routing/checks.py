"""Independent scalar, finite-difference and boundary checks."""
import unittest
import torch
import mechanisms as m
import oracles as o


class Checks(unittest.TestCase):
    def setUp(self):
        self.x,self.r,self.a,self.b,self.c=m.example()

    def test_scalar_expert_oracle(self):
        for e in range(3):
            actual=m.expert(self.x,self.a[e],self.b[e],self.c[e])
            expected=[o.expert(row,self.a[e].tolist(),self.b[e].tolist(),self.c[e].tolist()) for row in self.x.tolist()]
            torch.testing.assert_close(actual,torch.tensor(expected,dtype=m.DTYPE),rtol=1e-13,atol=1e-13)

    def test_routing_scalar_oracle(self):
        for count in [1,2,3]:
            actual=m.route(self.x,self.r,self.a,self.b,self.c,k=count)[0]
            expected=o.routed(*[z.tolist() for z in [self.x,self.r,self.a,self.b,self.c]],k=count)
            torch.testing.assert_close(actual,torch.tensor(expected,dtype=m.DTYPE),rtol=1e-13,atol=1e-13)

    def test_zero_f_zero_and_equivalence(self):
        for count in [1,2,3]:
            sparse=m.route(self.x,self.r,self.a,self.b,self.c,k=count)
            dense=m.route(self.x,self.r,self.a,self.b,self.c,k=count,mode='all_zero')
            torch.testing.assert_close(sparse[0],dense[0],rtol=0,atol=1e-14)
            self.assertEqual(sparse[-1],3*count);self.assertEqual(dense[-1],9)

    def test_bias_breaks_zero_input_equivalence(self):
        sparse=m.route(self.x,self.r,self.a,self.b,self.c,bias=.1)[0]
        dense=m.route(self.x,self.r,self.a,self.b,self.c,mode='all_zero',bias=.1)[0]
        torch.testing.assert_close(dense-sparse,torch.full_like(sparse,.2),rtol=0,atol=1e-14)

    def test_input_output_gate_differ(self):
        x=m.route(self.x,self.r,self.a,self.b,self.c)[0]
        y=m.route(self.x,self.r,self.a,self.b,self.c,mode='output_gate')[0]
        self.assertGreater((x-y).abs().max().item(),.01)

    def test_ties_explicit_low_index_convention(self):
        idx=m.route(self.x,torch.zeros_like(self.r),self.a,self.b,self.c,k=2)[3]
        self.assertEqual(idx.tolist(),[[0,1]]*3)

    def test_router_invalid_k_nonfinite(self):
        for bad in [0,4,True,1.5]:
            with self.assertRaises(ValueError):m.route(self.x,self.r,self.a,self.b,self.c,k=bad)
        bad=self.r.clone();bad[0,0]=float('nan')
        with self.assertRaises(ValueError):m.route(self.x,bad,self.a,self.b,self.c)

    def test_router_finite_difference_independent_objective(self):
        r=self.r.clone().requires_grad_()
        loss=m.route(self.x,r,self.a,self.b,self.c)[0].square().sum();loss.backward()
        eps=1e-6
        def scalar(r):
            y=o.routed(*[z.tolist() for z in [self.x,r,self.a,self.b,self.c]])
            return sum(v*v for row in y for v in row)
        for i in range(2):
            for j in range(3):
                plus=self.r.clone();minus=self.r.clone();plus[i,j]+=eps;minus[i,j]-=eps
                self.assertAlmostEqual(r.grad[i,j].item(),(scalar(plus)-scalar(minus))/(2*eps),places=8)

    def test_router_real_update_and_selection_stable(self):
        r=self.r.clone().requires_grad_()
        target=torch.tensor([[.1,.3],[-.2,.4],[.5,-.1]],dtype=m.DTYPE)
        before=(m.route(self.x,r,self.a,self.b,self.c)[0]-target).square().mean();before.backward()
        updated=r.detach()-.2*r.grad
        after=(m.route(self.x,updated,self.a,self.b,self.c)[0]-target).square().mean()
        self.assertLess(after.item(),before.item())
        self.assertEqual(m.route(self.x,r,self.a,self.b,self.c)[3].tolist(),m.route(self.x,updated,self.a,self.b,self.c)[3].tolist())

    def test_chunk_sliding_global_boundary_sets(self):
        expected={'chunk':[3],'sliding':[1,2,3],'global':[0,1,2,3]}
        for kind,indices in expected.items():
            self.assertEqual(m.visibility([3],range(8),kind).nonzero()[:,1].tolist(),indices)

    def test_layer_condition(self):
        self.assertEqual([i for i in range(9) if m.layer_kind(i)=='global_nope'],[3,7])

    def test_temperature_floor_and_effect(self):
        import math
        vals=m.query_multiplier([2,3,6,7]).tolist()
        for a,b in zip(vals,[1,1+.1*math.log(2),1+.1*math.log(2),1+.1*math.log(3)]):self.assertAlmostEqual(a,b,places=14)
        q=torch.tensor([[1.]],dtype=m.DTYPE);k=torch.tensor([[0.],[1.]],dtype=m.DTYPE)
        plain=m.attend(q,k,k,[7],[0,7],kind='global')[1]
        tuned=m.attend(q,k,k,[7],[0,7],kind='global',temperature=True)[1]
        self.assertGreater(tuned[0,1].item(),plain[0,1].item())

    def test_attention_scalar_oracle_and_cache(self):
        q=torch.tensor([[.2+i*.1,(-1)**i*.3] for i in range(9)],dtype=m.DTYPE)
        k=q.flip(0);v=torch.arange(27,dtype=m.DTYPE).reshape(9,3)
        for kind in ['chunk','global','sliding']:
            full=m.attend(q,k,v,range(9),range(9),kind)[0]
            expected=o.attention(q.tolist(),k.tolist(),v.tolist(),list(range(9)),list(range(9)),kind)
            torch.testing.assert_close(full,torch.tensor(expected,dtype=m.DTYPE),rtol=1e-13,atol=1e-13)
            for parts in [[1]*9,[2,3,4],[9],[3,6]]:
                torch.testing.assert_close(full,m.cached_attention(q,k,v,parts,kind),rtol=1e-13,atol=1e-13)

    def test_absolute_position_nonzero_start(self):
        q=torch.zeros((2,1),dtype=m.DTYPE);k=torch.zeros((5,1),dtype=m.DTYPE)
        v=torch.tensor([[0.],[0.],[0.],[3.],[5.]],dtype=m.DTYPE)
        y,_=m.attend(q,k,v,[3,4],range(5))
        torch.testing.assert_close(y,torch.tensor([[3.],[4.]],dtype=m.DTYPE))

    def test_dropping_chunk_mask_counterexample(self):
        q=torch.zeros((1,1),dtype=m.DTYPE);k=torch.zeros((6,1),dtype=m.DTYPE)
        v=torch.tensor([[0.],[0.],[0.],[3.],[3.],[3.]],dtype=m.DTYPE)
        self.assertEqual(m.attend(q,k,v,[5],range(6))[0].item(),3.)
        self.assertEqual(m.attend(q,k,v,[5],range(6),'global')[0].item(),1.5)

    def test_attention_future_independence(self):
        q=torch.ones((5,2),dtype=m.DTYPE);k=q.clone();v=torch.arange(5,dtype=m.DTYPE)[:,None]
        before=m.attend(q,k,v,range(5),range(5),'global')[0]
        k[3:]*=50;v[3:]*=-99
        after=m.attend(q,k,v,range(5),range(5),'global')[0]
        torch.testing.assert_close(before[:3],after[:3],rtol=0,atol=0)

    def test_no_visible_key_and_bad_partitions(self):
        q=torch.ones((1,1),dtype=m.DTYPE)
        with self.assertRaises(ValueError):m.attend(q,q,q,[0],[1])
        for parts in [[],[0,1],[2],[True]]:
            with self.assertRaises(ValueError):m.cached_attention(q,q,q,parts)

    def test_resource_independent_count(self):
        a=m.resource_ledger()
        # Explicitly count each retained layer-position/head/dimension K and V value.
        full=sum(2*2*8 for _ in range(8) for _ in range(12))
        ideal=sum(2*2*8 for layer in range(8) for _ in range(12 if layer in [3,7] else 3))
        self.assertEqual(a['full_preallocated_elements'],full)
        self.assertEqual(a['ideal_retained_elements_upper_bound'],ideal)
        self.assertEqual(a['full_preallocated_bytes'],6144)
        self.assertEqual(a['ideal_retained_bytes_upper_bound'],2688)
        self.assertEqual(a['one_layer_expanded_kv_bytes'],1536)
        self.assertEqual(a['full_preallocated_gib'],6144/(2**30))

    def test_resource_invalid(self):
        for kwargs in [{'batch':True},{'chunk':0},{'query_heads':3},{'bytes_per_element':1.5}]:
            with self.assertRaises(ValueError):m.resource_ledger(**kwargs)

    def test_parameter_ledger_independent_scalar_identities(self):
        # Enumerate named scalar coordinates, independently of numel/formulas.
        router={("r",i,e) for i in range(2) for e in range(3)}
        experts={e:{(name,e,i,j) for name in ['a','b','c'] for i in range(2) for j in range(2)} for e in range(3)}
        selections=torch.tensor([[0],[1],[2]],dtype=torch.int64)
        out=m.parameter_ledger(self.r,self.a,self.b,self.c,selections)
        self.assertEqual(out['resident_parameters'],len(router | set.union(*experts.values())))
        self.assertEqual(out['router_parameters'],len(router))
        self.assertEqual(out['selected_expert_parameters_per_token'],[len(experts[e]) for e in range(3)])
        self.assertEqual(out['used_parameter_set_per_token'],[len(router | experts[e]) for e in range(3)])
        self.assertEqual((out['resident_parameters'],out['used_parameter_set_per_token']), (42,[18,18,18]))

    def test_parameter_counterexamples_include_router(self):
        out=m.parameter_counterexamples()
        a=out['three_experts_width_two'];b=out['six_experts_width_one']
        self.assertEqual((a['router_parameters'],b['router_parameters']),(6,12))
        self.assertEqual((a['all_expert_parameters'],b['all_expert_parameters']),(36,36))
        self.assertEqual((a['resident_parameters'],b['resident_parameters']),(42,48))
        self.assertEqual(a['used_parameter_set_per_token'],[18]*3)
        self.assertEqual(b['used_parameter_set_per_token'],[18]*3)
        self.assertEqual((a['conditional_resident_weight_bytes'],b['conditional_resident_weight_bytes']),(84,96))
        self.assertEqual((a['actual_weight_tensor_bytes'],b['actual_weight_tensor_bytes']),(336,384))
        self.assertEqual(b['conditional_resident_weight_gib'],96/(2**30))

    def test_parameter_count_residency_independent_of_k(self):
        one=m.parameter_ledger(self.r,self.a,self.b,self.c,torch.tensor([[1]]))
        two=m.parameter_ledger(self.r,self.a,self.b,self.c,torch.tensor([[0,2]]))
        all_=m.parameter_ledger(self.r,self.a,self.b,self.c,torch.tensor([[0,1,2]]))
        self.assertEqual([o['resident_parameters'] for o in [one,two,all_]],[42]*3)
        self.assertEqual([o['used_parameter_set_per_token'][0] for o in [one,two,all_]],[18,30,42])

    def test_parameter_count_batch_reuse_not_duplicate_weights(self):
        one=m.parameter_ledger(self.r,self.a,self.b,self.c,torch.tensor([[1]]))
        many=m.parameter_ledger(self.r,self.a,self.b,self.c,torch.tensor([[1],[1],[0],[2]]))
        self.assertEqual(one['resident_parameters'],many['resident_parameters'])
        self.assertEqual(many['used_parameter_set_per_token'],[18]*4)

    def test_parameter_storage_assumption_not_compute_dtype(self):
        selected=torch.tensor([[0]])
        out=m.parameter_ledger(self.r,self.a,self.b,self.c,selected,bytes_per_parameter=1)
        other=m.parameter_ledger(self.r.float(),self.a.float(),self.b.float(),self.c.float(),selected,bytes_per_parameter=1)
        self.assertEqual(out['conditional_resident_weight_bytes'],42)
        self.assertEqual(other['conditional_resident_weight_bytes'],42)
        self.assertEqual((out['actual_weight_tensor_bytes'],other['actual_weight_tensor_bytes']),(336,168))

    def test_parameter_invalid_shapes_and_selection(self):
        for selected in [torch.tensor([[0,0]]),torch.tensor([[-1]]),torch.tensor([[3]]),torch.tensor([[.0]]),torch.tensor([True]),torch.empty((0,1),dtype=torch.int64)]:
            with self.assertRaises(ValueError):m.parameter_ledger(self.r,self.a,self.b,self.c,selected)
        for args in [(self.r,self.a[:2],self.b,self.c),(self.r,self.a,self.b[:,:,:1],self.c),(self.r,self.a,self.b,self.c[:,:,:1])]:
            with self.assertRaises(ValueError):m.parameter_ledger(*args,torch.tensor([[0]]))
        for size in [0,True,1.5]:
            with self.assertRaises(ValueError):m.parameter_ledger(self.r,self.a,self.b,self.c,torch.tensor([[0]]),size)


if __name__=='__main__':unittest.main(verbosity=2)
