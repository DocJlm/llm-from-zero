from pathlib import Path
import json,hashlib
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
changes={
 'docs/zh-cn/models/hunyuan-hy4.md':[
 ('官方文章的获取缺口仍单列；这组公式来自已读固定HF实现。','这组公式以固定HF实现为依据，独立iHC文章未作为本节的公式来源。'),
 ('实现主四流构造，把原softmax读入留作另行定义的可选对照。','实现主四流构造；若另设softmax读入对照，应单独定义其归一化和变量。')],
 'docs/zh-cn/labs/index-reuse.md':[
 ('若重做本批六步、128词元诊断：','若重做六步、128词元诊断：'),
 ('两候选、实验页和两项小交互最后接入现有VitePress：一个展示跨册证据路径与层间选址，一个展示恒等旁路、读写门和恢复状态；与主线稀疏注意力、IndexCache、残差、缓存及现有实验建立互链。公式、搜索、目录、下载、移动布局、进度/书签和练习答案另作真实浏览器验收。','复现实验时，把每组的配置、真实运行日志、失败请求和独立评分一起归档。先用本页两项交互区分位置复用和四流读写，再核对源码；交互中的卡片数值不能代替完整模型的学习结果。')]
}
rows=[]
for name,replacements in changes.items():
 p=R/name;before=p.read_bytes();snap=D/'before-reader-review'/name;snap.parent.mkdir(parents=True,exist_ok=True);assert not snap.exists();snap.write_bytes(before);s=before.decode()
 for a,b in replacements:assert s.count(a)==1;s=s.replace(a,b)
 p.write_bytes(s.encode());rows.append({'path':name,'before_sha256':hashlib.sha256(before).hexdigest(),'after_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'replacements':replacements})
with (D/'reader-text-review.json').open('x',encoding='utf8') as f:json.dump({'passed':True,'scope':'Remove production-plan language from reader text; core source, design and experiment evidence unchanged','changes':rows},f,ensure_ascii=False,indent=2);f.write('\n')
print({'reader_text_adjusted':len(rows)})
