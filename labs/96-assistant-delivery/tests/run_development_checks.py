"""Independent boundary/control checks beyond the frozen 29 core cases.

These are development checks, not new frozen inputs or release acceptance.
"""

import argparse
import base64
import contextlib
import io
import json
import copy
import math
import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from llm_study_assistant.jsonio import AppError, canonical, loads, obj, sha
from llm_study_assistant.resources import data, source_manifest
from llm_study_assistant.retrieval import Analyzer, chunks, make_document, retrieve
from llm_study_assistant.runtime import Runtime


OUT = None


class Boundaries(unittest.TestCase):
    def test_strict_parser(self):
        bad = [(b'\xef\xbb\xbf{}', 'json_bom'), (b'{"a":1,"a":2}', 'duplicate_json_key'),
               (b'1e400', 'nonfinite_json'), (b'NaN', 'nonfinite_json'), (b'"\xff"', 'invalid_utf8'),
               (b'"\\ud800"', 'surrogate_json'), (b'{} {}', 'invalid_json'),
               (b'[' * 17 + b'0' + b']' * 17, 'json_depth')]
        for raw, code in bad:
            with self.subTest(code=code), self.assertRaises(AppError) as ctx:
                loads(raw)
            self.assertEqual(ctx.exception.code, code)
        self.assertEqual(loads(b'[' * 16 + b'0' + b']' * 16)[0][0][0][0], [[[[[[[[[[[[0]]]]]]]]]]]])
        self.assertEqual(loads(b'{"string":"[[[[[[[[[[[[[[[[[[[["}'), {"string": "[" * 20})
        with self.assertRaises(AppError) as ctx:
            loads(b'{} ', cap=2)
        self.assertEqual(ctx.exception.code, 'body_too_large')

    def test_offsets_and_manual_bm25(self):
        config = data('retrieval-config', 'RetrievalConfig')
        analyze = Analyzer(config['analyzer'])
        self.assertEqual(analyze('JSON_ID 12.5资料回执 ＡＢＣ'), ['json_id', '12.5', '资料', '回执'])
        raw = '甲' * 601 + '\n\n' + '尾\n行' + '\n\n\n\n' + '末'
        document = make_document(dict(doc_id='offsets', collection_id='course', title='offsets', text=raw, course_path=None), 1, 'operator_import')
        pieces = list(chunks(document))
        self.assertEqual([(e['start'], e['end']) for e in pieces], [(0, 600), (600, 601), (603, 606), (610, 611)])
        for e in pieces:
            self.assertEqual(raw[e['start']:e['end']], e['text'])
        docs = [make_document(dict(doc_id=name, collection_id=collection, title=name, text=text, course_path=None), 1, 'operator_import')
                for name, collection, text in [('a', 'course', 'apple apple'), ('b', 'course', 'apple pear'),
                                               ('hidden', 'private-demo', 'apple ' * 100)]]
        request = obj('ask', request_id='manual', task_id='task', query='APPLE', collections=['course'], top_k=3, mode='extract')
        result = retrieve(request, docs, data('default-policy', 'Policy'), config, 'attempt')
        self.assertEqual(result['statistical_chunk_count'], 2)
        self.assertEqual([h['evidence']['doc_id'] for h in result['top_hits']], ['a', 'b'])
        self.assertAlmostEqual(result['top_hits'][0]['score'], math.log1p(.5 / 2.5) * 2 * 2.2 / 3.2)
        self.assertAlmostEqual(result['top_hits'][1]['score'], math.log1p(.5 / 2.5))


