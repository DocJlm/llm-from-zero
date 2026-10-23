from pathlib import Path
import difflib,hashlib,json,re
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/minimax-m2-followups-v1';OLD=R/'.references/minimax-m2-primary-v1'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
rows=[];summaries=[]
for name in ['m21','m25','m27']:
 root=C/name/'hf';text=(root/'README.md').read_text(encoding='utf8');clean=re.sub(r'<svg\b[\s\S]*?</svg>','[BRAND SVG OMITTED FROM TEACHING READING]',text,flags=re.I);out=C/name/'readme-without-brand-svg.md';assert not out.exists();out.write_text(clean,encoding='utf8')
 for p in sorted(root.rglob('*')):
  if not p.is_file():continue
  rel=p.relative_to(root).as_posix();base=OLD/'hf'/rel
  if not base.exists():base=OLD/'github'/rel
  row={'model':name,'path':p.relative_to(R).as_posix(),'relative':rel,'lines':len(p.read_text(encoding='utf8').splitlines()),'sha256':sha(p),'state':'not_read'}
  if base.exists():
   row.update(baseline_path=base.relative_to(R).as_posix(),baseline_sha256=sha(base),exact_bytes_equal=p.read_bytes()==base.read_bytes())
   if p.read_bytes()!=base.read_bytes():
    delta='\n'.join(difflib.unified_diff(base.read_text(encoding='utf8').splitlines(),p.read_text(encoding='utf8').splitlines(),fromfile=base.relative_to(R).as_posix(),tofile=p.relative_to(R).as_posix(),lineterm=''))+'\n'
    dp=C/name/('delta-'+rel.replace('/','-')+'.txt');assert not dp.exists();dp.write_text(delta,encoding='utf8');row.update(diff_path=dp.relative_to(R).as_posix(),diff_lines=len(delta.splitlines()))
  peers=[]
  for earlier in ['m21','m25']:
   other=C/earlier/'hf'/rel
   if earlier<name and other.exists() and other.read_bytes()==p.read_bytes():peers.append(other.relative_to(R).as_posix())
  row['exact_peer_matches']=peers;rows.append(row)
 config=json.loads((root/'config.json').read_bytes());old=json.loads((OLD/'hf/config.json').read_bytes())
 summaries.append({'model':name,'config_changes':{k:{'old':old.get(k),'new':config.get(k)} for k in sorted(set(old)|set(config)) if old.get(k)!=config.get(k)},'github_links':sorted(set(re.findall(r'https://github.com/MiniMax-AI/[A-Za-z0-9._-]+',text))),'model_bytes_equal_old':(root/'modeling_minimax_m2.py').read_bytes()==(OLD/'hf/modeling_minimax_m2.py').read_bytes(),'readme_clean_lines':len(clean.splitlines())})
(D/'source-comparison.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n',encoding='utf8');(D/'comparison-summary.json').write_text(json.dumps(summaries,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps(summaries,ensure_ascii=False,indent=2));print(json.dumps([{'model':x['model'],'file':x['relative'],'same_old':x.get('exact_bytes_equal'),'diff_lines':x.get('diff_lines'),'peers':len(x['exact_peer_matches'])} for x in rows if not x['relative'].endswith('_cn.md') and x['relative']!='README.md'],ensure_ascii=False))
