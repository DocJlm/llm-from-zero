"""Offline checks of seventeen reader packages. For internal review from a trusted checkout only."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import sys
import re
from reader_copies import run, invoke, read, stable, checksum,environment,save,ROOT,HERE

JOBS={
 2: ('.',[
   'labs/121-small-lm-project/prepare_v1.py --index labs/121-small-lm-project/data/author-v1/records.jsonl --output labs/121-small-lm-project/results/my-data',
   'labs/121-small-lm-project/verify_prepared_v1.py --index labs/121-small-lm-project/data/author-v1/records.jsonl --prepared labs/121-small-lm-project/results/my-data --output labs/121-small-lm-project/results/my-data-audit.json']),
 3: ('.',['labs/132-bebop-rejection/run.py --out labs/runs/my-run']),
 4: ('.',['labs/132-bebop-rejection/run.py --out labs/runs/my-run']),
 5: ('.',['run.py --out output-arithmetic','build-data.py --out output-data',
          'check-data.py --data output-data --out output-data-check','resource-budget.py --out output-budget']),
 6: ('.',['build-data.py --out my-data','check-data.py --data my-data --out my-data-check',
          'check-core.py --data my-data --out my-core-check --scratch my-check-scratch',
          'check-reference.py --out my-reference',
          'search.py --data my-data --split test --limit 4 --config configs/search-small.json --out my-search',
          'evaluate.py --data my-data --run my-search --out my-evaluation']),
 8: ('153-beat-preservation',['build-data.py --output my-data','check-data.py --data my-data --output my-data-check',
                             'check-alignment.py --data my-data --output my-alignment']),
 9: ('labs/157-warehouse-route',['test_routes.py','run_plan.py --verify plans/full-cpu-v1.json']),
 11: ('dit-gradients',['labs/110-diffusion-transformer/a_read_evidence.py --group foundations --case 1',
                       'labs/110-diffusion-transformer/a_read_evidence.py --group components',
                       'labs/110-diffusion-transformer/b_verify_probe.py']),
 12: ('multimodal-plan-inputs',[
      'labs/112-video-generation/c_job_plan_v1.py --output labs/112-video-generation/results/my-c-plan',
      'labs/113-unified-multimodal/probe_data_eval_v1.py --data labs/113-unified-multimodal/results/data-v1 --output labs/113-unified-multimodal/results/my-data-check',
      'labs/113-unified-multimodal/b_job_plan_v1.py --output labs/113-unified-multimodal/results/my-b-plan',
      'labs/113-unified-multimodal/c_plan_eval_v1.py plan --output labs/113-unified-multimodal/results/my-c-plan']),
 13: ('speech-clock',[
      'labs/104-audio-inputs/make_materials.py --out labs/104-audio-inputs/materials/my-run',
      'labs/104-audio-inputs/analyze_materials.py --materials labs/104-audio-inputs/materials/my-run --out labs/104-audio-inputs/results/my-run',
      'labs/105-speech-recognition/ctc_decoding.py --output labs/105-speech-recognition/results/my-prefix',
      'research/first-edition-review/part16-audio-check.py']),
 14: ('speech-generation',['research/first-edition-review/part16-voice-check.py',
      'labs/106-speech-generation/seed-audio-v1/run.py --out my-seed-run',
      'labs/106-speech-generation/seed-audio-v1/verify_saved.py my-seed-run']),
 15: ('video-time-evidence',[
      'labs/107-video-time-evidence/timeline_probe.py --output labs/107-video-time-evidence/results/my-timeline',
      'research/first-edition-review/part16-video-check.py']),
 16: ('vision-alignment',['labs/97-image-inputs/run.py --output labs/97-image-inputs/results/my-run --expectation-revision v2',
      'labs/98-visual-sequence/run.py --output labs/98-visual-sequence/results/my-run',
      'labs/99-image-text-alignment/run.py --output results/my-run',
      'research/first-edition-review/part16-score-check.py']),
 19: ('151-preserve-edits',['build-data.py --out data-new','check-data.py --data data-new --out data-check-new',
          'check-protocol.py --data data-new --out protocol-new']),
 21: ('.',['score_cli.py --inputs scorer-package-v2/inputs.jsonl --truth scorer-package-v2/truth.jsonl --responses scorer-package-v2/controls.jsonl --out scored-controls']),
 22: ('152-turning-boat',['check-data.py --data data-v1 --out verify-data-new',
          'check-protocol.py --data data-v1 --out verify-protocol-new',
          'check-score.py --data data-v1 --out verify-score-new',
          'check-plan.py --data data-v1 --out verify-plan-new']),
 23: ('vision-language',['labs/100-visual-language-connectors/run.py --output results/my-connectors',
      'labs/101-image-resolution/run.py --suite geometry --output results/my-geometry',
      'labs/101-image-resolution/check_document_mapping.py --output results/my-document',
      'research/first-edition-review/part16-budget-score.py --partial',
      'research/first-edition-review/part16-projector-check.py'])
}


def check(i,root,log):
    folder,cmds=JOBS[i]
    cwd=root/folder
    name={2:'labs/121-small-lm-project/README.md',9:'README_DOWNLOAD.md',21:'RUNNING.md'}.get(i,
          'README.md' if i in (5,6,8,19,22) else 'START.txt')
    guide=(root if i==9 else cwd)/name
    text=guide.read_text('utf-8-sig')
    if i==11:
        assert "$lab = 'labs/110-diffusion-transformer'" in text
        text=re.sub(r'"\$lab/(\w+\.py)"',r'labs/110-diffusion-transformer/\1',text)
    evidence=dict(cwd=folder,guide=guide.relative_to(root).as_posix(),guide_sha256=checksum(guide))
    lines=[]
    for cmd in cmds:
        line=next(n for n,l in enumerate(text.splitlines(),1) if l.endswith(cmd) and 'python ' in l)
        lines.append(line)
        print('line',line,flush=True)
        out,err=invoke(cwd,cmd,log)
    evidence['lines']=lines
    comparisons={
     2:[('labs/121-small-lm-project/results/my-data/report.json','labs/121-small-lm-project/results/data-stage-v2/prepared/report.json')],
     3:[('labs/runs/my-run/results.json','labs/132-bebop-rejection/cpu-run-v1/results.json')],
     4:[('labs/runs/my-run/results.json','labs/132-bebop-rejection/cpu-run-v1/results.json')],
     5:[('output-arithmetic/results.json','arithmetic-v1/results.json'),('output-data-check/results.json','data-check-v1/results.json')],
     6:[('my-data-check/results.json','data-check-v1/results.json'),('my-reference/results.json','reference-v1/results.json')],
     8:[('my-data-check/results.json','results/data-check-v2/results.json')],
     19:[('data-check-new/result.json','results/data-check-v2/result.json')],
     22:[('verify-data-new/report.json','results/data-check-v1/report.json')]
    }
    pairs=[]
    for a,b in comparisons.get(i,[]):
        x,y=cwd/a,cwd/b
        row=dict(new=a,saved=b,new_sha256=checksum(x),saved_sha256=checksum(y))
        changed=[k for k in read(x) if read(x).get(k)!=read(y).get(k)] if row['new_sha256']!=row['saved_sha256'] else []
        if changed:print('different fields',i,changed[:10],flush=True)
        row['same_json']=stable(read(x))==stable(read(y))
        pairs.append(row)
    if pairs:evidence['pairs']=pairs
    if i==12:
        f=cwd/'labs/112-video-generation/results/my-c-plan/requests.jsonl'
        rows=[json.loads(s) for s in f.read_text('utf8').splitlines()]
        assert len(rows)==96
        evidence['planned_requests']=len(rows)
    return evidence


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    base=Path(sys.argv[1]).resolve(strict=True)
    out=Path(sys.argv[2]).resolve(strict=True)
    for arg in sys.argv[3:]:
        i=int(arg)
        try:
            receipt=run(base,i,check)
            row=dict(environment=environment(),driver=checksum(Path(__file__)),row=i,record=receipt)
            save(out/f'{i}.json',row)
            print('OK',i,receipt['added'],flush=True)
        except Exception as exc:
            print('FAILED',i,repr(exc)[:1100],flush=True)