class StateControls(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='lab96-control-')
        self.app = Runtime(self.temp.name, initialize=True)
        self.app.create_task(obj('task_create', operation_id='create', task_id='task', title='单独的开发检查'))
        self.request = obj('ask', request_id='request', task_id='task', query='保存回执丢失', collections=['course'], top_k=3, mode='extract')

    def tearDown(self):
        self.app.close()
        self.temp.cleanup()

    def test_single_writer_and_parallel_reader(self):
        with Runtime(self.temp.name) as reader:
            self.assertEqual(len(reader.tasks()['items']), 1)
        with self.assertRaises(AppError) as ctx:
            with Runtime(self.temp.name, writable=True):
                self.fail('second writer acquired lock')
        self.assertEqual(ctx.exception.code, 'workspace_busy')
        self.assertEqual(len(self.app.tasks()['items']), 1)

    def test_read_only_unchanged_bytes_and_raw(self):
        view = self.app.ask_wait(self.request)
        before = Path(self.temp.name, 'app.sqlite3').read_bytes()
        with Runtime(self.temp.name) as reader:
            raw_view = reader.read_attempt(view['attempt']['attempt_id'], view['check']['candidate_artifact_id'])
        after = Path(self.temp.name, 'app.sqlite3').read_bytes()
        self.assertEqual(sha(before), sha(after))
        artifact = raw_view['requested_artifact']
        self.assertEqual(loads(base64.b64decode(artifact['body_base64'])), view['draft']['answer'])

    def test_import_atomic_and_identical_no_revision(self):
        before = self.app.status()['index_sha256']
        doc = dict(doc_id='new-card', collection_id='course', title='new', text='UNIQUE_NEW_CARD', course_path=None)
        request = obj('corpus_import', operation_id='import-bad', expected_index_sha256=before,
                      documents=[doc, dict(doc, doc_id='other', collection_id='unregistered')])
        with self.assertRaises(AppError):
            self.app.import_documents(request)
        self.assertEqual(self.app.status()['index_sha256'], before)
        request.update(operation_id='import-ok', documents=[doc])
        self.app.import_documents(request)
        first = self.app.status()['index_sha256']
        request.update(operation_id='import-identical', expected_index_sha256=first)
        self.app.import_documents(request)
        self.assertEqual(self.app.status()['index_sha256'], first)
        with self.app.store.snapshot() as con:
            self.assertEqual(con.execute("SELECT count(*) FROM document_revisions WHERE id LIKE 'new-card:%'").fetchone()[0], 1)

    def test_cursor_pages_do_not_repeat(self):
        for n in range(4):
            self.app.create_task(obj('task_create', operation_id=f'create-{n}', task_id=f'task-{n}', title='分页检查'))
        seen = []
        cursor = None
        while True:
            page = self.app.tasks(2, cursor)
            seen += [t['task_id'] for t in page['items']]
            cursor = page['next_cursor']
            if cursor is None:
                break
        self.assertEqual(len(seen), 5)
        self.assertEqual(len(set(seen)), 5)
        with self.assertRaises(AppError):
            self.app.tasks(2, 'e30')  # {} has no allowed sorting keys.

    def test_raw_corruption_is_not_repaired(self):
        view = self.app.ask_wait(self.request)
        aid = view['check']['candidate_artifact_id']
        with self.app.store.transaction() as con:
            con.execute('UPDATE raw_artifacts SET body=? WHERE id=?', (b'corrupted', aid))
        with Runtime(self.temp.name) as reader, self.assertRaises(AppError) as ctx:
            reader.read_attempt(view['attempt']['attempt_id'])
        self.assertEqual(ctx.exception.code, 'artifact_integrity')
        with self.app.store.snapshot() as con:
            self.assertEqual(self.app.store.raw_body(con, aid), b'corrupted')

    def test_unknown_workspace_version_preserved(self):
        with self.app.store.transaction() as con:
            self.app.store.put(con, 'metadata', 'schema', {'version': 'future-version'})
        before = Path(self.temp.name, 'app.sqlite3').read_bytes()
        with self.assertRaises(AppError) as ctx:
            with Runtime(self.temp.name):
                self.fail('unknown version was accepted')
        self.assertEqual(ctx.exception.code, 'unsupported_workspace_version')
        self.assertEqual(before, Path(self.temp.name, 'app.sqlite3').read_bytes())

    def test_missing_packet_preserved(self):
        view = self.app.ask_wait(self.request)
        # Deliberate corruption in this disposable database, bypassing the
        # normal service/FK rules; never a repair of a user's workspace.
        con = self.app.store.connection
        con.execute('PRAGMA foreign_keys=OFF')
        try:
            with self.app.store.transaction() as tx:
                tx.execute('DELETE FROM packets WHERE id=?', (view['packet']['packet_id'],))
        finally:
            con.execute('PRAGMA foreign_keys=ON')
        before = Path(self.temp.name, 'app.sqlite3').read_bytes()
        with Runtime(self.temp.name) as reader, self.assertRaises(AppError) as ctx:
            reader.read_attempt(view['attempt']['attempt_id'])
        self.assertEqual(ctx.exception.code, 'record_integrity')
        self.assertEqual(before, Path(self.temp.name, 'app.sqlite3').read_bytes())

    def test_explicit_rollback_has_no_effect(self):
        before = self.app.status()['policy_revision']
        with self.assertRaises(RuntimeError):
            with self.app.store.transaction() as con:
                policy = self.app.store.get(con, 'policy', 'current')
                policy['revision'] += 1
                self.app.store.put(con, 'policy', 'current', policy)
                raise RuntimeError('controlled exception before COMMIT')
        self.assertEqual(self.app.status()['policy_revision'], before)

    def test_extract_review_refused(self):
        view = self.app.ask_wait(self.request)
        with self.assertRaises(AppError) as ctx:
            self.app.review(obj('review', operation_id='review', task_id='task',
                                draft_id=view['draft']['draft_id'], candidate_sha256=view['draft']['candidate_sha256'],
                                claim_reviews=[], no_claims_reason='extract has no model judgment'))
        self.assertEqual(ctx.exception.code, 'review_not_applicable')

    def test_schema_integer_queries_and_model_port(self):
        from run_network import WirePeer, LAB
        from llm_study_assistant.resources import validate
        case_path = LAB / 'fixtures/network/n01.json'
        case = copy.deepcopy(json.loads(case_path.read_bytes()))
        request = dict(self.request, mode='generate', top_k=3.0)
        # JSON Schema integer is mathematical: 3.0 is integral, True and 3.5
        # are not. Preserve the request identity while using int for indexes.
        validate(request, 'AskRequest')
        case['application_request'] = request
        peer = WirePeer(case, case_path); peer.app = self.app; peer.start()
        try:
            profile = data('vllm-profile.example', 'GenerationProfile')
            profile['port'] = float(peer.port)
            self.app.configure_model(obj('model_configure', operation_id='numeric-profile',
                                         expected_config_sha256=self.app.status()['config_sha256'], generation_profile=profile))
            (OUT / 'integer-controls.json').write_bytes(canonical(dict(request=request, profile=profile,
                                                                       wire_fixture_sha256=sha(case_path.read_bytes()))))
            view = self.app.ask_wait(request)
            self.assertEqual(view['attempt']['status'], 'completed')
            self.assertEqual(view['attempt']['request']['top_k'], 3.0)
            self.assertEqual([r['path'] for r in peer.requests], ['/tokenize', '/v1/chat/completions'])
            for value in (True, 3.5):
                with self.assertRaises(AppError) as ctx:
                    self.app.ask_wait(dict(self.request, request_id='invalid-numeric', top_k=value))
                self.assertEqual(ctx.exception.code, 'request_schema')
            (OUT / 'integer-controls-result.json').write_bytes(canonical(dict(view=view, requests=peer.requests, real_model=False)))
        finally:
            peer.finish()
        self.assertFalse(peer.errors)


