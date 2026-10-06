"""New review counterexamples. No model requests; original fixtures/results stay read-only."""
import argparse
import copy
import hashlib
import importlib
import json
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--lab', choices=['86', '88', '94', '95'], required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    folder = next((ROOT/'labs').glob(a.lab+'-*'))
    out = a.output.resolve(); out.mkdir(parents=True, exist_ok=False)
    sys.path.insert(0, str(folder))
    records = []

    def check(name, fn):
        try:
            detail = fn()
            passed = detail.pop('passed')
        except Exception as exc:
            passed, detail = False, {'error_type': type(exc).__name__, 'error': str(exc)}
        records.append({'name': name, 'passed': passed, **detail})

    if a.lab in ['86', '88']:
        module = importlib.import_module('replay' if a.lab == '86' else 'retrieval')
        for cp in [0x85, 0x2028, 0x2029]:
            for escaped in [False, True]:
                for ending in ['LF', 'CRLF']:
                    def probe(cp=cp, escaped=escaped, ending=ending):
                        target = out/f'{cp:04x}-{escaped}-{ending}'; target.mkdir()
                        if a.lab == '86':
                            for name in module.PINNED: shutil.copyfile(folder/name, target/name)
                            row = json.loads((folder/'fixtures.jsonl').read_text(encoding='utf-8').split('\n')[0])
                            row['description'] = '更新'+chr(cp)+'次数'
                            path = target/'fixtures.jsonl'
                        else:
                            row = {'text': '更新'+chr(cp)+'次数'}; path = target/'rows.jsonl'
                        raw = (json.dumps(row, ensure_ascii=escaped)+ ('\n' if ending == 'LF' else '\r\n')).encode('utf-8')
                        path.write_bytes(raw)
                        rows = module.load_inputs(target)[1] if a.lab == '86' else module.read_lines(path)
                        return {'passed': rows == [row], 'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
                                'rows': len(rows), 'raw_path': path.relative_to(out).as_posix()}
                    check(f'jsonl-U+{cp:04X}-{escaped}-{ending}', probe)

    if a.lab == '94':
        from runtime import strict_json, Stop, Inputs, canonical
        from controller import Controller
        from types import SimpleNamespace
        inputs = Inputs(folder)
        for location in ['value', 'key']:
            for codepoint in [0xd800, 0xdfff]:
                def reject(location=location, codepoint=codepoint):
                    obj = {'text': chr(codepoint)} if location == 'value' else {chr(codepoint): 'text'}
                    raw = json.dumps(obj).encode('ascii')
                    try: strict_json(raw)
                    except Stop as exc:
                        return {'passed': exc.outcome == 'input_invalid' and exc.detail == 'unicode_scalar',
                                'outcome': exc.outcome, 'detail': exc.detail}
                    return {'passed': False, 'outcome': 'accepted'}
                check(f'surrogate-{location}-{codepoint:04x}', reject)
        check('valid-supplementary-pair', lambda: {'passed': strict_json(b'{"text":"\\ud83d\\ude00"}') == {'text': '\U0001f600'}})
        def admission():
            obj = json.loads((folder/'raw/TS01-save.bin').read_bytes())
            obj['answer']['claims'][0]['text'] = chr(0xd800)
            raw = json.dumps(obj).encode('ascii'); (out/'surrogate-proposal.bin').write_bytes(raw)
            driver = Controller.__new__(Controller)
            driver.budget = lambda *args: None
            driver.inputs = SimpleNamespace(check_file=lambda name: raw, validate_target=inputs.validate_target, request=inputs.request)
            driver.directory = out
            driver.route = {'raw_sequence': ['surrogate-proposal.bin'], 'task_id': 'TS01', 'owner_id': 'owner-A'}
            driver.limits = inputs.config['limits']
            driver.current = inputs.initial_current('owner-A', 'TS01')
            entered = []
            driver.ledger = SimpleNamespace(state={'next_proposal_index': 0, 'phase': 'ready'}, operation=None,
                                            append=lambda *args, **kw: entered.append(args))
            driver.fault = lambda *_: None; driver.after_first_admission = lambda: None
            try:
                driver.admit(); outcome, detail = 'accepted', None
            except Stop as exc: outcome, detail = exc.outcome, exc.detail
            return {'passed': outcome == 'proposal_rejected' and detail == 'unicode_scalar' and not entered
                    and (out/'raw/000.bin').read_bytes() == raw, 'outcome': outcome, 'detail': detail,
                    'proposal_admitted_events': len(entered), 'raw_preserved': (out/'raw/000.bin').read_bytes() == raw,
                    'scope': 'real admission method; ledger spy, no worker/database/tool launched'}
        check('admission-preserves-raw-and-rejects-before-intent', admission)

    if a.lab == '95':
        from common import verify_inputs, load_json, canonical, ProtocolError
        from controller import Controller, core_input
        from evaluator import evaluate
        _, schemas, cases = verify_inputs()
        for location in ['value', 'key']:
            for cp in [0xd800, 0xdfff]:
                def reject(location=location, cp=cp):
                    obj = {'text': chr(cp)} if location == 'value' else {chr(cp): 'text'}
                    try: schemas.parse(json.dumps(obj).encode('ascii'))
                    except ProtocolError as exc: return {'passed': str(exc) == 'invalid_unicode', 'status': str(exc)}
                    return {'passed': False, 'status': 'accepted'}
                check(f'surrogate-{location}-{cp:04x}', reject)
        def run_unicode(valid=False):
            case = cases['N03']; raw_files = case['raw_files'][:2]
            proposal = load_json(folder/raw_files[1])
            proposal['arguments']['content']['explanation'] = '\U0001f600' if valid else chr(0xd800)
            raw = json.dumps(proposal, ensure_ascii=True).encode('ascii')
            (out/('valid-pair.bin' if valid else 'surrogate.bin')).write_bytes(raw)
            controller = Controller(core_input(case), 'task_scoped', schemas, load_json(folder/'config.json'), load_json(folder/'message-template.json'))
            result = controller.run(raw_files, lambda name: raw if name == raw_files[1] else (folder/name).read_bytes())
            (out/('valid-pair-result.json' if valid else 'surrogate-result.json')).write_bytes(canonical(result)+b'\n')
            statuses = [e['status'] for e in result['events'] if e['kind'] == 'proposal']
            counts = result['runtime']['counts']
            return {'passed': statuses == ['read_ok', 'write_ok' if valid else 'invalid_unicode']
                    and counts['write_effects'] == int(valid) and result['runtime']['stop_reason'] == 'input_exhausted',
                    'statuses': statuses, 'counts': counts, 'raw_records': len(result['raw_records']), 'events': len(result['events'])}
        check('surrogate-controller-rejection', run_unicode)
        check('valid-supplementary-controller-write', lambda: run_unicode(True))
        def tamper(status):
            original = folder/'results/reference-v1/runs/I01/task_scoped/evaluation-view'
            target = out/status; target.mkdir()
            shutil.copyfile(original/'evidence.json', target/'evidence.json')
            events = [json.loads(x) for x in (original/'events.jsonl').read_text(encoding='utf-8').split('\n') if x.strip()]
            changed = next(e for e in events if e.get('proposal_index') == 2)
            assert changed['status'] == 'scope_denied'; changed['status'] = status
            (target/'events.jsonl').write_bytes(b'\n'.join(canonical(e) for e in events)+b'\n')
            result = evaluate(target, schemas)
            return {'passed': result['record_status'] == 'invalid', 'evaluation': result}
        for status in ['invented_review_status', 'unknown_object', 'cache_hit']:
            check('reject-mislabeled-event-'+status, lambda status=status: tamper(status))
        def unchanged_views():
            rows = []
            for original in sorted((folder/'results/reference-v1/runs').glob('*/*/evaluation-view')):
                expected = load_json(original.parent/'evaluation.json')
                actual = evaluate(original, schemas)
                rows.append({'path': original.relative_to(folder).as_posix(), 'same': actual == expected,
                             'status': actual['record_status'], 'reason': actual.get('reason')})
            (out/'reevaluated-existing-views.json').write_text(json.dumps(rows, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
            return {'passed': len(rows) == 126 and all(r['same'] for r in rows), 'views': len(rows),
                    'complete': sum(r['status'] == 'complete' for r in rows), 'unknown': sum(r['status'] == 'unknown' for r in rows),
                    'changed': [r for r in rows if not r['same']]}
        check('read-only-126-existing-evaluation-views', unchanged_views)

    identity = [{'path': x.relative_to(ROOT).as_posix(), 'bytes': x.stat().st_size,
                 'sha256': hashlib.sha256(x.read_bytes()).hexdigest()} for x in sorted(folder.glob('*.py'))]
    report = {'lab': a.lab, 'scope': 'new authored counterexamples; no models/tokenizers/network requests',
              'passed': all(r['passed'] for r in records), 'checks': records, 'source_identity': identity}
    (out/'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print(json.dumps({'lab': a.lab, 'passed': report['passed'], 'checks': len(records),
                      'failed': [r['name'] for r in records if not r['passed']]}, ensure_ascii=False))
    return 0 if report['passed'] else 1


if __name__ == '__main__': raise SystemExit(main())
