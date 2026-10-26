from pathlib import Path
R=Path(__file__).resolve().parents[2]
IDS=['model-seed-audio','paper-seed-tts','paper-seed-asr','paper-clasi','paper-seed-liveinterpret','paper-seed-full-duplex','paper-seed-scene-audio']
SOURCES={
 'tts':('Seed-TTS: A Family of High-Quality Versatile Speech Generation Models','https://arxiv.org/abs/2406.02430v1','v1，2024-06-04，18页'),
 'asr':('Seed-ASR: Understanding Diverse Speech and Contexts with LLM-based Speech Recognition','https://arxiv.org/abs/2407.04675v2','v2，2024-07-10，20页'),
 'clasi':('Towards Achieving Human Parity on End-to-end Simultaneous Speech Translation via LLM Agent','https://arxiv.org/abs/2407.21646v2','v2，arXiv 2024-08-30，PDF首页2024-09-02，28页'),
 'live':('Seed LiveInterpret 2.0: End-to-end Simultaneous Speech-to-speech Translation with Your Voice','https://arxiv.org/abs/2507.17527v3','v3，arXiv 2025-07-27，PDF首页2025-07-29，17页'),
 'duplex':('Seeduplex官方发布文','https://seed.bytedance.com/en/blog/introducing-seed-full-duplex-speech-llm-attentive-listening-robust-interference-suppression-enabling-more-natural-interaction','2026-04-09，全文文字及两静态图'),
 'scene':('Seed Audio 1.0官方发布文','https://seed.bytedance.com/en/blog/from-speech-to-audio-creation-introducing-the-seed-audio-1-0-audio-creation-model','2026-07-20，全文文字及三静态图'),
 'realtime':('SeedRealtime官方发布文','https://seed.bytedance.com/en/blog/seedrealtime-audio-visual-full-duplex-llm-released-toward-omni-modal-natural-interaction','2026-08-05，全文文字；演示音视频另属媒体证据')}
def page(slug,id,title,description,kind,order,keys,body,questions):
    s=''.join('  - title: "'+SOURCES[k][0]+'"\n    url: '+SOURCES[k][1]+'\n    version: '+SOURCES[k][2]+'\n' for k in keys)
    original=SOURCES[keys[0]]
    text=f'''---
id: {id}
title: {title}
description: {description}
kind: {kind}
part: Seed与声音模型
order: {order}
originalTitle: "{original[0]}"
originalUrl: {original[1]}
sourceChecked: 2026-10-27
code: labs/106-speech-generation/seed-audio-v1
prerequisites:
  - id: course-audio-inputs
    title: 声音怎样变成模型输入
    link: /zh-cn/course/16-multimodal/audio-inputs
related: [{', '.join(x for x in IDS if x!=id)}]
sources:
{s}---

# {title}

{body.strip()}

## 检查你能否解释这个例子

'''
    assert len(questions)==6
    for q,a in questions:text+=f'<details class="check-question">\n<summary>{q}</summary>\n\n{a}\n\n</details>\n\n'
    p=R/'docs/zh-cn'/f'{slug}.md';p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('x',encoding='utf8',newline='\n') as f:f.write(text.rstrip()+'\n')
