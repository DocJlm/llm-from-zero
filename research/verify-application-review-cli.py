"""Read-only display check on existing actual reviewed/saved AttemptViews."""
import argparse
import ast
import contextlib
import hashlib
import io
import json
from pathlib import Path

root = Path(__file__).resolve().parents[1]
lab = root/'labs/96-assistant-delivery'
p = argparse.ArgumentParser(); p.add_argument('--output', type=Path, required=True)
out = p.parse_args().output.resolve(); out.mkdir(parents=True, exist_ok=False)
source = (lab/'src/llm_study_assistant/cli.py').read_bytes()
tree = ast.parse(source)
node = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'display')
namespace = {'json': json}; exec(compile(ast.Module(body=[node], type_ignores=[]), '<actual display>', 'exec'), namespace)
reviewed = next(v for v in json.loads((lab/'results/installed-browser-v2/UI-cancelled.json').read_bytes())['attempts'] if (v.get('review') or {}).get('overall') == 'supported')
saved = json.loads((lab/'results/distribution-v5/reader-results.json').read_bytes())['original_view']
checks = []
for label, view in [('reviewed', reviewed), ('previously-saved', saved)]:
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer): namespace['display'](view, False)
    text = buffer.getvalue(); (out/(label+'.txt')).write_text(text, encoding='utf-8')
    expected = view['review']['overall'] if view.get('review') else view['draft']['initial_review_state']
    checks.append({'name': label, 'passed': '审核：'+expected in text and '尚未保存为笔记' not in text,
                   'expected_review': expected, 'display': text})
report = {'passed': all(c['passed'] for c in checks), 'source_sha256': hashlib.sha256(source).hexdigest(), 'checks': checks,
          'scope': 'actual display extracted by AST; old evidence read-only; no new runtime/model/tool writes'}
(out/'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
print(json.dumps({'passed': report['passed'], 'checks': len(checks)}))
raise SystemExit(0 if report['passed'] else 1)
