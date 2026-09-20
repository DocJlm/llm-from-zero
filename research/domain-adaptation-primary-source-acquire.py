"""Pin official small text files without checking out model/data artifacts."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import urllib.request

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'.references/domain-adaptation-primary/official'
COMMIT='266269faca8645482eef2e710d916607ea2c71d2'
FILES=['README.md','ADAPTIVE_PRETRAINING.md','DATA_SELECTION.md','environment.yml',
       'environments/datasets.py','environments/hyperparameters.py','training_config/classifier.jsonnet',
       'search_space/classifier.jsonnet','scripts/train.py','scripts/run_language_modeling.py',
       'scripts/tapt_selection/build_index.py','scripts/tapt_selection/query_index.py',
       'scripts/tapt_selection/run_vampire.py','scripts/tapt_selection/pretokenize.py',
       'scripts/tapt_selection/train_tokenizer.py','scripts/tapt_selection/convert_pytorch_to_memmap.py',
       'scripts/tapt_selection/run_vampire_parallel.sh','scripts/vocab_overlap.py',
       'dont_stop_pretraining/data/dataset_readers/text_classification_json_reader_with_sampling.py',
       'dont_stop_pretraining/models/basic_classifier_with_f1.py',
       'dont_stop_pretraining/modules/seq2vec_encoders/cls_pooler.py','mlm_study/README.md']


def main():
    tree={line.split('\t')[1]:line.split()[2] for line in (BASE/'tree.txt').read_text(encoding='utf-8').splitlines()}
    out=[]
    for name in FILES:
        url=f'https://raw.githubusercontent.com/allenai/dont-stop-pretraining/{COMMIT}/{name}'
        with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'llm-from-zero-primary-research/1.0'}),timeout=45) as r:
            b=r.read()
        gitsha=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
        assert gitsha==tree[name],name
        p=BASE/COMMIT/name;p.parent.mkdir(parents=True,exist_ok=True)
        with p.open('xb') as f:f.write(b)
        out.append({'url':url,'path':p.relative_to(ROOT).as_posix(),'bytes':len(b),
                    'sha256':hashlib.sha256(b).hexdigest(),'git_blob_sha1':gitsha,
                    'lines':len(b.decode('utf-8').splitlines()),'reading_status':'acquired_only'})
    with (ROOT/'research/manifests/domain-adaptation-primary-source-acquisition.json').open('x',encoding='utf-8') as f:
        json.dump({'acquired_utc':datetime.now(timezone.utc).isoformat(),'commit':COMMIT,'files':out},f,ensure_ascii=False,indent=2);f.write('\n')
    print(json.dumps([{'path':r['path'],'lines':r['lines']} for r in out],ensure_ascii=False,indent=2))


if __name__=='__main__':main()
