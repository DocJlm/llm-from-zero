from runtime import R,D,C,load
import ast,hashlib,json,types
from typing import Optional,Tuple,List,Union
from fractions import Fraction
import numpy as np,torch
from transformers.image_processing_utils import select_best_resolution
torch.set_num_threads(1)
out=D/'geometry-check.json';assert not out.exists()
pr=load('processing_minimax_vl_01');im=load('image_processor')
p=C/'modeling_minimax_vl_01.py';tree=ast.parse(p.read_text(encoding='utf8'));cls=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='MiniMaxVL01ForConditionalGeneration')
names={'get_anyres_image_grid_shape','image_size_to_num_patches','unpad_image'}
nodes=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in names]
nodes += [n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name in {'pack_image_features','_merge_input_ids_with_image_features'}]
ns={'torch':torch,'np':np,'select_best_resolution':select_best_resolution,'Optional':Optional,'Tuple':Tuple,'List':List,'Union':Union}
exec(compile(ast.Module(body=nodes,type_ignores=[]),str(p),'exec'),ns)
cfg=json.loads((C/'config.json').read_bytes());grid=cfg['image_grid_pinpoints'];assert len(grid)==28
obj=types.SimpleNamespace(config=types.SimpleNamespace(vision_config=types.SimpleNamespace(image_size=336,patch_size=14),image_grid_pinpoints=grid,image_token_index=200025,ignore_index=-100),training=False,padding_side='left',pad_token_id=0)
def reference_resolution(w,h):
 # Exact rational resize ranking; tie resolved by the published grid order.
 ranked=[]
 for idx,(gw,gh) in enumerate(grid):
  r=min(Fraction(gw,w),Fraction(gh,h));ew,eh=int(w*r),int(h*r);effective=min(ew*eh,w*h)
  ranked.append((-effective,gw*gh-effective,idx,gw,gh))
 return min(ranked)[-2:]
def reference_features(w,h,gw,gh):
 # Build rows explicitly instead of using the upstream reshape/permute implementation.
 rh,rw=gh//14,gw//14;nh,nw=gh//336,gw//336
 tiles=[]
 for t in range(1+nh*nw):
  ids=torch.arange(576)+t*10000;tiles.append(torch.stack([ids,ids+1000000],-1).float())
 tiles=torch.stack(tiles);canvas=torch.empty(rh,rw,2)
 for ty in range(nh):
  for tx in range(nw):
   for y in range(24):
    for x in range(24):canvas[ty*24+y,tx*24+x]=tiles[1+ty*nw+tx,y*24+x]
 # The published center crop removes equal integer margins on both sides, retaining an odd remainder.
 if w*rh>rw*h:
  useful=(h*rw)//w;pad=(rh-useful)//2;canvas=canvas[pad:rh-pad]
 else:
  useful=(w*rh)//h;pad=(rw-useful)//2;canvas=canvas[:,pad:rw-pad]
 newline=torch.tensor([-1.,-2.]);lines=[torch.cat([row,newline[None]],0) for row in canvas]
 packed=torch.cat([tiles[0],*lines],0)
 return tiles,newline,packed,list(canvas.shape[:2])
sizes=[tuple(x) for x in grid]+[(335,336),(336,335),(337,336),(336,337),(1000,673),(673,1000),(1440,240),(240,1440),(403,201),(201,403),(1,1),(31,2500),(2500,31)]
rows=[]
for w,h in sizes:
 gw,gh=reference_resolution(w,h);assert im.select_best_resolution((w,h),grid)==(gw,gh)
 features,newline,ref,unpadshape=reference_features(w,h,gw,gh)
 actual,lens=ns['pack_image_features'](obj,[features],torch.tensor([[h,w]]),newline)
 count=pr.get_num_token(h,w,grid,14)
 torch.testing.assert_close(actual,ref,atol=0,rtol=0);assert lens.tolist()==[count]==[len(ref)]
 assert ns['image_size_to_num_patches']([h,w],grid,336)==len(features)
 rows.append({'width':w,'height':h,'selected_width':gw,'selected_height':gh,'tiles_with_thumbnail':len(features),'kept_feature_grid_hw':unpadshape,'packed_tokens':count,'all_feature_values_match':True})
# Independently concatenate each sample's text and image vectors; cover both padding sides and 2 images in one sample.
merge_rows=[]
for side,training in [('left',False),('right',False),('right',True)]:
 obj.padding_side=side;obj.training=training
 plain=[[11,200025,12,200025,13],[21,200025,22]];lengths=torch.tensor([2,3,4]);vectors=torch.arange(18).reshape(9,2).float()+100
 ids=torch.zeros(2,5,dtype=torch.long);mask=torch.zeros_like(ids)
 for i,x in enumerate(plain):
  start=5-len(x) if side=='left' else 0;ids[i,start:start+len(x)]=torch.tensor(x);mask[i,start:start+len(x)]=1
 embeds=torch.stack([ids.float(),ids.float()+.5],-1);labels=ids.clone()
 result=ns['_merge_input_ids_with_image_features'](obj,vectors,lengths,embeds,ids,mask,labels=labels)
 expected=[];expected_labels=[];cursor=0;j=0
 for sample in plain:
  chunks=[];labs=[]
  for token in sample:
   if token==200025:
    n=int(lengths[j]);chunks.extend(vectors[cursor:cursor+n].tolist());labs.extend([-100]*n);cursor+=n;j+=1
   else:chunks.append([float(token),token+.5]);labs.append(token)
  expected.append(torch.tensor(chunks));expected_labels.append(labs)
 maxlen=max(len(x) for x in expected)
 for i,ref in enumerate(expected):
  start=maxlen-len(ref) if side=='left' else 0
  torch.testing.assert_close(result[0][i,start:start+len(ref)],ref,atol=0,rtol=0)
  assert result[1][i].sum()==len(ref) and result[3][i,start:start+len(ref)].tolist()==expected_labels[i]
  assert result[2][i,start:start+len(ref)].tolist()==list(range(len(ref)))
 merge_rows.append({'padding':side,'training':training,'lengths':[len(x) for x in expected],'output_shape':list(result[0].shape),'embeddings_masks_positions_labels_match':True})
report={'script_sha256':hashlib.sha256((D/'check-geometry.py').read_bytes()).hexdigest(),'source_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),
 'scope':'5 unchanged AST functions/methods plus actual processor helpers, exact synthetic coordinate features; no encoder or language model in this check.',
 'geometry_cases':rows,'unique_sizes':len(sizes),'merge_cases':merge_rows,'max_tiles_including_thumbnail':max(x['tiles_with_thumbnail'] for x in rows),'max_packed_tokens':max(x['packed_tokens'] for x in rows),
 'geometry_pack_calls':len(rows),'geometry_token_count_calls':len(rows),'merge_calls':len(merge_rows),'backwards':0,'GPU_calls':0}
out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps({'cases':len(rows),'merge_cases':merge_rows,'max_tokens':report['max_packed_tokens'],'max_tiles':report['max_tiles_including_thumbnail']}))
