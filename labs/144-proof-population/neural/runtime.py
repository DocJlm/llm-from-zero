"""Utilities independent of the rule-search source identity."""
from pathlib import Path
import hashlib,json,sys
HERE=Path(__file__).resolve().parent;CORE=HERE.parent
if str(CORE) not in sys.path:sys.path.insert(0,str(CORE))
from common import canonical,digest,file_sha,read,read_lines,write,write_lines,new_output
SOURCE_FILES=['runtime.py','codec.py','model.py','corpus.py','checkpointing.py','training.py','train.py','prepare.py','sample.py','rl.py']
def require(ok,message):
 if not ok:raise ValueError(message)
def integer(value,low=0,high=10**9):return type(value) is int and low<=value<=high
def source_identity():
 return digest({'neural/'+name:file_sha(HERE/name) for name in SOURCE_FILES}|{'core/'+p.name:file_sha(p) for p in sorted(CORE.glob('*.py'))})
def device_for(name,precision):
 import torch
 require(name in ['cpu','cuda'],'device must be cpu or cuda');require(precision in ['fp32','bf16','fp16'],'Unknown precision')
 if name=='cpu':require(precision=='fp32','CPU diagnostic uses fp32');return torch.device('cpu')
 require(torch.cuda.is_available(),'CUDA unavailable; install matching CUDA build and driver explicitly')
 if precision=='bf16':require(torch.cuda.is_bf16_supported(),'bf16 unavailable')
 return torch.device('cuda')
