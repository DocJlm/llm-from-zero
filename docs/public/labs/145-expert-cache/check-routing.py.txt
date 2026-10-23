import argparse,itertools,copy
from common import new_dir,write_json,require
from routing import batch_route,causal_route
def check():
 batch_count=0;causal_count=0
 for experts,n,cap in itertools.product([2,3,4],range(1,6),[1,2,3]):
  for choices in itertools.product(range(experts),repeat=n):
   scores=[[float(i==e) for i in range(experts)] for e in choices];r=batch_route(scores,[True]*n,cap)
   assert r['dropped']==max(0,n-experts*cap) and max(r['loads'])<=cap;batch_count+=1
 for mode,choices,cap,seed in itertools.product(['dropless','drop','recycle'],itertools.product(range(3),repeat=4),[0,1,2],[0,145]):
  chosen,state,trace=causal_route(list(choices),[True]*4,3,3,cap,mode,seed,'example')
  prefix=[];carry=None
  for choice in choices:
   got,carry,_=causal_route([choice],[True],3,3,cap,mode,seed,'example',carry);prefix+=got
  assert prefix==chosen and carry==state
  for cut in range(1,4):
   early,_,_=causal_route(list(choices[:cut]),[True]*cut,3,3,cap,mode,seed,'example');assert early==chosen[:cut]
  padded,st,_=causal_route([0,*choices,0],[False,*([True]*4),False],3,3,cap,mode,seed,'example');assert padded[1:-1]==chosen and st==state;causal_count+=1
 negatives=[]
 for name,args in [('NaN',([[float('nan'),0]],[True],1)),('ragged',([[1,0],[1]],[True,True],1)),('negative_capacity',([[1,0]],[True],-1)),('bad_mask',([[1,0]],[1],1)),('empty',([],[],1))]:
  try:batch_route(*args);raise AssertionError(name)
  except ValueError:negatives.append(name)
 try:causal_route([9],[True],3,3,1,'recycle',0,'x');raise AssertionError('expert')
 except ValueError:negatives.append('invalid_expert')
 return {'passed':True,'batch_cases':batch_count,'causal_prefix_incremental_padding_cases':causal_count,'negative_cases':negatives,'batch_vs_causal_contracts_distinct':True}
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',required=True);a=p.parse_args();result=check();out=new_dir(a.out);write_json(out/'results.json',result);print(result)
if __name__=='__main__':main()
