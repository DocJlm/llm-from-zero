"""Actual neural roles and an exact-transcript replay provider. No offline truth imports."""
from copy import deepcopy
import sys,math
from runtime import require,source_identity
from online_common import online_identity
import codec
class NeuralRoles:
 def __init__(self,paths,data_identity):
  import torch
  import checkpointing as cp
  torch.set_num_threads(1);self.models={};dependencies={}
  for role,stages in {'G':['G','G-RL'],'V':['V'],'F':['F'],'PATCH':['PATCH'],'RANK':['RANK']}.items():
   model,dependency=cp.inference(paths[role],data_identity,stages)
   if role in ['PATCH','RANK']:require(cp.load(paths[role])['payload']['context']['online_source_sha256']==online_identity(),'Online role source changed')
   self.models[role]=model;dependencies[role]=dependency
  self.metadata={'mode':'neural-online-v1','training_source_sha256':source_identity(),'online_source_sha256':online_identity(),'data_identity':data_identity,'tokenizer_sha256':codec.IDENTITY,'python':list(sys.version_info[:3]),'torch':str(torch.__version__),'device':'cpu','threads':1,'dependencies':dependencies}
 def run(self,request):
  import torch
  from model import sample
  role=request['role'];model=self.models[{'generate':'G','verify':'V','rewrite':'F','patch':'PATCH','rank':'RANK'}[role]];prefix=request['prefix_tokens']
  if role!='rank':return sample(model,prefix,request['max_tokens'],generator=torch.Generator().manual_seed(request['seed']))
  scores=[];model.eval()
  with torch.no_grad():
   for label in range(3):
    context=list(prefix);score=0.
    for token in codec.encode(label)+[codec.EOS]:
     logits=model(torch.tensor([context[-256:]]))[0,-1].float();logits[[codec.PAD,codec.BOS,codec.ANSWER]]=-float('inf');score+=float(logits.log_softmax(-1)[token]);context.append(token)
    scores.append(score)
  maximum=max(scores);exps=[math.exp(x-maximum) for x in scores];probabilities=[x/sum(exps) for x in exps]
  return {'kind':'three_label_sequence_likelihood','label_logprobs':scores,'label_probabilities':probabilities,'label':max(range(3),key=lambda i:scores[i]),'input_tokens':len(prefix)*3,'output_tokens':6,'transformer_input_tokens':3*(min(256,len(prefix))+min(256,len(prefix)+1)),'tokenizer_sha256':codec.IDENTITY}
class TranscriptRoles:
 def __init__(self,metadata,records):self.metadata=deepcopy(metadata);self.records=deepcopy(records);self.cursor=0
 def run(self,request):
  require(self.cursor<len(self.records),'Transcript ended before requested call');row=self.records[self.cursor];self.cursor+=1
  require(row['request']==request,'Transcript request/order mismatch');return deepcopy(row['raw'])
 def finish(self):require(self.cursor==len(self.records),'Unused transcript calls remain')
