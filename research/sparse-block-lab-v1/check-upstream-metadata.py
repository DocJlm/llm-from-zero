"""Execute reviewed metadata-only functions on CPU; never import CUDA kernel module."""
from pathlib import Path
from typing import Optional
import ast,hashlib,json,torch
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/minimax-msa-interface-v1'
p=C/'interface.py';tree=ast.parse(p.read_text(encoding='utf8'))
names={'_validate_cu_seqlens','_validate_csr_varlen_inputs'}
nodes=[x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name in names];assert len(nodes)==2
ns={'torch':torch,'Optional':Optional,'_SUPPORTED_FWD_DTYPES':(torch.bfloat16,torch.float8_e4m3fn),'_SUPPORTED_SPARSE_TOPK':(4,8,16,32)}
exec(compile(ast.Module(body=nodes,type_ignores=[]),str(p),'exec'),ns)
q=torch.zeros(3,64,128,dtype=torch.bfloat16);k=torch.zeros(2,4,128,128,dtype=torch.bfloat16);v=k.clone()
args={'q':q,'k':k,'v':v,'k2q_row_ptr':torch.zeros(4,3,dtype=torch.int32),'k2q_q_indices':torch.full((4,12),-1,dtype=torch.int32),'topK':4,'blk_kv':128,'page_table':torch.tensor([[0,1]],dtype=torch.int32),'cu_seqlens_q':torch.tensor([0,3],dtype=torch.int32),'cu_seqlens_k':torch.tensor([0,129],dtype=torch.int32),'seqused_k':torch.tensor([129],dtype=torch.int32)}
result=ns['_validate_csr_varlen_inputs'](**args);assert result==(1,4)
reject=[]
for name,changes in [('fp16_QKV',{'q':q.half(),'k':k.half(),'v':v.half()}),('page64_block128',{'k':torch.zeros(3,4,64,128,dtype=torch.bfloat16),'v':torch.zeros(3,4,64,128,dtype=torch.bfloat16)}),('README_paged_layout',{'k':k.permute(0,2,1,3),'v':v.permute(0,2,1,3)}),('wrong_head_dim',{'q':q[:,:,:64]})]:
    try:ns['_validate_csr_varlen_inputs'](**{**args,**changes})
    except (ValueError,TypeError,NotImplementedError) as e:reject.append({'case':name,'exception':type(e).__name__,'message':str(e)})
    else:raise AssertionError(name)
f=next(x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name=='sparse_atten_func')
required=[a.arg for a,d in zip(f.args.kwonlyargs,f.args.kw_defaults) if d is None]
assert 'cu_seqlens_k' in required
report={'passed':True,'source_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'functions':[{'name':n.name,'first_line':n.lineno,'last_line':n.end_lineno} for n in nodes],
 'scope':'Extracted metadata validation only on CPU;not sparse_atten_func execution orGPUkernels','paged_with_both_metadata_accepted':True,'required_keywords':required,'expected_rejections':reject,'torch':torch.__version__,'model_forwards':0,'GPU_calls':0}
(D/'upstream-metadata-check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps({'passed':True,'positive':1,'negative':len(reject),'GPU_calls':0}))
