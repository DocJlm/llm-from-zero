from pathlib import Path
import argparse,json,subprocess,sys,shutil
import torch
from PIL import Image
from spec import canonical,digest
from runtime_data import Data
import evaluate
def main(data,views,generation_record,out):
    out=out.resolve();out.mkdir(parents=True,exist_ok=False);record=json.loads(generation_record.read_bytes());assert record['passed'];folders={r['name']:Path(r['folder']) for r in record['runs']};scores={};runs=[]
    names=['text-full','clean-full','noisy-full','text-cached','clean-cached','oracle','rollout']
    for name in names:
        selection='oracle_chain' if name=='oracle' else 'rollout_chain' if name=='rollout' else 'single';limit=2 if name in ['oracle','rollout'] else 4
        cmd=[sys.executable,'-B','-X','utf8',str(Path(__file__).with_name('evaluate.py')),'--data',str(data.resolve()),'--views',str(views.resolve()),'--predictions',str(folders[name]),'--selection',selection,'--limit',str(limit),'--out',str(out/name)]
        with (out/(name+'.log')).open('xb') as f:p=subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT)
        assert p.returncode==0,name;scores[name]=json.loads((out/name/'result.json').read_bytes());runs.append({'name':name,'exit_code':0,'expected':scores[name]['expected_requests'],'counts':scores[name]['counts']})
        assert scores[name]['counts']['valid']==scores[name]['expected_requests']
    reference=folders['clean-full'];base=[json.loads(x) for x in (reference/'predictions.jsonl').read_bytes().splitlines()];d=Data(data,views);checks=[];fixtures=[]
    def fixture(name):
        root=out/'fixtures'/name;root.mkdir(parents=True,exist_ok=False)
        for n in ['run-manifest.json','predictions.jsonl']:(root/n).write_bytes((reference/n).read_bytes())
        for row in base:
            for key in ['image','raw_file']:
                dest=root/row[key];dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(reference/row[key],dest)
        return root,[dict(r) for r in base]
    def save_rows(root,rows): (root/'predictions.jsonl').write_bytes(b''.join(canonical(r)+b'\n' for r in rows))
    def check_case(name,change,valid,missing=0,duplicate=0,unknown=0,malformed=0):
        root,rows=fixture(name);change(root,rows);result=evaluate.evaluate(d,root,'single',4)
        assert result['expected_requests']==4 and result['counts']['valid']==valid and result['protocol']['missing']==missing and result['protocol']['duplicate_request_ids']==duplicate and len(result['protocol']['unknown_ids'])==unknown and len(result['protocol']['malformed_lines'])==malformed,name
        checks.append(name);fixtures.append({'name':name,'expected':4,'valid':valid,'protocol':result['protocol'],'errors':[r['error'] for r in result['rows'] if r['error']]});(root/'score.json').write_bytes(canonical(result)+b'\n')
    check_case('missing_one',lambda root,r:save_rows(root,r[1:]),3,missing=1)
    check_case('missing_all',lambda root,r:save_rows(root,[]),0,missing=4)
    check_case('duplicate_one',lambda root,r:save_rows(root,r+[r[0]]),3,duplicate=1)
    check_case('unknown_id',lambda root,r:save_rows(root,r+[dict(r[0],id='0'*64)]),4,unknown=1)
    def malformed(root,r):
        with (root/'predictions.jsonl').open('ab') as f:f.write(b'not-json\n')
    check_case('malformed_line',malformed,4,malformed=1)
    def mutate_file(root,r,kind):
        row=r[0];ip=root/row['image'];rp=root/row['raw_file']
        if kind=='broken_png':ip.write_bytes(b'broken PNG')
        elif kind=='wrong_dimensions':Image.new('RGB',(32,32),'white').save(ip)
        elif kind=='wrong_mode':Image.new('L',(64,64),255).save(ip)
        elif kind=='broken_raw':rp.write_bytes(b'broken tensor file')
        elif kind=='nonfinite_raw':
            x=torch.load(rp,map_location='cpu',weights_only=True);x['pixels'][0,0,0,0]=float('nan');x['raw_sha256']=evaluate.tensor_identity(x['pixels']);torch.save(x,rp);row['raw_sha256']=x['raw_sha256'];row['raw_finite']=False
        row['png_sha256']=digest(ip.read_bytes());row['raw_file_sha256']=digest(rp.read_bytes());save_rows(root,r)
    for kind in ['broken_png','wrong_dimensions','wrong_mode','broken_raw','nonfinite_raw']:check_case(kind,lambda root,r,kind=kind:mutate_file(root,r,kind),3)
    def swap(root,r):
        a=(root/r[0]['image']).read_bytes();b=(root/r[1]['image']).read_bytes();(root/r[0]['image']).write_bytes(b);(root/r[1]['image']).write_bytes(a);save_rows(root,r)
    check_case('swapped_images',swap,2)
    check_case('raw_finite_flag_false',lambda root,r:save_rows(root,[dict(r[0],raw_finite=False),*r[1:]]),3)
    check_case('wrong_source_hash',lambda root,r:save_rows(root,[dict(r[0],source_pixel_sha256='0'*64),*r[1:]]),3)
    check_case('bad_noise_seed_type',lambda root,r:save_rows(root,[dict(r[0],noise_seed='151'),*r[1:]]),3)
    root,r=fixture('narrow_producer_scope');m=json.loads((root/'run-manifest.json').read_bytes());m['expected']=m['expected'][:3];(root/'run-manifest.json').write_bytes(canonical(m)+b'\n')
    try:evaluate.evaluate(d,root,'single',4)
    except ValueError:checks.append('producer_cannot_shrink_denominator')
    else:raise AssertionError('scope shrink')
    for name in ['text','clean']:
        # This run observed byte-identical exported PNGs for the two algorithms.
        full=scores[name+'-full'];cached=scores[name+'-cached'];assert full['counts']==cached['counts']
    assert len(checks)==15
    primary=['text-full','clean-full','noisy-full','oracle','rollout'];totals={k:sum(scores[n]['counts'][k] for n in primary) for k in scores['clean-full']['counts']};den=sum(scores[n]['expected_requests'] for n in primary)
    result={'passed':True,'file_protocol_checks':checks,'check_count':len(checks),'cohorts':runs,'primary_request_count':den,'primary_counts':totals,'cached_cohorts_are_duplicate_execution_controls':True,'paired_oracle_and_rollout':record['paired_oracle_and_rollout_second_request_ids'],'fixtures':fixtures,'fixture_neural_calls':0,'optimizer_updates':0,'neural_quality_scope':'Observed outputs after six updates only; no convergence or full three-seed learning claim.'}
    (out/'result.json').write_bytes(canonical(result)+b'\n');(out/'fixture-read-audit.json').write_bytes(canonical(d.audit.events)+b'\n');print(json.dumps({'passed':True,'file_protocol_checks':len(checks),'primary_request_count':den,'primary_counts':totals,'cohorts':runs},ensure_ascii=False))
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--data',type=Path,required=True);ap.add_argument('--views',type=Path,required=True);ap.add_argument('--generation-record',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();main(a.data,a.views,a.generation_record,a.out)
