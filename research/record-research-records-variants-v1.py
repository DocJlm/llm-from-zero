from pathlib import Path
import hashlib,json,shutil,sys
ROOT=Path(__file__).resolve().parents[1];LAB=ROOT/'labs/120-research-records'
sys.path.insert(0,str(LAB))
from record_packet_v1 import digest,encoded,loads,resource_summary,verify_packet
OUT=LAB/'results/explanatory-variants-v1';OUT.mkdir(exist_ok=False)
source=LAB/'results/reference-v2/packet'
source_files={p.relative_to(source).as_posix():digest(p.read_bytes()) for p in source.rglob('*') if p.is_file()}
anchor=digest((source/'manifest.json').read_bytes())
changed=OUT/'changed-file';shutil.copytree(source,changed)
(changed/'inspection.json').write_bytes(encoded({'author_created_integrity_change':True,'model_executed':False}))
rewritten=OUT/'changed-file-and-manifest';shutil.copytree(changed,rewritten)
manifest=loads((rewritten/'manifest.json').read_bytes());b=(rewritten/'inspection.json').read_bytes()
entry=next(x for x in manifest['files'] if x['path']=='inspection.json');entry.update(bytes=len(b),sha256=digest(b))
(rewritten/'manifest.json').write_bytes(encoded(manifest))
cases=[]
for key,folder in [('unchanged',source),('changed_file',changed),('changed_file_and_manifest',rewritten)]:
    outcomes=[]
    for label,expected in [('internal_only',None),('prior_anchor',anchor)]:
        try:result={'accepted':True,'verification':verify_packet(folder,expected)}
        except ValueError as e:result={'accepted':False,'error':str(e),'exception':type(e).__name__}
        outcomes.append({'mode':label,**result})
    cases.append({'id':key,'folder':folder.relative_to(ROOT).as_posix(),'manifest_sha256':digest((folder/'manifest.json').read_bytes()),'outcomes':outcomes})
assert [[x['accepted'] for x in c['outcomes']] for c in cases]==[[True,True],[False,False],[True,False]]
resources=loads((LAB/'author-resources-v1.json').read_bytes())
original=resource_summary(resources);assert original==loads((source/'resource-summary.json').read_bytes())
resources['segments'][3].update(status='failed',end=170,last_observed=None)
(OUT/'confirmed-end-input.json').write_bytes(encoded(resources))
confirmed=resource_summary(resources);(OUT/'confirmed-end-summary.json').write_bytes(encoded(confirmed))
assert confirmed['per_device_class']['GPU-A']['known_device_seconds']==520
assert confirmed['observed_union']['seconds']==250 and confirmed['total_complete']
assert source_files=={p.relative_to(source).as_posix():digest(p.read_bytes()) for p in source.rglob('*') if p.is_file()}
report={'passed':True,'scope':'six actual verifier calls on preserved copies; two authored arithmetic states, not new model/hardware observations',
        'anchor_retained_before_changes':anchor,'integrity_cases':cases,'source_packet_unchanged':True,
        'resource_states':[{'id':'unknown_end','summary':original},{'id':'authored_confirmed_end_170','summary':confirmed}],
        'provenance':'actual file verification and explicitly authored resource assumptions','model_executed':False,
        'source_script_sha256':digest((LAB/'record_packet_v1.py').read_bytes())}
(OUT/'report.json').write_bytes(encoded(report))
print(json.dumps({'passed':True,'verifier_outcomes':[[x['accepted'] for x in c['outcomes']] for c in cases],
                  'authored_GPU_A_device_seconds':[480,520],'source_packet_unchanged':True}))
