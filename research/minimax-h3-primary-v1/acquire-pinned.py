from acquire import batch,C,D
import json
targets=[];pins={}
for key in ['h3','music3']:
    meta=json.loads((C/key/'hf-meta.json').read_bytes());pins[key]={k:meta.get(k) for k in ['id','sha','private','gated','lastModified']}
h3=['README.md','LICENSE','docs/QA-about-License.md','model_index.json','modular_model_index.json','transformer/config.json','transformer_ref/config.json','vae/config.json','audio_vae/config.json','text_encoder/config.json','processor/preprocessor_config.json','processor/video_preprocessor_config.json','scheduler/scheduler_config.json','audio_scheduler/scheduler_config.json','FL2VA/transformer/config.json','Ref2VA/transformer/config.json','FL2VA/video_vae/config.json','FL2VA/video_vae/source/config.json','FL2VA/audio_vae/config.json','FL2VA/model_index.json','Ref2VA/model_index.json','docs/VIDEO_PROMPT_WRITING_GUIDE_base_en.md','docs/VIDEO_PROMPT_WRITING_GUIDE_ref_en.md']
h3+=['scripts/readme/'+n+'.sh' for n in ['reproducible-768p-t2va-request','reproducible-768p-fl2va-request','reproducible-768p-ref2va-request','full-2k-t2va-h3-context-ir','full-2k-t2va-h3-base','full-2k-t2va-h3-regenerate-2k','full-2k-t2va-reference-2k-result-by-directly-calling-open-platform-api']]
music=['README.md','LICENSE','config.json','language_model/config.json','rvq_depth_decoder/config.json','condition_encoder/config.json','transformer/config.json','vocoder/config.json','modular_model_index.json']
for key,names in [('h3',h3),('music3',music)]:
    meta=pins[key]
    for name in names:targets.append((key+'/hf/'+name,f'https://huggingface.co/{meta["id"]}/resolve/{meta["sha"]}/{name}'))
gh=json.loads((C/'music3/github-head.json').read_bytes());pins['music3_github']={'repository':'MiniMax-AI/MiniMax-Music3','sha':gh['sha']}
targets.append(('music3/github/README.md',f'https://raw.githubusercontent.com/MiniMax-AI/MiniMax-Music3/{gh["sha"]}/README.md'))
(D/'pins.json').write_text(json.dumps(pins,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
batch(targets,'pinned-acquisition')
