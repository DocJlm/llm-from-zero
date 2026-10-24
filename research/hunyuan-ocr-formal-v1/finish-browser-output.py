from pathlib import Path
import json,hashlib
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
a=read(D/'browser-archive-check.json');root=(R/'output/playwright/hunyuan-ocr-formal').resolve();dest=(R/'tmp/ocr-formal-v1/playwright-output').resolve()
assert root.is_relative_to(R.resolve()) and dest.is_relative_to((R/'tmp').resolve()) and root!=R.resolve()
rows=[x['original'] for x in a['images']]+[a['download']]
assert {p.resolve() for p in root.iterdir()}=={(R/x['path']).resolve() for x in rows}
for image in a['images']:assert sha(R/image['retained']['path'])==image['original']['sha256']
dest.mkdir(parents=True,exist_ok=True);moved=[]
for row in rows:
    p=(R/row['path']).resolve();q=dest/p.name
    assert p.parent==root and q.parent==dest and not q.exists() and sha(p)==row['sha256']
    p.rename(q);assert sha(q)==row['sha256'];moved.append({'from':row['path'],'to':q.relative_to(R).as_posix(),'sha256':row['sha256']})
assert not list(root.iterdir())
with (D/'browser-output-completion.json').open('x',encoding='utf8') as f:json.dump({'passed':True,'owned_files_only':True,'resolved_source_and_destination_within_workspace':True,'all_PNGs_retained_byte_exact_under_research':True,'download_matches_existing_committed_package':True,'moved_to_ignored_tmp':moved},f,ensure_ascii=False,indent=2)
print({'passed':True,'owned_temporary_files_moved':len(moved)})
