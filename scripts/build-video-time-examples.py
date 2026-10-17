"""Export frozen authored Lab107 data for browser teaching; never re-run a lab."""
from pathlib import Path
import hashlib
import json

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'docs/.vitepress/theme/data/video-time-examples.json'
RECEIPT=ROOT/'research/video-interaction-source-v1.json'


def identity(p):
    b=p.read_bytes();return dict(path=p.relative_to(ROOT).as_posix(),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())


def records(obj):
    if isinstance(obj,dict):
        if all(k in obj for k in ['path','bytes','sha256']):yield obj
        else:
            for value in obj.values():yield from records(value)
    elif isinstance(obj,list):
        for value in obj:yield from records(value)


def main():
    if OUT.exists() or RECEIPT.exists():raise SystemExit('Preserve the existing teaching export')
    registry={}
    for name in ['video-videomae-c1-run-acceptance-v1.json','video-videomme-reading-acceptance-v1.json',
                 'video-tall-reading-acceptance-v1.json','video-d-design-acceptance-v1.json',
                 'manifests/multimodal-video-qwen3vl-contract-v1.json']:
        for item in records(json.loads((ROOT/'research'/name).read_text(encoding='utf-8'))):registry[item['path']]=item
    used={}
    def read(name):
        path=ROOT/name;item=identity(path);old=registry[name]
        if (item['bytes'],item['sha256'])!=(old['bytes'],old['sha256']):raise ValueError('Frozen source changed: '+name)
        used[name]=item
        return json.loads(path.read_text(encoding='utf-8'))
    original=read('labs/107-video-time-evidence/timeline-inputs-v1.json')
    results=read('labs/107-video-time-evidence/results/first-run-v1/results.json')
    media={}
    for case in ['B04','B05','B06']:
        obs=read(f'labs/107-video-time-evidence/results/media-first-v1/{case}-check.json')['observations']
        media[case]={'video_times':obs['video_times'],'alignment':obs['alignment'],
                     'stream_origins':[{k:s[k] for k in ['codec_type','time_base','start_pts']} for s in obs['metadata']['streams']]}
    tall=read('research/video-tall-metric-cases-v1.json')
    tall_actual=read('research/results/video-tall-metrics-first-v1/report.json')
    parser=read('research/results/video-videomme-parser-first-v1/report.json')
    exercises=read('labs/107-video-time-evidence/exercise-inputs-v1.json')
    config=read('.references/multimodal-video/qwen3vl-contract-v1/model/config.json')
    output={
        'scope':'Authored browser arithmetic and saved finite observations, not live model predictions or hardware measurements',
        'timeline':{'source':original['source'],'baselines':[r for r in results if r['operation'] in ['uniform_slots','sample']],
                    'precision':next(r for r in results if r['id']=='T20')},
        'alignment':media,
        'model_config':{'text':{k:config['text_config'][k] for k in ['num_hidden_layers','num_key_value_heads','head_dim','max_position_embeddings']},
                        'vision':{k:config['vision_config'][k] for k in ['patch_size','temporal_patch_size','spatial_merge_size']}},
        'metrics':{k:tall[k] for k in ['duration','iou_cases','queries','ranking_cases','coupled_nms']},
        'metric_observations':{k:tall_actual[k] for k in ['ranking','top1_mean_iou_fraction','coupled_nms']},
        'parser_observations':parser['parser'],
        'denominator_observations':[{k:s[k] for k in ['id','expected_questions','parsed','correct','printed_overall_percent']} for s in parser['scores']],
        'exercises':{c['id']:c for c in exercises['cases']},
        'sources':list(used.values()),
    }
    OUT.parent.mkdir(parents=True,exist_ok=True)
    with OUT.open('xb') as f:f.write((json.dumps(output,ensure_ascii=False,separators=(',',':'))+'\n').encode())
    receipt={'scope':'Read-only export from frozen authored sources, no upstream code or model weights included',
             'sources':list(used.values()),'output':identity(OUT),'script':identity(Path(__file__)),
             'experiment_rerun':False,'model_execution':False}
    with RECEIPT.open('xb') as f:f.write((json.dumps(receipt,ensure_ascii=False,indent=2)+'\n').encode())
    print(json.dumps({'output':identity(OUT),'verified_sources':len(used),'old_lab_rerun':False},ensure_ascii=False))


if __name__=='__main__':main()