class CliControl(unittest.TestCase):
    def test_new_query_save_reopen_new_import(self):
        logs = []
        with tempfile.TemporaryDirectory(prefix='lab96-cli-') as temp:
            work = Path(temp, 'workspace')
            def run(*arguments, expected=0):
                argv = [sys.executable, '-X', 'utf8', '-B', '-m', 'llm_study_assistant',
                        *arguments, '--workspace', str(work), '--json']
                result = subprocess.run(argv, cwd=temp, capture_output=True, text=True, encoding='utf-8', timeout=30)
                logs.append(dict(argv=argv, returncode=result.returncode, stdout=result.stdout, stderr=result.stderr))
                (OUT / 'cli-observations.json').write_text(json.dumps(logs, ensure_ascii=False, indent=2), encoding='utf-8')
                self.assertEqual(result.returncode, expected, result.stderr)
                return json.loads(result.stdout if result.stdout else result.stderr)
            status = run('init')
            task = run('task', 'create', '--title', '命令行新问题', '--task-id', 'reader-task')
            view = run('ask', '--task', task['task_id'], '--query', '为什么先查回执，而不是根据页面提示判断保存结果？')
            self.assertEqual(view['draft']['origin'], 'extract')
            self.assertIn('receipt-ack', {e['doc_id'] for e in view['packet']['evidence']})
            save = obj('save_note', operation_id='reader-save', task_id=task['task_id'],
                       draft_id=view['draft']['draft_id'], note_id='reader-note', expected_revision=0,
                       title='回执的含义', annotation='读者输入：下次保留原操作ID。')
            save_path = Path(temp, 'save.json'); save_path.write_bytes(canonical(save))
            receipt = run('note', 'save', '--input', str(save_path))
            note = run('note', 'show', '--note', 'reader-note')
            again = run('operation', '--id', 'reader-save')
            self.assertEqual(receipt, again)
            self.assertEqual(note['note']['revision'], 1)
            imp = obj('corpus_import', operation_id='new-reader-import', expected_index_sha256=status['index_sha256'],
                      documents=[dict(doc_id='not-in-fixtures', collection_id='course', title='实际新建的检查卡片',
                                      text='CLI_CARD_OCT06是这次检查新导入的文本：每次摘录都要保留原文位置。', course_path=None)])
            imp_path = Path(temp, 'import.json'); imp_path.write_bytes(canonical(imp))
            run('corpus', 'import', '--input', str(imp_path))
            fresh = run('ask', '--task', task['task_id'], '--query', 'CLI_CARD_OCT06')
            self.assertEqual([e['doc_id'] for e in fresh['packet']['evidence']], ['not-in-fixtures'])
            diagnosis = run('doctor', expected=1)
            self.assertFalse(diagnosis['model_contacted'])
            self.assertIn('release_not_built', [c['code'] for c in diagnosis['checks']])
            failure = run('ask', '--task', task['task_id'], '--query', '保存回执', '--generate', expected=1)
            self.assertEqual(failure['attempt']['stop_reason'], 'backend_not_configured')
            self.assertIsNone(failure['draft'])


