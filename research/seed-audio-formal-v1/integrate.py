from pathlib import Path
import json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;oldD=R/'research/seed-video-formal-v1'
rel='docs/.vitepress/theme/index.js';old=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==old
needle=b"    app.component('VideoEvidenceLab', defineAsyncComponent(() => import('./components/VideoEvidenceLab.vue')))"
assert old.count(needle)==1
add=''.join("\n    app.component('"+name+"', defineAsyncComponent(() => import('./components/"+name+".vue')))" for name in ['ContextSpeechLab','InterpretationCommitLab','SpeechRewardLab'])
(R/rel).write_bytes(old.replace(needle,needle+add.encode()))
docs=['docs/zh-cn/models/seed-video.md','docs/zh-cn/course/16-multimodal/speech-recognition.md','docs/zh-cn/course/16-multimodal/speech-generation-dialogue.md','docs/zh-cn/labs/reference-voice.md','docs/zh-cn/labs/beat-preservation.md']
roots=['labs/105-speech-recognition','labs/106-speech-generation','labs/143-reference-voice','labs/153-beat-preservation']
for rel in docs+[x+'/README.md' for x in roots]:
    old=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==old
    if rel.startswith('docs/'):
        text='''## 继续阅读Seed声音机制与同传

[Seed声音专题](/zh-cn/models/seed-audio)区分听写、合成、同传、全双工与场景生成。[Seed-TTS](/zh-cn/papers/seed-tts)解释音色解耦，[Seed-ASR交互](/zh-cn/papers/seed-asr#context-speech)展示上下文与声学冲突，[CLASI交互](/zh-cn/papers/clasi#interpretation-commit)比较首词、全程等待和遗漏，[LiveInterpret奖励交互](/zh-cn/papers/seed-liveinterpret#speech-reward)检查只追时长的漏洞。

[全双工带读](/zh-cn/papers/seed-full-duplex)继续到播放期间的收听与打断，[场景音频带读](/zh-cn/papers/seed-scene-audio)连接人物、台词和环境声。下载[声音原创伴随包](/labs/seed-audio/seed-audio-v1.zip)，解压运行`python -B run.py --out outputs/my-run`，再用`python -B verify_saved.py outputs/my-run`核保存记录。

包内14组有限核查使用242个所选公开数值及原创反例；DESIGN.md另给上下文学习、读写策略、真实媒体评价与CPU至多GPU完整增量设计。B/C/D新增入口尚未实现或执行，既有实验结果保持各自范围。'''
    else:
        link='seed-audio-v1/README.md' if '/106-' in rel else '../106-speech-generation/seed-audio-v1/README.md'
        text=f'''## Seed声音原创伴随包

[seed-audio-v1]({link})增加14组可运行有限核查和独立保存记录复核，覆盖上下文概率、语义提交、奖励平顶与历史表格。DESIGN.md冻结B1/B2材料、划分/对照、C真实媒体/盲听/计时和D CPU至多GPU资源与恢复；新增B/C/D入口尚未实现或执行。原代码、材料和结果不重写，不把算术通过当新的语音模型成绩。'''
    (R/rel).write_bytes(old+('\n\n'+text+'\n').encode())
for name in ['pw.py','pw-run.py','browser-runtime-start.js']:
    text=(oldD/name).read_text('utf8').replace('seed-video','seed-audio').replace('seedvideo','seedaudio').replace('seedVideo','seedAudio')
    (D/name).write_text(text,encoding='utf8',newline='\n')
text=(oldD/'check-content.mjs').read_text('utf8').replace('seed-video-formal','seed-audio-formal')
text=text.replace("['models/seed-video','papers/seedance','papers/seedance-audio-video','papers/seedance-evaluation']","['models/seed-audio','papers/seed-tts','papers/seed-asr','papers/clasi','papers/seed-liveinterpret','papers/seed-full-duplex','papers/seed-scene-audio']")
text=text.replace('405','412').replace('398','405').replace('content-check-v2.json','content-check-v1.json')
(D/'check-content.mjs').write_text(text,encoding='utf8',newline='\n')
text=(oldD/'build-package.py').read_text('utf8').replace('seed-video','seed-audio').replace('152-turning-boat','106-speech-generation')
text=text.replace('==20','==16').replace("'members':20","'members':16").replace("'manifest_files':19","'manifest_files':15")
(D/'build-package.py').write_text(text,encoding='utf8',newline='\n')
text=(oldD/'check-companion-controls.py').read_text('utf8').replace('152-turning-boat/seed-video-v1','106-speech-generation/seed-audio-v1').replace('disclosures.json','mechanisms.json')
text=text.replace("o.__setitem__('numeric_bounds_checked',9)","o.__setitem__('chart_selected_numeric_cells',70)")
text=text.replace("o.__setitem__('model_calls',False)","o.__setitem__('model_runs',False)")
text=text.replace("o.pop('bounds_per_disclosure')","o['results'].pop('adaptive_kl_positive_bound')")
text=text.replace("o.__setitem__('text_interval_span_ratio',float('nan'))","o.__setitem__('chart_selected_numeric_cells',float('nan'))")
text=text.replace("text.replace('10000','1e999')","text.replace('1250','1e999')")
(D/'check-companion-controls.py').write_text(text,encoding='utf8',newline='\n')
(D/'integration.json').write_text(json.dumps({'append_only':docs+[x+'/README.md' for x in roots],'new_components':3,'new_pages':7,'expected_content':405,'navigation':7,'new_reading_credit':0},ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print('Registered three widgets and appended nine preserved entrances.')
