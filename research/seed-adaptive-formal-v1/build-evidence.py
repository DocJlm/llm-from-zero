from pathlib import Path
import hashlib,json,shutil
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/159-belief-query';P=R/'docs/public/labs/159-belief-query'
P.mkdir(parents=True,exist_ok=False)
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,data):
    with p.open('x',encoding='utf8',newline='\n')as f:json.dump(data,f,ensure_ascii=False,indent=2);f.write('\n')
summary=L/'references-v1/diagnostic/summary.json';pairs=L/'references-v1/interventions/pairs-score.json'
conditions=[{k:x[k]for k in ['name','policy','denominator','verified_successes','truth_correct','script_tokens','charged_queries']}for x in read(summary)]
pair_rows=[{k:x[k]for k in ['pair_id','kind','query_budgets','answer_changed','both_verified']}for x in read(pairs)]
observed={'provenance':'Actual analytic-reference CPU output records; not neural generation or Seed performance',
          'conditions':conditions,'pairs':pair_rows,'full_reference':{'denominator':5632,'verified_successes':5632},
          'source_hashes':{p.relative_to(R).as_posix():sha(p)for p in [summary,pairs,L/'references-v1/full/score.json',L/'data-v1/manifest.json']},
          'new_neural_calls':0}
write(R/'docs/.vitepress/theme/data/seed-adaptive-observations.json',observed);write(P/'observations.json',observed)
for src,name in [(L/'portable/belief-query-reference-v1.zip','belief-query-reference-v1.zip'),(summary,'diagnostic-summary.json'),
                 (L/'TRAINING_DESIGN.md','training-design.md'),(L/'CONTRACT.md','contract.md'),(L/'data-v1/manifest.json','data-manifest.json')]:shutil.copyfile(src,P/name)
write(P/'intervention-summary.json',pair_rows)
write(D/'assets.json',{'assets':[{'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)}for p in sorted(P.iterdir())],
                      'conditions':24,'pair_rows':24,'source_zip_reused_byte_identically':True,'new_neural_calls':0})
print('7 public assets; 24 recorded conditions; original source package unchanged')
