"""Acquire necessary public TPU source at the underscore URL printed in Table 13."""
from pathlib import Path
import hashlib,json,subprocess,urllib.request
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'.references/domain-adaptation-primary/tpu'
SHA='10e8f262b9a28d3bef51a103ce6f7003e8bc19a9'
NAMES=['README.md','LICENSE','requirements.txt','pretrain.py','utils.py',
       'pytorch_transformers_lm_finetuning/pregenerate_training_data.py']

def main():
    assert subprocess.check_output(['git','-C',str(BASE/'git-metadata'),'rev-parse','HEAD'],text=True).strip()==SHA
    rawtree=subprocess.check_output(['git','-C',str(BASE/'git-metadata'),'ls-tree','-r','--full-tree',SHA])
    treepath=BASE/'tree.txt'
    with treepath.open('xb') as f:f.write(rawtree)
    tree={line.split('\t')[1]:line.split()[2] for line in rawtree.decode().splitlines()}
    records=[{'path':treepath.relative_to(ROOT).as_posix(),'bytes':len(rawtree),'sha256':hashlib.sha256(rawtree).hexdigest(),'status':'tree read only'}]
    for n in NAMES:
        url=f'https://raw.githubusercontent.com/allenai/tpu_pretrain/{SHA}/{n}'
        with urllib.request.urlopen(url,timeout=45) as r:b=r.read()
        gitsha=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest();assert gitsha==tree[n]
        p=BASE/SHA/n;p.parent.mkdir(parents=True,exist_ok=True)
        with p.open('xb') as f:f.write(b)
        records.append({'url':url,'path':p.relative_to(ROOT).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),
                        'lines':len(b.decode().splitlines()),'git_blob_sha1':gitsha,'status':'acquired_only'})
    with (ROOT/'research/manifests/domain-adaptation-primary-tpu-acquisition.json').open('x',encoding='utf-8') as f:
        json.dump({'acquired_utc':datetime.now(timezone.utc).isoformat(),'commit':SHA,
                   'provenance':'ACL Table 13 has underscore URL; hyphen URL in appendix footnote/README returned repository not found.',
                   'files':records},f,ensure_ascii=False,indent=2);f.write('\n')
    print(json.dumps([{'path':r['path'],'lines':r.get('lines')} for r in records],ensure_ascii=False))
if __name__=='__main__':main()
