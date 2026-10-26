from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def read(p):return json.loads((R/p).read_bytes())
def check(rows):
    for row in rows:
        b=(R/row['path']).read_bytes();assert hashlib.sha256(b).hexdigest()==row['sha256'],row['path']
        if 'bytes' in row:assert len(b)==row['bytes']
    return len(rows)
out={}
for label,path in [('code_companion','research/seed-code-companion-v1/lab-source-lock.json'),('Lab159','research/belief-query-data-v1/lab-source-lock.json'),('Lab158','research/two-counter-run-v1/lab-source-lock.json'),('Lab157','research/warehouse-route-queue-v1/lab-source-lock.json')]:out[label]=check(read(path)['files'])
m=read('research/manifests/seed-code-primary-v1.json');out['source_records']=check(m['primary_sources']+m['derived_files'])
candidate=read('research/seed-code-companion-v1/content-check.json')
for row in candidate['pages']:assert hashlib.sha256((R/row['file']).read_bytes()).hexdigest()==row['sha256']
archive=read(f'research/{D.name}/package.json');original=read('research/seed-code-companion-v1/package-check.json');assert archive['sha256']==original['archive_sha256']
assert (R/archive['path']).read_bytes()==(R/original['archive']).read_bytes()
data=read('docs/.vitepress/theme/data/seed-code-lab.json');source=R/data['provenance']['source'];assert hashlib.sha256(source.read_bytes()).hexdigest()==data['provenance']['sha256']
rows=[json.loads(x) for x in source.read_text('utf8').splitlines()];groups=read('labs/34-data-pipeline/seed-code-companion-v1/results/reference-v2/groups.json');groupidx={x['group']:i for i,x in enumerate(groups)}
for public,full in zip(data['rows'],rows):assert public[:5]==[groupidx[full['group']],['train','validation','test'].index(full['split']),['compact','documented','renamed','parenthesized'].index(full['style']),full['style_score'],full['score']['all_points']]
assert len(data['rows'])==len(rows)==704
for split in range(3):
    items=[(r,p) for r,p in zip(rows,data['rows']) if p[1]==split];ranked=sorted(items,key=lambda x:hashlib.sha256(('seed-code-random-v1:'+x[0]['id']).encode()).hexdigest())
    assert [p[5] for _,p in ranked]==list(range(len(ranked)))
report={'passed':True,'counts':out,'candidates_unchanged':3,'derived_rows_checked':704,'archive_copied_without_changes':True}
(D/'preservation-check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n');print(json.dumps(report,ensure_ascii=False))
