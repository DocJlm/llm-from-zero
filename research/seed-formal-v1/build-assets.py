from pathlib import Path
import hashlib,json,shutil,sys,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/157-warehouse-route';A=R/'docs/public/labs/157-warehouse-route'
sys.path.insert(0,str(L))
from route_io import write_json
from independent_score import grade
A.mkdir(parents=True,exist_ok=False)
details=json.loads((L/'queues/version-v2/continuous/details.json').read_text(encoding='utf8'))
tasks={t['id']:t for t in [json.loads(x) for x in (L/'data-v1/diagnostic/test/inputs.jsonl').read_text(encoding='utf8').splitlines()]}
observed={'kind':'actual CPU snapshot replay','source':'labs/157-warehouse-route/queues/version-v2/continuous','rows':[]}
for row in details:
    observed['rows'].append({'id':row['id'],'tokens':row['tokens'],'discarded_tokens':sum(len(x['tokens']) for x in row['discarded']),
                            'strict_success':grade(tasks[row['id']],[x['action'] for x in row['tokens']])['success']})
write_json(R/'docs/.vitepress/theme/data/seed-queue-observation.json',observed)
selected=list(L.glob('*.py'))+list(L.glob('*.md'))
for directory in ['configs','data-v1','baselines-v1','plans','reports','simulations','group-sampling','queue-policies-v1','results/core-v3']:
    selected += [p for p in (L/directory).rglob('*') if p.is_file()]
selected += [R/'LICENSE.md',R/'THIRD_PARTY_NOTICES.md',R/'research/seed-intake-v1/experiment-design.md',
 R/'research/reading/seed-rl-adoption-v1.md',R/'research/warehouse-route-core-v1/diagnostic-comparison-v3.json',
 R/'research/warehouse-route-core-v1/portable-inference-check.json',R/'research/warehouse-route-queue-v1/queue-check-v2.json',
 R/'research/warehouse-route-queue-v1/probability-replay.json']
blobs={p.relative_to(R).as_posix():p.read_bytes() for p in sorted(set(selected))}
readme='''# Lab157原创源码与数据包

解压后进入 labs/157-warehouse-route。标准库数据/评分/解析基线不需要模型依赖：
python -B test_routes.py
python -B run_plan.py --verify plans/full-cpu-v1.json

神经部分实测运行时：Python3.13.7、PyTorch2.9.1+cpu、NumPy2.3.5。
NEURAL_GUIDE与QUEUE_GUIDE列实际命令。CPU完整21配置/147命令仅计划；GPU/DDP为设计。
包含原创数据与诊断三快照；不含上游源码/论文/模型权重、依赖或虚拟环境。
三个单模型推理、独立评分和队列专用包另行下载。源代码包里的queue-policies-v1可直接供队列命令使用。
重复训练/故障检查点保留在主仓库及研究台账，未重复塞进本下载。此选择不改变其真实失败状态。
仓库：https://github.com/DocJlm/llm-from-zero 。CC-BY-NC-SA-4.0及来源说明见LICENSE.md和THIRD_PARTY_NOTICES.md。
'''
blobs['README_DOWNLOAD.md']=readme.encode('utf8')
source_manifest={'format':'warehouse-source-bundle-v1','files':[{'path':n,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()} for n,b in sorted(blobs.items())],
 'excludes':'upstream snapshots, dependencies, environments, repeated/failed binary checkpoints; preserved in repository research records',
 'model_calls_during_packaging':0}
blobs['SOURCE-MANIFEST.json']=(json.dumps(source_manifest,ensure_ascii=False,indent=2)+'\n').encode('utf8')
archive=A/'warehouse-source-v1.zip'
with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED) as z:
    for n,b in sorted(blobs.items()):
        entry=zipfile.ZipInfo(n,date_time=(2026,10,26,0,0,0));entry.compress_type=zipfile.ZIP_DEFLATED;z.writestr(entry,b)
mapping={
 'warehouse-score-v1.zip':L/'packages/warehouse-score-v1.zip',
 'warehouse-neural-v1.zip':L/'packages/warehouse-neural-v1.zip',
 'warehouse-prefix-queue-v1.zip':L/'packages/warehouse-prefix-queue-v1.zip',
 'full-cpu-plan.json':L/'plans/full-cpu-v1.json','run-report.json':L/'reports/run-v1.json',
 'virtual-schedule.json':L/'simulations/schedule-v1.json','group-summary.json':L/'group-sampling/v1/summary.json',
 'queue-summary.json':L/'queues/version-v2/continuous/summary.json',
 'diagnostic-comparison.json':R/'research/warehouse-route-core-v1/diagnostic-comparison-v3.json',
 'probability-replay.json':R/'research/warehouse-route-queue-v1/probability-replay.json','dataset-manifest.json':L/'data-v1/manifest.json'}
for name,source in mapping.items():shutil.copyfile(source,A/name)
write_json(A/'source-manifest.json',source_manifest)
assets=[{'path':p.relative_to(R).as_posix(),'url':'/labs/157-warehouse-route/'+p.name,'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in sorted(A.iterdir())]
write_json(A/'download-manifest.json',{'assets':assets,'all_original_or_permitted_project_material':True,'upstream_snapshots_included':False})
assets.append({'path':(A/'download-manifest.json').relative_to(R).as_posix(),'url':'/labs/157-warehouse-route/download-manifest.json','bytes':(A/'download-manifest.json').stat().st_size,'sha256':hashlib.sha256((A/'download-manifest.json').read_bytes()).hexdigest()})
write_json(D/'assets.json',{'assets':assets,'source_bundle_members':len(blobs),'source_bundle_bytes':archive.stat().st_size,
          'source_files':source_manifest['files'],'observed_widget_sha256':hashlib.sha256((R/'docs/.vitepress/theme/data/seed-queue-observation.json').read_bytes()).hexdigest()})
print({'assets':len(assets),'source_members':len(blobs),'source_bytes':archive.stat().st_size,'model_calls':0})
