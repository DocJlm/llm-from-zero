"""Independent hand arithmetic, loop oracles, gradient and behavioral checks."""
import math
import unittest
import torch
from mechanisms import (rms, gated_ffn, ple_prepare, ple_inject, classic_altup, gemma_altup,
                        laurel_residual, low_rank_delta, kv_sources, kv_capacity, causal_read)


def t(x):
    return torch.tensor(x,dtype=torch.float64)


def gelu_scalar(x):
    return .5*x*(1+math.tanh(math.sqrt(2/math.pi)*(x+.044715*x**3)))


def rms_list(x,eps=1e-6):
    denominator=math.sqrt(sum(v*v for v in x)/len(x)+eps)
    return [v/denominator for v in x]


class TestMechanisms(unittest.TestCase):
    def test_ffn_neuron_sum_oracle(self):
        x=t([[1,-2]])
        g=t([[.2,.4],[-.3,.1],[.1,.2]])
        u=t([[.1,.2],[.2,-.1],[.3,.2]])
        d=t([[.3,-.2,.4],[.1,.4,-.3]])
        actual=gated_ffn(x,g,u,d,2)[0].tolist()
        hidden=[gelu_scalar(sum(x[0,i].item()*g[j,i].item() for i in range(2)))
                *sum(x[0,i].item()*u[j,i].item() for i in range(2)) for j in range(2)]
        expected=[sum(hidden[j]*d[i,j].item() for j in range(2)) for i in range(2)]
        torch.testing.assert_close(t(actual),t(expected),atol=1e-14,rtol=1e-14)

    def test_ffn_slice_equals_mask_not_full(self):
        x=t([[1,2]])
        g=t([[1,0],[0,1]]); u=g.clone(); d=g.clone()
        zero=d.clone(); zero[:,1]=0
        torch.testing.assert_close(gated_ffn(x,g,u,d,1),gated_ffn(x,g,u,zero))
        self.assertGreater((gated_ffn(x,g,u,d)-gated_ffn(x,g,u,d,1)).abs().max().item(),1)

    def test_ffn_tail_gradient_is_zero(self):
        g=t([[.3,.2],[.1,-.4],[.1,.2]]).requires_grad_()
        gated_ffn(t([[1,2]]),g,g,t([[1,1,1],[1,-1,1]]),2).sum().backward()
        self.assertEqual(g.grad[2].abs().sum().item(),0)
        self.assertGreater(g.grad[:2].abs().sum().item(),0)

    def test_ffn_dimensions_validated(self):
        for width in (0,3):
            with self.assertRaises(ValueError): gated_ffn(t([[1,2]]),torch.eye(2),torch.eye(2),torch.eye(2),width)

    def test_ple_preparation_scalar_oracle(self):
        table=t([[[1,2]],[[3,4]]]); e=t([[2,-1]])
        projection=t([[[1,0],[0,2]]])
        result=ple_prepare(torch.tensor([1]),table,e,projection)
        p=rms_list([math.sqrt(2),-math.sqrt(2)])
        expected=[(3*math.sqrt(2)+p[0])/math.sqrt(2),(4*math.sqrt(2)+p[1])/math.sqrt(2)]
        torch.testing.assert_close(result[0,0],t(expected),atol=1e-14,rtol=1e-14)

    def test_ple_repeated_id_lookup_and_context(self):
        table=t([[[1,2]],[[3,4]]]); e=t([[1,2],[1,2]])
        result=ple_prepare(torch.tensor([1,1]),table,e,t([[[1,0],[0,1]]]))
        torch.testing.assert_close(result[0],result[1])
        routes=t([[[1,2],[-2,1]],[[0,0],[0,0]]])
        output,delta=ple_inject(routes,result[:,0],torch.eye(2,dtype=torch.float64),torch.eye(2,dtype=torch.float64),t([1,1]))
        torch.testing.assert_close(output[0],routes[0])
        self.assertGreater((delta[0]-delta[1]).abs().max().item(),.1)
        torch.testing.assert_close(output[1],delta)

    def test_ple_table_gradient_only_selected_rows(self):
        table=t([[[1,2]],[[3,4]],[[2,3]]]).requires_grad_()
        ple_prepare(torch.tensor([1]),table,t([[1,2]]),t([[[1,0],[0,1]]])).sum().backward()
        torch.testing.assert_close(table.grad[1],torch.ones_like(table.grad[1])) # sqrt(P)/sqrt(2), P=2
        self.assertEqual(table.grad[[0,2]].abs().sum().item(),0)

    def test_ple_invalid_token_rejected(self):
        with self.assertRaises(ValueError): ple_prepare(torch.tensor([-1]),t([[[1,2]]]),t([[1,2]]),t([[[1,0],[0,1]]]))

    def test_classic_altup_hand_result(self):
        output,pred,act=classic_altup(t([[1,2],[3,-1]]),t([[1,.5],[-.25,1]]),t([.5,2]),lambda z:2*z)
        torch.testing.assert_close(pred,t([[2.5,1.5],[2.75,-1.5]]))
        torch.testing.assert_close(act,t([2,4]))
        torch.testing.assert_close(output,t([[2.25,2.75],[1.75,3.5]]))
        self.assertFalse(torch.equal(output[0],act))

    def test_classic_active_gain_one(self):
        output,_,act=classic_altup(t([[1,2],[3,-1]]),t([[1,.5],[-.25,1]]),t([1,2]),lambda z:2*z)
        torch.testing.assert_close(output[0],act)

    def test_gemma_altup_independent_scalar_oracle(self):
        x=t([[[1,-2]],[[.3,.5]]])
        r=t([[.4,.2],[-.1,.3]])
        p=t([[.2,.1],[.3,-.2],[-.1,.4],[.1,.2]])
        c=t([[.2,.3],[-.1,.2]])
        actual=gemma_altup(x,r,p,c,lambda z:2*z)[0][:,0]
        def route(z):
            zz=rms_list(z)
            return [math.tanh(sum(r[i,j].item()*zz[j]/2 for j in range(2))) for i in range(2)]
        features=route(x[0,0].tolist())
        coefs=[[sum(p[i*2+j,a].item()*features[a] for a in range(2)) for j in range(2)] for i in range(2)]
        pred=[[x[i,0,d].item()+sum(coefs[i][j]*x[j,0,d].item() for j in range(2)) for d in range(2)] for i in range(2)]
        activated=[2*v for v in pred[0]]
        f=route(activated)
        gains=[1+sum(c[i,j].item()*f[j] for j in range(2)) for i in range(2)]
        expected=[[pred[i][d]+gains[i]*(activated[d]-pred[0][d]) for d in range(2)] for i in range(2)]
        torch.testing.assert_close(actual,t(expected),atol=1e-13,rtol=1e-13)

    def test_gemma_predictor_zero_corrector_zero(self):
        x=t([[[1,2]],[[3,4]]])
        calls=[]
        def expensive(z): calls.append(z.clone()); return z+1
        out,pred,act,_,gains=gemma_altup(x,t([[1,0],[0,1]]),torch.zeros(4,2,dtype=torch.float64),torch.zeros(2,2,dtype=torch.float64),expensive)
        self.assertEqual(len(calls),1)
        torch.testing.assert_close(pred,x);torch.testing.assert_close(out,x+1)
        torch.testing.assert_close(gains,torch.ones_like(gains))

    def test_gemma_altup_gradcheck(self):
        x=t([[[.2,.4]],[[.3,-.1]]]).requires_grad_()
        r=t([[.4,.2],[-.1,.3]]);p=t([[.2,.1],[.3,-.2],[-.1,.4],[.1,.2]]);c=t([[.2,.3],[-.1,.2]])
        self.assertTrue(torch.autograd.gradcheck(lambda z:gemma_altup(z,r,p,c,lambda v:v+v.tanh())[0],(x,),eps=1e-6,atol=1e-5))

    def test_lowrank_explicit_matrix(self):
        x=t([[1,2,3]]);u=t([[.2,.4,-.1]]);v=t([[.3],[-.2],[.1]])
        torch.testing.assert_close(low_rank_delta(x,u,v),x@(v@u).T,atol=1e-15,rtol=1e-15)

    def test_laurel_plain_is_linear_normed_is_not(self):
        x=t([[1,2,3]]);y=t([[2,-1,1]]);u=t([[.2,.4,-.1]]);v=t([[.3],[-.2],[.1]])
        torch.testing.assert_close(laurel_residual(x+y,u,v),laurel_residual(x,u,v)+laurel_residual(y,u,v))
        self.assertGreater((laurel_residual(x+y,u,v,True)-laurel_residual(x,u,v,True)-laurel_residual(y,u,v,True)).abs().max().item(),.1)

    def test_laurel_one_zero_factor_can_learn(self):
        u=t([[1,2]]).requires_grad_();v=t([[0],[0]]).requires_grad_()
        laurel_residual(t([[1,1]]),u,v).sum().backward()
        torch.testing.assert_close(u.grad,t([[0,0]]));torch.testing.assert_close(v.grad,t([[3],[3]]))

    def test_laurel_both_zero_factors_no_first_gradient(self):
        u=t([[0,0]]).requires_grad_();v=t([[0],[0]]).requires_grad_()
        laurel_residual(t([[1,1]]),u,v).sum().backward()
        self.assertEqual(u.grad.abs().sum().item()+v.grad.abs().sum().item(),0)

    def test_laurel_normalized_gradcheck(self):
        x=t([[.1,.2,.3]]).requires_grad_();u=t([[.2,.4,-.1]]).requires_grad_();v=t([[.3],[-.2],[.1]]).requires_grad_()
        self.assertTrue(torch.autograd.gradcheck(lambda a,b,c:laurel_residual(a,b,c,True),(x,u,v),eps=1e-6,atol=1e-5))

    def test_rms_zero_is_finite(self):
        torch.testing.assert_close(rms(torch.zeros(3,dtype=torch.float64)),torch.zeros(3,dtype=torch.float64))
        with self.assertRaises(ValueError):rms(t([1,2]),0)

    def test_kv_sources_last_matching_pre_share(self):
        kinds=["local","local","global","local","global","local"]
        self.assertEqual(kv_sources(kinds,3),[0,1,2,1,2,1])
        with self.assertRaises(ValueError):kv_sources(["local","global"],1)

    def test_kv_capacity_manual_bytes(self):
        result=kv_capacity(["local","global","local","global"],2,10,3,2,1,4,2)
        self.assertEqual(result["bytes"],2*2*1*4*2*(3+10))
        self.assertEqual(result["GiB"],result["bytes"]/(1024**3))

    def test_kv_gemma_condition(self):
        kinds=["global" if (i+1)%5==0 else "local" for i in range(35)]
        self.assertEqual(kv_capacity(kinds,20,32768,512,1,2,256,2)["MiB"],272)
        self.assertEqual(kv_capacity(kinds,35,32768,512,1,2,256,2)["MiB"],476)
        self.assertEqual(kv_sources(kinds,20)[20:],[18,18,18,18,19]*3)

    def test_storage_view_not_compaction(self):
        x=torch.ones(2,8,2,dtype=torch.float64);tail=x[:,-2:]
        self.assertEqual(tail.numel()*tail.element_size(),64)
        self.assertEqual(tail.untyped_storage().nbytes(),256)
        self.assertEqual(tail.clone().untyped_storage().nbytes(),64)

    def test_causal_read_scalar_probability(self):
        out,p=causal_read(t([[0],[1]]),t([[0],[1]]),t([[2],[4]]))
        torch.testing.assert_close(out,t([[2],[(2+4*math.e)/(1+math.e)]]),atol=1e-14,rtol=1e-14)
        self.assertEqual(p[0,1].item(),0)

    def test_shared_kv_different_queries(self):
        k=t([[1],[2]]);v=t([[0],[4]])
        a,_=causal_read(t([[1]]),k,v,torch.tensor([1]));b,_=causal_read(t([[-1]]),k,v,torch.tensor([1]))
        self.assertGreater((a-b).abs().item(),1)

    def test_tail_enough_for_last_query_not_prefill(self):
        q=t([[1],[2],[3]]);k=t([[1],[2],[3]]);v=t([[0],[1],[4]])
        full,_=causal_read(q,k,v,window=2)
        last,_=causal_read(q[-1:],k[-2:],v[-2:],torch.tensor([2]),torch.tensor([1,2]),2)
        torch.testing.assert_close(last[0],full[-1])
        with self.assertRaises(ValueError):causal_read(q,k[-2:],v[-2:],k_positions=torch.tensor([1,2]),window=2)

    def test_capacity_invalid_dimensions(self):
        with self.assertRaises(ValueError):kv_capacity(["local"],1,0,3,1,1,2,2)


if __name__=="__main__":
    torch.set_num_threads(1)
    unittest.main(verbosity=2)