def main():
    global OUT
    parser = argparse.ArgumentParser(); parser.add_argument('--out', required=True, type=Path)
    parser.add_argument('--only')
    args = parser.parse_args(); OUT = args.out; OUT.mkdir(parents=True, exist_ok=False)
    stream = io.StringIO()
    suite = (unittest.defaultTestLoader.loadTestsFromName(args.only, sys.modules[__name__]) if args.only else
             unittest.defaultTestLoader.loadTestsFromModule(sys.modules[__name__]))
    result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
    (OUT / 'unittest.txt').write_text(stream.getvalue(), encoding='utf-8')
    manifest, code_sha = source_manifest()
    (OUT / 'code-snapshot.json').write_bytes(canonical(manifest))
    report = dict(passed=result.wasSuccessful(), tests_run=result.testsRun,
                  failures=[dict(test=str(t), traceback=trace) for t, trace in result.failures],
                  errors=[dict(test=str(t), traceback=trace) for t, trace in result.errors],
                  code_snapshot_sha256=code_sha, scope='development controls/source CLI and authored loopback integer control',
                  installed_wheel=False, browser=False, real_model=False)
    (OUT / 'report.json').write_bytes(canonical(report))
    print(stream.getvalue())
    return 0 if result.wasSuccessful() else 1


if __name__ == '__main__':
    raise SystemExit(main())
