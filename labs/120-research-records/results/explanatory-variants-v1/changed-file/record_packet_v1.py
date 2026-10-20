"""Inspect archived evidence and authored resource arithmetic. No model execution."""
from pathlib import Path,PurePosixPath
import argparse,hashlib,json,math,platform,re,sys

def need(condition,message):
    if not condition:raise ValueError(message)

def unique_pairs(items):
    out={}
    for key,value in items:
        need(key not in out,'duplicate JSON key: '+key);out[key]=value
    return out

def finite_float(text):
    value=float(text);need(math.isfinite(value),'non-finite JSON');return value

def loads(raw):
    return json.loads(raw,object_pairs_hook=unique_pairs,parse_float=finite_float,
                      parse_constant=lambda x:(_ for _ in ()).throw(ValueError('non-finite JSON')))

def encoded(data):return (json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode('utf-8')
def digest(raw):return hashlib.sha256(raw).hexdigest()

def safe_path(root,name):
    need(type(name) is str and bool(name) and '\\' not in name and ':' not in name,'invalid relative path')
    p=PurePosixPath(name)
    need(not p.is_absolute() and p.as_posix()==name and all(x not in ['.','..'] for x in p.parts),'invalid relative path')
    root=Path(root).resolve();current=root
    for part in p.parts:
        current=current/part;need(not current.is_symlink(),'symlink not allowed')
    need(current.resolve().is_relative_to(root),'path escapes packet')
    return current

def union_seconds(intervals):
    merged=[]
    for start,end in sorted(intervals):
        if merged and start<=merged[-1][1]:merged[-1][1]=max(end,merged[-1][1])
        else:merged.append([start,end])
    return {'intervals':merged,'seconds':sum(b-a for a,b in merged)}

def resource_summary(data):
    need(data.get('schema')=='research-records-author-resources-v1','resource schema')
    need(data.get('provenance')=='author_assumptions_not_observed_hardware_or_model_runs','resource provenance')
    need(data.get('clock')=='one_authored_timeline_seconds','incomparable clocks')
    rows=data['segments'];need(type(rows) is list and len(rows)>0,'segments')
    ids=set();attempts=set();per_class={};intervals=[];details=[];unknown=[];planned=[]
    for r in rows:
        for k in ['id','attempt','device_class']:need(type(r.get(k)) is str and r[k].strip(),'segment identity')
        need(r['id'] not in ids,'duplicate allocation segment');ids.add(r['id'])
        need(r['attempt'] not in attempts,'this teaching schema allows one segment per attempt');attempts.add(r['attempt'])
        status=r['status'];need(status in ['succeeded','failed','interrupted','planned'],'status')
        need(type(r['devices']) is int and r['devices']>0,'positive integral device count')
        start,end,seen=r['start'],r['end'],r['last_observed']
        if status=='planned':
            need(start is None and end is None and seen is None,'planned is not observed')
            planned.append(r['id']);continue
        need(type(start) is int,'integer authored start')
        if status=='interrupted':
            need(end is None and type(seen) is int and seen>=start,'unknown end needs observed lower bound')
            stop=seen;unknown.append(r['id'])
        else:
            need(type(end) is int and end>=start and seen is None,'completed interval')
            stop=end
        span=stop-start;amount=span*r['devices'];intervals.append((start,stop))
        cls=per_class.setdefault(r['device_class'],{'known_device_seconds':0,'complete_for_observed_segments':True})
        cls['known_device_seconds']+=amount
        if status=='interrupted':cls['complete_for_observed_segments']=False
        details.append({'id':r['id'],'status':status,'observed_seconds':span,'known_device_seconds':amount,'is_lower_bound':status=='interrupted','device_class':r['device_class']})
    by_attempt={r['attempt']:r for r in rows}
    for r in rows:
        parent=r.get('resumes_attempt')
        if parent is not None:
            need(parent in by_attempt and parent!=r['attempt'],'unknown or self resume parent')
            prior=by_attempt[parent]
            need(prior['status'] in ['interrupted','failed'] and r['status']!='planned','resume relation')
            prior_boundary=prior['last_observed'] if prior['end'] is None else prior['end']
            need(r['start']>=prior_boundary,'resume precedes prior observation')
        visited={r['attempt']};cursor=parent
        while cursor is not None:
            need(cursor in by_attempt and cursor not in visited,'cyclic or missing resume chain')
            visited.add(cursor);cursor=by_attempt[cursor].get('resumes_attempt')
    observed_union=union_seconds(intervals)
    envelope=max(b for a,b in intervals)-min(a for a,b in intervals) if intervals else None
    return {'provenance':data['provenance'],'per_device_class':per_class,'segments':details,
            'observed_union':observed_union,'observed_envelope_seconds':envelope,
            'sum_segment_observed_seconds':sum(d['observed_seconds'] for d in details),
            'uncovered_within_observed_envelope_seconds':None if envelope is None else envelope-observed_union['seconds'],
            'unknown_end_segments':unknown,'planned_segments':planned,'total_complete':not unknown,
            'scope':'authored allocation arithmetic; envelope and union are not project completion time, busy compute, money or energy',
            'money':None,'energy':None,'model_executed':False}

def inspect_spec(spec,root):
    need(spec.get('schema')=='research-records-spec-v1','record schema')
    need(spec.get('provenance')=='archived_lab119_execution_not_rerun','archive provenance')
    records=spec['artifacts'];need(type(records) is list and len(records)==3,'three archived artifacts')
    ids=set();names=set();blobs={}
    for r in records:
        need(type(r['path']) is str and r['path'].startswith('archived-evidence/'),'artifact must stay in evidence namespace')
        need(r['id'] not in ids and r['path'] not in names,'duplicate artifact')
        ids.add(r['id']);names.add(r['path'])
        p=safe_path(root,r['path']);need(p.is_file(),'missing artifact: '+r['path'])
        b=p.read_bytes();need(type(r['bytes']) is int and len(b)==r['bytes'],'byte mismatch: '+r['id'])
        need(digest(b)==r['sha256'],'digest mismatch: '+r['id']);blobs[r['path']]=b
    need(ids=={'input','program','result'},'artifact roles')
    activity=spec['activity']
    need(activity['uses']==['input','program'] and activity['generates']==['result'],'activity edges')
    need(activity['kind']=='archived_conditional_arithmetic','activity kind')
    lookup={r['id']:r for r in records};report=loads(blobs[lookup['result']['path']])
    need(report['schema']=='failure-evidence-conditional-report-v1','upstream report schema')
    for role,key in [('input','input_sha256'),('program','script_sha256')]:
        need(report['sources'][key]==lookup[role]['sha256'],'reported lineage mismatch')
    need(report['model_executed'] is False and report['observations_collected'] is False,'wrong execution scope')
    # Only explicit original dependency declarations are checked, not inferred causality.
    return blobs,{'artifact_count':3,'reported_lineage_matches':True,'archived_result_schema':report['schema'],
                  'scientific_validity_checked':False,'archived_program_rerun':False}

def verify_packet(folder,expected_manifest_sha256=None):
    root=Path(folder).resolve();manifest_path=safe_path(root,'manifest.json')
    raw=manifest_path.read_bytes();manifest_sha=digest(raw)
    if expected_manifest_sha256 is not None:
        need(re.fullmatch('[0-9a-f]{64}',expected_manifest_sha256) is not None,'invalid external anchor')
        need(manifest_sha==expected_manifest_sha256,'external manifest anchor mismatch')
    manifest=loads(raw);need(manifest.get('schema')=='research-records-packet-v1','packet schema')
    paths=set()
    for row in manifest['files']:
        name=row['path'];need(name!='manifest.json' and name not in paths,'duplicate or self manifest entry')
        paths.add(name);p=safe_path(root,name);need(p.is_file(),'missing packet file')
        b=p.read_bytes();need(type(row['bytes']) is int and len(b)==row['bytes'] and digest(b)==row['sha256'],'packet bytes mismatch: '+name)
    actual=set()
    for p in root.rglob('*'):
        need(not p.is_symlink(),'packet symlink')
        if p.is_file():actual.add(p.relative_to(root).as_posix())
    need(actual==paths|{'manifest.json'},'unlisted or missing packet file')
    return {'integrity_matches_manifest':True,'manifest_sha256':manifest_sha,'files_checked':len(paths),
            'external_anchor_supplied':expected_manifest_sha256 is not None,
            'scope':'file bytes relative to supplied manifest/anchor; not authorship, scientific validity or executable recovery'}

def build_packet(spec_path,resources_path,output):
    output=Path(output);need(not output.exists(),'output already exists')
    spec_path=Path(spec_path);resources_path=Path(resources_path)
    spec_bytes=spec_path.read_bytes();resources_bytes=resources_path.read_bytes()
    blobs,lineage=inspect_spec(loads(spec_bytes),spec_path.parent)
    arithmetic=resource_summary(loads(resources_bytes))
    outputs={**blobs,'record-spec.json':spec_bytes,'author-resources.json':resources_bytes,
             'resource-summary.json':encoded(arithmetic),'record_packet_v1.py':Path(__file__).read_bytes()}
    inspection={'scope':'actual local file validation/copy plus authored arithmetic, not model execution',
                'lineage':lineage,'resource_example_is_cost_of_archived_run':False,
                'runtime':{'python':platform.python_version(),'implementation':platform.python_implementation()},
                'input_sha256':{'spec':digest(spec_bytes),'resources':digest(resources_bytes)},
                'model_executed':False,'recovery_executed':False}
    outputs['inspection.json']=encoded(inspection)
    # Validate completely before creating output. Leave partial writes intact on OS failure.
    for name in outputs:safe_path(output,name)
    output.mkdir(parents=True,exist_ok=False)
    for name,b in outputs.items():
        p=safe_path(output,name);p.parent.mkdir(parents=True,exist_ok=True)
        with p.open('xb') as f:f.write(b)
    manifest={'schema':'research-records-packet-v1','files':[{'path':name,'bytes':len(b),'sha256':digest(b)} for name,b in sorted(outputs.items())],
              'scope':'exact pedagogical packet contents, not proof of scientific completeness'}
    # Manifest is the last file; its mere presence is not verification.
    manifest_bytes=encoded(manifest)
    with (output/'manifest.json').open('xb') as f:f.write(manifest_bytes)
    return verify_packet(output)

def main():
    p=argparse.ArgumentParser(description=__doc__);subs=p.add_subparsers(dest='command',required=True)
    b=subs.add_parser('build');b.add_argument('--spec',required=True);b.add_argument('--resources',required=True);b.add_argument('--output',required=True)
    v=subs.add_parser('verify');v.add_argument('--packet',required=True);v.add_argument('--expected-manifest-sha256')
    args=p.parse_args()
    try:
        result=build_packet(args.spec,args.resources,args.output) if args.command=='build' else verify_packet(args.packet,args.expected_manifest_sha256)
        print(json.dumps(result,ensure_ascii=False,indent=2));return 0
    except (ValueError,OSError,KeyError,TypeError) as e:
        print(type(e).__name__+': '+str(e),file=sys.stderr);return 1
if __name__=='__main__':raise SystemExit(main())
