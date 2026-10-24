from pathlib import Path
import ast,hashlib,json,numpy as np,torch
from functools import lru_cache
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
name='.references/hunyuan-video-code-v1/video15/hyvideo/models/transformers/modules/ssta_attention.py'
source=(R/name).read_bytes();digest=hashlib.sha256(source).hexdigest()
row=next(x for x in json.loads((R/'research/hunyuan-video-code-v1/cache-file-index.json').read_bytes()) if x['path']==name)
assert digest==row['sha256']
tree=ast.parse(source);function=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='create_sta_3d_mask_optimize')
scope={'np':np,'torch':torch,'lru_cache':lru_cache};exec(compile(ast.Module(body=[function],type_ignores=[]),name,'exec'),scope)
rows=[]
for width in [1,3,5]:
    mask=scope[function.name]('1_1_9','1_1_1',f'1_1_{width}')
    assert mask.shape==(9,9)
    for query in range(9):rows.append({'query':query,'width':width,'allowed':mask[query].nonzero().flatten().tolist()})
report={'kind':'actual fixed upstream STA function with its standard-library lru_cache decorator, one-dimensional special case; no QK scoring or GPU kernel','source':name,'sha256':digest,'read_ranges_rechecked':[[322,372]],'new_full_read_credit':0,'function_calls':3,'rows':rows,'new_neural_calls':0}
(D/'interactive-reference.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print({'passed':True,'actual_function_calls':3,'rows':27,'source_sha256':digest})
