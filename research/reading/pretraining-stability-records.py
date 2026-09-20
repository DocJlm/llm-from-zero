"""Write final source/read-scope records and static parser evidence without touching a run."""
import ast
import hashlib
import json
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parents[2]
PREFIX=ROOT/'research/reading/pretraining-stability-'


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path,value):
    with path.open('x',encoding='utf8',newline='\n') as f:
        json.dump(value,f,ensure_ascii=False,indent=2);f.write('\n')


def main():
    snapshots=json.loads((ROOT/'research/reading/pretraining-stability-source-snapshots.json').read_text(encoding='utf8'))
    sources={Path(s['path']).name:s for s in snapshots['sources']}
    entries=[]
    def record(repository,commit,path,scope,points,observations,caveats,mapping,**extra):
        entries.append(dict(repository=repository,commit=commit,path=path,status='partial',read_date='2026-09-20',
                            read_scope=scope,knowledge_points=points,writing_observations=observations,
                            technical_caveats=caveats,course_mapping=mapping,**extra))
    for name,api,scope,points in [
        ('clip-grad-norm-2.8.html','clip_grad_norm_',
         'API body, signature, parameters and return value; web extracted lines 66–95; not navigation/link targets',
         ['concatenated global norm','gradient mutation only','returned pre-clip norm','nonfinite option']),
        ('adamw-2.8.html','AdamW',
         'algorithm/constructor body lines68–128; load_state_dict140–178; selected state_dict/zero_grad descriptions; not all hooks or linked paper',
         ['decoupled decay','moment/bias correction/epsilon','optimizer state separate from model','gradient clearing semantics'])]:
        item=sources[name]
        record('pytorch.org', 'docs 2.8; snapshot SHA256 '+item['sha256']+' (not Git commit)',item['path'],scope,points,
               ['derive one update before discussing a library call'],['no GPU or hook behavior claim'],['805','806','Lab39'],url=item['url'])
    fixed='a1cb3cc05d46d198467bebbb6e8fba50a325d4e7'
    record('pytorch/pytorch',fixed,'.references/pretraining-stability/clip_grad-a1cb3cc.py',
           'lines145–244; also installed same text range',
           ['coefficient max_norm/(total_norm+1e-6)','clamp max1','in-place multiply and return pre-clip norm'],
           ['separate ideal hand calculation from implementation epsilon'],
           ['not entire module read; raw/installed bytes differ only in newline normalization'],['805','Lab39'])
    record('HuggingFaceTB/smol-training-playbook','179c71bb4a1c10c8be98768dea04fbc2cfc8e9f9',
           '.references/smollm-primary/playbook-article.mdx','re-read lines2890–3055 prose; prior whole-text record reused, no new full-read count',
           ['root cause determines restart or recover','data/parameter interaction','staged data mixtures','trained length versus inference extrapolation'],
           ['start with what changed in the run; separate stage names and objective'],
           ['iframe and HtmlEmbed images not examined this round','referenced papers not counted as read','no wholesale adoption of broad FP16 claim'],
           ['805','806'])
    own=[('labs/28-transformer-block/decoder.py','lines1–214 model/config/formula relevant body'),
         ('labs/30-first-lm-training/train.py','selected leading data/collate/stream/evaluate/update/checkpoint body through about474; prior author record reused'),
         ('labs/32-training-upgrade/training_upgrade.py','selected config/model/collate/device/evaluation/stream/Trainer body through480; prior author record reused')]
    identities=[]
    for path,scope in own:
        digest=sha(ROOT/path);identities.append(dict(path=path,sha256=digest))
        record('llm-from-zero original local teaching code','SHA256 '+digest+' (local file identity)',path,scope,
               ['explicit model dtype/shape and source identity','sampler position is training state'],
               ['reuse known interfaces without repeating whole prior chapter'],['not a new external full-text reading'],['805','806','Lab39'])
    output=ROOT/'research/reading/pretraining-stability-reading.jsonl'
    with output.open('x',encoding='utf8',newline='\n') as f:
        for row in entries:f.write(json.dumps(row,ensure_ascii=False)+'\n')
    raw=ROOT/'.references/pretraining-stability/clip_grad-a1cb3cc.py'
    installed=ROOT/'.venv/Lib/site-packages/torch/nn/utils/clip_grad.py'
    assert raw.read_text(encoding='utf8')==installed.read_text(encoding='utf8')
    write(ROOT/'research/reading/pretraining-stability-source-identities.json',
          dict(date='2026-09-20',prior_source_files=identities,
               playbook_sha256=sha(ROOT/'.references/smollm-primary/playbook-article.mdx'),
               raw_clip_sha256=sha(raw),installed_clip_sha256=sha(installed),
               raw_installed_newline_normalized_equal=True,reading_records=len(entries),
               status='all records explicitly partial/reuse; no new whole-document reading count'))
    result=subprocess.run(['node',str(ROOT/'research/reading/pretraining-stability-math-check.mjs')],cwd=ROOT,
                          capture_output=True,text=True,encoding='utf8',check=True)
    parsed=json.loads(result.stdout);assert not result.stderr
    python_files=list((ROOT/'labs/39-pretraining-stability').glob('*.py'))
    python_files+=list((ROOT/'research/reading').glob('pretraining-stability-*.py'))
    for path in python_files:ast.parse(path.read_text(encoding='utf8'))
    parsed['python_ast_files']=[p.relative_to(ROOT).as_posix() for p in python_files]
    write(ROOT/'research/reading/pretraining-stability-static-validation.json',parsed)
    print(json.dumps(dict(reading_records=len(entries),math=sum(r['formulas'] for r in parsed['results']),
                         python_ast_files=len(python_files),status='passed'),ensure_ascii=False))


if __name__=='__main__':main()
