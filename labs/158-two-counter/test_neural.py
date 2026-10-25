import copy,json,math,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import torch
from counter_io import VERSION,TOKEN_ID,policy,encode_input
from neural_model import CounterDecoder,DEFAULT_ARCH,token_loss_sum
from neural_data import examples,collate,dataset,CONDITIONS
from neural_infer import infer_one,NeuralProducer
from neural_train import Sampler,Lease,lr_at,DEFAULT_CONFIG,validate_config,shapes
from neural_state import save_state,load_state,tree_hash,replace_with_retry

REGISTRY=[];BACKWARDS=0
original_init=CounterDecoder.__init__;original_backward=torch.Tensor.backward
def counted_init(self,*args,**kwargs):original_init(self,*args,**kwargs);REGISTRY.append(self)
def counted_backward(self,*args,**kwargs):
    global BACKWARDS
    BACKWARDS+=1;return original_backward(self,*args,**kwargs)
CounterDecoder.__init__=counted_init;torch.Tensor.backward=counted_backward
torch.set_num_threads(1);torch.use_deterministic_algorithms(True)

def example_task():return {'id':'n','version':VERSION,'initial':[2,4],'operations':['ADD0_3','SWAP','SUM0'],'registers':['A','B']}
def training_records():
    from counter_io import input_hash
    task=example_task();truth={'id':task['id'],'input_hash':input_hash(task),'states':[[5,4],[4,5],[9,5]],'final':[9,5,4]}
    return examples(task,truth)

