"""Flask request-type check and an independent history trace, no server or image generation."""
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
import platform

from flask import Flask, request
from werkzeug.exceptions import UnsupportedMediaType

OUT = Path('.references/self-chat-history-20261214')


def probe():
    app = Flask(__name__)

    @app.post('/dispatch')
    def dispatch():
        # Only the field extraction being compared. Use the same fixture for both paths.
        guarded = request.args.get('mode') == 'by_type'
        try:
            if guarded:
                fields = request.get_json() if request.is_json else request.form
                user = fields.get('user_input', '')
            else:
                user = request.form.get('user_input') or request.json.get('user_input', '')
            history = json.loads(request.form.get('chat_history', '[]'))
            return {'text': bool(user), 'last_has_image': bool(history) and
                    any(item['type'] == 'image' for item in history[-1]['content'])}
        except UnsupportedMediaType as error:
            # Model the outer broad catch separately from the framework exception.
            return {'framework_status': error.code}, 500

    client = app.test_client()
    images = [{'role': 'user', 'content': [{'type': 'image', 'image': 'placeholder'}]}]
    forms = [('image_only', ''), ('caption', '读图')]
    observations = []
    for mode in ['fallback', 'by_type']:
        path = '/dispatch?mode='+mode
        for name, text in forms:
            history = json.loads(json.dumps(images))
            if text:
                history[-1]['content'].append({'type': 'text', 'text': text})
            response = client.post(path, content_type='multipart/form-data',
                                   data={'user_input':text, 'chat_id':'x', 'max_history_length':'2',
                                         'max_new_tokens':'256', 'chat_history':json.dumps(history)})
            observations.append(dict(mode=mode, case=name, status=response.status_code, result=response.json))
        plain = client.post(path, json={'user_input':'读图'})
        observations.append(dict(mode=mode, case='json_text', status=plain.status_code, result=plain.json))
    assert observations[0]['status'] == 500 and observations[0]['result'] == {'framework_status':415}
    assert all(x['status'] == 200 for x in observations[1:])
    assert observations[3]['result'] == dict(last_has_image=True, text=False)
    return observations


def trace():
    # Strings are identifiers, not generated answers, encoded images or tokenizer outputs.
    ui, memory, log = ['greeting'], [], []
    for turn, pictures in enumerate([['red', 'blue'], [], ['green'], []], 1):
        q, a = f'U{turn}', f'A{turn}'
        ui.append(q)
        sent = ui[-4:]
        latest = sent[-1]
        memory.append(latest)
        model = [latest] if pictures else memory[-4:]
        log.append(dict(ui_slice=sent, template_roles=model, direct_images=pictures))
        memory = (memory+[a])[-4:]
        ui.append(a)
    assert log[1]['template_roles'] == ['U1','A1','U2'] and not log[1]['direct_images']
    assert log[2]['ui_slice'] == ['A1','U2','A2','U3'] and log[2]['template_roles'] == ['U3']
    assert log[3]['template_roles'] == ['A2','U3','A3','U4']
    # If history is full, the next current user can leave an unpaired assistant first.
    edge = []
    for limit in range(2,21):
        stored = [f'{role}{t}' for t in range(1,limit+1) for role in 'UA']
        now = f'U{limit+1}'
        sliced = (stored+[now])[-2*limit:]
        paired = stored[-2*(limit-1):]+[now]
        assert sliced[0] == 'A1' and sliced[1:] == paired and paired[0] == 'U2'
        edge.append(dict(limit=limit, raw=len(sliced), paired_if_current_included=len(paired)))
    return dict(mixed=log, text_turn_edges=edge)


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    result = dict(script=sha256(Path(__file__).read_bytes()).hexdigest(), python=platform.python_version(),
                  flask=version('flask'), werkzeug=version('werkzeug'), request_cases=probe(), history=trace(),
                  synthetic=True, listening=False, loaded_model=False, executed_tutorial=False)
    OUT.mkdir(exist_ok=True, parents=True)
    (OUT/'probe.json').write_bytes((json.dumps(result,indent=2)+'\n').encode())
    print([(r['case'],r['status']) for r in result['request_cases']],len(result['history']['text_turn_edges']))
