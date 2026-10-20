from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
DIR = ROOT / 'labs/114-multimodal-evidence/material-b-v1'
def identity(path):
    data = path.read_bytes()
    return {'path': path.relative_to(ROOT).as_posix(), 'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()}
def new(name, obj):
    with (DIR / name).open('x', encoding='utf-8') as f:
        f.write(json.dumps(obj, ensure_ascii=False, indent=2) + '\n')

generation = json.loads((DIR / 'speech-generation.json').read_text(encoding='utf-8'))
scripts = json.loads((DIR / 'speech-scripts.json').read_text(encoding='utf-8'))
checked = []
for item in generation['files']:
    file = identity(DIR / item['file'])
    assert file['sha256'] == item['sha256'] and file['bytes'] == item['bytes']
    script = next(s for s in scripts['items'] if s['file'] == item['file'])
    checked.append({**file, 'id': script['id'], 'user_checked_text': script['intended_text'], 'scope': 'entire clip against supplied script; no word timestamps'})

review = {
    'recorded_date': '2026-10-20', 'reviewer': 'human user via explicit asynchronous question reply',
    'question_item_id': '["request_user_input_async","call_bd2aabc4a11c4105b58f145b10a99899",0]',
    'question_scope': '完整试听原讲解和更正，对照speech-scripts；原版12题/9有回答/6有充分依据，更正6到7、12和9不变，核漏读、错字、清晰度',
    'user_reply_verbatim': '已完整试听，与脚本一致且清楚',
    'auditory_review': 'user_confirmed_complete_clear_and_matches_script',
    'assistant_listened': False,
    'files': checked, 'scripts': identity(DIR / 'speech-scripts.json'),
    'previous_review': identity(DIR / 'material-review-v1.json'),
    'word_time_alignment': None, 'first_second_window_listening': 'not_provided',
    'new_ASR_runs': 0, 'new_model_runs': 0,
    'public_TTS_redistribution_review': 'pending_final_release_audit',
    'scope_exclusions': ['no model accuracy score', 'no short-window or word alignment verification', 'no change to original media or historical reports'],
}
new('material-review-v2.json', review)
questions = json.loads((DIR / 'questions-reference-v1.json').read_text(encoding='utf-8'))
questions['previous_reference'] = identity(DIR / 'questions-reference-v1.json')
questions['listening_evidence'] = identity(DIR / 'material-review-v2.json')
for item in questions['questions']:
    if item['id'] == 'B05':
        item.update(reference_status='ready_user_checked_full_clip_reference',
                    author_rubric='完整原声经用户对照脚本听核：9是已回答问题数，12是全部问题数；原版充分依据数为6，分别形成6/9与6/12。只接受整段父窗口语义，不产生词级定位或模型成绩。')
    if item['id'] == 'B06':
        item.update(reference_status='full_clip_content_checked_short_window_audit_pending',
                    author_rubric='用户完整听核更正：充分依据数6改7，总数12和已回答9不变；更正绑定speech-correction原件。B5-first-second未单独听核或对齐，不能把整段确认当作短窗验收，不同原件不能互换。')
new('questions-reference-v2.json', questions)
print(json.dumps({'whole_clips_user_checked': 2, 'word_alignment': None, 'short_window_audit': 'pending', 'media_unchanged': True}))
