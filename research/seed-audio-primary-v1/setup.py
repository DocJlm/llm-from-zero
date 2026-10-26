from pathlib import Path
import json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
BASE='5100f28ae6e33f050f14f6bfcebf6523abc759b2'
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R).decode().strip()==BASE
assert not subprocess.check_output(['git','diff','HEAD','--name-only'],cwd=R).strip()
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']:
    p=D/'before'/rel;p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('xb') as f:f.write((R/rel).read_bytes())
with (D/'start.json').open('x',encoding='utf8') as f:json.dump({'parent_commit':BASE,'previous_goal_turn':'progress','goal_status':'active','formal_content':398,'navigation':7,'scope':'audio history and simultaneous interpretation primary reports; full-duplex and scene-audio official disclosures; no media listening credit','new_agents':0,'model_calls':0,'public_release':False},f,indent=2);f.write('\n')
(D/'run-command.py').write_bytes((R/'research/seed-video-primary-v1/run-command.py').read_bytes())
source=(R/'research/seed-video-primary-v1/acquire-pages.py').read_text('utf8')
begin=source.index('items=[');end=source.index('\ndef fetch(',begin)
items=[('audio-index','https://seed.bytedance.com/en/blog_list/audio'),
 ('seed-audio-product','https://seed.bytedance.com/en/seedaudio1_0'),('seed-realtime-product','https://seed.bytedance.com/en/seedrealtime'),
 ('seeduplex-product','https://seed.bytedance.com/en/seeduplex'),('liveinterpret-product','https://seed.bytedance.com/en/seed_liveinterpret'),
 ('seed-audio-blog','https://seed.bytedance.com/en/blog/from-speech-to-audio-creation-introducing-the-seed-audio-1-0-audio-creation-model'),
 ('seed-realtime-blog','https://seed.bytedance.com/en/blog/seedrealtime-audio-visual-full-duplex-llm-released-toward-omni-modal-natural-interaction'),
 ('seeduplex-blog','https://seed.bytedance.com/en/blog/introducing-seed-full-duplex-speech-llm-attentive-listening-robust-interference-suppression-enabling-more-natural-interaction'),
 ('liveinterpret-blog','https://seed.bytedance.com/en/blog/seed-liveinterpret-2-0-released-an-end-to-end-simultaneous-interpretation-model-featuring-ultra-high-accuracy-close-to-human-interpreters-low-latency-of-3-seconds-and-real-time-voice-cloning')]
source=source[:begin]+'items='+repr(items)+source[end:]
(D/'acquire-pages.py').write_text(source,encoding='utf8',newline='\n')
print('Prepared four preserved maintenance baselines and official-page acquisition.')
