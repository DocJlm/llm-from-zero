"""Behavior checks with independent scalar/finite-difference oracles."""
import math
import unittest
import torch
from mechanisms import (dialogue_batch,TinyCausalNet,masked_nll,reward_pair_loss,
                        answer_logps,preference_loss,shared_scalar_update,ghost_attention_example)
from oracles import causal_logits,token_loss,preference,central_difference


class Checks(unittest.TestCase):
    def setUp(self):
        torch.set_num_threads(1)
        self.ids,self.targets,self.masks=dialogue_batch()
        self.net=TinyCausalNet()

    def test_target_shift(self):
        self.assertEqual(self.targets[0].tolist(),[2,3,4,5,6,2,7,4,8,6])
        self.assertEqual(self.targets[self.masks['assistant']].tolist(),[5,6,8,6,10,6])

    def test_final_answer_mask(self):
        self.assertEqual(self.targets[self.masks['last_assistant']].tolist(),[8,6,10,6])

    def test_ghost_format(self):
        g=ghost_attention_example()
        self.assertEqual(g['synthetic_generation_tokens'].count('说短句'),2)
        self.assertEqual(g['training_tokens'].count('说短句'),1)
        self.assertEqual(g['inference_prompt'].count('说短句'),1)
        self.assertEqual([g['training_tokens'][i+1] for i,m in enumerate(g['next_token_mask']) if m],['答乙','END'])

    def test_scalar_network_oracle(self):
        actual=self.net(self.ids)
        expected=causal_logits(self.ids.tolist(),self.net.embedding.weight.tolist(),self.net.output.weight.tolist())
        torch.testing.assert_close(actual,torch.tensor(expected,dtype=torch.float64),atol=1e-15,rtol=1e-14)

    def test_future_cannot_change_past(self):
        alt=self.ids.clone();alt[0,7]=10
        torch.testing.assert_close(self.net(alt)[0,:7],self.net(self.ids)[0,:7],atol=0,rtol=0)

    def test_weighted_nll(self):
        logits=self.net(self.ids)
        actual,values=masked_nll(logits,self.targets,self.masks['assistant'])
        oracle=token_loss(logits.tolist(),self.targets.tolist(),self.masks['assistant'].tolist())
        self.assertAlmostEqual(actual.item(),oracle,14)
        self.assertNotAlmostEqual(actual.item(),sum(values[i][self.masks['assistant'][i]].mean().item() for i in range(2))/2,5)

    def test_padding_does_not_dilute(self):
        logits=self.net(self.ids);mask=self.masks['assistant']
        before=masked_nll(logits,self.targets,mask)[0]
        after=masked_nll(torch.cat([logits,torch.zeros(2,5,12,dtype=torch.float64)],1),
                         torch.cat([self.targets,torch.zeros(2,5,dtype=torch.long)],1),
                         torch.cat([mask,torch.zeros(2,5,dtype=torch.bool)],1))[0]
        self.assertEqual(before.item(),after.item())

    def test_empty_mask_rejected(self):
        with self.assertRaises(ValueError):masked_nll(self.net(self.ids),self.targets,torch.zeros_like(self.targets,dtype=torch.bool))

    def test_bad_contract(self):
        with self.assertRaises(ValueError):masked_nll(self.net(self.ids),self.targets,self.masks['assistant'].float())
        bad=self.targets.clone();bad[0,0]=12
        with self.assertRaises(ValueError):masked_nll(self.net(self.ids),bad,self.masks['assistant'])

    def test_masked_logit_not_zero_input_gradient(self):
        logits=self.net(self.ids);logits.retain_grad()
        masked_nll(logits,self.targets,self.masks['assistant'])[0].backward()
        self.assertEqual(logits.grad[~self.masks['assistant']].abs().max().item(),0)
        self.assertGreater(self.net.embedding.weight.grad[3].norm().item(),.01)

    def test_embedding_gradient_finite_difference(self):
        masked_nll(self.net(self.ids),self.targets,self.masks['assistant'])[0].backward()
        actual=self.net.embedding.weight.grad[3,0].item()
        embedding=self.net.embedding.weight.detach().tolist();weights=self.net.output.weight.detach().tolist()
        original=embedding[3][0]
        def objective(value):
            embedding[3][0]=value
            out=causal_logits(self.ids.tolist(),embedding,weights)
            return token_loss(out,self.targets.tolist(),self.masks['assistant'].tolist())
        self.assertAlmostEqual(actual,central_difference(objective,original),8)

    def test_true_network_step(self):
        before=masked_nll(self.net(self.ids),self.targets,self.masks['assistant'])[0];before.backward()
        with torch.no_grad():
            for p in self.net.parameters():p-=.3*p.grad
        self.assertLess(masked_nll(self.net(self.ids),self.targets,self.masks['assistant'])[0].item(),before.item())

    def test_margin_gradient(self):
        for margin in [0.,.5,1.]:
            gap=torch.tensor(.8,dtype=torch.float64,requires_grad=True)
            reward_pair_loss(gap,0.,margin).backward()
            self.assertAlmostEqual(gap.grad.item(),-1/(1+math.exp(.8-margin)),14)

    def test_margin_extremes(self):
        for d in [-1000.,1000.]:self.assertTrue(torch.isfinite(reward_pair_loss(torch.tensor(d),0.,1.)))
        with self.assertRaises(ValueError):reward_pair_loss(torch.tensor(0.),0.,-1.)

    def test_preference_scalar_oracle(self):
        policy=torch.tensor([[.2,-.1,.4],[.3,.1,-.2],[-.4,.2,.1]],dtype=torch.float64)
        reference=policy/2
        for fmt in [False,True]:
            self.assertAlmostEqual(preference_loss(policy,reference,include_format=fmt)[0].item(),
                                   preference(policy.tolist(),reference.tolist(),include_format=fmt),14)

    def test_format_perturbation(self):
        r=torch.zeros(3,3,dtype=torch.float64);p=r.clone();p[1,0]=3
        self.assertEqual(preference_loss(r,r,alpha=0)[0].item(),preference_loss(p,r,alpha=0)[0].item())
        self.assertLess(preference_loss(p,r,alpha=0,include_format=True)[0].item(),preference_loss(r,r,alpha=0,include_format=True)[0].item())

    def test_reference_detached(self):
        p=torch.zeros(3,3,dtype=torch.float64,requires_grad=True);r=p.clone().detach().requires_grad_()
        preference_loss(p,r)[0].backward()
        self.assertIsNone(r.grad);self.assertEqual(p.grad[1:].abs().sum().item(),0)

    def test_preference_gradient_finite_difference(self):
        p=torch.tensor([[.2,-.1,.4],[.3,.1,-.2],[-.4,.2,.1]],dtype=torch.float64,requires_grad=True)
        r=torch.zeros(3,3,dtype=torch.float64);preference_loss(p,r)[0].backward()
        data=p.detach().tolist()
        def objective(v):
            data[0][0]=v;return preference(data,r.tolist())
        self.assertAlmostEqual(p.grad[0,0].item(),central_difference(objective,.2),8)

    def test_preference_step(self):
        p=torch.zeros(3,3,dtype=torch.float64,requires_grad=True);r=p.detach().clone()
        loss=preference_loss(p,r)[0];loss.backward()
        self.assertLess(preference_loss(p.detach()-.5*p.grad,r)[0].item(),loss.item())

    def test_relative_preference_counterexample(self):
        pure=shared_scalar_update(0);anchored=shared_scalar_update(.2)
        self.assertGreater(pure['after_log_odds'],0)
        self.assertLess(pure['after_probabilities'][0],1/3)
        self.assertGreater(anchored['after_probabilities'][0],1/3)

    def test_invalid_preference_parameters(self):
        p=torch.zeros(3,3)
        with self.assertRaises(ValueError):preference_loss(p,p,beta=0)
        with self.assertRaises(ValueError):answer_logps(torch.zeros(3,2))


if __name__=='__main__':unittest.main(verbosity=2)
