from pathlib import Path
import ast,copy,json,types,hashlib
import torch
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-ocr-code-v1'
torch.set_num_threads(1);records=[]
def extract(path,cls,fn,name,env):
    tree=ast.parse(path.read_text(encoding='utf8'));parent=next(x for x in tree.body if isinstance(x,ast.ClassDef) and x.name==cls) if cls else tree
    node=next(x for x in parent.body if isinstance(x,ast.FunctionDef) and x.name==fn);n=copy.deepcopy(node);n.name=name;n.decorator_list=[]
    mod=ast.Module(body=[ast.ImportFrom(module='__future__',names=[ast.alias(name='annotations')],level=0),n],type_ignores=[])
    exec(compile(ast.fix_missing_locations(mod),str(path),'exec'),env)
    records.append({'path':path.relative_to(R).as_posix(),'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'node':(cls+'.' if cls else '')+fn,'lines':[node.lineno,node.end_lineno]})
native=C/'transformers/src/transformers/models/hunyuan_vl/modeling_hunyuan_vl.py';legacy=C/'ocr/train/modeling_hunyuan_vl.py';env={'torch':torch}
extract(native,'HunYuanVLRotaryEmbedding','recomposition_frequencies','recompose',env)
extract(native,None,'rotate_half','rotate_half',env)
extract(native,None,'apply_rotary_pos_emb','apply_native',env)
extract(legacy,'HunYuanVLRotaryEmbedding','forward','legacy_forward',env)
extract(legacy,None,'apply_rotary_pos_emb_xdrope','apply_legacy',env)
dim=128;sections=[16]*4
inv=1/(10000**(torch.arange(0,dim,2,dtype=torch.float32)/dim));carrier=types.SimpleNamespace(mrope_section=sections,inv_freq=inv,attention_scaling=1.0)
q=torch.linspace(-1,1,dim).reshape(1,1,1,dim);k=q.flip(-1);rows=[]
for label,axes in [('text_equal',[3,3,3,3]),('spatial_different',[11,2,1,0]),('second_image',[11,2,1,1])]:
    pos=torch.tensor(axes).reshape(4,1,1)
    freq=pos[...,None].float()*inv
    cn=env['recompose'](carrier,freq.cos());sn=env['recompose'](carrier,freq.sin())
    cl,sl=env['legacy_forward'](carrier,q,position_ids=pos.permute(1,0,2),xdrope_section=sections)
    yn,kn=env['apply_native'](q,k,cn,sn)
    yl,kl=env['apply_legacy'](q,k,cl,sl,pos.permute(1,0,2),sections)
    # Independent per-rotary-pair axis selection, with the same theta for both coordinates.
    half=dim//2;pair_axes=[axis for axis,n in enumerate(sections) for _ in range(n)]
    yr=torch.empty_like(q)
    for j,axis in enumerate(pair_axes):
        angle=axes[axis]*inv[j];a=q[...,j];b=q[...,j+half]
        yr[...,j]=a*angle.cos()-b*angle.sin();yr[...,j+half]=b*angle.cos()+a*angle.sin()
    assert torch.allclose(yl,yr,atol=1e-6)
    assert torch.allclose(yl.square().sum(-1),q.square().sum(-1),atol=1e-5)
    equal=torch.allclose(yn,yl,atol=1e-6)
    assert bool(equal)==(label=='text_equal')
    rows.append({'case':label,'axes':axes,'native_legacy_max_abs':float((yn-yl).abs().max()),'legacy_explicit_pair_max_abs':float((yl-yr).abs().max()),'input_norm2':float(q.square().sum()),'native_norm2':float(yn.square().sum()),'legacy_norm2':float(yl.square().sum()),'native_cos_half_match':bool(torch.equal(cn[...,:half],cn[...,half:]))})
assert abs(rows[1]['native_norm2']-rows[1]['input_norm2'])>1e-3
result={'passed':True,'source_methods':records,'head_dim':dim,'sections':sections,'rows':rows,'finding':'At these exact revisions the pure-Python native recomposition doubles each section length, whereas repository legacy code repeats the section list. Equal-axis text agrees; different spatial axes disagree. Native selected fallback need not preserve pre-QK-RMS Euclidean norm; legacy agrees with explicit paired rotations.','scope':'Executed selected reviewed methods on synthetic tensors only; not full HF loading, optional kernel path, released model quality, or a fix to upstream','adoption':'Do not claim the two implementations are interchangeable. Teaching implementation should state its paired-axis convention explicitly and record any deviation.','full_model_runs':0,'autograd_calls':0,'optimizer_updates':0}
with (D/'rope-layout-v1.json').open('x',encoding='utf8') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print({'passed':True,'cases':rows})
