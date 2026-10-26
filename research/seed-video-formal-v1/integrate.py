from pathlib import Path
import json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;oldD=R/'research/seed-image-formal-v1'
rel='docs/.vitepress/theme/index.js';old=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==old
needle=b"    app.component('ImageAccelerationLab', defineAsyncComponent(() => import('./components/ImageAccelerationLab.vue')))"
assert old.count(needle)==1
add=''.join("\n    app.component('"+name+"', defineAsyncComponent(() => import('./components/"+name+".vue')))" for name in ['CausalVideoBudgetLab','AVTimelineLab','VideoEvidenceLab'])
(R/rel).write_bytes(old.replace(needle,needle+add.encode()))
paths=['docs/zh-cn/models/seed-image.md','docs/zh-cn/course/16-multimodal/video-generation.md','docs/zh-cn/labs/turning-boat.md','docs/zh-cn/labs/beat-preservation.md','labs/152-turning-boat/README.md','labs/153-beat-preservation/README.md']
for rel in paths:
    old=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==old
    if rel.startswith('docs/'):
        text='''## 继续阅读Seed视频机制与评价

[Seed视频专题](/zh-cn/models/seed-video)把首帧条件、连续动作、联合音画与参考编辑连接起来。[Seedance 1.0带读](/zh-cn/papers/seedance#causal-video-budget)可操作首帧形状与分阶段耗时，[音画带读](/zh-cn/papers/seedance-audio-video#av-timeline)区分时间和人物错配，[评价带读](/zh-cn/papers/seedance-evaluation#video-evidence)比较均分、门槛与联合通过。

下载[Seed视频原创伴随包](/labs/seed-video/seed-video-v1.zip)，解压进入目录后执行：

```powershell
python -B run.py --out outputs/my-run
python -B verify_saved.py outputs/my-run
```

标准库入口提供11组固定核查，包含2,008个历史数值结构与范围、163个校验子集、80个支持标记及原创反例。DESIGN.md另给双角色路径修改、声音时钟/身份消融、240请求服务评价和CPU至八GPU方案；新增B/C/D入口仍是设计，尚未实现或执行。既有实验结果不因此改变，也没有默认云GPU费用。'''
    else:
        link='seed-video-v1/README.md' if '/152-' in rel else '../152-turning-boat/seed-video-v1/README.md'
        text=f'''## Seed视频原创伴随包

[seed-video-v1]({link})提供11组可运行有限核查与独立保存记录复核。DESIGN.md完整冻结双角色路径修改、时间/身份对照、服务评价与CPU至八GPU预算和恢复；B/C/D新增入口未实现或执行。原实验、数据和质量记录保持，算术通过不替代模型学习。'''
    (R/rel).write_bytes(old+('\n\n'+text+'\n').encode())
for name in ['build-package.py','pw.py','pw-run.py','browser-runtime-start.js']:
    text=(oldD/name).read_text('utf8').replace('seed-image','seed-video').replace('151-preserve-edits','152-turning-boat').replace('seedimage','seedvideo').replace('seedImage','seedVideo')
    (D/name).write_text(text,encoding='utf8',newline='\n')
text=(oldD/'check-content.mjs').read_text('utf8').replace('seed-image-formal','seed-video-formal')
text=text.replace("['models/seed-image','papers/seedream','papers/seededit','papers/rewarddance','papers/hyper-bagel']","['models/seed-video','papers/seedance','papers/seedance-audio-video','papers/seedance-evaluation']")
text=text.replace('401','405').replace('394','398').replace('content-check-v2.json','content-check-v1.json')
text='\n'.join(line for line in text.splitlines() if not line.startswith("assert(fs.readFileSync('docs/zh-cn/papers/"))+'\n'
(D/'check-content.mjs').write_text(text,encoding='utf8',newline='\n')
text=(oldD/'check-companion-controls.py').read_text('utf8').replace('151-preserve-edits/seed-image-v1','152-turning-boat/seed-video-v1').replace('support.json','disclosures.json').replace('primary.json','mechanisms.json')
text=text.replace("o['results'][0].__setitem__('relative_percent_main',5.0)","o.__setitem__('numeric_bounds_checked',9)")
text=text.replace("o['results'].pop()","o.pop('bounds_per_disclosure')")
text=text.replace("o['results'][0].__setitem__('relative_percent_main',float('nan'))","o.__setitem__('text_interval_span_ratio',float('nan'))")
text=text.replace("text.replace('3.9215686274509802','1e999')","text.replace('10000','1e999')")
(D/'check-companion-controls.py').write_text(text,encoding='utf8',newline='\n')
(D/'integration.json').write_text(json.dumps({'append_only':paths,'new_components':3,'new_pages':4,'expected_content':398,'navigation':7,'new_reading_credit':0},ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print('Registered three widgets and appended six preserved entrances.')
