import argparse,copy,torch
from common import new_dir,write_json
from model import Model,DEFAULT,cache_metrics,validate_cache
def run(out):
 torch.set_num_threads(1);torch.manual_seed(145);checks=[];attempts=0
 ids=torch.tensor([[1,2,8,9,10,11,12,13,14],[0,0,1,2,15,16,17,18,19]]);valid=ids.ne(0);keys=['example-a','example-b']
 for mode in ['dropless','drop','recycle']:
  cfg={**DEFAULT,'width':32,'ffn':64,'window':4,'capacity':1,'mode':mode};m=Model(cfg).eval();measure={};results={}
  with torch.no_grad():
   full=m(ids,valid,keys)['logits'];attempts+=1
   for storage in ['shared','duplicate']:
    parts=[];cache=None
    for lo,hi in [(0,3),(3,4),(4,7),(7,9)]:
     result=m(ids[:,lo:hi],valid[:,lo:hi],keys,cache=cache,use_cache=True,storage=storage);attempts+=1;cache=result['cache'];parts.append(result['logits'])
    actual=torch.cat(parts,1);error=float((full-actual).abs().max());assert error<2e-6,(mode,storage,error);measure[storage]=cache_metrics(cache);results[storage]=actual
    path=out/(mode+'-'+storage+'-cache.pt');torch.save(cache,path);restored=torch.load(path,weights_only=True)
    a=m(torch.tensor([[20],[21]]),route_keys=keys,cache=cache,use_cache=True,storage=storage);b=m(torch.tensor([[20],[21]]),route_keys=keys,cache=restored,use_cache=True,storage=storage);attempts+=2;assert torch.equal(a['logits'],b['logits'])
   assert torch.equal(results['shared'],results['duplicate']);assert measure['shared']['unique_storage_bytes']*2==measure['duplicate']['unique_storage_bytes']
   altered=ids.clone();altered[:,-2:]=torch.tensor([[24,25],[26,27]]);future=m(altered,valid,keys)['logits'];attempts+=1;future_error=float((full[:,:-2]-future[:,:-2]).abs().max());write_json(out/'progress.json',{'forward_calls':attempts,'mode':mode,'future_max_error':future_error,'tolerance':2e-6});assert future_error<2e-6,'Future routing leakage'
  checks.append({'mode':mode,'max_full_incremental_error':error,'storage':measure,'shared_duplicate_exact':True,'restore_exact':True,'future_invariance_max_error':future_error,'float32_tolerance':2e-6})
 # Corruptions of an owned cache must fail before use.
 negatives=[];base=cache;m.eval()
 changes=[('identity',lambda c:c.update(model_sha256='wrong')),('config',lambda c:c.update(config_sha256='wrong')),('codec',lambda c:c.update(codec_sha256='wrong')),('request',lambda c:c.update(keys=['a','b'])),('storage',lambda c:c.update(storage='shared')),('length',lambda c:c.update(length=1)),('owner',lambda c:c['kv'].pop('0')),('routing_cursor',lambda c:c['routing'][0][0].update(seen=0)),('routing_capacity',lambda c:c['routing'][0][0].update(loads=[9,0,0,0])),('nonfinite',lambda c:c['kv']['0'][0].fill_(float('nan'))),('dtype',lambda c:c['kv'].update({'0':tuple(t.double() for t in c['kv']['0'])})),('extra',lambda c:c.update(extra=1))]
 for name,mutate in changes:
  c=copy.deepcopy(base);mutate(c)
  try:validate_cache(c,m,keys,'duplicate');raise AssertionError('Accepted '+name)
  except ValueError:negatives.append(name)
 return {'passed':True,'checks':checks,'cache_rejections':negatives,'forward_calls':attempts,'backward_calls':0,'optimizer_updates':0,'parameters':sum(p.numel() for p in m.parameters()),'scope':'Original width32 diagnostics; full training model width64 separately checked'}
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',required=True);a=p.parse_args();out=new_dir(a.out);r=run(out);write_json(out/'results.json',r);print(r)
if __name__=='__main__':main()
