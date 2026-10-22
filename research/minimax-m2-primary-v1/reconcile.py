from pathlib import Path
import ast,difflib,hashlib,json,re
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/minimax-m2-primary-v1'
g=(C/'github/README.md').read_text(encoding='utf8');h=(C/'hf/README.md').read_text(encoding='utf8');diff='\n'.join(difflib.unified_diff(g.splitlines(),h.splitlines(),fromfile='github-readme',tofile='hf-readme',lineterm=''))+'\n';(C/'readme-diff.txt').write_text(diff,encoding='utf8')
v1=(C/'series-v1/layout-normalized.txt').read_text(encoding='utf8');v2=(C/'series-v2/layout-normalized.txt').read_text(encoding='utf8');a=v1.split('\n',1)[1].split('A. Contributors')[0];b=v2.split('\n',1)[1].split('A. Contributors')[0];assert a==b
cfg=json.loads((C/'hf/config.json').read_bytes());gen=json.loads((C/'hf/generation_config.json').read_bytes())
assert len(cfg['attn_type_list'])==cfg['num_hidden_layers']==62 and set(cfg['attn_type_list'])=={1} and cfg['max_position_embeddings']==192*1024
assert cfg['num_attention_heads']==48 and cfg['num_key_value_heads']==8 and cfg['head_dim']==128 and cfg['hidden_size']==3072
assert cfg['num_local_experts']==256 and cfg['num_experts_per_tok']==8 and cfg['num_mtp_modules']==3 and cfg['shared_intermediate_size']==0
assert cfg['quantization_config']['weight_block_size']==[128,128] and gen['top_k']==40
tree=ast.parse((C/'hf/modeling_minimax_m2.py').read_text(encoding='utf8'));classes=[{'name':x.name,'first':x.lineno,'last':x.end_lineno} for x in tree.body if isinstance(x,ast.ClassDef)]
source=(C/'hf/modeling_minimax_m2.py').read_text(encoding='utf8');mtp_hits=[i for i,line in enumerate(source.splitlines(),1) if 'mtp' in line.lower()];assert not mtp_hits
report={'passed':True,'versions':{'v1':'2026-05-26','v2':'2026-07-30','v1_body_before_contributors_equals_v2_after_removing_first_version_line':True,'technical_text_sha256':hashlib.sha256(a.encode()).hexdigest(),'v1_full_read_credit':False,'v1_PDF_pixel_equality_claim':False},'github_readme_lines':len(g.splitlines()),'hf_readme_lines':len(h.splitlines()),'readme_diff_lines':len(diff.splitlines()),'HF_README_body_equal_from_meet_heading':g[g.index('# Meet MiniMax-M2'):]==h[h.index('# Meet MiniMax-M2'):],'configuration_checks':'62 full-attention flags;192*1024positions;48Q8KV128head,3072hidden;256experts/top8;3MTPconfigured;FP8block128,exceptions;generationtopk40','model_code_AST_only':{'classes':classes,'mtp_identifier_hits':mtp_hits,'warning':'No mtp text in this remote model file despite config flags. This is an inventory observation, not full source reading or all-backend MTP absence.'},'upstream_execution':False,'new_model_or_GPU_runs':0}
(D/'source-reconciliation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps(report,ensure_ascii=False))
