import copy,itertools,json,random,sys,tempfile,unittest
from pathlib import Path
from collections import Counter
import torch
from neural_model import ARCH,BOS,RouteNet,VOCAB,encode_task,generate,pad,state_hash,support,tensors
from neural_objectives import advantages,ppo_terms,reduction_weights,selected_and_entropy
from neural_state import load_state,save_state,tree_hash
from neural_train import Sampler,lr_at,validate_config,update_actor_critic,sample_rollout
from route_io import read_jsonl,write_json

HERE=Path(__file__).resolve().parent
MODELS=[];COUNTS=Counter()
def model(kind='actor'):
    net=RouteNet(kind);MODELS.append(net);return net
def backward(loss):loss.backward();COUNTS['backward_calls']+=1


class NeuralTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        torch.set_num_threads(2);torch.use_deterministic_algorithms(True)
        cls.tasks=read_jsonl(HERE/'data-v1/diagnostic/train/inputs.jsonl')
        cls.truth=read_jsonl(HERE/'data-v1/diagnostic/train/truth.jsonl')
        cls.config=json.loads((HERE/'configs/diagnostic-ppo-exact.json').read_text(encoding='utf8'))

    def setUp(self):torch.manual_seed(317)

    def test_input_is_invariant_to_identity_and_edge_order(self):
        t=self.tasks[0];other=copy.deepcopy(t);other['id']='different';other['edges'].reverse();other['nodes'].reverse()
        self.assertEqual(encode_task(t),encode_task(other));self.assertLessEqual(len(encode_task(t)),256)
        other['goal'],other['start']=other['start'],other['goal'];self.assertNotEqual(encode_task(t),encode_task(other))

    def test_decoder_future_cannot_change_prefix_predictions(self):
        t=self.tasks[0];m=model();source=pad([encode_task(t)],0)
        a=torch.tensor([[BOS,0,1,2]]);b=torch.tensor([[BOS,0,9,8]])
        with torch.no_grad():x=m(source,a);y=m(source,b)
        torch.testing.assert_close(x[:,:2],y[:,:2],atol=1e-6,rtol=1e-6)
        self.assertFalse(torch.equal(x[:,2:],y[:,2:]))

    def test_encoder_padding_does_not_change_valid_output(self):
        m=model();src=pad([encode_task(self.tasks[0])],0);prefix=torch.tensor([[BOS,0]])
        with torch.no_grad():a=m(src,prefix);b=m(torch.nn.functional.pad(src,(0,7)),prefix)
        torch.testing.assert_close(a,b,atol=2e-6,rtol=2e-6)

    def test_sft_token_mask_and_gradient(self):
        m=model();ts=self.tasks[:2];acts=[x['reference_actions'] for x in self.truth[:2]];src,prefix,labels=tensors(ts,acts)
        chosen,entropy,valid=selected_and_entropy(m(src,prefix),ts,labels)
        self.assertEqual(int(valid.sum()),sum(map(len,acts)));self.assertTrue(torch.isfinite(entropy).all())
        loss=-chosen[valid].mean();backward(loss)
        self.assertTrue(all(p.grad is None or torch.isfinite(p.grad).all() for p in m.parameters()))
        self.assertGreater(float(m.head.weight.grad.norm()),0.)

    def test_accumulated_token_gradient_matches_full_batch(self):
        m=model();other=model();other.load_state_dict(m.state_dict());ts=self.tasks[:2];acts=[x['reference_actions'] for x in self.truth[:2]]
        total=sum(map(len,acts));src,prefix,labels=tensors(ts,acts);lp,_,mask=selected_and_entropy(m(src,prefix),ts,labels)
        backward(-lp[mask].sum()/total)
        for t,a in zip(ts,acts):
            s,p,l=tensors([t],[a]);lp,_,mask=selected_and_entropy(other(s,p),[t],l);backward(-lp[mask].sum()/total)
        for p,q in zip(m.parameters(),other.parameters()):torch.testing.assert_close(p.grad,q.grad,atol=5e-6,rtol=3e-4)

    def test_sampling_rng_restore_and_support(self):
        m=model();rng=torch.Generator().manual_seed(33);before=rng.get_state();t=self.tasks[0]
        first=generate(m,t,rng=rng);rng.set_state(before);second=generate(m,t,rng=rng)
        self.assertEqual(first,second);self.assertLessEqual(len(first['actions']),t['max_actions'])
        self.assertTrue(all(a in t['nodes']+['STOP'] for a in first['actions']))

    def test_policy_replay_probability_and_value_warmup_freeze(self):
        actor=model();critic=model('critic');rng=torch.Generator().manual_seed(21)
        roll=sample_rollout(actor,critic,self.tasks[:2],rng,self.config,0)
        self.assertLess(max(r['replay_max_error'] for r in roll['rows']),3e-5)
        old=state_hash(actor.state_dict());aopt=torch.optim.AdamW(actor.parameters());vopt=torch.optim.AdamW(critic.parameters())
        result=update_actor_critic(actor,critic,aopt,vopt,roll,self.config,value_only=True)
        COUNTS['backward_calls']+=result['backward_calls'];COUNTS['test_critic_updates']+=1
        self.assertEqual(old,state_hash(actor.state_dict()))

    def test_gae_mc_and_short_length(self):
        for values in [[.3],[.2,.7],[.1,.3,-.2,.5]]:
            a,returns=advantages(1.,values,1.)
            for x,v in zip(a,values):self.assertAlmostEqual(x+v,1.)
            self.assertEqual(returns,[1.]*len(values))
            a,_=advantages(1.,values,1-1/len(values));self.assertTrue(all(torch.isfinite(torch.tensor(a))))
        for args in [(1.,[],.9),(1.,[0.],-1.),(float('nan'),[0.],.9)]:
            with self.assertRaises(ValueError):advantages(*args)

    def test_clipping_gradient_and_denominators(self):
        # Direct PPO objective derivatives independently of softmax parameterization.
        ratios=torch.tensor([1.,1.6,.6,1.6],requires_grad=True);adv=torch.tensor([1.,1.,-1.,-1.])
        loss=-torch.minimum(ratios*adv,ratios.clamp(.8,1.2)*adv).sum();backward(loss)
        torch.testing.assert_close(ratios.grad,torch.tensor([-1.,0.,0.,1.]))
        self.assertEqual(reduction_weights([2,6],'token'),[.125,.125])
        self.assertEqual(reduction_weights([2,6],'response'),[.25,1/12])

    def test_sampler_recovery_mid_epoch_and_initial_state(self):
        a=Sampler(7,17);b=Sampler(7,19);b.restore(a.state());self.assertEqual(a.take(3),b.take(3))
        b.restore(a.state());self.assertEqual(a.take(13),b.take(13))
        corrupt=a.state();corrupt['order']=[0]*7
        with self.assertRaises(ValueError):b.restore(corrupt)

    def test_checkpoint_integrity_and_safe_loading(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'state.pt';data={'rng':random.getstate(),'tensor':torch.arange(3),'schedule':{'total':12,'step':5}}
            save_state(p,data);self.assertEqual(tree_hash(data),tree_hash(load_state(p)))
            raw=torch.load(p,weights_only=True);raw['payload']['schedule']['step']=6;torch.save(raw,p)
            with self.assertRaises(ValueError):load_state(p)

    def test_registered_budget_and_learning_rate(self):
        for p in (HERE/'configs').glob('*.json'):validate_config(json.loads(p.read_text(encoding='utf8')))
        self.assertEqual(lr_at(0,12,2,.001),.0005);self.assertNotEqual(lr_at(4,5,2,.001),lr_at(4,12,2,.001))
        bad=dict(self.config,total_steps=True)
        with self.assertRaises(ValueError):validate_config(bad)


if __name__=='__main__':
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(NeuralTests))
    calls=Counter()
    for m in MODELS:calls.update(m.calls)
    summary={'test_methods':result.testsRun,'failures':len(result.failures),'errors':len(result.errors),'model_calls':dict(calls),'operations':dict(COUNTS)}
    if len(sys.argv)>1:write_json(sys.argv[1],summary)
    print(json.dumps(summary));sys.exit(0 if result.wasSuccessful() else 1)
