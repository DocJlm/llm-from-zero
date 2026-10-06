"""Actual HTTP/SQLite lifecycle and deliberately gated queue, no model calls."""
import argparse
import http.client
import json
import tempfile
import threading
import time
import traceback
from pathlib import Path
from unittest.mock import patch

from llm_study_assistant import runtime as runtime_module
from llm_study_assistant.jsonio import AppError, canonical, obj
from llm_study_assistant.resources import source_manifest
from llm_study_assistant.runtime import Runtime
from llm_study_assistant.server import HTTPService, load_web_assets


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


class Client:
    def __init__(self, service, record):
        self.service, self.record = service, record

    def call(self, path, body=None, expected=200, *, token=None, static=False):
        headers = {} if static else {'Authorization': 'Bearer ' + (self.service.capability if token is None else token)}
        headers['Origin'] = self.service.origin
        if body is not None:
            headers['Content-Type'] = 'application/json'
        conn = http.client.HTTPConnection('127.0.0.1', self.service.port, timeout=10)
        try:
            conn.request('POST' if body is not None else 'GET', path, body=canonical(body) if body is not None else None, headers=headers)
            response = conn.getresponse(); raw = response.read()
            assert response.getheader('Cache-Control') == 'no-store'
            value = raw if static and response.status == 200 else json.loads(raw)
            self.record.setdefault('requests', []).append(dict(path=path, status=response.status,
                request=body, response={'bytes': len(raw)} if isinstance(value, bytes) else value))
            assert response.status == expected, (path, response.status, value)
            assert self.service.capability.encode() not in raw
            return value
        finally:
            conn.close()

    def completed(self, aid):
        until = time.monotonic() + 12
        while time.monotonic() < until:
            value = self.call('/api/attempts/' + aid)
            if value['attempt']['status'] not in ('queued', 'running'):
                return value
            time.sleep(.05)
        raise AssertionError('owned attempt did not terminate')


def task(client, name='flow-task'):
    return client.call('/api/tasks', obj('task_create', operation_id=name + '-create', task_id=name, title='HTTP 实际交互检查'), 201)


def ask(request_id, task_id='flow-task'):
    return obj('ask', request_id=request_id, task_id=task_id, query='保存回执丢失', collections=['course'], top_k=3, mode='extract')


def lifecycle(record):
    with tempfile.TemporaryDirectory(prefix='lab96-http-flow-') as directory:
        with Runtime(directory, initialize=True) as app:
            service = HTTPService(app, port=0); service.start()
            c = Client(service, record)
            old_token = service.capability
            try:
                for path, (raw, _) in load_web_assets().items():
                    assert c.call(path, static=True) == raw
                c.call('/assets/not-in-manifest.js', expected=404, static=True)
                c.call('/%2e%2e/cli.py', expected=404, static=True)
                task(c)
                request = ask('flow-request')
                ref = c.call('/api/asks', request, 202)
                assert c.call('/api/asks', request, 202)['attempt_id'] == ref['attempt_id']
                assert c.call('/api/asks', {**request, 'query': 'different'}, 409)['error_code'] == 'request_conflict'
                view = c.completed(ref['attempt_id'])
                assert view['attempt']['status'] == 'completed' and view['check']['mechanical_pass']
                save = obj('save_note', operation_id='flow-save', task_id='flow-task', draft_id=view['draft']['draft_id'],
                           note_id='flow-note', expected_revision=0, title='先查回执', annotation='HTTP 输入的读者注释')
                receipt = c.call('/api/notes', save)
                assert receipt['outcome'] == 'committed' and receipt['result_revision'] == 1
                assert c.call('/api/notes', save) == receipt
                assert c.call('/api/operations/flow-save') == receipt
                c.call('/api/notes', {**save, 'annotation': 'changed'}, 409)
                source = c.call('/api/notes/flow-note/source')
                assert source['attempt']['attempt_id'] == ref['attempt_id']
                updated = {**save, 'operation_id': 'flow-update', 'expected_revision': 1, 'annotation': '第二次明确保存'}
                assert c.call('/api/notes', updated)['result_revision'] == 2
                assert c.call('/api/notes', {**updated, 'operation_id': 'stale-write'}, 409)['error_code'] == 'revision_conflict'
                with Runtime(directory) as readonly:
                    assert readonly.read_note('flow-note')['note']['revision'] == 2
                try:
                    with Runtime(directory, writable=True):
                        raise AssertionError('second writer accepted')
                except AppError as exc:
                    assert exc.code == 'workspace_busy'
                app.update_policy(obj('policy_update', operation_id='revoke', expected_revision=1,
                                      allowed_collections=[], denied_documents=[], allow_note_write=True, allow_review=True))
                assert c.call('/api/notes/flow-note')['visibility'] == 'redacted'
                assert c.call('/api/notes/flow-note/source', expected=403)['error_code'] == 'source_forbidden'
                app.update_policy(obj('policy_update', operation_id='restore', expected_revision=2,
                                      allowed_collections=['course'], denied_documents=[], allow_note_write=True, allow_review=True))
                assert c.call('/api/notes/flow-note/source')['visibility'] == 'current'
                assert len(c.call('/api/tasks/flow-task/attempts')['items']) == 1
                assert len(c.call('/api/notes')['items']) == 1
            finally:
                service.close()
                assert not service.thread.is_alive() and not service.scheduler.thread.is_alive()
        with Runtime(directory, writable=True) as reopened:
            second = HTTPService(reopened, port=0); second.start()
            try:
                c = Client(second, record)
                assert second.capability != old_token
                assert c.call('/api/status', expected=401, token=old_token)['error_code'] == 'unauthorized'
                assert c.call('/api/notes/flow-note')['note']['revision'] == 2
                assert c.call('/api/operations/flow-save') == receipt
                assert len(c.call('/api/tasks/flow-task/attempts')['items']) == 1
                assert old_token not in json.dumps(record, ensure_ascii=False)
            finally:
                second.close()
                assert not second.thread.is_alive() and not second.scheduler.thread.is_alive()
    record['checks'] = ['actual static manifest mapping', 'ask identity dedup/conflict', 'real extract and check',
                        'save and receipt retry', 'revision CAS', 'read CLI coexistence and second writer rejection',
                        'note-source current scope', 'new service token rotation', 'reopen without another attempt']