class NeuralTests(unittest.TestCase):
    def setUp(self):torch.manual_seed(17)
    def test_shape_count_and_expanded_queries(self):
        model=CounterDecoder();self.assertEqual(sum(p.numel() for p in model.parameters()),25312)
        self.assertEqual({k:tuple(v.shape) for k,v in model.state_dict().items()},shapes(DEFAULT_ARCH))
        self.assertEqual(tuple(model.blocks[0].attention.q.weight.shape),(64,32));self.assertEqual(tuple(model.blocks[0].attention.k.weight.shape),(16,32))
    def test_causal_future_independence(self):
        m=CounterDecoder().eval();x=torch.tensor([[1,5,23,25,26]])
        with torch.no_grad():a,_=m(x);x[0,-1]=31;b,_=m(x)
        self.assertTrue(torch.equal(a[:,:-1],b[:,:-1]))
    def test_cache_full_and_multi_token_append(self):
        m=CounterDecoder().eval();x=torch.tensor([[1,5,23,25,26,27]])
        with torch.no_grad():
            full,_=m(x);_,cache=m(x[:,:3],use_cache=True);last,cache=m(x[:,3:],past=cache,use_cache=True)
        self.assertTrue(torch.allclose(last,full[:,3:],atol=1e-6,rtol=0));self.assertEqual(tuple(cache[0][0].shape),(1,2,6,8))
    def test_right_padding_does_not_change_valid_logits(self):
        m=CounterDecoder().eval();records=training_records();x,y,mask,n=collate(records)
        with torch.no_grad():a,_=m(x,key_mask=mask)
        for i,r in enumerate(records):
            one,_,valid,_=collate([r])
            with torch.no_grad():b,_=m(one,key_mask=valid)
            self.assertTrue(torch.allclose(a[i,:one.shape[1]],b[0],atol=1e-6,rtol=0))
    def test_prompt_prefill_and_padding_loss_mask(self):
        records=training_records();x,y,mask,n=collate(records)
        self.assertEqual([r['condition'] for r in records],list(CONDITIONS));self.assertEqual(n,sum(len(r['target']) for r in records))
        for i,r in enumerate(records):
            start=len(r['prompt'])-1
            self.assertTrue(bool(y[i,:start].eq(-100).all()));self.assertEqual(y[i,start:start+len(r['target'])].tolist(),r['target'])
        self.assertEqual(records[3]['prompt'][-2:],[TOKEN_ID['THINK'],TOKEN_ID['ENDTHINK']])
        self.assertEqual(records[3]['target'][0],TOKEN_ID['ANSWER'])
    def test_masked_CE_exact_uniform_and_gradient(self):
        _,labels,_,n=collate(training_records());logits=torch.zeros((*labels.shape,38),requires_grad=True)
        loss=token_loss_sum(logits,labels);self.assertAlmostEqual(float(loss.detach()),n*math.log(38),places=4)
        loss.backward();self.assertTrue(bool(logits.grad[labels.eq(-100)].eq(0).all()))
    def test_microbatch_uses_common_token_denominator(self):
        a=CounterDecoder().eval();b=CounterDecoder().eval();b.load_state_dict(a.state_dict());records=training_records()
        x,y,mask,n=collate(records);logits,_=a(x,key_mask=mask);whole=token_loss_sum(logits,y)/n;whole.backward()
        micro=0.
        for r in records:
            x,y,mask,_=collate([r]);logits,_=b(x,key_mask=mask);loss=token_loss_sum(logits,y)/n;micro+=float(loss.detach());loss.backward()
        self.assertAlmostEqual(float(whole.detach()),micro,places=6)
        for p,q in zip(a.parameters(),b.parameters()):self.assertTrue(torch.allclose(p.grad,q.grad,atol=5e-7,rtol=0))
    def test_dropout_training_finite(self):
        m=CounterDecoder().train();x,y,mask,n=collate(training_records());logits,_=m(x,key_mask=mask);(token_loss_sum(logits,y)/n).backward()
        self.assertTrue(all(p.grad is not None and bool(torch.isfinite(p.grad).all()) for p in m.parameters()))
    def test_sampler_cross_epoch_restore(self):
        a=Sampler(7,17);a.take(5);state=a.state();b=Sampler(7,99);b.restore(state)
        self.assertEqual(a.take(20),b.take(20));self.assertEqual(tree_hash(a.state()),tree_hash(b.state()))
        broken=copy.deepcopy(state);broken['cursor']=4
        with self.assertRaises(ValueError):b.restore(broken)
    def test_total_horizon_schedule(self):
        full=[lr_at(i,12,2,.0003) for i in range(12)]
        self.assertEqual(full,full[:5]+[lr_at(i,12,2,.0003) for i in range(5,12)])
        self.assertNotEqual(full[:5],[lr_at(i,5,2,.0003) for i in range(5)])
    def test_context_and_bad_config(self):
        m=CounterDecoder()
        for x in [torch.zeros((1,513),dtype=torch.long),torch.tensor([[38]]),torch.ones((1,1))]:
            with self.assertRaises(ValueError):m(x)
        bad=copy.deepcopy(DEFAULT_CONFIG);bad['architecture']['max_context']=128
        with self.assertRaises(ValueError):validate_config(bad)
    def test_prefill_not_duplicated_and_forced_consumed(self):
        task=example_task();m=CounterDecoder().eval();inputs=[]
        hook=m.register_forward_pre_hook(lambda module,args:inputs.append(args[0].tolist()))
        out,work=infer_one(m,task,policy('S',0,1));self.assertEqual(inputs[0][0],encode_input(task,policy('S',0,1)))
        self.assertEqual(work['prefill_tokens'],2);inputs.clear()
        out,work=infer_one(m,task,policy('F',0,1));self.assertEqual(inputs[0][0],encode_input(task,policy('F',0,1))+[TOKEN_ID['ANSWER']])
        self.assertEqual(work['forced_tokens'],1);self.assertTrue(all('logprob' not in e for e in out['events'] if e['kind']=='forced'));hook.remove()
    def test_cache_consumes_extra_forced_ids(self):
        m=CounterDecoder().eval();producer=NeuralProducer(m,example_task(),policy('F',16));visible=(TOKEN_ID['THINK'],)
        token=producer(visible);before=dict(m.work);producer(visible+(token,TOKEN_ID['ENDTHINK'],TOKEN_ID['ANSWER']))
        self.assertEqual(m.work['input_token_positions']-before['input_token_positions'],3)
    def test_cached_uncached_generated_ids_and_logprob(self):
        m=CounterDecoder().eval();a,wa=infer_one(m,example_task(),policy('U',max_new_tokens=8),True);b,wb=infer_one(m,example_task(),policy('U',max_new_tokens=8),False)
        self.assertEqual([e['token_id'] for e in a['events']],[e['token_id'] for e in b['events']]);self.assertLessEqual(wa['input_token_positions'],wb['input_token_positions'])
        for p,q in zip(a['events'],b['events']):self.assertAlmostEqual(p.get('logprob',0),q.get('logprob',0),places=5)
    def test_zero_total_cap_no_neural_call(self):
        m=CounterDecoder();before=dict(m.work);out,work=infer_one(m,example_task(),policy('H',max_new_tokens=0))
        self.assertEqual(before,m.work);self.assertEqual(work['generated_tokens'],0)
    def test_atomic_integrity_and_old_commit_preserved(self):
        with tempfile.TemporaryDirectory(prefix='counter-state-test-') as temp:
            p=Path(temp)/'state.pt';first={'x':torch.tensor([1.]),'step':0};save_state(p,first);original=p.read_bytes()
            with patch('neural_state.os.replace',side_effect=PermissionError('deliberate non-retryable failure')):
                with self.assertRaises(PermissionError):save_state(p,{'x':torch.tensor([2.]),'step':1})
            self.assertEqual(p.read_bytes(),original);self.assertEqual(tree_hash(load_state(p)),tree_hash(first))
            blob=torch.load(p,weights_only=True);blob['payload']['step']=99;torch.save(blob,p)
            with self.assertRaises(ValueError):load_state(p)
    def test_directory_lease_rejects_second_writer(self):
        with tempfile.TemporaryDirectory(prefix='counter-lease-test-') as temp:
            p=Path(temp)/'run.lock'
            with Lease(p):
                with self.assertRaises(RuntimeError):
                    with Lease(p):pass

if __name__=='__main__':
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(NeuralTests))
    import sys
    report={'passed':result.wasSuccessful(),'test_methods':result.testsRun,'model_forward_calls':sum(m.work['forward_calls'] for m in REGISTRY),
     'input_token_positions':sum(m.work['input_token_positions'] for m in REGISTRY),'backward_calls':BACKWARDS,'pure_tensor_backward_calls':1,'optimizer_updates':0}
    if len(sys.argv)>1:Path(sys.argv[1]).write_text(json.dumps(report,indent=2)+'\n',encoding='utf8',newline='\n')
    print(json.dumps(report));sys.exit(0 if result.wasSuccessful() else 1)
