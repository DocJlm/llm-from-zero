from pathlib import Path
import json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
rel='docs/.vitepress/theme/index.js';old=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==old
needle=b"    app.component('SpeechRewardLab', defineAsyncComponent(() => import('./components/SpeechRewardLab.vue')))"
assert old.count(needle)==1
addition=''.join("\n    app.component('"+name+"', defineAsyncComponent(() => import('./components/"+name+".vue')))" for name in ['SpatialCameraLab','SpatialEvaluationLab'])
(R/rel).write_bytes(old.replace(needle,needle+addition.encode(),1))
texts={
 'models/seed-vision':'视觉理解还可继续到空间。[Seed空间路线](/zh-cn/models/seed-spatial)区分生成资产与重建已观察区域；[DA3带读](/zh-cn/papers/depth-anything-3)用像素、Z深度和相机变换把空间点算出来，避免把漂亮深度图直接当成完整世界。',
 'models/seed-image':'从一张图走到可换灯资产，还需分清形状、底色与光照。[Seed3D1.0](/zh-cn/papers/seed3d-1)解释多视图RGB到PBR的级联，[Seed3D2.0](/zh-cn/papers/seed3d-2)进一步合并材质生成并分解部件；总览见[Seed空间路线](/zh-cn/models/seed-spatial)。',
 'models/seed-video':'生成运动可以为关节估计提供先验，但不是对真实机构的测量。[Seed3D2.0带读](/zh-cn/papers/seed3d-2)区分部件、关节与物理验收，[Seed空间路线](/zh-cn/models/seed-spatial)把视频、资产与几何重建的任务边界接起来。',
 'models/hunyuan-3d':'[Seed空间路线](/zh-cn/models/seed-spatial)提供另一组可比较的设计：[Seed3D1.0](/zh-cn/papers/seed3d-1)的几何与材质级联、[2.0](/zh-cn/papers/seed3d-2)的粗到细、部件和关节。比较时固定输入条件、换灯协议和资产门，不能把不同模型的漂亮示例直接排成质量榜。',
 'models/hunyuan-world':'[DA3带读](/zh-cn/papers/depth-anything-3)继续解释深度、ray与相机如何形成共同空间；[评价交互](/zh-cn/papers/depth-anything-3#spatial-evaluation)显示统一坐标后仍可能漏点。[Seed空间总览](/zh-cn/models/seed-spatial)另将这种重建与不可见部分生成分开。',
 'labs/star-surface':'[Seed3D1.0](/zh-cn/papers/seed3d-1)把统一场、多视图、PBR与UV串成资产流程，[Seed3D2.0](/zh-cn/papers/seed3d-2)继续到粗到细、部件与关节。[空间CPU伴随包](/labs/seed-spatial/seed-spatial-v1.zip)提供漏薄面、光照歧义和数值复算；DESIGN.md给完整增量设计，新增学习分支尚未执行，原实验诊断保持原结论。',
 'labs/doorway-world':'[Seed空间路线](/zh-cn/models/seed-spatial)区分资产补全与已观察空间重建。[DA3相机交互](/zh-cn/papers/depth-anything-3#spatial-camera)检查Z深度与坐标方向，[评价交互](/zh-cn/papers/depth-anything-3#spatial-evaluation)检查共同尺度和固定分母。下载[空间CPU伴随包](/labs/seed-spatial/seed-spatial-v1.zip)，解压运行`python -B run.py --out outputs/my-run`，再用`python -B verify_saved.py outputs/my-run`复核保存结果。增量训练设计不改变本实验既有失败结果。',
}
for slug,text in texts.items():
 rel='docs/zh-cn/'+slug+'.md';old=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==old
 (R/rel).write_bytes(old+('\n\n## 继续阅读Seed空间机制\n\n'+text+'\n').encode())
for root in ['labs/154-star-surface','labs/155-doorway-world']:
 rel=root+'/README.md';old=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==old
 link='../155-doorway-world/seed-spatial-v1/README.md' if '154-' in root else 'seed-spatial-v1/README.md'
 text=f'\n\n## Seed空间增量设计与CPU伴随包\n\n[seed-spatial-v1]({link})提供18组标准库核查与独立保存复核，含498个选定公开数值以及相机/点集/AUC例子。DESIGN.md冻结B1透视depth/ray学习、B2同预算粗到细查询、B3部件/关节及独立评分、数据隔离、CPU至多GPU预算和恢复；新增学习入口尚未实现或执行。旧数据、训练、资产与失败诊断不覆盖，不把算式通过当新的模型成绩。\n'
 (R/rel).write_bytes(old+text.encode())

OLD=R/'research/seed-audio-formal-v1'
for name in ['pw.py','pw-run.py','browser-runtime-start.js']:
 text=(OLD/name).read_text('utf8').replace('seed-audio','seed-spatial').replace('seedaudio','seedspatial').replace('seedAudio','seedSpatial')
 (D/name).write_text(text,encoding='utf8',newline='\n')
text=(OLD/'start-preview.ps1').read_text('utf8').replace('build-v2','build-v1').replace('4228','4230').replace('Seed audio','Seed spatial')
(D/'start-preview.ps1').write_text(text,encoding='utf8',newline='\n')
text=(OLD/'check-content.mjs').read_text('utf8').replace('seed-audio-formal','seed-spatial-formal').replace("['models/seed-audio','papers/seed-tts','papers/seed-asr','papers/clasi','papers/seed-liveinterpret','papers/seed-full-duplex','papers/seed-scene-audio']","['models/seed-spatial','papers/seed3d-1','papers/seed3d-2','papers/depth-anything-3']")
text=text.replace('412','416').replace('405','409')
(D/'check-content.mjs').write_text(text,encoding='utf8',newline='\n')
text=(OLD/'build-package.py').read_text('utf8').replace('seed-audio','seed-spatial').replace('106-speech-generation','155-doorway-world').replace('==16','==17').replace("'members':16","'members':17").replace("'manifest_files':15","'manifest_files':16")
(D/'build-package.py').write_text(text,encoding='utf8',newline='\n')
text=(OLD/'check-companion-controls.py').read_text('utf8').replace('106-speech-generation/seed-audio-v1','155-doorway-world/seed-spatial-v1')
text=text.replace("o.__setitem__('chart_selected_numeric_cells',70)","o.__setitem__('numeric_cells',499)")
text=text.replace("o.__setitem__('model_runs',False)","o['actual_execution'].__setitem__('neural_model_calls',False)")
text=text.replace("o['results'].pop('adaptive_kl_positive_bound')","o['checks'].pop(2)")
text=text.replace("o.__setitem__('chart_selected_numeric_cells',float('nan'))","o.__setitem__('numeric_cells',float('nan'))")
text=text.replace("text.replace('1250','1e999')","text.replace('\"numeric_cells\": 498','\"numeric_cells\": 1e999')")
(D/'check-companion-controls.py').write_text(text,encoding='utf8',newline='\n')
(D/'integration.json').write_text(json.dumps({'append_only_docs':list(texts),'append_only_README':['labs/154-star-surface/README.md','labs/155-doorway-world/README.md'],'new_pages':4,'new_widgets':2,'formal_content':409,'navigation':7,'new_full_reading_credit':0},ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print('Integrated four entrances and two widgets; existing prose and README bytes retained.')
