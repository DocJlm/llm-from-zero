from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/152-turning-boat';T=R/'tmp/turning-boat-core-v1'
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for label in ['portable-data-build','rebuilt-compare','package','portable-protocol','portable-score','portable-plan']:
    assert read(D/(label+'-v1.status.json'))['exit_code']==0,label
rebuilt=T/'bootstrap-extracted/152-turning-boat/data-v1';original=L/'data-v1'
rebuilt_report=read(D/'rebuilt-comparison.json');assert rebuilt_report['passed'] and rebuilt_report['files_identical']==16394
assert sha(rebuilt/'manifest.json')==sha(original/'manifest.json')==rebuilt_report['manifest_sha256']
bootstrap=read(D/'portable-bootstrap-source-index.json');changed=[]
for r in bootstrap:
    p=T/'bootstrap-extracted/152-turning-boat'/r['path'];assert sha(p)==r['sha256']
    if sha(L/r['path'])!=r['sha256']:changed.append(r['path'])
assert changed==['training-design.md'],changed
# The final bundle includes the amended explanation and frozen diagnostic IDs.
package=read(D/'package-v1.json');final=T/'final-extracted/152-turning-boat'
for row in read(D/'lab-file-index.json'):
    p=R/row['path'];q=final/p.relative_to(L);assert sha(p)==sha(q)==row['sha256']
compared=[]
for local,portable in [('protocol-v1','protocol-v1'),('score-v1','score-v1'),('plan-v1','plan-v1')]:
    src=L/'results'/local;dest=T/'portable-checks'/portable
    a={p.relative_to(src).as_posix() for p in src.rglob('*') if p.is_file()};b={p.relative_to(dest).as_posix() for p in dest.rglob('*') if p.is_file()};assert a==b
    for name in sorted(a):assert (src/name).read_bytes()==(dest/name).read_bytes(),name;compared.append(f'{local}/{name}')
report={'passed':True,'regenerated_files_identical':rebuilt_report['files_identical'],'regenerated_payload_bytes':rebuilt_report['payload_bytes'],'regenerated_manifest_sha256':sha(rebuilt/'manifest.json'),'rebuilt_evidence_sha256':sha(D/'rebuilt-comparison.json'),'bootstrap_sources':len(bootstrap),'bootstrap_to_final_doc_changes_only':changed,'generator_sources_unchanged':True,'final_bundle_members':package['members'],'final_bundle_verified_against_current_lab':True,'portable_check_outputs_identical':len(compared),'output_names':compared,'neural_probe':'portable-model-v1.json','one_fresh_default_forward_only':True,'full_training_generation_or_model_quality':False}
with (D/'portable-comparison.json').open('x',encoding='utf8') as f:json.dump(report,f,ensure_ascii=False,indent=2);f.write('\n')
print({k:v for k,v in report.items() if k!='output_names'})