def queue_deadline(record):
    entered, release = threading.Event(), threading.Event()
    real_retrieve = runtime_module.retrieve
    calls = []

    def gated_retrieve(*args, **kwargs):
        calls.append(args[4]); entered.set()
        assert release.wait(15), 'test gate deadline'
        return real_retrieve(*args, **kwargs)

    record['authored_control'] = 'The first actual retrieval waits at an explicit test gate; 4000ms trusted deadline includes waiting. No model or generated timing claim.'
    with tempfile.TemporaryDirectory(prefix='lab96-http-queue-') as directory, Runtime(directory, initialize=True, run_timeout_ms=4000) as app:
        service = HTTPService(app, port=0); service.start(); c = Client(service, record)
        try:
            task(c)
            with patch.object(runtime_module, 'retrieve', gated_retrieve):
                refs = [c.call('/api/asks', ask('queue-first'), 202)]
                assert entered.wait(5)
                refs += [c.call('/api/asks', ask('queue-' + str(i)), 202) for i in range(4)]
                status = c.call('/api/status')
                assert status['queued_count'] == 4
                assert c.call('/api/asks', ask('queue-overflow'), 409)['error_code'] == 'queue_full'
                assert c.call('/api/asks', ask('queue-0'), 202)['attempt_id'] == refs[1]['attempt_id']
                for ref in refs[:2]:
                    aid = ref['attempt_id']
                    receipt = c.call('/api/attempts/' + aid + '/cancel', obj('cancel', operation_id='cancel-' + ref['request_id'], attempt_id=aid))
                    assert receipt['outcome'] == 'committed'
                # All queued deadlines elapse before the gate opens.
                time.sleep(4.1)
                release.set()
                views = [c.completed(ref['attempt_id']) for ref in refs]
                assert [v['attempt']['stop_reason'] for v in views] == ['cancelled', 'cancelled', 'deadline', 'deadline', 'deadline']
                assert len(calls) == 1 and all(v['draft'] is None for v in views)
                assert all(v['attempt']['elapsed_ms'] >= 4000 for v in views)
                assert c.call('/api/status')['queued_count'] == 0
                assert len(c.call('/api/tasks/flow-task/attempts')['items']) == 5
                assert c.call('/api/notes')['items'] == []
            # Queue is usable after rejected/expired work; production limit is unchanged.
            app.run_timeout_ms = app.limits['run_timeout_ms']
            last = c.call('/api/asks', ask('queue-after'), 202)
            assert c.completed(last['attempt_id'])['attempt']['status'] == 'completed'
        finally:
            release.set(); service.close()
            assert not service.thread.is_alive() and not service.scheduler.thread.is_alive()
    record['checks'] = ['one running plus four queued', 'fifth pending rejected before acceptance',
                        'dedup still available when full', 'running and queued cancel receipts',
                        'deadline includes queue', 'no expired retrieval or draft', 'queue reusable']


def main():
    parser = argparse.ArgumentParser(); parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args(); args.out.mkdir(parents=True, exist_ok=False)
    manifest, digest = source_manifest(); write(args.out / 'code-snapshot.json', manifest)
    results = []
    for name, fn in [('H01-lifecycle', lifecycle), ('H02-queue-deadline', queue_deadline)]:
        record = dict(case_id=name, passed=False, model_calls=0)
        try:
            fn(record); record['passed'] = True
        except Exception:
            record['error'] = traceback.format_exc()
        write(args.out / (name + '.json'), record)
        results.append(dict(case_id=name, passed=record['passed']))
        print(name, record['passed'], flush=True)
    report = dict(passed=all(r['passed'] for r in results), cases=results, code_snapshot_digest=digest,
                  scope='actual loopback API, static bytes, SQLite, threads; explicit retrieval gate; not model or wheel acceptance', model_calls=0)
    write(args.out / 'report.json', report)
    return 0 if report['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
