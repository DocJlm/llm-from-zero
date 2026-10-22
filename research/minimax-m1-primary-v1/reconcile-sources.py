from pathlib import Path
import difflib,hashlib,json,re,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/minimax-m1-primary-v1';OLD=R/'.references/minimax01-primary-v1/hf-text'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
rows=[]
for stem in ['modeling','configuration']:
 old=OLD/(stem+'_minimax_text_01.py');new=C/'github'/(stem+'_minimax_m1.py')
 a=old.read_text(encoding='utf8');b=new.read_text(encoding='utf8');normalized=a.replace('MiniMaxText01','MiniMaxM1').replace('minimax_text_01','minimax_m1')
 diff=''.join(difflib.unified_diff(normalized.splitlines(True),b.splitlines(True),fromfile=old.relative_to(R).as_posix()+'(renames normalized)',tofile=new.relative_to(R).as_posix()))
 (C/(stem+'-normalized.diff')).write_text(diff,encoding='utf8')
 rows.append({'old':old.relative_to(R).as_posix(),'new':new.relative_to(R).as_posix(),'old_sha256':sha(old),'new_sha256':sha(new),'normalization':['MiniMaxText01 -> MiniMaxM1','minimax_text_01 -> minimax_m1'],'normalized_equal':not diff,'diff_lines':len(diff.splitlines()),'diff_path':(C/(stem+'-normalized.diff')).relative_to(R).as_posix()})
duplicates=[]
for name in ['config.json','configuration_minimax_m1.py','modeling_minimax_m1.py','LICENSE']:
 paths=[C/x/name for x in ['github','hf-40k','hf-80k']]
 duplicates.append({'name':name,'identical':len({sha(p) for p in paths})==1,'files':[{'path':p.relative_to(R).as_posix(),'sha256':sha(p)} for p in paths]})
 for p in paths[1:]:
  if name=='config.json' and p.read_bytes()!=paths[0].read_bytes():
   a=json.loads(paths[0].read_bytes());b=json.loads(p.read_bytes());print(p.parent.name,{k:[a.get(k),b.get(k)] for k in set(a)|set(b) if a.get(k)!=b.get(k)})
base=(C/'github/README.md').read_text(encoding='utf8');start=base.index('# MiniMax-M1');body=base[start:]
for version in ['40k','80k']:
 p=C/f'hf-{version}/README.md';s=p.read_text(encoding='utf8');start2=s.index('# MiniMax-M1');diff=''.join(difflib.unified_diff(body.splitlines(True),s[start2:].splitlines(True),fromfile='github body',tofile=f'hf-{version} body'));(C/f'card-{version}.diff').write_text(diff,encoding='utf8')
 rows.append({'kind':'model_card_body_diff','path':p.relative_to(R).as_posix(),'body_first_line':s[:start2].count('\n')+1,'base_first_line':base[:start].count('\n')+1,'diff_lines':len(diff.splitlines()),'diff_path':(C/f'card-{version}.diff').relative_to(R).as_posix(),'logos_SVG_not_read':True})
args=[r'C:/Program Files/Git/mingw64/bin/pdftotext.exe','-layout','-enc','UTF-8',str(C/'github/MiniMax_M1_tech_report.pdf'),str(C/'github-paper-raw.txt')]
p=subprocess.run(args,capture_output=True);assert p.returncode==0
def normalized_text(b):
 s=b.decode('utf8','surrogatepass');s=re.sub(r'arXiv:2506\.13585v1\s*\[cs.CL\]\s*16 Jun 2025','',s);return re.sub(r'\s+',' ',s).strip()
a=normalized_text((C/'layout-raw.txt').read_bytes());b=normalized_text((C/'github-paper-raw.txt').read_bytes())
report={'source_diff_rows':rows,'release_duplicates':duplicates,'pdf':{'arxiv_sha256':sha(C/'paper.pdf'),'github_sha256':sha(C/'github/MiniMax_M1_tech_report.pdf'),'byte_equal':False,'text_equal_after_whitespace_and_arxiv_stamp_removal':a==b,'github_text_extracted_not_separately_read':True},'github_tree_contains_training_or_RL_code':False,'github_tree_scope_note':'Full27blob names inspected; only configuration/model/main Python files; no CISPO trainer in this pinned release tree.'}
if a!=b:
 diff='\n'.join(difflib.unified_diff(a.split(' '),b.split(' '),n=3));(C/'github-paper-words.diff').write_bytes(diff.encode('utf8','backslashreplace'));report['pdf']['word_diff_lines']=len(diff.splitlines())
(D/'source-reconciliation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps(report,ensure_ascii=False))
