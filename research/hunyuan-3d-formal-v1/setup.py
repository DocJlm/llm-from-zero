from pathlib import Path
import json,shutil,subprocess,datetime
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
rows=['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json','docs/.vitepress/theme/index.js','docs/.vitepress/theme/data/catalog.json',
'docs/zh-cn/course/16-multimodal/latent-image-generation.md','docs/zh-cn/course/16-multimodal/flow-matching.md','docs/zh-cn/course/16-multimodal/video-time-evidence.md','docs/zh-cn/models/hunyuan-image.md','docs/zh-cn/models/hunyuan-video.md','docs/zh-cn/resources/memory-ledger.md']
for rel in rows:
    p=D/'before'/rel;p.parent.mkdir(parents=True,exist_ok=True)
    if p.exists():assert p.read_bytes()==(R/rel).read_bytes()
    else:shutil.copyfile(R/rel,p)
with (D/'start.json').open('x',encoding='utf8') as f:json.dump({'parent_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip(),
    'date':datetime.datetime.now(datetime.timezone.utc).isoformat(),'previous_goal_turn':'progress','scope':'Five Hunyuan3D guides, Lab154 page, actual asset interaction, package and local site verification'},f,ensure_ascii=False,indent=2);f.write('\n')
shutil.copyfile(R/'research/hunyuan-3d-lab-run-v1/run-command.py',D/'run-command.py')
(D/'setup-observation.md').write_text('初次备份列表误用了不存在的image-generation.md，复制到该项时退出。已有六项备份完整、项目原件未改；随后读取目录索引，以实际latent-image-generation.md定位继续。不是内容或运行失败。\n','utf8')
print('before snapshots and previous-turn progress recorded')
