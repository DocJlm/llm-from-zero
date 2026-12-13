"""Check client and server text, figure locations and our independent history fixtures."""
import json
from pathlib import Path
import ast

from systems_media_evidence import COOKBOOK, Corpus, D, MAN, ROOT, digest, read

STEM = Path(__file__).stem
SELF = 'datawhalechina/self-llm'
PREVIOUS = COOKBOOK + ['self-atom-bge-20261213.jsonl', 'self-chat-outputs-20261213.jsonl',
                       'self-chatglm-20261214.jsonl', 'self-deepseek-pairs-20261214.jsonl',
                       'self-v4-flash-20261214.jsonl', 'self-deepseek-ernie-20261214.jsonl',
                       'self-glm-vision-20261214-video.jsonl', 'self-glm-vision-20261214.jsonl',
                       'self-glm-throughput-20261214.jsonl', 'self-glm52-20261214.jsonl',
                       'self-gemma-masks-20261214.jsonl', 'self-gemma34-20261214.jsonl',
                       'self-hunyuan-a13b-20261214.jsonl', 'self-hunyuan3d-20261214-gif.jsonl',
                       'self-hunyuan3d-20261214.jsonl', 'self-internlm-20261214.jsonl']



def ordered(source, parts):
    at, found = -1, []
    for part in parts:
        at = source.index(part, at+1)
        found.append(source[:at].count('\n')+1)
    return found


def inspect(corpus, model):
    start = 'models/'+model+'/01-'
    docs = {p:corpus.document(repo, p).decode('utf-8-sig') for repo,p in corpus.documents
            if repo == SELF and p.startswith(start) and p.endswith(('.py','.md','.html','.txt'))}
    assert len(docs) == 5
    def get(suffix):
        only, = [data for path,data in docs.items() if path.endswith(suffix)]
        return only
    assert 'flask==3.1.0' in get('/requirements.txt').lower()
    app, template = get('/app.py'), get('/templates/index.html')
    assert 'id="history-length-slider" min="2" max="20" step="1" value="10"' in template
    assert "return render_template('index.html', chat_id=chat_id)" in app
    ui = ordered(template, ["{{ chat_id }}", "const chatId = document.getElementById('chat-id').textContent",
                            "user_input: '', chat_id: chatId", 'if (response.status === 503)', 'setTimeout(checkModelStatus, 5000)'])
    text = ordered(app, ['def generate():', 'max_history_length = max(2, min(max_history_length, 20))',
                         'chat_histories[chat_id].append({"role": "user", "content": user_input})',
                         'messages = chat_histories[chat_id][-max_history_length*2:]',
                         'inputs = tokenizer.apply_chat_template(messages,',
                         'chat_histories[chat_id].append({"role": "assistant", "content": cleaned_response})',
                         'chat_histories[chat_id] = chat_histories[chat_id][-max_history_length*2:]'])
    result = dict(status_check=ui, text_path=text)
    if model == 'Kimi-VL':
        result['browser_form'] = ordered(template, ['image: img.dataUrl', 'chatHistory.push({', 'async function sendMessage()',
            'const message = userInput.value.trim()', 'if (!message && uploadedImages.length === 0) return',
            'addMessage(message, true)', "formData.append('user_input', message)",
            'const recentHistory = chatHistory.slice(-maxHistoryLength*2)', "formData.append('chat_history', JSON.stringify(recentHistory))",
            "fetch('/api/generate'", 'body: formData'])
        result['image_path'] = ordered(app, ["user_input = request.form.get('user_input') or request.json.get('user_input', '')",
            "chat_history_json = request.form.get('chat_history')", 'user_message = received_history[-1]', 'images = []',
            'images.append(image)', "f'image_{len(images)-1}'", "user_message['content'] = processed_content",
            'chat_histories[chat_id].append(user_message)', 'messages = [', 'processor.apply_chat_template(messages',
            'processor(images=images, text=text', 'chat_histories[chat_id].append({"role": "assistant"',
            'if not has_input:', 'if not user_input and not request.form:', 'except Exception as e:', '500'])
        # The image branch builds one user item. It does not send the retained server list here.
        function = next(node for node in ast.parse(app).body if isinstance(node, ast.FunctionDef) and node.name == 'generate')
        records = [a.value for a in ast.walk(function) if isinstance(a, ast.Assign) and
                   ast.unparse(a.targets[0]) == 'messages' and isinstance(a.value, ast.List)]
        assert len(records) == 1 and ast.unparse(records[0]) == "[{'role': 'user', 'content': processed_content}]"
    else:
        result['browser_json'] = ordered(template, ["fetch('/api/generate'", 'user_input: message',
                                                     'chat_id: chatId', 'max_history_length: maxHistoryLength'])
        assert 'chat_history' not in template and 'data = request.json' in app
    return result


def main():
    c = Corpus()
    sources = {model:inspect(c,model) for model in ['Kimi-VL', 'Llama4']}
    report = c.review(STEM+'.jsonl', PREVIOUS)
    assert [im['representative'] for im in report['images']] == [479,480,481,518,519]
    assert [im['locations'][0]['refs'][0]['line'] for im in report['images']] == [8,10,6,772,770]
    assert len(report['sources']) == 10
    assert report['progress']['paths'] == 562 and report['progress']['outside'] == 1544
    probe = read(ROOT/'.references'/STEM/'probe.json')
    assert probe['script'] == digest((D/(STEM+'-cpu.py')).read_bytes())
    assert (probe['flask'], probe['werkzeug']) == ('3.1.0','3.1.3')
    assert not probe['listening'] and not probe['loaded_model'] and not probe['executed_tutorial']
    assert [t['status'] for t in probe['request_cases']] == [500,200,200,200,200,200]
    assert probe['request_cases'][0]['result'] == {'framework_status':415}
    assert [h['template_roles'] for h in probe['history']['mixed']] == [
        ['U1'], ['U1','A1','U2'], ['U3'], ['A2','U3','A3','U4']]
    assert [h['limit'] for h in probe['history']['text_turn_edges']] == list(range(2,21))
    report.update(script=digest(Path(__file__).read_bytes()), excerpts=sources, independent_probe=probe)
    (MAN/(STEM+'.json')).write_bytes((json.dumps(report, ensure_ascii=False, indent=2)+'\n').encode())
    print(sources, report['progress']['by_repository'])


if __name__ == '__main__':
    main()
